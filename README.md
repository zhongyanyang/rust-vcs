# MyVCS · Rust 本地版本控制系统

MyVCS 是一个使用 Rust 实现的命令行版本控制项目，提供文件暂存、快照提交、历史查看、分支切换、三方合并以及对象库维护功能。项目围绕「工作区 → 暂存区 → 提交快照」组织代码，适合用于操作系统课程实验和版本控制原理学习。

底层采用 SHA-256 内容寻址、zlib 压缩和自定义增量存储，并针对 openEuler 实现文件系统感知的 I/O 与页缓存优化。MyVCS 使用独立的 `.myvcs` 数据格式，不与 Git 仓库格式互通。

## 构建与安装

需要 **Rust 1.88 或更新版本**及 Cargo，项目使用 Rust 2024 edition。Windows 还需准备对应 Rust 工具链所需的链接器，例如 MSVC 工具链的 Visual Studio C++ Build Tools；Linux 需具备 C 链接工具。

```sh
git clone https://github.com/zhongyanyang/rust-vcs.git
cd rust-vcs
cargo build --release
```

生成程序位于 `target/release/myvcs`，Windows 下为 `target/release/myvcs.exe`。

如需在任意目录使用 `myvcs` 命令，可安装到 Cargo 的可执行文件目录，并确认该目录已加入 `PATH`：

```sh
cargo install --path .
myvcs --help
```

## 五分钟上手

以下示例使用已安装的 `myvcs`，可在 PowerShell 或常见 Linux shell 中逐行执行。请在新建的实验目录中操作。

```sh
mkdir myvcs-demo
cd myvcs-demo
myvcs init

echo "hello" > notes.txt
myvcs add notes.txt
myvcs status
myvcs commit -m "Record first version"

echo "hello, myvcs" > notes.txt
myvcs diff notes.txt
myvcs add notes.txt
myvcs commit -m "Update notes"
myvcs log
```

`init` 创建 `.myvcs` 目录、默认 `main` 分支和一个空的初始提交。`add` 保存指定路径当前的文件内容，`commit` 将暂存变更应用到上一份快照，并在成功后清空暂存区。

### 创建分支并合并

```sh
myvcs branch feature
myvcs checkout feature
echo "Work on feature branch" > feature.txt
myvcs add feature.txt
myvcs commit -m "Add feature notes"
myvcs checkout main
myvcs merge feature
myvcs verify
```

`branch feature` 只创建分支，切换需要单独执行 `checkout`。当前分支是目标分支的祖先时，合并会直接快进；历史分叉时，程序查找共同祖先并执行三方合并，无冲突则自动创建包含两个父提交的合并提交。

### 处理合并冲突

出现冲突后，用 `myvcs status` 查看路径，编辑文本文件中的 `<<<<<<< OURS`、`=======`、`>>>>>>> THEIRS` 区域，保存最终内容后执行：

```sh
myvcs add notes.txt
myvcs commit -m "Resolve merge conflict"
```

将 `notes.txt` 替换为实际冲突文件，并对每个冲突路径执行 `add`；若解决方案是删除文件，则执行 `myvcs rm <path>`。冲突上下文会持久化，后续手动提交仍会保留双方父提交。二进制冲突需自行恢复或提供最终文件，再进行暂存。

## 命令速查

| 命令 | 用途 |
| --- | --- |
| `myvcs init` | 在当前目录初始化仓库 |
| `myvcs add <path>...` | 暂存文件或递归暂存目录 |
| `myvcs rm <path>...` | 删除文件或目录中的受跟踪文件，并暂存删除 |
| `myvcs status` | 查看暂存、工作区、未跟踪文件及冲突状态 |
| `myvcs diff [path]` | 查看 HEAD 快照与工作区之间的文本差异 |
| `myvcs commit -m "message"` | 提交暂存区变更 |
| `myvcs log` | 从 HEAD 沿第一父提交查看历史 |
| `myvcs branch` | 列出分支，当前分支带 `*` 标记 |
| `myvcs branch <name>` | 从当前提交创建分支 |
| `myvcs branch -d <name>` | 删除分支引用 |
| `myvcs checkout <branch-or-id>` | 切换到分支或指定提交 |
| `myvcs merge <branch-or-id>` | 将目标分支或提交合并到当前版本 |
| `myvcs reset <branch-or-id> --hard` | 恢复目标快照并移动当前 HEAD |
| `myvcs gc` | 清理不可达对象，并按策略尝试增量压缩 |
| `myvcs verify` | 检查可达提交与文件内容的哈希完整性 |

提交参数请使用 `myvcs log` 输出的**完整 64 位对象 ID**或分支名；当前未实现短 ID 解析。切换到提交 ID 后会进入分离 HEAD 状态。

## 存储与代码结构

每份提交记录文件路径到 blob ID 的映射、父提交、作者、时间和提交说明。文件内容与提交均通过哈希寻址，相同内容可复用已有对象。增量 blob 通过基础对象与复制／插入指令重建内容。

```text
.myvcs/
├── HEAD                  当前分支引用或分离 HEAD 的提交 ID
├── index.json            待提交的新增、修改和删除记录
├── objects/              按哈希前缀分目录保存的压缩对象
├── refs/heads/           各分支的提交 ID
├── repo.lock             仓库操作锁
├── status-cache.json     执行 status 时维护的文件指纹缓存
└── merge-state.json      存在合并冲突时保存的上下文
```

| 源文件 | 职责 |
| --- | --- |
| `main.rs` / `cli.rs` | 命令行入口、参数定义与分派 |
| `model.rs` | 提交、暂存区、合并状态及增量对象的数据结构 |
| `repo/core.rs` | 仓库发现、初始化、对象读写、引用与文件锁 |
| `repo/workspace.rs` | 文件暂存、删除、状态与差异 |
| `repo/history.rs` | 创建提交、历史遍历与重置 |
| `repo/branch_merge.rs` | 分支管理、切换、共同祖先查找与合并 |
| `repo/commit_graph.rs` | 提交图及祖先关系查询加速 |
| `repo/gc_verify.rs` | 对象回收、增量优化与完整性检查 |
| `util.rs` | 哈希、压缩、增量算法和平台相关 I/O 辅助 |

## openEuler 与运行参数

程序识别 `/etc/os-release` 中的 `ID=openeuler` 后，在相关操作中启用平台优化：根据文件系统和内存条件选择 I/O 缓冲区，为冷热对象发送页缓存建议，在适用时预分配 EulerFS 文件空间，并根据系统负载决定是否执行深度增量优化。大文件读取也支持 mmap；具体行为取决于系统能力和配置。

常用环境变量如下，可在运行命令前由当前 shell 设置：

| 环境变量 | 作用 |
| --- | --- |
| `MYVCS_DEBUG=1` | 打开详细调试日志 |
| `MYVCS_IO_CHUNK_KB` | 指定 I/O 缓冲区大小，范围为 64–4096 KiB |
| `MYVCS_DISABLE_MMAP=1` | 关闭 mmap 读取 |
| `MYVCS_FORCE_DEEP_DELTA=1` | 强制执行深度增量优化 |
| `MYVCS_DISABLE_DEEP_DELTA=1` | 跳过深度增量优化；强制开启参数优先 |
| `MYVCS_DEEP_DELTA_LOAD_RATIO` | 设置 openEuler 深度增量优化的负载比例阈值，默认 0.8 |

## 当前边界与注意事项

- 尚未提供远程同步、标签、stash 或可配置的忽略规则；目录遍历会跳过仓库根目录下的 `.myvcs`、`.git` 和 `target`。
- `diff` 比较 HEAD 与工作区，未提供暂存区差异模式；`log` 沿第一父提交遍历，不展示完整分支图。
- 三方合并按文件内容判断双方是否修改，同一文件的不同修改仍可能产生冲突，需要手动处理。
- `checkout` 和 `reset --hard` 会恢复文件、清空暂存区和合并状态；执行前请提交或另行备份要保留的修改。合并前也应保持工作区和暂存区干净。
- `status` 缓存使用秒级修改时间和文件大小，两者都不变时可能漏掉内容变化。
- 残缺仓库重新执行 `init` 可能覆盖原分支引用，详见 [PROBLEMS.md](PROBLEMS.md)。

## 开发与验证

```sh
cargo check
cargo test
```

仓库内包含增量编码、平台参数解析、祖先关系和合并流程等单元测试。更多开发说明见 [HANDOFF.md](HANDOFF.md)。
