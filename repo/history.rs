use super::*;

impl Repo {
    /// 在当前提交的文件快照上应用暂存区修改，创建并保存新提交。
    /// 旧提交保持不变；新提交只记录直接父提交 ID，祖先通过父提交逐级查找。
    /// 保存成功后，将当前分支（分离 HEAD 时为 HEAD 本身）指向新提交。
    pub fn commit(&self, message: &str) -> Result<()> {
        crate::debug_log!("commit start message={}", message);
        let index = self.read_index()?;
        let merge_state = self.read_merge_state()?;
        let parent = self.head_commit_id()?;
        if let Some(state) = &merge_state {
            if parent.as_deref() != Some(state.ours.as_str()) {
                bail!("HEAD changed since the merge started; use reset --hard to abandon the merge");
            }
            self.read_commit(&state.theirs).context("merge parent is unavailable")?;
            // add 或 rm 表示用户确认了该冲突的解决结果；不靠扫描标记猜测是否解决。
            for path in &state.conflicts {
                if !index.entries.contains_key(path) && !index.removed.contains(path) {
                    bail!("unresolved merge conflict: {}; resolve it and use add or rm first", path);
                }
            }
        } else if !self.read_merge_conflicts()?.is_empty() {
            bail!("legacy merge has no saved parents; use reset --hard and merge again");
        }
        if index.entries.is_empty() && index.removed.is_empty() {
            bail!("nothing to commit (index is empty)")
        }

        // 读取旧快照得到内存中的独立数据，修改 tree 不会改写旧提交。
        // 暂存区只记录变更，因此从旧快照出发，才能保留未修改文件。
        // 先应用删除，再应用新增/修改。
        // 合并时从当次结果快照出发，保留另一分支自动合入的新增、修改与删除。
        let mut tree = match &merge_state {
            Some(state) => state.tree.clone(),
            None => self.head_tree()?,
        };
        for p in &index.removed {
            tree.remove(p);
        }
        for (p, oid) in index.entries {
            tree.insert(p, oid);
        }

        let mut parents: Vec<String> = parent.into_iter().collect();
        if let Some(state) = merge_state {
            parents.push(state.theirs);
        }
        let author = std::env::var("USER").unwrap_or_else(|_| "unknown".to_string());
        let timestamp = now_unix() as i64;
        let commit = Commit {
            tree,
            // 首次提交为 []，普通提交为 [HEAD]，冲突解决提交为 [原 HEAD, 被合并提交]。
            parents,
            // 兼容旧格式的单父提交字段；新提交统一使用上面的 parents。
            parent: None,
            message: message.to_string(),
            author,
            timestamp,
        };

        let raw = serde_json::to_vec(&commit)?;
        // 新建提交对象为 Hot，使用快速压缩
        let id = self.write_object_with_temp(&raw, crate::util::BlobTemperature::Hot)?;
        self.update_head_to_commit(&id)?;
        self.write_index(&Index::default())?;
        self.clear_merge_state()?;
        crate::debug_log!("commit done id={}", id);
        println!("[{}] {}", short_id(&id), message);
        Ok(())
    }

    /// 从 HEAD 向后打印提交链。
    pub fn log(&self) -> Result<()> {
        let mut cur = self.head_commit_id()?;
        if cur.is_none() {
            println!("no commits yet");
            return Ok(());
        }

        while let Some(id) = cur {
            let c = self.read_commit(&id)?;
            println!("commit {}", id);
            println!("Author: {}", c.author);
            println!("Date:   {}", c.timestamp);
            println!();
            println!("    {}", c.message);
            println!();
            cur = Self::commit_parents(&c).into_iter().next();
        }

        Ok(())
    }

    // 将工作区恢复到目标提交，并移动 HEAD。
    pub fn reset_hard(&self, commit: &str) -> Result<()> {
        let current = self.head_tree()?;
        let target = self.read_commit(commit)?;
        self.restore_tree(&current, &target.tree)?;
        self.update_head_to_commit(commit)?;
        self.write_index(&Index::default())?;
        self.clear_merge_state()?;
        println!("HEAD is now at {}", short_id(commit));
        Ok(())
    }
}
