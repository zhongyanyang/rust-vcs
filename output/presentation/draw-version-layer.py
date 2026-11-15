from pathlib import Path
from html import escape

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).parent
WIDTH, HEIGHT, SCALE = 1600, 710, 2
im = Image.new('RGB', (WIDTH * SCALE, HEIGHT * SCALE), 'white')
draw = ImageDraw.Draw(im)
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
       '<title>MyVCS 版本管理层文件架构</title>',
       '<desc>repo/mod.rs 定义 Repo，组织工作区、提交历史、分支合并和仓库维护。分支合并使用提交代数缓存。model.rs 与 core.rs 提供共享支持。实线表示组织关系，虚线表示辅助依赖。</desc>',
       '<rect width="1600" height="710" fill="white"/>']


def line(points, dash=False, width=2):
    coords = [(round(x * SCALE), round(y * SCALE)) for x, y in points]
    if dash:
        for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
            distance = ((x2-x1)**2 + (y2-y1)**2)**0.5
            for start in range(0, int(distance), 16):
                stop = min(start + 9, distance)
                draw.line([(x1+(x2-x1)*start/distance, y1+(y2-y1)*start/distance),
                           (x1+(x2-x1)*stop/distance, y1+(y2-y1)*stop/distance)],
                          fill='black', width=round(width*SCALE))
    else:
        draw.line(coords, fill='black', width=round(width*SCALE))
    pts = ' '.join(f'{x},{y}' for x,y in points)
    dash_attr = ' stroke-dasharray="5 4"' if dash else ''
    svg.append(f'<polyline points="{pts}" fill="none" stroke="black" stroke-width="{width}"{dash_attr}/>')


def box(x, y, w, h, width=2):
    draw.rectangle((x*SCALE,y*SCALE,(x+w)*SCALE,(y+h)*SCALE), outline='black',width=width*SCALE)
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white" stroke="black" stroke-width="{width}"/>')


def text(x, y, value, size=28, code=False, bold=False):
    font_path = r'C:\Windows\Fonts\consola.ttf' if code else r'C:\Windows\Fonts\msyh.ttc'
    font = ImageFont.truetype(font_path, size*SCALE, index=1 if bold and not code else 0)
    draw.text((x*SCALE,y*SCALE),value,font=font,fill='black',anchor='mm')
    family = 'Consolas, monospace' if code else "'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
    svg.append(f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" font-family="{family}" font-size="{size}" font-weight="{600 if bold else 400}" fill="black">{escape(value)}</text>')


# File organization is distinct from the dashed helper dependency below.
line([(800,138),(800,184)])
line([(220,184),(1380,184)])
centers = [220,607,993,1380]
for center in centers:
    line([(center,184),(center,228)])

box(530,32,540,106)
text(800,67,'repo/mod.rs',32,code=True)
text(800,109,'Repo · 统一组织仓库操作',27)

nodes = [
    (55, 'workspace.rs', '工作区与暂存管理', 'add / rm / status / diff'),
    (442, 'history.rs', '提交与版本恢复', 'commit / log / reset'),
    (828, 'branch_merge.rs', '分支与合并', 'branch / checkout / merge'),
    (1215, 'gc_verify.rs', '仓库维护', 'gc / verify'),
]
for x, filename, role, commands in nodes:
    box(x,228,330,130)
    text(x+165,259,filename,28,code=True)
    text(x+165,300,role,26)
    text(x+165,336,commands,21,code=True)

line([(993,358),(993,403)],dash=True)
line([(987,394),(993,403),(999,394)])
box(828,403,330,85)
text(993,430,'commit_graph.rs',27,code=True)
text(993,465,'提交代数缓存',24)

line([(55,528),(1545,528)],width=1)
text(800,553,'共享支持',23)
box(55,585,718,92,width=1)
text(414,611,'model.rs',27,code=True)
text(414,650,'Index / Commit 等数据结构',24)
box(827,585,718,92,width=1)
text(1186,611,'repo/core.rs',27,code=True)
text(1186,650,'对象读写、引用更新、仓库锁',24)

svg.append('</svg>')
svg_path = OUT / 'version-management-layer.svg'
png_path = OUT / 'version-management-layer.png'
svg_path.write_text('\n'.join(svg), encoding='utf-8')
im.save(png_path, dpi=(192,192))
print(png_path)
print(svg_path)
