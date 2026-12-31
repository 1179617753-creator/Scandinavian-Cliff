"""Optional, printable six-page field guide derived from the verified run. No network calls."""
import argparse
import csv
import json
from pathlib import Path

import pymupdf as pdf

W,H=1060,750
INK=(.075,.17,.21)
DIM=(.265,.365,.39)
TEAL=(.025,.43,.39)
RED=(.72,.25,.15)
BG=(.973,.973,.956)
LIGHT=(.889,.934,.91)
LINE=(.76,.82,.81)
WHITE=(1.,1.,1.)
CN=pdf.Font(fontname='china-s')
MONO=pdf.Font(fontname='cobo')
SANS=pdf.Font(fontname='hebo')


def write(x,y,text,size=16,color=INK,font='CN',max_width=None):
    text=str(text)
    f={'CN':CN,'cobo':MONO,'hebo':SANS}[font]
    width=f.text_length(text,fontsize=size)
    if max_width is not None and width>max_width:
        size*=max_width/width
        width=max_width
    if width+x>W-18 or y>H-12:
        raise ValueError('Text outside page: '+text)
    page.insert_text((x,y),text,fontsize=size,fontname=font,color=color)


def box(x,y,w,h,color):
    page.draw_rect(pdf.Rect(x,y,x+w,y+h),fill=color,color=None)


def rule(x,y,x2,color=LINE,width=1):
    page.draw_line((x,y),(x2,y),color=color,width=width)


def start(book,index,tag):
    global page
    page=book.new_page(width=W,height=H)
    page.insert_font(fontname='CN',fontbuffer=CN.buffer)
    box(0,0,W,H,BG)
    write(38,38,'P10   /   UV FIELD NOTES     +     '+tag,13,TEAL,'cobo')
    write(925,38,'0'+str(index)+'  /  06',13,DIM,'cobo')
    rule(38,53,1022,INK,1.5)


def note(x,y,heading,lines,width=290):
    write(x,y,heading,19,TEAL,'CN',width)
    for i,line in enumerate(lines):
        write(x,y+31+23*i,line,14,DIM,'CN',width)


def plate(book,data,index,label,image):
    start(book,index,label)
    page.insert_image(pdf.Rect(30,62,1030,712),filename=str(data/image),keep_proportion=True)
    if index==3:
        write(40,730,'固定同一 2K 目标后，在合格方案中优先选择接缝更少、实际净空更大的布局。',14,TEAL)
    else:
        write(40,730,'工程复验还要核对平台纹理格式、LOD Bias、驻留级、过滤和实际光照构建。',14,TEAL)


def make(data,path):
    if path.exists():
        raise FileExistsError(path)
    book=pdf.open()
    raw=json.loads((data/'summary.json').read_text(encoding='utf8'))
    rows=raw['objects']
    def require(cond):
        if not cond:
            raise ValueError('Unexpected fixture profile')
    require(raw['status']=='PASS' and raw['control_hits']==16 and list(rows)==['A_Arc','B_Screen','B_Trim'] and raw['gles'])
    names=['拱门框','百叶窗  /  唯一','百叶窗  /  饰带']
    start(book,1,'FIELD GUIDE')
    write(38,115,'模块建筑的 2K 纹理与 UV 验收',42)
    write(40,155,'用一扇拱门和两版百叶窗，核对密度、接缝、重叠与远景漏色。',20,DIM)
    page.insert_image(pdf.Rect(38,192,655,610),filename=str(data/'scene.jpg'),keep_proportion=True)
    box(680,192,342,119,INK)
    write(702,232,'BASE TEXTURE  /  2048 x 2048',13,(.69,.87,.83),'cobo')
    write(702,290,'512 px/m',47,WHITE,'hebo')
    note(684,357,'01    先按实长检查',[
        '64 px 检测格对应 12.5 cm。', '逐三角形检查，不让平均值掩盖端盖。'],320)
    note(684,462,'02    分清哪一层可复用',[
        '右上四片叶板共用饰带，右下逐面独占。','两版光照通道均为 36 岛，逐角一致。'],320)
    note(684,567,'03    最后用反例验证',[
        '16 个故障副本全部触发预期检查。','源文件与传输结果可在工作包内复验。'],320)
    write(38,639,'Cycles CPU   /   左侧为拱门，右侧为相同几何的两种纹理策略。',14,DIM)
    rule(38,679,1022)
    write(38,714,'实测  Blender 4.3.2  ·  Mesa llvmpipe 软件采样',15,TEAL)
    write(688,714,'待测  UE 5.9  ·  目标设备与静态照明',15,RED)
    start(book,2,'GEOMETRY')
    page.insert_image(pdf.Rect(15,75,732,705),filename=str(data/'atlas.png'),keep_proportion=True)
    write(750,127,'看哪三项？',29)
    note(750,192,'01    是否独占',[
        '拱门 UV0 切出 12 岛。百叶窗唯一版', '有 36 岛。饰带版仍有 36 岛，但只有',
        '18 个独占位置，许可重叠仅限六组。'],266)
    note(750,345,'02    是否够宽',[
        '以两岛占用区的最短距离算净空。', '包含或相交时净空取 0。光照图降至',
        '128 后，三版都不足 4 px。'],266)
    note(750,496,'03    是否真省资源',[
        '复用后唯一面积从 42.48% 降至', '20.04%。若仍用同一分辨率，空出',
        '的空间不会直接减少贴图显存。'],266)
    box(748,624,272,64,LIGHT)
    write(760,650,'表面 UV0    24 px  最低净空',15,TEAL)
    write(760,674,'光照 UV1      4 px  最低净空',15,TEAL)
    plate(book,data,3,'SEAM PLANS','seam-study.png')
    plate(book,data,4,'MIP FILTERING','mip-sweep.png')
    start(book,5,'FAILURE ATLAS')
    write(38,107,'故障索引',34)
    write(250,104,'在 Faults.blend 按对象名定位，或在 review.html 中切换故障样本。',17,DIM)
    bank={
      'centimetre':('整体比例缩至百分之一','核对世界矩阵和单位。当前密度约 51,200 px/m。'),
      'whole_stack':('未声明的整岛重叠','取消堆叠，或补齐经过验证的复用声明。'),
      'thin_sliver':('压入 0.125 px','三角形裁剪测出约 5.12 px²，不能只查像素中心。'),
      'gap_only':('净空只有 1.5 px','没有正面积相交。扩大净空后重查外边距。'),
      'quarter_area':('局部密度只有 256 px/m','端盖线性尺寸减半。恢复目标比例并重排。'),
      'equal_area':('密度不变，方向比变为 4','恢复长度和宽度比例，同时检查角差。'),
      'flip':('一面被镜像','检查带符号面积、图案方向与切线符号。'),
      'fold':('岛内折叠','交换错序的角点，复查同面三角形。'),
      'collapsed':('四角合到一点','重展开后重新计算切线基。'),
      'tile_exit':('越界 2 px','把岛移回留白范围，复核其他岛间距。'),
      'lost_seam':('硬边缝标记缺失','比对实际 UV 端点与网格缝标记。'),
      'welded_hard':('硬边两侧被误焊','沿硬边分开 UV，重新校准再打包。'),
      'lost_crease':('折边被平滑','按几何二面角和真实角点法线复核 Sharp。'),
      'trim_drift':('一片错位 2 px','同组许可失效，重新对齐四角和朝向。'),
      'lightmap_stack':('只有 UV1 出现重叠','保留 UV0，单独重排第二通道。'),
      'lightmap_missing':('UV1 不存在','建立独立光照通道后再检查导出顺序。')}
    with (data/'controls.csv').open(encoding='utf8') as f:
        faults=list(csv.DictReader(f))
    require(len(faults)==16)
    box(38,137,984,37,INK)
    for x,s in ((53,'对象名'),(310,'观测'),(565,'修复线索')):
        write(x,162,s,15,WHITE)
    for n,r in enumerate(faults):
        require(r['detected']=='True')
        key=r['case']
        desc,step=bank[key[2:]]
        y=174+n*31
        if n%2==0:
            box(38,y,984,31,LIGHT)
        write(53,y+21,key,14,INK,'cobo')
        write(310,y+21,desc,14,INK,'CN',238)
        write(565,y+21,step,14,DIM,'CN',440)
    rule(38,684,1022)
    write(38,716,'已实际重开 16 个故障网格。额外解析算例与策略测试另见 results/policy_tests.json。',15,TEAL)
    start(book,6,'HANDOFF')
    write(38,112,'交给引擎前，先记录证据',36)
    write(38,152,'第一轮保留自制 UV1。在另一个测试副本中比较自动重排。',18,DIM)
    labels=[(53,'模型'),(260,'尺寸 cm'),(492,'三角形'),(604,'UV0 净空'),(766,'UV1 净空'),(908,'违规重叠')]
    box(38,184,984,41,INK)
    for x,s in labels:
        write(x,211,s,15,WHITE)
    for i,rec in enumerate(rows.values()):
        y=225+i*46
        if i%2==0:
            box(38,y,984,46,LIGHT)
        m=rec['mesh']
        t=rec['texture']
        l=rec['lightmap']
        fields=[names[i],' x '.join(str(round(d*100)) for d in m['size_m']),m['triangles'],
                '%.2f px'%t['closest']['gap_px'],'%.2f px'%l['closest']['gap_px'],
                t['illegal_triangle_pairs']+l['illegal_triangle_pairs']]
        for j,((x,_),v) in enumerate(zip(labels,fields)):
            write(x,y+30,v,16,INK,'CN' if not j else 'cobo')
    note(39,420,'来自 Blender 的证据',[
        '两份原生文件实际重开，检查 3 个基准布局和 16 个故障副本。',
        'FBX 回读对齐 1,068 个角点，UV0、UV1 均无坐标偏移。',
        '标记缝未随 FBX 回来，需保留原生工程继续编辑。',
        '诊断色采样共 %s 次，设备为软件渲染器。'%format(raw['gles']['texture_samples'],',')],466)
    note(548,420,'UE 5.9 仍需实测',[
        '记录版本、导入器、单位、朝向、三角化与切线处理。',
        '用通道 0 检查材质，通道 1 检查实际静态光照 UV。',
        '核对实例覆盖、256 与 128 的构建差异，以及近远景漏色。',
        '记录纹理组、驻留级、压缩、过滤和实体 GPU。'],465)
    rule(38,575,1022)
    write(38,613,'从技能目录复跑',17,TEAL)
    write(38,646,'python3 -B scripts/run.py --reopen results',18,INK,'cobo')
    write(38,690,'详细口径见 references/metrics.md。官方文档索引见 Sources.csv。所有表面和测试信号均为原创合成内容。',15,DIM)
    book.set_toc([[1,s,i+1] for i,s in enumerate(['UV 验收','双通道布局','切缝取舍','软件过滤实测','故障定位','引擎交接'])])
    book.set_metadata({'title':'模块建筑的 2K 纹理与 UV 验收','subject':'Blender 4.3.2 / Phase 10'})
    book.subset_fonts()
    book.save(path,garbage=4,deflate=True)
    book.close()
    with pdf.open(path) as review:
        require(len(review)==6 and all(p.get_text().strip() for p in review))
    print('Guide:',path.name, path.stat().st_size,'bytes')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    opt=parser.parse_args()
    make(opt.directory,opt.output or opt.directory/'FieldGuide.pdf')
