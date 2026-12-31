"""Moss-11. Parametric original courier automata, Blender 4.3.x, metre units."""
from math import sin, cos, pi, radians
import bpy
from mathutils import Matrix, Vector

FPS, N, DUTY, STRIDE = 30, 40, .60, 1.00
CLIPS = ('Walk_RM','Walk_IP','Idle')
BAD = ('NEG_LocalCopy','NEG_AlignedFK','NEG_Twist')
SIDES = (('L',1),('R',-1))
ROLES = ['root','pelvis','spine','head']+[part+s for s,_ in SIDES for part in ('thigh','shin','foot','arm','fore')]
UID = {r:'P11.%02d'%i for i,r in enumerate(ROLES)}
SOURCE = dict(tag='A',upper=.400, lower=.380, gap=.148, ankle=.104, body=1., arm=.231, fore=.218)
TARGET = dict(tag='B',upper=.560, lower=.400, gap=.185, ankle=.112, body=1.07, arm=.248, fore=.199)

def spec(p):
    p=p.copy()
    p['leg']=p['upper']+p['lower']
    p['hip']=p['leg']+p['ankle']
    p['scale']=p['leg']/(SOURCE['upper']+SOURCE['lower'])
    p['stride']=STRIDE*p['scale']
    p['shoulder']=p['gap']+.160
    return p

def names(p):
    src = p['tag']=='A'
    out=dict(zip(ROLES[:4],('Travel','Cradle','Hull','Beacon') if src else ('root','pelvis','spine_01','head')))
    for s,_ in SIDES:
        for part,a,b in [('thigh','UpperStrut','thigh'),('shin','LowerStrut','calf'),('foot','Pad','foot'),
                         ('arm','Swing','upperarm'),('fore','Flipper','lowerarm')]:
            out[part+s] = a+'.'+s if src else b+'_'+s.lower()
    return out

def plan(p):
    z, b = p['hip'],p['body']
    out={'root':(None,(0,0,0),(0,0,.14),0),
         'pelvis':('root',(0,0,z),(0,0,z+.115*b),0),
         'spine':('pelvis',(0,0,z+.115*b),(0,0,z+.38*b),0),
         'head':('spine',(0,0,z+.38*b),(0,0,z+.58*b),0)}
    for s,sign in SIDES:
        x=p['gap']*sign
        u=p['shoulder']*sign
        k=z-p['upper']
        a=p['ankle']
        h=z+.288*b
        q=h-p['arm']
        r=sign if p['tag']=='B' else 0
        out['thigh'+s]=('pelvis',(x,0,z),(x,0,k),17*r)
        out['shin'+s]=('thigh'+s,(x,0,k),(x,0,a),-11*r)
        out['foot'+s]=('shin'+s,(x,0,a),(x,-.170*b,a),8*r)
        out['arm'+s]=('spine',(u,0,h),(u,0,q),24*r)
        out['fore'+s]=('arm'+s,(u,0,q),(u,0,q-p['fore']),-12*r)
    return out

def new_rig(p):
    label='Moss_'+p['tag']
    data=bpy.data.armatures.new(label+'_Skeleton')
    ob=bpy.data.objects.new(label,data)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    nm=names(p)
    for role,(parent,head,tail,roll) in plan(p).items():
        b=data.edit_bones.new(nm[role])
        b.head,b.tail,b.roll=head,tail,radians(roll)
        if parent:
            b.parent=data.edit_bones[nm[parent]]
            b.use_connect=(b.parent.tail-b.head).length<1e-5
        b.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.show_in_front=True
    data.display_type='STICK'
    for role,key in nm.items():
        b=data.bones[key]
        b['p11_id']=UID[role]
        b['p11_role']=role
        b['p11_length_m']=float(b.length)
        b['p11_roll_deg']=plan(p)[role][3]
        pb=ob.pose.bones[key]
        pb.rotation_mode='QUATERNION'
    ob['asset']='Moss-11 / '+p['tag']
    ob['distance_per_cycle_m']=p['stride']
    ob['basis']='Z up, -Y forward, +X left, metres'
    return ob

def material(label,color,rough=.36,metal=.12,emit=0):
    m=bpy.data.materials.new(label)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    rgba=(*color,1.)
    m.diffuse_color=rgba
    bs.inputs['Base Color'].default_value=rgba
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if emit:
        bs.inputs['Emission Color'].default_value=rgba
        bs.inputs['Emission Strength'].default_value=emit
    return m

class Skin:
    """One editable mesh. The underside of each shoe and the knee seam are marked by ID."""
    def __init__(self):
        self.v=[]; self.f=[]; self.m=[]; self.w=[]; self.marks={}
    def loft(self, rings, weights, mat, mark=None):
        start=len(self.v); n=len(rings[0]); ix=[]
        for j,ring in enumerate(rings):
            assert len(ring)==n
            row=list(range(len(self.v),len(self.v)+n)); ix.append(row)
            self.v.extend(ring)
            w=weights if isinstance(weights,str) else weights[j]
            if isinstance(w,str): w={w:1.}
            self.w.extend([w]*n)
        self.f.append(tuple(reversed(ix[0]))); self.m.append(mat)
        for i in range(1,len(ix)):
            for j in range(n):
                b=(j+1)%n
                self.f.append((ix[i-1][j],ix[i-1][b],ix[i][b],ix[i][j])); self.m.append(mat)
        self.f.append(tuple(ix[-1])); self.m.append(mat)
        if mark:
            self.marks[mark]=ix[0] if mark.startswith('sole') else ix[len(ix)//2]
        return start
    def case(self,loc,size,mat,bone,edge=.008,cut=.20,mark=None):
        a,b,c=[s*.5 for s in size]
        d=min(a,b)*cut
        e=min(edge,a*.48,b*.48,c*.48)
        rings=[]
        for z,offset in [(-c,e),(-c+e,0),(c-e,0),(c,e)]:
            x=a-offset; y=b-offset; h=min(d,min(x,y)*.82)
            outline=[(x-h,y),(-x+h,y),(-x,y-h),(-x,-y+h),(-x+h,-y),(x-h,-y),(x,-y+h),(x,y-h)]
            rings.append([(loc[0]+u,loc[1]+v,loc[2]+z) for u,v in outline])
        self.loft(rings,bone,mat,mark)
    def drum(self,loc,r,l,axis,mat,bone,n=12):
        R=Matrix.Rotation(pi/2,3,'Y') if axis=='X' else Matrix.Rotation(pi/2,3,'X') if axis=='Y' else Matrix.Identity(3)
        e=min(.006,l*.18,r*.22)
        rings=[]
        for z,rr in [(-.5*l,r-e),(-.5*l+e,r),(.5*l-e,r),(.5*l,r-e)]:
            rings.append([tuple(Vector(loc)+R@Vector((rr*cos(2*pi*i/n),rr*sin(2*pi*i/n),z))) for i in range(n)])
        self.loft(rings,bone,mat)
    def cuff(self,x,z,r,h,top,bot,mark,n=16):
        rings=[]; weights=[]
        for i in range(9):
            f=i/8.
            rad=r*[.91,1.,.92,1.,.94,1.,.92,1.,.91][i]
            rings.append([(x+rad*cos(2*pi*j/n),rad*sin(2*pi*j/n),z+(f-.5)*h) for j in range(n)])
            weights.append({top:f,bot:1-f})
        self.loft(rings,weights,3,mark)
    def build(self,ob,p):
        me=bpy.data.meshes.new('Moss_Skin_'+p['tag'])
        me.from_pydata(self.v,[],self.f)
        assert not me.validate(verbose=False)
        obj=bpy.data.objects.new(me.name,me)
        bpy.context.collection.objects.link(obj)
        ocean=p['tag']=='B'
        mats=[material('00_Porcelain',(.76,.79,.68),.31),
              material('01_Shell',(.013,.35,.38) if ocean else (.95,.25,.032),.32,.25),
              material('02_Hinge',(.045,.073,.097),.29,.68),
              material('03_Flex',(.075,.12,.145),.67,.03),
              material('04_Visor',(.009,.028,.043),.19,.32),
              material('05_Glow',(1.,.58,.085) if ocean else (.075,.91,1.),.18,.14,2.2),
              material('06_Brass',(.81,.49,.106),.28,.55)]
        for m in mats: me.materials.append(m)
        for f,m in zip(me.polygons,self.m): f.material_index=m
        names_by_role=names(p)
        groups={k:obj.vertex_groups.new(name=v) for k,v in names_by_role.items()}
        bins={}
        for i,vw in enumerate(self.w):
            for role,w in vw.items():
                if w>0: bins.setdefault((role,w),[]).append(i)
        for (role,w),indices in bins.items():
            groups[role].add(indices,w,'REPLACE')
        attr=me.attributes.new('_GID','FLOAT','POINT')
        attr.data.foreach_set('value',[float(i) for i in range(len(self.v))])
        obj.parent=ob
        mod=obj.modifiers.new('Linear skin','ARMATURE')
        mod.object=ob; mod.use_bone_envelopes=False; mod.use_vertex_groups=True
        mod.use_deform_preserve_volume=False
        bpy.context.view_layer.update()
        return obj,self.marks

def new_skin(ob,p):
    g=Skin()
    case,drum=g.case,g.drum
    z=p['hip']; w=p['gap']; b=p['body']; a=p['ankle']
    case((0,0,z+.024*b),(2*w+.102,.235*b,.132*b),2,'pelvis',.018,.44)
    case((0,-.021*b,z+.036*b),(2*w-.016,.247*b,.096*b),0,'pelvis',.012,.36)
    g.cuff(0,z+.115*b,.103*b,.105*b,'spine','pelvis','waist',20)
    case((0,.012*b,z+.235*b),(2*w+.165,.290*b,.214*b),1,'spine',.030,.51)
    case((0,-.119*b,z+.237*b),(.271*b,.063*b,.149*b),0,'spine',.012,.46)
    case((0,-.151*b,z+.240*b),(.191*b,.022*b,.070*b),2,'spine',.006,.36)
    for j in range(3):
        case(((j-1)*.051*b,-.165*b,z+.240*b),(.034*b,.010*b,.032*b),5 if j<2 else 6,'spine',.002)
    case((0,.164*b,z+.226*b),(.268*b,.081*b,.164*b),2,'spine',.014)
    for j in range(3):
        case((0,.207*b,z+(.189+.037*j)*b),(.185*b,.010*b,.016*b),6,'spine',.003)
    drum((0,0,z+.358*b),.082*b,.093*b,'Z',2,'spine',16)
    H=z+.500*b
    case((0,-.020*b,H),(.462*b,.324*b,.236*b),0,'head',.037,.49)
    case((0,-.165*b,H),(.391*b,.091*b,.173*b),2,'head',.020,.60)
    case((0,-.192*b,H),(.374*b,.067*b,.152*b),4,'head',.022,.65)
    case((0,-.039*b,H+.112*b),(.329*b,.239*b,.035*b),1,'head',.008,.6)
    drum((.103*b,.037*b,H+.166*b),.012*b,.092*b,'Z',2,'head',8)
    drum((.103*b,.037*b,H+.216*b),.025*b,.042*b,'Z',5,'head',10)
    for s,sign in SIDES:
        x=w*sign; u=p['shoulder']*sign
        k=z-p['upper']; shoulder=z+.288*b; q=shoulder-p['arm']
        arm,fore,hi,lo,foot=[part+s for part in ('arm','fore','thigh','shin','foot')]
        case((.078*b*sign,-.229*b,H+.003*b),(.040*b,.015*b,.077*b),5,'head',.006,.77)
        drum((.228*b*sign,-.003*b,H),.077*b,.051*b,'X',1,'head',14)
        drum((.258*b*sign,-.003*b,H),.045*b,.019*b,'X',2,'head',12)
        drum((.266*b*sign,-.003*b,H),.025*b,.010*b,'X',6,'head',10)
        drum((sign*(abs(u)-.043),0,shoulder),.064,.137,'X',2,arm)
        case((u,0,shoulder-.066),(.125,.165,.214),0,arm,.020,.38)
        case((u,-.007,shoulder-.038),(.134,.172,.073),1,arm,.010,.41)
        drum((u,0,q+.012),.039,.143,'Z',2,arm,10)
        drum((u,0,q),.058,.112,'X',3,fore,12)
        case((u,0,q-.104),(.128,.170,.175),1,fore,.018,.50)
        case((u,-.006,q-.184),(.103,.141,.091),2,fore,.014,.48)
        case((u,-.006,q-.217),(.109,.146,.028),6,fore,.005,.35)
        drum((x,0,z),.077,.166,'X',2,hi,12)
        h=p['upper']-.122
        case((x,0,z-.062-h*.5),(.146,.157,h),0,hi,.016,.4)
        case((x,-.068,z-.065-h*.43),(.091,.035,h*.72),1,hi,.007,.32)
        g.cuff(x,k,.064,.156,hi,lo,'knee'+s)
        drum((x+sign*.073,0,k),.056,.025,'X',2,hi)
        drum((x+sign*.089,0,k),.034,.012,'X',6,hi,10)
        h=p['lower']-.122
        case((x,0,k-.062-h*.5),(.150,.165,h),1,lo,.018,.48)
        case((x,-.070,k-.062-h*.45),(.102,.046,h*.77),0,lo,.011,.4)
        drum((x,0,a+.038),.047,.142,'Z',2,lo)
        drum((x,0,a),.063,.176,'X',2,foot,12)
        case((x,-.047*b,.026),(.205*b,.343*b,.052),3,foot,.010,.37,'sole'+s)
        case((x,-.049*b,.071),(.208*b,.331*b,.071),0,foot,.014,.32)
        case((x,-.119*b,.101),(.209*b,.188*b,.061),1,foot,.012,.48)
        case((x,-.213*b,.076),(.101*b,.015*b,.021),6,foot,.004)
    return g.build(ob,p)
