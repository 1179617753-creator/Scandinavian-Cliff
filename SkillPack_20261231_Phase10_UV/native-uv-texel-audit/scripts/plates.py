"""Draw high-resolution data graphics directly from the measured triangles and readbacks."""
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,json,os,sys,math

from audit import inspect
from topology import channels,observations
from audit import CFG

INK='#162C38'
DIM='#475E68'
BG='#F8F8F4'
GRID='#DCE4E1'
WHITE='#FFFFFF'
ORANGE='#C34E25'
RED='#BA382F'
TEAL='#087567'
BLUE='#285C94'
CJK=os.environ.get('UV_FONT','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
BOLD=os.environ.get('UV_BOLD','/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc')
MONO=os.environ.get('UV_MONO','/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf')
S=2
W=2100
LABELS={'A_Arc':'A  /  拱门框','B_Screen':'B  /  百叶窗 · 唯一 UV','B_Trim':'B  /  百叶窗 · Trim 复用'}
COLORS=[['#87C8C1','#5CB4AF','#ACDED5','#6AABA8','#A9D7DD','#4B9D99'],
        ['#91B9DF','#AACDE8','#79ACC9','#659DBE','#7FBAD0','#B1D9DC'],
        ['#E4AD60','#E7BE81','#D49750','#F6CE87','#E2AC87','#ECC89E']]


@lru_cache(None)
def font(size,style):
    path={'r':CJK,'b':BOLD,'m':MONO}[style]
    idx=2 if str(path).lower().endswith('.ttc') else 0
    return ImageFont.truetype(str(path),S*size,index=idx)


def txt(x,y,s,size=24,fill=INK,style='r',anchor='lm'):
    d.text((round(x*S),round(y*S)),str(s),font=font(size,style),fill=fill,anchor=anchor)


def ln(p,color=GRID,w=1):
    d.line([(round(x*S),round(y*S)) for x,y in p],fill=color,width=max(1,round(w*S)),joint='curve')


def rect(x,y,w,h,fill=WHITE,stroke=None,size=1):
    d.rectangle((x*S,y*S,(x+w)*S,(y+h)*S),fill=fill,outline=stroke,width=round(size*S))


def dot(x,y,r,c):
    d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill=c)


def start(height,num,title,subtitle):
    global im,d
    im=Image.new('RGB',(W*S,height*S),BG)
    d=ImageDraw.Draw(im)
    txt(70,52,'10    /    UV   FIELD   NOTES',22,TEAL,'m')
    txt(2030,52,'BLENDER  4.3.2      •      '+num+' / 03',21,DIM,'m','rm')
    txt(70,125,title,51,INK,'b')
    txt(2030,134,subtitle,25,DIM,'r','rm')
    ln([(70,185),(2030,185)],INK,2)


def finish(folder,name):
    path=folder/name
    if path.exists():
        raise FileExistsError(path)
    im.resize((W,im.height//S),Image.Resampling.LANCZOS).save(path)


def tile(obj,layer,xy,width,theme,chart=None,overscan=.0,mark=None):
    x,y=xy
    extent=width/(1+2*overscan)
    x+=extent*overscan
    y+=extent*overscan
    rect(x,y,extent,extent,WHITE)
    for i in range(1,8):
        t=extent*i/8
        ln([(x+t,y),(x+t,y+extent)],GRID)
        ln([(x,y+t),(x+extent,y+t)],GRID)
    def screen(uv):
        return (x+extent*uv[0],y+extent*(1-uv[1]))
    uv=obj['uv'][layer]
    for i,ids in enumerate(obj['faces']):
        cid=chart[i] if chart else i
        if theme==2 and i<24:
            cid=i%6
        color=COLORS[theme if theme!=2 or i<24 else 1][cid%6]
        pts=[screen(uv[k]) for k in ids]
        d.polygon([(round(a*S),round(b*S)) for a,b in pts],fill=color)
        ln(pts+[pts[0]],color if len(obj['faces'])>60 else INK,.8)
    for i,ids in enumerate(obj['faces']):
        if len(obj['faces'])<60:
            continue
        # An outline on every fourth sector gives a light topology cue without hiding thin islands.
        if i%4==1 or i%4==0:
            pts=[screen(uv[k]) for k in ids]
            ln(pts+[pts[0]],'#448885',.55)
    rect(x,y,extent,extent,None,INK,1.5)
    if mark:
        s=mark['stats']
        w=s['closest']
        p,q=[screen([t/s['res'] for t in w[v]]) for v in ('p','q')]
        ln([p,q],RED,4)
        for a,b in [p,q]:
            dot(a,b,5.5,WHITE)
            dot(a,b,4,RED)
    if theme==2 and layer=='UV0_Surface':
        for i in [1,3]:
            u,v=[sum(uv[l][k] for l in obj['faces'][i])/4 for k in range(2)]
            p,q=screen((u,v))
            txt(p,q,'×4',18,INK,'m','mm')


def atlas(data,scene,exam):
    start(1820,'01','同一网格，两套用途','红线连接最近的非豁免岛对   /   每列分别使用一张方形贴图')
    for i,(name,res) in enumerate(exam.items()):
        x=70+670*i
        obj=scene[name]
        txt(x,236,LABELS[name],33,INK,'b')
        for j,key in enumerate(('texture','lightmap')):
            y=297+j*744
            c=res[key]
            stats=c['stats']
            txt(x,y,('UV0   /   2048²' if not j else 'UV1   /   256²'),23,TEAL if j==0 else BLUE,'m')
            txt(x+612,y,'净空  %.2f px'%stats['closest']['gap_px'],22,INK,'b','rm')
            tile(obj,stats['name'],(x,y+38),612,i if not j else min(1,i),c['face_chart'],mark=c)
            txt(x,y+684,'%d 岛   /   %d 个独立区域   /   占用 %.2f%%'%(
                stats['island_count'],stats['owner_count'],stats['distinct_pct']),23,DIM)
    ln([(70,1758),(2030,1758)],GRID,2)
    txt(70,1786,'右上仅四片叶板的六组同向面复用。下排光照通道逐面独占，百叶窗两版的 UV1 逐角一致。',23,INK,'b')
    finish(data,'atlas.png')


def seams(data):
    start(1350,'02','在拱门上，切哪一条缝？','四次原生展开与打包   /   同一几何、同一留边、同一 512 px/m 目标')
    plans=list(csv.DictReader((data/'seam_plans.csv').open(encoding='utf8')))
    trials=json.loads((data/'seam_trials.json').read_text(encoding='utf8'))
    for i,row in enumerate(plans):
        x=70+497*i
        name=row['plan']
        active=name=='spring'
        color=TEAL if active else (RED if i<2 else DIM)
        if active:
            rect(x-12,210,486,1042,'#E4F1EB')
        txt(x+8,255,['连续正背面','拱顶切开','起拱线切开','两处都切'][i],32,INK,'b')
        txt(x+452,255,['越界','越界','采用','备选'][i],23,color,'b','rm')
        obj=trials[name]['mesh']
        def pt(v):
            a,b,c=obj['verts'][v]
            return x+230+116*a,590-116*c
        for a,b,seam,hard in obj['edges']:
            if obj['verts'][a][1]>0 or obj['verts'][b][1]>0:
                continue
            if hard:
                ln([pt(a),pt(b)],INK,3)
            elif not seam:
                ln([pt(a),pt(b)],GRID,1)
            else:
                ln([pt(a),pt(b)],ORANGE,7)
        txt(x+230,631,'%s 岛   ·   %s 条标记缝'%(row['islands'],row['seams']),23,DIM,'r','mm')
        _,edges=observations(obj,CFG['controls'])
        uv=[(a*2048,b*2048) for a,b in obj['uv']['UV0_Surface']]
        _,chart,_,_=channels(obj,edges,uv,.001)
        tile(obj,'UV0_Surface',(x+2,653),456,0,chart,overscan=.112)
        for j,(label,key,unit) in enumerate([('打包原值','native_density','px/m'),('校准后外边距','border','px'),('最小净空','min_gap','px')]):
            y=1125+44*j
            txt(x+12,y,label,22,DIM)
            txt(x+450,y,'%.2f %s'%(float(row[key]),unit),23,color if j==1 else INK,'m','rm')
    ln([(70,1267),(2030,1267)],INK,1.5)
    txt(70,1305,'橙色是新增的正面平滑切缝，背面同步。线框为 0–1 贴图区。前两案净空足够，但校准密度后已有 UV 跑出边界。',25,INK,'b')
    finish(data,'seam-study.png')


def sweep(data):
    start(1380,'03','岛之间留了空，采样还会串色吗？','Mesa llvmpipe   /   OpenGL ES 3.2   /   软件光栅化与 RGBA8 回读')
    rows=list(csv.DictReader((data/'gles.csv').open(encoding='utf8')))
    keys=['0','8','12','full']
    colors=[ORANGE,'#BA8B28',BLUE,TEAL]
    for i,key in enumerate(keys):
        x=72+i*491
        ln([(x,240),(x+65,240)],colors[i],7)
        txt(x+84,240,['不扩边','扩边 8 px','扩边 12 px','按最近岛填满'][i],26,INK,'b')
    def peak(asset,fill,lod,item='max_loss'):
        return max(float(r[item])*100 for r in rows if r['asset']==asset and r['fill_px']==fill and float(r['lod'])==lod)
    for i,(asset,label) in enumerate(LABELS.items()):
        x=76+i*672
        txt(x,325,label,31,INK,'b')
        left=x+65
        top=380
        wide=527
        h=410
        def project(lod,z):
            return left+wide*lod/7,top+h*(1-z/100)
        for v in range(0,101,20):
            a,b=project(0,v)
            ln([(a,b),(a+wide,b)],GRID,1.5)
            txt(a-11,b,str(v)+'%',18,DIM,'m','rm')
        for lod in range(8):
            a,b=project(lod,0)
            if lod in [3,4]:
                ln([(a,b),(a,top)],'#B7C8CA',2)
            txt(a,b+28,str(lod),21,DIM,'m','mm')
        for j,k in enumerate(keys):
            p=[project(n/2,peak(asset,k,n/2)) for n in range(15)]
            ln(p,colors[j],4.5)
            for a,b in p[::2]:
                dot(a,b,5,colors[j])
        txt(x,882,'12 px 扩边时的最坏偏差',24,INK,'b')
        for hidx,label in enumerate(['LOD','合计','异岛','空白']):
            txt(x+[0,250,435,590][hidx],934,label,21,DIM,'b','lm' if hidx==0 else 'rm')
        for j,lod in enumerate((3.,3.5,4.,5.)):
            y=987+j*48
            ln([(x,y-27),(x+590,y-27)],GRID)
            txt(x,y,'%.1f'%lod,23,INK,'m')
            for hidx,item in enumerate(('max_loss','max_other','max_empty')):
                txt(x+[250,435,590][hidx],y,'%.2f%%'%peak(asset,'12',lod,item),23,
                    BLUE if hidx==0 else DIM,'m','rm')
    ln([(70,1198),(2030,1198)],INK,1.5)
    txt(70,1243,'横轴为显式 mip 层级。纵轴为两个最近岛边缘上最坏的目标色损失，数值越小越好。三列独立取整，峰值可能出现在不同样点。',24,INK,'b')
    txt(70,1308,'这是诊断色图的三线性采样。实体显卡、纹理压缩、各向异性、流送和 UE 光照构建仍需单独验证。',24,DIM)
    finish(data,'mip-sweep.png')


def draw(data):
    scene=json.loads((data/'reopened.json').read_text(encoding='utf8'))['objects']
    exam={k:inspect(v) for k,v in scene.items()}
    atlas(data,scene,exam)
    seams(data)
    sweep(data)


if __name__=='__main__':
    draw(Path(sys.argv[1]))
