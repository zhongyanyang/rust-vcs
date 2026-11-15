from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
import html

OUT = Path(__file__).resolve().parent
S = 2
REG = 'C:/Windows/Fonts/msyh.ttc'
BOLD = 'C:/Windows/Fonts/msyhbd.ttc'

class Canvas:
    def __init__(self):
        self.im = Image.new('RGB', (1600*S, 900*S), 'white')
        self.d = ImageDraw.Draw(self.im)
        self.svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="3200" height="1800" viewBox="0 0 1600 900">', '<rect width="1600" height="900" fill="white"/>']

    def rect(self, box, fill='white', stroke='black', width=1.5, dash=False):
        x,y,x2,y2 = box
        self.d.rectangle(tuple(round(v*S) for v in box), fill=fill, outline=None)
        if stroke:
            self.line([(x,y),(x2,y),(x2,y2),(x,y2),(x,y)], stroke, width, dash)
        self.svg.append(f'<rect x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" fill="{fill or "none"}" stroke="none"/>')
        if stroke:
            self.svg.append(f'<rect x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" fill="none" stroke="{stroke}" stroke-width="{width}"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')

    def line(self, pts, color='black', width=1.5, dash=False):
        if dash:
            for (x,y),(xx,yy) in zip(pts,pts[1:]):
                length=math.hypot(xx-x,yy-y)
                for a in range(0,math.ceil(length),12):
                    b=min(a+7,length)
                    self.d.line([(S*(x+(xx-x)*a/length),S*(y+(yy-y)*a/length)),(S*(x+(xx-x)*b/length),S*(y+(yy-y)*b/length))], fill=color, width=round(width*S))
        else:
            self.d.line([(round(x*S),round(y*S)) for x,y in pts],fill=color,width=round(width*S),joint='curve')
        self.svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{color}" stroke-width="{width}"'+(' stroke-dasharray="7 5"' if dash else '')+'/>')

    def text(self,x,y,t,size=24,bold=False,fill='black',anchor='left'):
        font=ImageFont.truetype(BOLD if bold else REG,round(size*S))
        w=self.d.textlength(t,font=font)/S
        if anchor=='center': x-=w/2
        if anchor=='right': x-=w
        self.d.text((round(x*S),round(y*S)),t,font=font,fill=fill,anchor='lt')
        self.svg.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" dominant-baseline="text-before-edge">{html.escape(t)}</text>')
        return w

    def arrow(self,pts,width=2,color='black',head=9):
        self.line(pts,color,width)
        x,y=pts[-1]; px,py=pts[-2]
        a=math.atan2(y-py,x-px)
        p1=(x-head*math.cos(a-.45),y-head*math.sin(a-.45))
        p2=(x-head*math.cos(a+.45),y-head*math.sin(a+.45))
        self.line([p1,(x,y),p2],color,width)

    def circle(self,x,y,r,fill='white',stroke='black',width=2):
        self.d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=fill,outline=stroke,width=round(width*S))
        self.svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def save(self,name):
        self.im.save(OUT/f'{name}.png',dpi=(200,200))
        (OUT/f'{name}.svg').write_text('\n'.join(self.svg+['</svg>']),encoding='utf-8')

def header(c,num,title,subtitle):
    c.text(70,38,'VERSION CONTROL SYSTEM',17,bold=True)
    c.text(1530,38,f'概念示意  /  {num}',17,anchor='right')
    c.line([(70,72),(1530,72)],width=1)
    c.text(70,99,title,42,bold=True)
    c.text(70,163,subtitle,22)

def panel(c,x,title,en):
    c.rect((x,235,x+420,568),width=2)
    c.text(x+25,257,title,29,bold=True)
    c.text(x+395,267,en,15,anchor='right')
    c.line([(x,307),(x+420,307)],width=1)

def file_icon(c,x,y):
    c.line([(x,y),(x+24,y),(x+34,y+10),(x+34,y+42),(x,y+42),(x,y)],width=1.5)
    c.line([(x+24,y),(x+24,y+10),(x+34,y+10)],width=1.2)
    c.line([(x+7,y+22),(x+26,y+22)],width=1.2)
    c.line([(x+7,y+30),(x+24,y+30)],width=1.2)

def make_first():
    c=Canvas()
    header(c,'01','从文件修改到版本历史','选择要保存的内容，再生成一个完整的项目版本。')
    panel(c,70,'工作区','WORKING TREE')
    panel(c,590,'暂存区','STAGING AREA')
    panel(c,1110,'版本仓库','REPOSITORY')
    for y,label,sub in [(333,'新文件','尚未跟踪'),(422,'已有文件','已在工作区修改')]:
        c.rect((95,y,465,y+70),width=1)
        file_icon(c,112,y+14)
        c.text(162,y+10,label,22,bold=True)
        c.text(162,y+41,sub,17)
    c.text(95,526,'平时在这里打开、编辑文件',19)
    for y,label in [(333,'新文件 · 当前内容'),(422,'已有文件 · 暂存时内容')]:
        c.rect((615,y,985,y+70),width=1)
        file_icon(c,632,y+14)
        c.text(682,y+23,label,21,bold=True)
    c.text(615,526,'选定下一次提交要更新的内容',19)
    c.text(540,355,'add',24,bold=True,anchor='center')
    c.arrow([(508,402),(572,402)],width=2.3)
    c.text(1060,355,'commit',21,bold=True,anchor='center')
    c.arrow([(1028,402),(1092,402)],width=2.3)
    c.rect((1150,342,1490,481),width=1.5)
    c.rect((1143,335,1483,474),width=1.5)
    c.rect((1136,328,1476,467),width=1.5)
    c.text(1306,350,'完整项目快照',26,bold=True,anchor='center')
    for x in [1205,1289,1373]: file_icon(c,x,403)
    c.text(1136,492,'提交信息',20,bold=True)
    c.text(1136,527,'父提交 · 修改说明 · 作者 · 时间',17)
    c.rect((70,603,790,676),width=1)
    c.text(92,625,'首次 add',21,bold=True)
    c.text(217,626,'开始跟踪新文件，并暂存当前内容',20)
    c.rect((810,603,1530,676),width=1)
    c.text(832,625,'再次 add',21,bold=True)
    c.text(957,626,'将后续修改更新到暂存区',20)
    c.rect((70,716,1530,844),width=1)
    c.text(95,738,'版本仓库中的历史',23,bold=True)
    c.text(95,777,'提交相连，形成修改路径',18)
    c.arrow([(435,750),(937,750)],width=1.7)
    c.arrow([(625,750),(700,807),(937,807)],width=1.7)
    for x,label in [(445,'v0'),(625,'v1'),(835,'v2')]:
        c.circle(x,750,10,fill='black')
        c.text(x,769,label,17,anchor='center')
    c.circle(835,807,10,fill='white')
    c.text(850,817,'另一分支',16)
    c.text(970,739,'主分支',18)
    c.line([(1082,737),(1082,824)],width=1)
    c.text(1110,741,'回看与恢复',21,bold=True)
    c.text(1110,783,'通过分支开展不同的修改路径',19)
    c.save('01_vcs_workflow')

def state_card(c,x,y,w,code,description,new=False,dashed=False):
    fill='black' if new else 'white'
    fg='white' if new else 'black'
    c.rect((x,y,x+w,y+79),fill=fill,width=1.6,dash=dashed)
    c.text(x+20,y+18,code,32,bold=True,fill=fg)
    c.text(x+w-18,y+30,description,19,fill=fg,anchor='right')

def make_second():
    c=Canvas()
    header(c,'02','一次提交，得到完整项目快照','只暂存 A、B 的改动：新提交更新 A、B，C 沿用上一版本的内容。')
    cols=[(70,310,'上一版本','已提交的快照'),(450,310,'工作区','A、B、C 均已修改'),(830,310,'暂存区','只选入 A、B'),(1210,320,'新提交','完整项目快照')]
    for x,w,title,sub in cols:
        c.rect((x,245,x+w,659),width=2 if x in [70,1210] else 1)
        c.text(x+w/2,266,title,28,bold=True,anchor='center')
        c.text(x+w/2,307,sub,18,anchor='center')
        c.line([(x,342),(x+w,342)],width=1)
    for x,label in [(415,'编辑'),(795,'add'),(1175,'commit')]:
        c.text(x,266,label,16 if label=='commit' else 18,bold=True,anchor='center')
        c.arrow([(x-26,316),(x+26,316)],width=2)
    ys=[362,458,554]
    for i,(letter,y) in enumerate(zip('ABC',ys)):
        state_card(c,89,y,272,letter+'0','原内容')
        state_card(c,469,y,272,letter+'1','修改后',new=True)
        if letter!='C':
            state_card(c,849,y,272,letter+'1','已暂存',new=True)
            state_card(c,1229,y,282,letter+'1','使用暂存内容',new=True)
        else:
            c.rect((849,y,1121,y+79),width=1.4,dash=True)
            c.text(985,y+26,'未选入本次更新',20,anchor='center')
            state_card(c,1229,y,282,'C0','沿用上一版本')
    c.arrow([(605,659),(605,708)],width=1.5,head=7)
    c.circle(605,659,3,fill='black',width=1)
    c.rect((70,708,760,788),width=1)
    c.text(93,725,'C1 仍保留在工作区',23,bold=True)
    c.text(93,759,'可以之后再 add，并在后续提交中保存。',18)
    c.rect((830,708,1530,788),width=1)
    c.text(853,725,'新快照包含 A1、B1、C0',23,bold=True)
    c.text(853,759,'未暂存 C 的修改，不会让 C 从新版本中消失。',18)
    c.rect((70,820,1530,875),fill='black',stroke=None)
    c.text(800,833,'完整项目版本  =  上一版本  +  本次暂存的更新',25,bold=True,fill='white',anchor='center')
    # A compact key uses both fill and literal version identifiers.
    c.text(70,675,'0 = 原内容    1 = 修改后内容',16)
    c.save('02_commit_snapshot')

if __name__=='__main__':
    make_first()
    make_second()
    print(str(OUT))
