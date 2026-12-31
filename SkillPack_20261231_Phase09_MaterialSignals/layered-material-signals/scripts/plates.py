"""Build Chinese QA plates from the actual render passes. Requires a CJK font."""
from pathlib import Path
from functools import lru_cache
import argparse,json,os
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from audit import srgb,direct,angle

INK='#edf5ef'; SEA='#72ddc8'; GRAY='#adc0c5'; CORAL='#ff9b75'; BG='#10191e'; BAR='#202e34'
FONT=None
@lru_cache(None)
def font(size,bold=False):
    custom=FONT or os.environ.get('P09_FONT')
    if custom:return ImageFont.truetype(str(custom),size)
    for file,idx in [
        ('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc',2),
        ('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',0),
        ('/System/Library/Fonts/PingFang.ttc',0)]:
        if Path(file).is_file():return ImageFont.truetype(file,size,index=idx)
    raise RuntimeError('Use --font with a CJK font, or skip creating contact sheets.')
def rgb(a):
    a=np.asarray(a)
    if a.dtype!=np.uint8:a=np.rint(np.clip(a,0,1)*255).astype('uint8')
    return Image.fromarray(a).convert('RGB')
def heat(a,scale=1):
    t=np.clip(np.asarray(a)*scale,0,1)[...,None]
    return rgb((1-t)*np.array([.055,.098,.12])+t*np.array([1.,.55,.29]))
class Card:
    def __init__(self,n,title,sub,width=1680,height=1260):
        self.img=Image.new('RGB',(width,height),BG);self.d=ImageDraw.Draw(self.img);self.w=width;self.h=height
        self.label(49,30,'NORTH QUAY   /   MATERIAL SIGNALS                                        0'+str(n)+'   •   04',18,SEA,True)
        self.label(46,68,title,43,INK,True)
        self.label(49,136,sub,21,GRAY)
        self.d.line((48,186,width-48,186),fill='#39474e',width=2)
    def label(self,x,y,txt,sz=22,color=INK,bold=False,limit=None):
        f=font(sz,bold);bb=self.d.textbbox((x,y),txt,font=f,anchor='lt')
        if bb[2]>(self.w-26 if limit is None else x+limit):raise ValueError('Text outside card '+txt)
        self.d.text((x,y),txt,font=f,fill=color,anchor='lt')
    def photo(self,im,x,y,w,h):
        if not isinstance(im,Image.Image):im=rgb(im)
        self.img.paste(im.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y))
    def tile(self,x,y,w,h,title,im,sub='',tint=INK):
        self.label(x,y,title,22,tint,True,w+4);self.photo(im,x,y+36,w,h)
        if sub:self.label(x,y+h+51,sub,17,GRAY,False,w+4)
    def save(self,path,note):
        y=self.h-71
        self.d.line((48,y,self.w-48,y),fill='#39474e',width=2)
        self.label(48,y+20,note,18,GRAY)
        self.img.save(path,quality=95,subsampling=0)

def make(out,custom=None):
    global FONT
    FONT=custom;font.cache_clear()
    out=Path(out);proof=out/'proof';src=out/'input'
    gallery=proof/'QA';gallery.mkdir(exist_ok=True)
    info=json.loads((proof/'audit.json').read_text())['metrics']
    studio=json.loads((proof/'studio.json').read_text())
    get=lambda case,k:np.load(out/'raw'/case/(k+'.npy'),allow_pickle=False,mmap_mode='r')
    art=lambda c:Image.open(proof/('studio_'+c+'.png')).convert('RGB')
    lit=lambda c:rgb(direct(get(c,'Image')))
    chan=lambda c,k,i:rgb(get(c,k)[...,i])
    raw=np.asarray(Image.open(src/'effects.png'))
    show=lambda c:rgb(srgb(get(c,'BC')))
    a=Card(1,'一块潮位站铭牌，三种湿润范围',
        '同机位棚灯对照  /  钢底、釉漆、氧化污斑和雨水薄膜  /  木背板与螺栓使用独立材质',height=1220)
    a.tile(48,215,1040,770,'局部湿润　雨水覆盖「07」下缘',art('local'),'液膜让这一区域的反射更集中。画面中较亮的反光不等于底色变白。',SEA)
    a.tile(1114,215,518,383,'干燥　保留全部底材细节',art('dry'))
    a.tile(1114,660,518,383,'整板湿润　作为范围对照',art('global'),tint=CORAL)
    a.label(48,1091,'湿区 {:,} / {:,}   ·   平均粗糙度 {:.4f} → {:.4f}   ·   法线平均倾角 {:.2f}° → {:.2f}°   ·   底色、金属度、高度未改'.format(
        info['n_wet'],info['texels'],info['dry_mean_roughness'],info['wet_mean_roughness'],info['dry_mean_tilt_degrees'],info['wet_mean_tilt_degrees']),23,SEA,True)
    a.save(gallery/'01_studio.jpg','Blender {}  /  Cycles CPU  /  {} spp  /  AgX  /  同相机与灯光。粗糙度和倾角来自独立的 1∶1 线性 AOV。'.format(studio['version'],studio['samples']))

    a=Card(2,'从笔刷数据到表面属性',
        '前两排逐列对照四个通道的原始值与生效权重。底排展示全部图层计算完成后的四项表面属性。',height=1290)
    for j,(letter,title,what,where,caption,result) in enumerate([
        ('R','釉漆','剩余覆盖率',('Weights',1),'底色 · 线性混合后显示',show('local')),
        ('G','边缘磨损','边缘 × 接触 × G',('Weights',2),'金属度 · 白色为裸钢',chan('local','RMH',1)),
        ('B','氧化污斑','允许区 × B',('Controls',2),'粗糙度 · 白色更粗糙',chan('local','RMH',0)),
        ('A','雨痕','局部范围 × A',('Controls',1),'切线法线 · GL +Y',rgb(get('local','NTS')))]):
        x=48+400*j
        a.tile(x,219,382,255,letter+'   /   '+title,raw[...,j],tint=SEA)
        a.tile(x,548,382,255,what,chan('local',*where))
        a.tile(x,876,382,255,caption,result)
    a.save(gallery/'02_signals.jpg','同一像素可有多个非零通道。A 是雨痕强度，独立于透明度。此处将各通道单独显示为灰阶，未将 RGBA 当作可见图合成。')

    a=Card(3,'让误用留下看得见的证据',
        '固定正交镜头和点光源。第一排只改表面覆盖模型，第二排只改切线法线，最后一排检查两个共用网格的实例。',height=1450)
    crop=(15,247,257,405)
    for j,(c,title,desc) in enumerate([('linear','直接使用 R','线性覆盖保留宽过渡。'),
        ('local','高度竞争','釉漆相对较高处优先覆盖，端点保留。'),('bad_height','错误示范 · 直接叠加高度差','本应封闭的全白或全黑区域被打破。')]):
        a.tile(48+j*533,214,518,329,title,show(c).crop(crop),desc,[INK,SEA,CORAL][j])
    detail=(261,91,445,205)
    for j,(c,title,desc) in enumerate([('bad_average','平均底法线和细节','干区平均倾角 {:.2f}°'.format(info['average_mean_tilt_degrees'])),
        ('local','RNM 重定向细节','干区平均倾角 {:.2f}°'.format(info['rnm_mean_tilt_degrees'])),
        ('bad_y','错误示范 · 单次多余的 Y 取反','与正确结果的夹角 P95 达 {:.2f}°'.format(info['y_inversion_degrees']['p95']))]):
        a.tile(48+j*533,646,518,321,title,lit(c).crop(detail),desc,[INK,SEA,CORAL][j])
    for j,(c,title,desc) in enumerate([('both_dry','两块牌都干燥','灰阶显示粗糙度，越暗越光滑。'),
        ('only_left','仅修改左侧材质','右牌逐值零变化。'),
        ('shared_error','误用 · 共享可变材质','右牌也有 {:,} 个采样点改变。'.format(info['shared_error_right_RMH']))]):
        a.tile(48+j*533,1066,518,173,title,chan(c,'RMH',0),desc,[INK,SEA,CORAL][j])
    a.save(gallery/'03_controls.jpg','上排为底色局部放大。第二排为相同受光区域，展示映射采用 x/(1+x) 后转 sRGB。下排为两块共用网格的真实 Cycles AOV。')

    if not (proof/'web_qa.json').is_file():return
    web=json.loads((proof/'web_qa.json').read_text())['metrics']
    a=Card(4,'网页笔刷写回 Cycles 后，范围还准确吗',
        'Chromium 中执行框选与擦除，导出 RGBA8，再由原生节点读回。橙色显示受光变化，青色框标出允许写入的范围。',height=1310)
    # AOV panel crops share the same screen-space selection in UV coordinates.
    box=web['selection_bounds']
    left=lit('local');right=lit('web_stroke')
    delta=np.abs(np.asarray(left,dtype=float)-np.asarray(right,dtype=float)).max(-1)
    diff=heat(delta,1/64)
    for im in (left,right,diff):ImageDraw.Draw(im).rectangle((box[0]-1,box[1]-1,box[2],box[3]),outline=SEA,width=1)
    roi=(344,199,624,382)
    for j,(title,img) in enumerate([('修改前 · 局部雨水',left),('修改后 · 擦除框内雨水',right),('受光差异 · 64 级色差达满刻度',diff)]):
        a.tile(48+j*533,220,518,339,title,img.crop(roi),tint=SEA if j==1 else INK)
    a.label(48,633,'{:,.0f} 个 A 字节改变　 /　{:,.0f} 个受光采样点改变　 /　框外 0　 /　R、G、B 改动 0　 /　网页与 Cycles 的 RMH 最大误差 {:.2e}'.format(
        web['stroke_changed_bytes'],web['native_replay_image_changed'],web['native_replay_rmh']['max_abs']),22,SEA,True)
    a.tile(48,715,677,451,'同一套输入 · 网页 GGX 近似预览',Image.open(proof/'web_light.png'))
    a.label(762,714,'粗 mip 采样后，框外仍可能出现差异',25,CORAL,True)
    a.label(762,759,'按原图坐标统计，单位为框外 A 值变化的采样点数。',19,GRAY)
    xs=[763,930,1150,1378]
    for x,v in zip(xs,['LOD','最近点','双线性','采样后限域']):a.label(x,821,v,20,SEA,True)
    for level in range(5):
        y=866+level*48
        m=[a for a in web['mips'] if a['lod']==level]
        for x,v in zip(xs,[level,m[0]['spill'],m[1]['spill'],max(z['guard'] for z in m)]):
            a.label(x,y,format(v,','),21,INK if v==0 or x==xs[0] else CORAL)
    a.label(762,1126,'限域做法保留同层旧值，框内再采用新值。',21,INK,True)
    a.label(762,1168,'此探针额外保留前后两张图及精确矩形，生产中须核算采样成本。',18,GRAY)
    a.save(gallery/'04_web_replay.jpg','WebGL2  /  曝光比较使用 Cycles 点光照明。网页 GGX 预览与 Cycles 的灯光不同，跨端只核对材质属性。')
    print('QA plates',gallery)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--font')
    a=p.parse_args();make(a.out,a.font)

