"""Create original tide-board textures from primitives and seeded, periodic noise."""
from pathlib import Path
import argparse
import json
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw

W,H=768,512
SEED=900731
rng=np.random.default_rng(SEED)
Y,X=np.mgrid[0:H,0:W].astype('float32')
X+=.5;Y+=.5

def sat(a): return np.clip(a,0,1)
def ramp(x,lo,hi):
    t=sat((x-lo)/(hi-lo))
    return t*t*(3-2*t)
def noise(sx,sy=None,shape=(H,W)):
    a=rng.standard_normal(shape,dtype=np.float32)
    if sx>0: a=gaussian_filter(a,(sy if sy is not None else sx,sx),mode='wrap')
    return (a-a.mean())/a.std()
def ellipse(x,y,a,b):
    return np.sqrt(((X-x)/a)**2+((Y-y)/b)**2)
def soft(x,y,a,b,feather=.22):
    return 1-ramp(ellipse(x,y,a,b),1-feather,1+feather)
def u8(a): return np.rint(sat(a)*255).astype('uint8')
def mix(a,b,t): return a+(b-a)*t
def normals(h,strength):
    dy,dx=np.gradient(h)
    v=np.stack((-dx*strength,dy*strength,np.ones_like(h)),axis=-1)
    return v/np.linalg.norm(v,axis=-1,keepdims=True)*.5+.5

# Vector design. No font files or third-party textures required.
def sign():
    scale=4
    im=Image.new('RGB',(W*scale,H*scale),'#14615f')
    d=ImageDraw.Draw(im)
    ivory='#e7dcae';coral='#d85c38';dark='#103b3f';deep='#0c5252'
    def pts(x):return tuple(round(a*scale) for a in x)
    def rect(x,fill=None,outline=None,width=1,r=0):
        d.rounded_rectangle(pts(x),r*scale,fill,outline,width*scale)
    def oval(x,c):d.ellipse(pts(x),fill=c)
    def poly(x,c):d.polygon([pts(p) for p in x],fill=c)
    def line(x,c,w=2):d.line([pts(p) for p in x],fill=c,width=w*scale,joint='curve')
    rect((0,385,W,H),dark)
    rect((0,378,W,385),coral)
    rect((19,19,W-19,H-19),None,ivory,5,20)
    rect((28,28,W-28,H-28),None,ivory,1,15)
    # A lighthouse, a low sun and two wave crests.
    oval((74,94,303,323),ivory)
    oval((82,102,295,315),deep)
    oval((185,130,271,216),coral)
    poly([(88,188),(176,162),(176,181)],ivory)
    poly([(285,188),(201,161),(201,180)],ivory)
    poly([(156,257),(170,183),(202,183),(217,257)],ivory)
    poly([(165,209),(204,195),(208,213),(161,228)],coral)
    rect((158,179,214,186),ivory);rect((170,159,202,180),ivory)
    rect((177,164,183,177),dark);rect((189,164,195,177),dark)
    poly([(163,155),(186,135),(209,155)],ivory)
    rect((184,125,188,141),ivory)
    rect((89,253,288,267),deep)
    for j in (251,269,287):
        line([(x,j+5*np.sin((x-99)*np.pi/28)) for x in range(110+(j-251)//2,270-(j-251)//2)],ivory,6)
    # Draw a geometric 07 by hand.
    rect((345,102,483,320),ivory,r=52)
    rect((385,141,443,281),'#14615f',r=24)
    poly([(508,102),(654,102),(654,139),(577,320),(534,320),(610,141),(508,141)],ivory)
    rect((340,77,655,83),coral)
    rect((340,339,655,345),ivory)
    for j in range(13):
        w=34 if j%3==0 else 17
        rect((716-w,79+22*j,716,82+22*j),ivory)
    for i in range(11):
        x=80+i*56
        poly([(x,423),(x+42,423),(x+23,451),(x-19,451)],ivory if i<7 else coral)
    # Brackets define bolt keep-outs.
    for x in (45,723):
        for y in (45,467):
            oval((x-17,y-17,x+17,y+17),deep)
            oval((x-14,y-14,x+14,y+14),ivory)
            oval((x-12,y-12,x+12,y+12),deep)
    return np.asarray(im.resize((W,H),Image.Resampling.LANCZOS),dtype='float32')/255

def wood(save):
    # A 120 cm plank texture, long fibers with band displacement around knots.
    h,w=384,1024
    v,u=np.mgrid[0:h,0:w].astype('float32')
    def f(x,y): return noise(x,y,(h,w))
    flow=v+4.5*f(95,30)+1.6*f(40,8)
    scorch=0.
    for x,y,a,b in ((180,104,64,22),(834,218,90,27),(439,348,42,13)):
        z=((u-x)/a)**2+((v-y)/b)**2
        flow+=17*np.sign(v-y)*np.exp(-z*.65)*np.minimum(np.abs(v-y)/9,1)
        scorch+=np.exp(-z*2)*(.43+.26*np.cos(np.sqrt(z)*37))
    ring=.5+.5*np.sin(flow*.41+1.2*f(120,8))
    streak=f(28,1)
    fibers=f(7,.5)
    pores=f(4,.5)
    luminance=.86+.10*f(57,12)+.065*streak+.035*fibers-.19*ring**4-.07*ramp(pores,1,2.3)-scorch
    rgb=luminance[...,None]*np.array([.687,.454,.301])+ramp(f(80,28),.4,2.0)[...,None]*np.array([-.03,.02,.055])
    save('cedar',rgb)
    save('cedar_n',normals(.014*streak-.020*ring**3+.009*fibers+.007*pores,4.9))

def create(out):
    global rng
    rng=np.random.default_rng(SEED)
    out=Path(out); out.mkdir(exist_ok=True,parents=True)
    def save(name,v):
        Image.fromarray(v if v.dtype==np.uint8 else u8(v)).save(out/(name+'.png'))
    n0,n1,n2,n3,n4,n5=[noise(s) for s in (0,.8,2.4,6,18,48)]
    # Signed height fields are independent of the brush or the wet state.
    flake=.45*n1+.45*n2+.6*n3+.3*n4
    pitting=ramp(.72*n1+.5*n2+.35*n3,1.12,2.25)
    steel=sat(.49+.12*n3+.072*n2+.035*noise(5,.78)+.025*n1-.15*pitting)
    enamel=sat(.5+.105*noise(6)+.072*noise(1.8)+.028*n1-.060*pitting)
    brushed=noise(7,.74)
    rsteel=sat(.44+.049*n2+.038*brushed+.06*pitting)
    renamel=sat(.49+.023*n1+.039*n3+.037*n4)
    save('surface',np.stack((steel,enamel,rsteel,renamel),axis=2))
    save('enamel',sign()*(.986+.013*n1+.021*n3+.038*n4+.028*n5-.09*pitting)[...,None])
    save('steel',np.array([.733,.755,.766])*(.99+.036*n3+.052*brushed+.018*n1-.16*pitting)[...,None])
    save('steel_n',normals(steel,2.45))
    save('enamel_n',normals(enamel,2.7))
    # A few fine oblique cuts sit across both substrates.
    scratch=Image.new('L',(W,H));draw=ImageDraw.Draw(scratch)
    for i in range(118):
        x,y=rng.uniform(0,W),rng.uniform(0,H)
        a=rng.uniform(-1.1,.62);l=rng.uniform(3,46)
        draw.line((x,y,x+np.cos(a)*l,y+np.sin(a)*l),int(rng.uniform(65,220)),1)
    cuts=np.asarray(scratch)/255.
    detail=.035*n1+.020*brushed-.104*cuts-.043*pitting
    save('detail_n',normals(detail,2.9))

    dist=np.minimum.reduce([X,Y,W-X,H-Y])
    bolt=np.minimum.reduce([np.hypot(X-x,Y-y) for x in (45,723) for y in (45,467)])
    # R = enamel brush. A broad, interrupted break at lower left provides a
    # controllable height transition. G reaches the interior on purpose.
    island=np.minimum.reduce([ellipse(87,357,102,39),ellipse(184,352,48,22),ellipse(538,23,80,19),
                               ellipse(38,300,45,26),ellipse(687,411,31,13),ellipse(370,487,45,22)])
    paint=ramp(island+.115*flake+.045*n0,.65,1.43)
    paint*=1-.93*ramp(.72*n1+.6*n2+.24*n4,1.85,2.55)
    paint*=1-.86*cuts
    wear=sat(.35+.56*soft(27,335,173,198)+.5*soft(735,114,138,187)+.42*soft(379,455,160,211)+.39*soft(401,162,105,112)+.19*n3)
    edge=np.maximum(1-ramp(dist+2.4*n2+1.7*n1,2,18),1-ramp(np.abs(bolt-13)+1.2*n1,1,9))
    contact=sat(ramp(.78*flake+.22*n0,-.57,.74)+.55*(1-ramp(dist,0,5)))
    # B = oxide runoff; strict local support is controlled separately.
    runoff=.0
    for x,y,length,radius in [(46,54,226,11),(56,55,170,7),(37,57,95,4),(723,52,125,9),(692,433,90,22)]:
        dx=(X-x-2.4*np.sin(.032*Y+x)-1.6*n3)/radius
        runoff=np.maximum(runoff,np.exp(-dx**2)*ramp(Y,y-12,y+7)*(1-ramp(Y,y+length*.24,y+length)))
    stain=sat(np.maximum.reduce([runoff*.87,.68*soft(88,367,156,61,.6),.75*soft(708,457,82,50,.47),
                                 .55*soft(519,295,90,49,.41),.52*soft(51,53,42,30,.5)])*sat(.74+.19*n2+.17*n4+.09*n1))
    stain_gate=np.maximum.reduce((soft(62,174,71,193,.14),soft(82,378,157,67,.22),soft(732,445,81,61,.3)))
    # A = rain swath plus capillary trails and droplets. Crosses an author lock.
    puddle=ellipse(505,292,152,99)
    rain=1-ramp(puddle+.056*n3+.067*n4+.022*n1,.72,1.04)
    rain=np.maximum(rain,.9*soft(604,226,44,111))
    for i in range(78):
        x=rng.uniform(324,680);y=rng.uniform(96,428)
        rx=rng.uniform(1.7,8.7); ry=rng.uniform(2.2,13.2)
        rain=np.maximum(rain,soft(x,y,rx,ry,.33))
        if i%5==0:
            rain=np.maximum(rain,.73*soft(x,y-28,rx*.4,ry*5,.43))
    rain=np.maximum(rain,.78*soft(162,258,72,33))
    rain=sat(rain*(.97+.03*n2))
    wet_gate=ramp(X,300,335)*(1-ramp(X,664,695))*ramp(Y,60,91)*(1-ramp(Y,423,458))
    mask=u8(np.stack((paint,wear,stain,rain),axis=2)); gate=u8(np.stack((edge,contact,stain_gate,wet_gate),axis=2))
    # Sentinel texels stay in a protected, mostly occluded strip on the top rim.
    for j,a in enumerate([0,1,2,127,128,254,255]):
        mask[2,120+j*8:128+j*8]=np.asarray([[r,(r*49+101)%256,255-r,a] for r in [0,1,17,65,127,128,224,255]])
    save('effects',mask);save('limits',gate)
    dry=mask.copy();dry[:,:,3]=0
    save('dry',dry)
    # Physical mask-edit receipt. Off-scope A bytes survive an erase as well.
    edit=mask.copy();sel=(gate[:,:,3]>0)&(ellipse(493,295,91,67)<1)
    edit[sel,3]=np.rint(edit[sel,3].astype(float)*.28).astype('uint8')
    save('edited',edit);save('selection',sel.astype(np.uint8)*255)
    wood(save)
    (out/'fixture.json').write_text(json.dumps(dict(seed=SEED,width=W,height=H,
        rows='top_down',normals='tangent GL +Y',color=['enamel','steel','cedar'],
        effects=['enamel','wear','oxide','wet'],limits=['edge','contact','stain_scope','wet_scope'],
        surface=['steel_level','enamel_level','steel_rough','enamel_rough']),indent=2)+'\n')
    print('Prepared',len(list(out.glob('*.png'))),'original texture inputs')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    create(ap.parse_args().out)

