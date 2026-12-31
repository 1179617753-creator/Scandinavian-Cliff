"""Bake evaluated source motion to a second rig with changed proportions and bone rolls."""
from math import cos,sin,pi,acos,sqrt
import bpy
from mathutils import Matrix,Vector
from anatomy import SIDES,FPS,N,DUTY,ROLES,names,plan

def rigid(pos,rot):
    m=rot.to_4x4(); m.translation=pos
    return m

def rot(a,axis='X'):
    return Matrix.Rotation(a,3,axis)

def rest(ob,p):
    return {r:ob.data.bones[nm].matrix_local.copy() for r,nm in names(p).items()}

def pose(ob,p):
    return {r:ob.pose.bones[nm].matrix.copy() for r,nm in names(p).items()}

def basis(G,B,r,parent):
    if parent is None: return B[r].inverted()@G[r]
    return (B[parent].inverted()@B[r]).inverted()@G[parent].inverted()@G[r]

def two_link(h,a,u,v):
    # Pole in character coordinates. Refuse unreachable goals instead of hiding stretch.
    line=a-h; d=line.length
    if not abs(u-v)+1e-5 < d < u+v-1e-5:
        raise ValueError('IK reach %.7f outside (%.7f,%.7f)'%(d,abs(u-v),u+v))
    n=line.normalized(); pole=Vector((0,-1,0)); pole=(pole-n*n.dot(pole)).normalized()
    if pole.length<.99: raise ValueError('IK pole parallel to limb')
    proj=(u*u+d*d-v*v)/(2*d)
    return h+n*proj+pole*sqrt(max(0,u*u-proj*proj))

def leg(G,B,s,ankle,orient,p):
    high,low,foot=['thigh'+s,'shin'+s,'foot'+s]
    h=(G['pelvis']@B['pelvis'].inverted()@B[high]).translation
    knee=two_link(h,ankle,p['upper'],p['lower'])
    for role,base,end in [(high,h,knee),(low,knee,ankle)]:
        direction=(end-base).normalized()
        align=Vector((0,0,-1)).rotation_difference(direction).to_matrix()
        G[role]=rigid(base,align@B[role].to_3x3())
    G[foot]=rigid(ankle,orient@B[foot].to_3x3())

def upper(G,B,p,rotations):
    specs=plan(p)
    for r in ['spine','head','armL','foreL','armR','foreR']:
        parent=specs[r][0]
        pos=(G[parent]@B[parent].inverted()@B[r]).translation
        G[r]=rigid(pos,rotations[r]@B[r].to_3x3())

def source_frame(p,B,clip,f):
    t=f/N; a=2*pi*(t-.05)
    idle=clip=='Idle'
    d=p['stride'] if not idle else 0.
    root=Vector((0,-d*t if clip=='Walk_RM' else 0.,0))
    G={'root':rigid(root,B['root'].to_3x3())}
    z=p['ankle']+p['leg']*((.911+.007*sin(a)) if idle else (.878-.017*cos(2*a)))
    pelvis=root+Vector((.003*sin(a) if idle else .022*sin(a),0,z))
    G['pelvis']=rigid(pelvis,B['pelvis'].to_3x3())
    torso=rot(.015*sin(a) if idle else -.068*cos(a),'Z')@rot(.024+.012*sin(2*a))
    body={'spine':torso,'head':rot(.061*sin(a) if idle else .024*cos(a),'Z')@rot(.018*cos(a))}
    for s,sign in SIDES:
        phase=(t+(0. if s=='L' else .5))%1
        st=(phase-DUTY)/(1-DUTY)
        sweep=0. if phase <= DUTY else st**3*(10-15*st+6*st*st)
        # In root space the support foot moves backwards by d*dt.
        y=d*(phase-DUTY*.5-sweep)
        lift=(.142*p['leg']*sin(pi*st)**2) if phase>DUTY and not idle else 0.
        goal=root+Vector((p['gap']*sign,y,p['ankle']+lift))
        leg(G,B,s,goal,Matrix.Identity(3),p)
        swing=.045*sin(a)*sign if idle else .46*cos(2*pi*t-.33)*sign
        body['arm'+s]=torso@rot(swing)@rot(-sign*.067,'Y')
        body['fore'+s]=torso@rot(swing-.275-.081*cos(2*pi*t)*sign)@rot(-sign*.054,'Y')
    upper(G,B,p,body)
    return G

def retarget_frame(p,B,src,S,A,mode='IK'):
    """A and S come from the source's actual evaluated pose and rest matrices."""
    scale=p['leg']/src['leg']
    root=A['root'].translation*scale
    G={'root':rigid(root,B['root'].to_3x3())}
    hip=A['pelvis'].translation*scale
    hip.z=p['ankle']+(A['pelvis'].translation.z-src['ankle'])*scale
    G['pelvis']=rigid(hip,B['pelvis'].to_3x3())
    delta={r:A[r].to_3x3()@S[r].to_3x3().transposed() for r in ROLES}
    upper(G,B,p,delta)
    specs=plan(p)
    for s,sign in SIDES:
        ankle=A['foot'+s].translation.copy()
        goal=Vector((p['gap']*sign+(ankle.x-src['gap']*sign)*scale,
                     ankle.y*scale,p['ankle']+(ankle.z-src['ankle'])*scale))
        if mode=='IK':
            leg(G,B,s,goal,delta['foot'+s],p)
        else:
            for part in ('thigh','shin','foot'):
                r=part+s; par=specs[r][0]
                follow=G[par]@B[par].inverted()@B[r]
                if mode=='NEG_LocalCopy':
                    # Deliberate semantic error: blindly reusing source local quaternions.
                    G[r]=follow@basis(A,S,r,par).to_3x3().to_4x4()
                elif mode=='NEG_AlignedFK':
                    # Axes aligned; target segment ratios remain different.
                    G[r]=rigid(follow.translation,delta[r]@B[r].to_3x3())
                else: raise ValueError(mode)
    return G

def twist_frame(B):
    G={k:v.copy() for k,v in B.items()}
    G['shinL']=B['shinL']@rot(pi,'Y').to_4x4()
    G['footL']=G['shinL']@B['shinL'].inverted()@B['footL']
    return G

def bake(ob,p,clip,frames):
    B=rest(ob,p); specs=plan(p); nm=names(p)
    action=bpy.data.actions.new(p['tag']+'_'+clip)
    action.use_fake_user=True
    ob.animation_data_create(); ob.animation_data.action=action
    prev={}
    for f,G in enumerate(frames):
        for r in ROLES:
            pb=ob.pose.bones[nm[r]]
            m=basis(G,B,r,specs[r][0])
            q=m.to_quaternion().normalized()
            if r in prev and prev[r].dot(q)<0: q.negate()
            prev[r]=q.copy()
            pb.rotation_quaternion=q
            pb.keyframe_insert('rotation_quaternion',frame=f,group=nm[r])
            if r in ('root','pelvis'):
                pb.location=m.translation
                pb.keyframe_insert('location',frame=f,group=nm[r])
            else:
                assert m.translation.length < 2e-5,(r,m.translation)
                pb.location=(0,0,0)
    for fc in action.fcurves:
        for key in fc.keyframe_points: key.interpolation='LINEAR'
    return action
