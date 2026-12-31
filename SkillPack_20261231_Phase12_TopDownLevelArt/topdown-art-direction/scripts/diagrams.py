"""Original SVG diagrams. All art is generated from authored geometry and measured rows."""
from pathlib import Path
from html import escape
import argparse
import csv
import json
import math
import random
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parents[1]/'topdown-camera-audit'/'scripts'))
from model import SCENE, obstacles

INK='#183f3d'
DARK='#102f31'
TEAL='#248078'
PALE='#d5e2ce'
MINT='#8ed6bb'
PAPER='#faf7ec'
SAND='#e9dfc6'
GREY='#63807a'
RED='#bd4731'
ORANGE='#edb760'
BLUE='#337991'
WHITE='#fffdf6'
BORDER='#d9ddcc'
FONT="'Noto Sans CJK SC','Microsoft YaHei','PingFang SC',sans-serif"


def f(x):
    return ('%.2f'%x).rstrip('0').rstrip('.')


class Svg:
    def __init__(self,w,h,bg=PAPER):
        self.w,self.h=w,h
        self.buf=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">']
        self.rect(0,0,w,h,bg)

    def raw(self,q):
        self.buf.append(q)

    def rect(self,x,y,w,h,fill,rx=0,stroke='none',sw=1,op=1):
        self.raw(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(rx)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')

    def line(self,x1,y1,x2,y2,color=INK,sw=1,dash='',op=1):
        self.raw(f'<path d="M{f(x1)} {f(y1)} L{f(x2)} {f(y2)}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-dasharray="{dash or "none"}" opacity="{op}" stroke-linecap="round"/>')

    def path(self,pts,color,sw=1,fill='none',close=False,dash='',op=1):
        d='M'+' L'.join(f'{f(x)} {f(y)}' for x,y in pts)+(' Z' if close else '')
        self.raw(f'<path d="{d}" stroke="{color}" stroke-width="{sw}" fill="{fill}" opacity="{op}" stroke-dasharray="{dash or "none"}" stroke-linejoin="round" stroke-linecap="round"/>')

    def circle(self,x,y,r,fill,stroke='none',sw=1,op=1):
        self.raw(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')

    def text(self,x,y,s,size=20,col=INK,bold=500,align='start',spacing=0):
        self.raw(f'<text x="{f(x)}" y="{f(y)}" text-anchor="{align}" fill="{col}" font-size="{size}" font-weight="{bold}" letter-spacing="{spacing}">{escape(str(s))}</text>')

    def badge(self,x,y,n,c=INK):
        self.circle(x,y,16,c,WHITE,2)
        self.text(x,y+6,n,16,WHITE,700,'middle')

    def tip(self,x,y,angle,col=INK,r=12):
        pts=[(x+math.cos(angle+a)*k,y+math.sin(angle+a)*k) for k,a in [(r,0),(r*.84,2.47),(r*.39,math.pi),(r*.84,-2.47)]]
        self.path(pts,col,1,col,True)

    def save(self,dest):
        dest.write_text('\n'.join(self.buf+['</svg>'])+'\n',encoding='utf-8')


def footprint(g,x,y):  # World to map, one metre is 28 px.
    return 417+x*28,381-y*28


def plan(out,data,placement=False):
    g=Svg(1240,756)
    rng=random.Random(616)
    g.rect(12,12,810,732,'#cedac4',15)
    g.raw('<defs><clipPath id="base"><rect x="12" y="12" width="810" height="732" rx="15"/></clipPath></defs><g clip-path="url(#base)">')
    P=lambda x,y:footprint(g,x,y)
    def R(x,y,w,d,color,rr=0,stroke='none',sw=1):
        u,v=P(x-w/2,y+d/2)
        g.rect(u,v,w*28,d*28,color,rr,stroke,sw)
    def sym(x,y,t,col=INK):
        u,v=P(x,y)
        g.badge(u,v,t,col)
    R(-6.525,0,3.35,30,'#57989c')
    for k in range(135):
        x,y=P(rng.uniform(-8.13,-4.92),rng.uniform(-13,13))
        g.line(x,y,x+2.5,y+rng.uniform(4,19),'#9bcdbe',1.5,op=.6)
    R(0,9.46,9.86,7.83,'#becbad')
    for i in range(4):
        for j in (-1,1):
            pts=[P(j*x,y+i*.34) for x,y in [(1.6,3.6),(3.3,3.78),(4.7,4.7),(5.02,6.5)]]
            g.path(pts,'#8ea286',1.7)
    for i in range(1174):
        x,y=rng.uniform(-14.7,14.7),rng.uniform(-13.3,13.3)
        if abs(x)<3.18 or abs(y)<2.11 or -8.48<x<-4.65 or (6.2<x<11.5 and 0<y<5.38):
            continue
        if (x+10.26)**2+(y-1.6)**2<3 or (abs(x)<4.2 and 0<y<7.2):
            continue
        u,v=P(x,y)
        radius=rng.uniform(8.5,21.5)
        color=rng.choice(['#4f8270','#5a8a78','#719878','#3b776a','#628974'])
        g.circle(u,v,radius,color,op=.87)
        if i%3==0:
            a=rng.random()*6.28
            for s in (-1,1):
                g.line(u,v,u+radius*math.cos(a+.74*s),v+radius*math.sin(a+.74*s),'#bed599',1.6,op=.46)
    for k in range(-12,14):
        x,y=P(k,k)
        g.line(x,0,x,755,'#fcf7d7',.65,op=.36)
        g.line(0,y,820,y,'#fcf7d7',.65,op=.36)
    for name,(l,b,r,t) in SCENE['walk_rects'].items():
        R((l+r)/2,(b+t)/2,r-l,t-b,'#ede1be' if name not in ('east','west','teahouse') else '#dae1c9')
    for i in range(6):
        R(0,3.4+i*.4,3.3,.35,'#d4c290',1,'#a79672',1)
    for v in obstacles({}):
        l,b,r,t=v['rect']
        R((l+r)/2,(b+t)/2,r-l,t-b,'#6e7565',2)
    for i in range(13):
        R(-8.16+i*.26,0,.23,1.86,'#b68456')
    for x,y,w,d in [(0,7.34,6.68,2.45),(8.83,3.06,4.84,3.28),(-10.25,1.64,2.46,1.78)]:
        R(x,y,w,d,INK,4,'#dfb46c',2)
        R(x,y,w,.08,'#ebb367')
        for i in range(11):
            R(x+(i-5)*w*.083,y,.022,d*.8,'#5f9284')
    g.circle(*P(0,6.01),12,'#ffc061',RED,3)
    g.circle(*P(-7.1,4.1),9,'#bb7e3d',WHITE,2)
    g.circle(*P(-1.87,.97),.84*28,'none',RED,2)
    if not placement:
        g.line(*P(0,-9.33),*P(0,9.72),WHITE,11)
        g.line(*P(0,-9.33),*P(0,9.72),RED,5)
        for yy in (-6.45,-2.13,3.87,9.81):
            g.tip(*P(0,yy),-math.pi/2,RED,10)
        for xx in (-9.86,8.86):
            g.line(*P(0,0),*P(xx,0),WHITE,8)
            g.line(*P(0,0),*P(xx,0),TEAL,4,'10 8')
            g.tip(*P(xx,0),0 if xx>0 else math.pi,TEAL)
        for x,y,t,c in [(0,-8.5,1,RED),(0,0,2,RED),(0,2.65,3,RED),(0,7.39,4,RED),
                        (-6.54,0,5,TEAL),(4.6,0,6,TEAL),(-7.1,4.1,7,'#95652e')]:
            sym(x,y,t,c)
        for x,y,t in [(0,-10.35,'南驿道'),(-10.26,-1.63,'西祠'),(8.8,-1.9,'东茶铺'),(0,11.3,'北山关')]:
            u,v=P(x,y)
            g.rect(u-45,v-17,90,30,INK,7)
            g.text(u,v+4,t,15,WHITE,700,'middle')
    else:
        byid={q['id']:q for q in data['candidate_mask']}
        ms=data['examples']['mist']
        for key,q in byid.items():
            if key=='m_seam':
                continue
            x,y=P(float(q['x']),float(q['y']))
            invalid=q['verdict'] not in ('ok','authored_anchor')
            c=RED if invalid else '#ce9537' if key in ('m0','v2','gate') else TEAL if key in ms else '#647d70'
            if invalid:
                g.circle(x,y,12,WHITE)
                for k in (-1,1):
                    g.line(x-6,y-6*k,x+6,y+6*k,c,3)
            elif key in ms:
                g.rect(x-10,y-10,20,20,c,3,WHITE,2)
            else:
                g.circle(x,y,8,WHITE,c,3)
        for name,dx,dy in [('m0',-5,32),('v2',-12,-27),('v0',0,-31),('island',0,-26),('m9',70,-10),('gate',67,-24)]:
            q=byid[name]
            x,y=P(float(q['x']),float(q['y']))
            if abs(dx)>60:
                g.line(x+12,y,x+dx-18,y+dy,INK,1.5)
            g.rect(x+dx-25,y+dy-12,50,24,INK,5)
            g.text(x+dx,y+dy+5,name,13,WHITE,700,'middle')
    g.raw('</g>')
    g.rect(31,32,65,87,INK,8)
    g.text(63,57,'N',17,WHITE,800,'middle')
    g.tip(63,85,-math.pi/2,ORANGE,20)
    g.rect(31,672,187,52,INK,6)
    g.line(51,704,191,704,WHITE,3)
    for i in range(6):
        g.line(51+28*i,698,51+28*i,708,WHITE,1.6)
    g.text(51,692,'0',13,WHITE)
    g.text(191,692,'5 m',13,WHITE,600,'end')
    if placement:
        g.text(856,61,'选择发生在过滤之后',27,INK,800)
        g.text(856,97,'MIST   /   SEED 17',15,GREY,700,spacing=2)
        for i,(col,t,sub) in enumerate([('#ce9537','固定或强制','保留太阳纹、m0 与 v2'),(TEAL,'按组入选','植被、摆件、可达拾取'),('#647d70','剩余或禁用','空圈保留候选身份'),(RED,'不合格','隔离岛或侵占路面')]):
            y=160+i*88
            if i==3:
                for k in (-1,1):
                    g.line(866,y-8*k,882,y+8*k,col,4)
            elif i==2:
                g.circle(874,y,9,WHITE,col,3)
            else:
                g.rect(864,y-10,20,20,col,3)
            g.text(901,y+6,t,20,INK,700)
            g.text(901,y+32,sub,16,GREY)
        g.line(856,493,1200,493,BORDER,2)
        g.text(856,542,'3',43,TEAL,800)
        g.text(900,541,'套生态',18)
        g.text(1034,542,'128',43,TEAL,800)
        g.text(1140,541,'种子',18)
        g.text(856,596,'固定同一组入口与出口。',18)
        g.text(856,629,'槽位不承诺最终实物尺寸。',18)
        g.text(856,690,'m_seam 与 m0 太近，仅标新位置。',15,GREY)
    else:
        g.text(854,64,'雾渡关   /   路线意图',26,INK,800)
        g.text(854,101,'北向固定   ·   占地与路线按米绘制',15,GREY)
        labels=[('收窄抵达','南路先读到前方台阶。'),('展开决策','让行动圈与三向出口分离。'),('确认登阶','石墩外移，重查最窄段。'),('北门目标','门牌与高屋脊识别远近。'),('西线过溪','木桥改变材质和截面。'),('东线补给','箱子与茶铺形成停留理由。'),('隔离岛反例','可站立，入口无法步行到达。')]
        for i,(a,b) in enumerate(labels):
            y=152+74*i
            g.badge(874,y,i+1,RED if i<4 else TEAL if i<6 else '#95652e')
            g.text(902,y+4,a,19,INK,750)
            g.text(902,y+29,b,16,GREY)
        g.line(855,660,1200,660,BORDER,2)
        g.line(857,696,902,696,RED,5)
        g.text(916,702,'主线',17)
        g.line(1004,696,1054,696,TEAL,4,'8 5')
        g.text(1065,702,'支线',17)
    g.save(out/('placement.svg' if placement else 'plan.svg'))


def sections(out,data):
    g=Svg(1240,610)
    g.text(48,57,'主路横截面   /   走向北门',28,INK,800)
    g.text(48,92,'从入口到出口，横轴为北向坐标 y。纵轴为包含中心线、按设计区封顶的自由宽度。',16,GREY)
    x=lambda y:100+(y+9)*57.6
    Y=lambda w:460-w*42.6
    for a,b,tag in [(-9,-2.8,'来路'),(-2.8,2.1,'广场'),(2.1,3.2,'颈部'),(3.2,5.6,'台阶'),(5.6,9.5,'门台')]:
        g.rect(x(a),129,x(b)-x(a)-2,331,'#ecebdb' if a not in (-2.8,3.2) else '#e4eada')
        g.text((x(a)+x(b))/2,159,tag,16,INK,700,'middle')
    for k in (0,1,2,3,4,5,6):
        g.line(99,Y(k),1170,Y(k),'#ccd4c4',1)
        g.text(81,Y(k)+5,k,14,GREY,500,'end')
    g.text(75,165,'m',15,GREY,600,'end')
    for t in (-9,-6,-3,0,3,6,9):
        g.text(x(t),489,str(t),16,GREY,600,'middle')
    g.text(1197,489,'m',15,GREY)
    g.line(100,Y(.86),1166,Y(.86),'#c38141',2,'6 5')
    g.text(113,Y(.86)-10,'scout 直径 0.86 m',15,'#986037',650)
    for v,col in [('B',TEAL),('A',RED)]:
        items=[s for s in data['width_slices'] if s['variant']==v and s['route']=='main']
        points=[(x(float(r['y'])),Y(float(r['local_cross_m']))) for r in items]
        if v=='A':
            points=[p for p in points if x(1.9)<=p[0]<=x(3.2)]
        g.path(points,col,5)
        if v=='B':
            g.circle(x(7.3),Y(2.78),7,col,WHITE,2)
            g.text(x(7.3),Y(2.78)+33,'B  门柱间 2.78 m',16,col,750,'middle')
            g.circle(x(2.6),Y(3.34),7,col,WHITE,2)
            g.line(x(2.6),Y(3.34)-10,x(2.6),Y(3.34)-42,col,1.5)
            g.text(x(2.6)+3,Y(3.34)-47,'B  两墩间 3.34 m',16,col,750)
        else:
            g.circle(x(2.6),Y(.76),7,col,WHITE,2)
            g.text(x(2.6)-49,Y(.76)-23,'A  夹口 0.76 m',17,col,750,'end')
    g.rect(43,519,1154,67,DARK,9)
    g.text(69,560,'A 与 B 只在石墩附近的净宽不同。',19,WHITE,700)
    g.text(480,560,'大体型挑夫仍过不了单级 0.20 m 台阶，不能单靠加宽处理。',18,ORANGE,600)
    g.save(out/'sections.svg')


def heat(out,data):
    g=Svg(1240,825)
    g.text(48,56,'同一角色在 20 个站位的读数',29,INK,800)
    g.text(48,89,'每格表示清晰点数。0 为九点全部不可见，9 为九点全部可见。主路由南向北，支路分别从广场向外。',17,GREY)
    series=['B','R','S','T']
    poses=['O0','O45','O90','O135','O180','O225','O270','O315','Top','P0']
    lookup={(r['variant'],r['pose'],int(r['station'])):int(r['clear'])
            for r in data['visibility'] if r['target']=='walker' and r['pose'] in poses}
    fills=['#a73527','#c6523c','#ce6941','#d98446','#d8a350','#d8b76e','#d8cd99','#a8c6a3','#71b4a0','#256d63']
    for idx,v in enumerate(series):
        x0=54+idx*293
        g.text(x0,140,v+'   '+['整理版','切门楼','加竹叶与旗','加两侧房顶'][idx],19,INK,800)
        g.text(x0,167,'清晰 '+str(sum(lookup[v,p,k] for p in poses for k in range(20)))+' / 1800',16,GREY)
        for i,p in enumerate(poses):
            g.text(x0+36+i*24,196,p.replace('O','') if p.startswith('O') else ('俯' if p=='Top' else '透'),11,INK,700,'middle')
        for k in range(20):
            y0=212+k*24+(9 if k>13 else 0)+(9 if k>16 else 0)
            g.text(x0+16,y0+15,f'{k:02d}',12,INK,600,'end')
            for i,p in enumerate(poses):
                n=lookup[v,p,k]
                x=x0+25+i*24
                g.rect(x,y0,22,22,fills[n],3)
                if n!=9:
                    g.text(x+11,y0+16,n,13,WHITE if n<=3 else DARK,800,'middle')
    for i,v in enumerate(fills):
        g.rect(54+i*28,746,26,23,v,2)
        g.text(67+i*28,762,i,13,WHITE if i<4 or i==9 else DARK,750,'middle')
    g.text(369,763,'0–13  主路     14–16  西线     17–19  东线',16,INK,600)
    g.text(783,763,'数字列为正交偏航角，俯为高俯角，透为 P0。',15,GREY)
    g.text(54,801,'T 在本组满分。偏航半步与横移的压力组仍有桥栏、宝箱造成局部遮挡。',16,RED,650)
    g.save(out/'heat.svg')


def rays(out,data):
    g=Svg(1240,564)
    g.text(47,54,'同一块悬板，三种结论',28,INK,800)
    g.text(47,88,'二维剖面教学例，单位米。坐标与三维节棚各自独立。',16,GREY)
    def p(x,z):
        return 101+(x+8)*51,482-z*43
    for z in range(9):
        g.line(*p(-8,z),*p(5,z),BORDER,1)
        if z%2==0:
            g.text(83,p(0,z)[1]+6,z,14,GREY,600,'end')
    for x in range(-8,6):
        g.line(*p(x,0),*p(x,8),BORDER,1)
        if x%2==0:
            g.text(p(x,0)[0],508,x,15,GREY,600,'middle')
    g.text(781,504,'x',15)
    g.text(77,119,'z',15)
    g.line(*p(-8,0),*p(5,0),INK,3)
    g.line(*p(-8,8),*p(4,1),RED,3,'10 6')
    g.rect(p(0,0)[0]-6,p(0,3.8)[1],12,1.3*43,DARK,3)
    g.circle(*p(-8,8),9,RED,WHITE,2)
    g.text(119,143,'相机 (−8, 8)',17,RED,650)
    g.circle(*p(0,10/3),6,ORANGE,RED,2)
    g.text(p(0,0)[0]+13,p(0,3.8)[1]-10,'命中 3.333',17,RED,700)
    g.text(p(0,0)[0]-12,p(0,2.5)[1]+10,'下沿 2.5',14,INK,600,'end')
    g.line(*p(-3.7,.12),*p(3.24,.12),TEAL,4)
    g.tip(*p(3.24,.12),0,TEAL)
    u,v=p(0,0)
    g.rect(u-11,v-54,22,47,TEAL,8)
    g.circle(u,v-66,11,TEAL)
    g.text(u-18,v-35,'1.8',15,TEAL,700,'end')
    g.circle(*p(4,1),14,'#d59640',WHITE,3)
    g.text(p(4,0)[0],p(4,1)[1]-24,'目标 (4, 1)',16,INK,650,'middle')
    g.rect(836,82,363,421,DARK,12)
    for i,(tag,s,t,c) in enumerate([('R','可通过','下沿比身高多 0.70 m。',MINT),('V','视线被挡','交点在 2.5 至 3.8 m 内。',ORANGE),('G','留待评审','几何未提供光色与寻路证据。',WHITE)]):
        y=151+i*125
        g.text(865,y,tag,30,c,800)
        g.text(918,y,s,23,c,700)
        g.text(866,y+37,t,18,WHITE,400)
        if i!=2:
            g.line(866,y+70,1165,y+70,'#40615c',1)
    g.save(out/'rays.svg')


def floors(out,data):
    g=Svg(1240,658)
    g.text(47,55,'同一 XY 的三个锚点',28,INK,800)
    g.text(47,87,'东茶铺逻辑演示   /   各楼层错位展开，立面未按比例绘制。',16,GREY)
    panels=[('loft','楼台','balcony',3.6,'#c4d7c8'),('yard','茶铺前场','tea',0,'#dfd3ac'),('cellar','地窖','stash',-2.6,'#c8d3d7')]
    for i,(floor,tag,node,z,fill) in enumerate(panels):
        y=172+163*i
        shape=[(70,y+5),(274,y-65),(576,y+4),(370,y+76)]
        g.path([(x,v+11) for x,v in shape],INK,1.5,'#a7b6ad',True)
        g.path(shape,INK,1.5,fill,True)
        g.path([(151,y+6),(282,y-37),(483,y+8),(346,y+50)],GREY,1.5,'none',True,'6 5')
        g.text(613,y-24,tag,19,INK,750)
        g.text(613,y+3,floor+' / '+node,16,GREY,650)
        g.text(613,y+29,('%+.1f m'%z) if z else '0.0 m',16,TEAL,700)
        g.line(555,y+16,598,y+16,GREY,1.5)
        if i<2:
            g.circle(283,y-25,9,WHITE,TEAL,2)
            g.text(256,y-18,'梯',13,INK,700)
    g.line(366,179,366,506,RED,2.5,'5 5')
    g.line(283,147,283,310,TEAL,2.5,'7 4')
    for i,(floor,tag,node,z,fill) in enumerate(panels):
        y=179+163*i
        g.circle(366,y,13,RED,WHITE,2)
        g.text(391,y+5,node,16,INK,700)
    g.text(66,614,'XY = (8.8, 0)    ·    红色虚线只标同一位置，不建立通路。',17,RED,700)
    g.rect(788,108,413,492,DARK,13)
    g.text(818,153,'从茶铺出发能到哪里',23,WHITE,750)
    for k,t in enumerate(['柜台','楼台','地窖']):
        g.text(992+k*74,207,t,16,MINT,700,'middle')
    reach={(q['case'],q['end']):q['reached']=='1' for q in data['floor_paths'] if q['start']=='tea'}
    for i,(case,tag) in enumerate([('shut','门关'),('ground','开门'),('opened','开门和梯'),('key_only','开门有钥匙'),('all','全部开启')]):
        y=249+i*54
        g.line(817,y-25,1171,y-25,'#40615c')
        g.text(819,y+6,tag,16,WHITE,600)
        for k,node in enumerate(['counter','balcony','stash']):
            val=reach[case,node]
            g.text(992+k*74,y+7,'通' if val else '断',18,MINT if val else ORANGE,750,'middle')
    g.text(817,551,'回程还需单测单向落差与传送。',16,WHITE)
    g.save(out/'floors.svg')


def boundary(out,data):
    g=Svg(1240,566)
    g.text(46,53,'遮住危险边界的是谁',28,INK,800)
    g.text(46,86,'预警半径 0.84 m   /   每圈 32 条射线，按目标地面方位排列。青色实点可见，朱红叉号被挡。',17,GREY)
    hits={(x['variant'],x['pose'],int(x['point'])):x for x in data['ring_rays'] if x['tick']=='-1'}
    for i,(v,p,label) in enumerate([('C','O0','只加顶棚'),('K','O0','仅切角色'),('Q','O0','加切危险区'),('Q','O45','旋转 45°'),('Q','O180','反看 180°')]):
        x,y=142+i*240,266
        g.circle(x,y,85,'none',BORDER,2)
        g.text(x,149,v+'  /  '+p,17,GREY,650,'middle')
        n=0
        names=set()
        for t in range(32):
            q=hits[v,p,t]
            a=t*math.tau/32
            u=x+85*math.cos(a)
            z=y-85*math.sin(a)
            if q['state']=='clear':
                n+=1
                g.circle(u,z,5.2,TEAL)
            else:
                names.add(q['final_hit'])
                for s in (-1,1):
                    g.line(u-4,z-4*s,u+4,z+4*s,RED,2.6)
        g.text(x,y+8,f'{n}/32',30,TEAL if n==32 else RED,800,'middle')
        g.text(x,404,label,20,INK,750,'middle')
        g.text(x,435,{'veil':'节棚','hero':'角色自身','rubble_l':'西侧石墩','':'无阻挡'}['|'.join(sorted(names))],16,GREY,500,'middle')
    g.rect(46,478,1148,61,DARK,9)
    g.text(70,516,'局部开孔不会处理所有角度。转到北侧后石墩挡住预警，需要另测目标描边、冗余提示或场景调整。',18,WHITE,550)
    g.save(out/'boundary.svg')


def yawband(out,data):
    rows=data['yaw_sweep']
    g=Svg(1300,500)
    labels=['原牌完整','仅贴面完整','仅部分点清晰','两处全失']
    cols=[DARK,MINT,ORANGE,RED]
    for i,(label,c) in enumerate(zip(labels,cols)):
        x=156+224*i
        g.rect(x,8,25,19,c,3)
        g.text(x+35,25,label,19,INK,650)
    g.circle(1104,18,5,INK)
    g.text(1120,25,'每 45° 抽样',18,INK,650)
    def band(y,items,x0,dx,height=50,from_yaw=0):
        x=lambda j:x0+dx*j
        c=lambda r:0 if r['sun']=='9' else 1 if r['thin']=='9' else 2 if r['best']!='0' else 3
        j=0
        while j<len(items):
            k=j+1
            while k<len(items) and c(items[j])==c(items[k]):
                k+=1
            g.rect(x(j),y,(k-j)*dx+.1,height,cols[c(items[j])])
            j=k
        for i,r in enumerate(items):
            if (from_yaw+i)%45==0:
                g.circle(x(i+.5),y+height+9,4.6,DARK)
    for n,p in enumerate([38,48,58]):
        items=[r for r in rows if r['site']=='X0' and r['projection']=='O' and int(r['pitch'])==p]
        assert len(items)==360
        y=82+n*76
        g.text(19,y+31,str(p)+'° 俯角',20,INK,720)
        band(y,items,156,2.78,43)
        total=sum(r['best']=='9' for r in items)
        g.text(1288,y+31,f'{total} / 360',21,INK,750,'end')
        if p==48:
            detail=items[170:201]
    for yaw in range(0,361,45):
        x=156+2.78*yaw
        g.text(x,64,f'{yaw}°',17,GREY,550,'middle')
    g.rect(156+2.78*170,152,31*2.78,55,'none',2,RED,2)
    g.text(19,332,'48° 放大',20,INK,740)
    g.text(19,360,'170–200°',18,GREY,540)
    band(302,detail,156,32,54,170)
    c_detail=lambda r:0 if r['sun']=='9' else 1 if r['thin']=='9' else 2 if r['best']!='0' else 3
    for i,r in enumerate(detail):
        g.text(172+32*i,337,r['best'],16,INK if c_detail(r) in (1,2) else WHITE,760,'middle')
        if i%5==0:
            g.text(172+32*i,393,str(170+i)+'°',17,GREY,620,'middle')
    g.text(1178,322,'最佳线索',17,GREY,580)
    g.text(1178,350,'清晰点数',17,GREY,580)
    g.rect(17,414,1269,70,DARK,8)
    g.text(47,456,'180° 时九点清晰。184° 到 192° 每一个整数角都有缺口。抽样间隔和起点会一起改变验收结果。',21,WHITE,610)
    g.save(out/'yawband.svg')


def main(root):
    folder=root/'figures'
    folder.mkdir(parents=True,exist_ok=True)
    data={}
    for key in ('candidate_mask','width_slices','visibility','floor_paths','ring_rays','yaw_sweep'):
        with (root/'data'/(key+'.csv')).open(encoding='utf-8') as f_in:
            data[key]=list(csv.DictReader(f_in))
    data['examples']=json.loads((root/'data'/'pcg_examples.json').read_text(encoding='utf-8'))
    plan(folder,data)
    plan(folder,data,True)
    for fn in [sections,heat,rays,floors,boundary,yawband]:
        fn(folder,data)
    print('DIAGRAMS_OK',len(list(folder.glob('*.svg'))))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--results',type=Path,required=True)
    main(parser.parse_args().results)
