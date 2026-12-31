"""A spatial diagnostic drawn from evaluated positions. No external fonts, tiles or assets."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from verify import read_table,accepted

def create(out):
    out=Path(out)
    rows=read_table(out/'base.csv')
    live=accepted(rows)
    cfg=json.loads((out/'scene.json').read_text(encoding='utf8'))['cases']
    check=json.loads((out/'checks.json').read_text(encoding='utf8'))
    base=check['cases']['base']
    cut=check['edits']['cut']
    road=check['edits']['route']
    rules=cfg['base']['settings']
    s=22
    ink='#172e33'
    field='#f1f4ed'
    paper='#fbfbf7'
    slate='#4e6162'
    red='#be4029'
    gold='#d0962e'
    colors=['#17674e','#667887','#8da32c']
    svg=ET.Element('svg',xmlns='http://www.w3.org/2000/svg',viewBox='0 0 1376 908',width='1376',height='908',
                   attrib={'font-family':'Noto Sans CJK SC, Microsoft YaHei, Arial, sans-serif'})
    ET.SubElement(svg,'title').text='散布验收｜同一批候选，三个空间决策'
    def item(tag,parent=svg,**attr):
        return ET.SubElement(parent,tag,{k.replace('_','-'):str(v) for k,v in attr.items()})
    def label(x,y,content,size=18,color=ink,weight='normal',parent=svg,**kw):
        item('text',parent,x=x,y=y,font_size=size,font_weight=weight,fill=color,**kw).text=content
    def xy(t):
        return (round(494+s*t[0],3),round(484-s*t[1],3))
    def poly(points,width,color,**kw):
        pts=' '.join('%.2f,%.2f'%xy(t) for t in points)
        item('polyline',plot,points=pts,fill='none',stroke=color,stroke_width=width,
             stroke_linecap='round',stroke_linejoin='round',**kw)
    item('rect',x=0,y=0,width=1376,height=908,fill=paper)
    label(54,52,'PHASE 08    /    NATIVE GN     •     XY     /     40 × 28 m',15,slate,'bold',letter_spacing=2)
    label(52,104,'折线路径、资产足迹与局部删点',37,ink,'bold')
    label(54,141,'俯视图按真实米制坐标绘制。圆盘表示缩放后的投影包络，悬停可查看点 ID。',18,slate)
    clip=item('clipPath',item('defs'),id='patch')
    item('rect',clip,x=54,y=176,width=880,height=616)
    item('rect',x=54,y=176,width=880,height=616,fill=field,stroke='#cbd5ca')
    plot=item('g',clip_path='url(#patch)')
    for x in range(-20,21,5):
        poly([(x,-14),(x,14)],1,'#dfe5db')
        label(xy((x,0))[0],818,str(x),14,slate,text_anchor='middle')
    for y in range(-10,11,5):
        poly([(-20,y),(20,y)],1,'#dfe5db')
        label(41,xy((0,y))[1]+4,str(y),14,slate,text_anchor='end')
    half=rules['Half road m']
    poly(cfg['base']['route'],round(2*s*(half+rules['Verge m']),2),'#dac09a')
    poly(cfg['base']['route'],round(2*s*half,2),'#f1dfbd')
    poly(cfg['base']['route'],2.2,'#ad7b38',stroke_dasharray='7 7')
    poly(cfg['route']['route'][2:5],2.6,'#744692',stroke_dasharray='10 6')
    cx,cy=xy(cfg['base']['center'])
    item('circle',plot,cx=cx,cy=cy,r=s*rules['Cut radius m'],fill='#f9bfad',fill_opacity=.35,
         stroke=red,stroke_width=2.3,stroke_dasharray='7 4')
    for k,r in rows.items():
        x,y=xy((r['x'],r['y']))
        g=item('g',plot)
        item('title',g).text=f"ID {k} • slope {r['slope']:.3f}° • radius {r['radius']:.3f} m • road {r['path']:.3f} m"
        if k in live:
            c=colors[r['variant']]
            item('circle',g,cx=x,cy=y,r=round(r['radius']*s,3),fill=c,fill_opacity=.16,stroke=c,stroke_width=1.5)
            item('circle',g,cx=x,cy=y,r=3.7,fill=c)
        if r['bad_slope']:
            item('path',g,d=f'M{x-5},{y-5}l10,10m-10,0l10,-10',fill='none',stroke='#888879',stroke_width=1.8)
        if r['bad_road']:
            item('circle',g,cx=x,cy=y,r=5.6,fill='none',stroke=gold,stroke_width=2.4)
        if k in cut['removed']:
            item('circle',g,cx=x,cy=y,r=round(r['radius']*s+2,2),fill='none',stroke=red,stroke_width=2.8)
        if k in road['removed']+road['added']:
            item('rect',g,x=x-9,y=y-9,width=18,height=18,fill=paper,stroke='#744692',stroke_width=1.5)
            label(x,y+6,'+' if k in road['added'] else '−',17,'#744692','bold',g,text_anchor='middle')
    for i,(c,t) in enumerate(zip(colors,('松树','页岩','竹簇'))):
        item('circle',cx=61+i*145,cy=858,r=8,fill=c)
        label(79+i*145,864,f"{t}  {base['variants'][i]}",17,ink)
    label(488,864,'×   超坡',17,slate)
    label(607,864,'○   道路拒绝',17,'#996300')
    label(775,864,'+Y ↑      +X →',15,slate)
    def line(y):
        item('line',x1=985,x2=1320,y1=y,y2=y,stroke='#d3dcd4')
    label(986,193,'01   基准筛选',21,ink,'bold')
    label(983,254,f"{base['candidates']}  →  {base['kept']}",42,colors[0],'bold')
    label(986,292,f"坡度拒绝 {base['slope_rejects']} 个，道路拒绝 {base['route_rejects']} 个。",17,slate)
    label(986,324,f"两项重叠 {base['slope_route_overlap']} 个，按并集剔除。",17,slate)
    line(354)
    label(986,398,'02   红圈内新增禁区',21,red,'bold')
    label(986,441,f"移除 {len(cut['removed'])} 个，保留 {cut['common']} 个。",18,ink)
    label(986,475,f"最大位移 {cut['max_displacement_m']:.3f} m。",17,slate)
    label(986,509,f"按 ID 重抽有 {cut['id_roll_changes']} 个变体改变。",17,slate)
    label(986,543,f"改用 Index 则会改变 {cut['index_roll_changes']} 个。",17,slate)
    line(575)
    label(986,618,'03   紫虚线所示路线改动',21,'#744692','bold')
    label(986,658,f"新增 {len(road['added'])} 个，移除 {len(road['removed'])} 个。",18,ink)
    label(986,692,f"{road['common']} 个共同实例的位置与样式不变。",17,slate)
    line(724)
    label(986,770,'横向距离与三维距离分开验收',17,ink,'bold')
    label(986,810,f"三维最小距离    {base['kept_min_3d_m']:.4f} m",16,slate)
    label(986,844,f"平面最小距离    {base['kept_min_xy_m']:.4f} m",16,slate)
    ET.ElementTree(svg).write(out/'footprints.svg',encoding='utf-8',xml_declaration=True)
