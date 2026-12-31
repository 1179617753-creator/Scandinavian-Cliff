"""Retarget a user-edited Moss A sample action onto the supplied Moss B rest skeleton.
Always writes to a new folder. This is deliberately a two-rig sample, not an arbitrary rig converter.
"""
import sys,argparse,math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix,Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import SOURCE,TARGET,spec,N,FPS,ROLES,names,UID,plan
from motion import rest,pose,bake,leg,retarget_frame,rot
from studio import set_frame,as_mats,as_dict,exporter,dump

def load_sample(path,p):
    tag=p['tag']
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
    sc=bpy.context.scene
    ob=bpy.data.objects['Moss_'+tag]
    skin=bpy.data.objects['Moss_Skin_'+tag]
    if ob.get('asset')!='Moss-11 / '+tag or (sc.frame_start,sc.frame_end)!=(0,N) or sc.render.fps/sc.render.fps_base!=FPS:
        raise ValueError('Use the corresponding Moss sample with frames 0..40 at 30 fps')
    if not np.allclose(ob.matrix_world,np.eye(4),atol=1e-6): raise ValueError('Unapplied object transform')
    model=plan(p); nm=names(p)
    for r,name in nm.items():
        b=ob.data.bones[name]; parent,h,t,angle=model[r]
        if not (b.get('p11_id')==UID[r] and (b.parent.name if b.parent else None)==nm.get(parent)
                and np.allclose(h,b.head_local,atol=1e-6) and np.allclose(t,b.tail_local,atol=1e-6)):
            raise ValueError('Changed skeleton: '+r)
    ob.data.pose_position='POSE'
    return sc,ob,skin

def sample(sc,ob,p):
    rows=[]
    for f in range(N+1):
        set_frame(sc,f)
        rows.append(as_mats(pose(ob,p)))
    return np.stack(rows)

def angle(a,b):
    c=a@b.T
    return math.degrees(math.acos(float(np.clip((np.trace(c)-1)/2,-1,1))))

def transfer(args):
    src=spec(SOURCE); dst=spec(TARGET)
    d=args.output.resolve()
    if d.exists(): raise FileExistsError('Use a new output folder')
    sc,ob,_=load_sample(args.source,src)
    ob.animation_data.action=bpy.data.actions[args.action]
    S=rest(ob,src)
    before=sample(sc,ob,src)
    # These samples assume unrotated locomotion root and pelvis.
    for r in ('root','pelvis'):
        k=ROLES.index(r)
        if np.max(abs(before[:,k,:3,:3]-np.array(S[r])[:3,:3]))>2e-5:
            raise ValueError('Root or pelvis orientation changed. Extend the solver first.')
    d.mkdir(parents=True)
    if args.probe:
        if args.action!='A_Walk_RM':raise ValueError('Use A_Walk_RM for this controlled probe')
        frames=[as_dict(M) for M in before]
        # Edit a short portion of the right-foot swing, then bake and evaluate the source again.
        for f in range(9,16):
            q=math.cos((f-12)*math.pi/8)**2
            G=frames[f]
            target=G['footR'].translation+Vector((0.,-.02*q,0.))
            ori=G['footR'].to_3x3()@S['footR'].to_3x3().transposed()
            leg(G,S,'R',target,ori,src)
            head=G['head']
            G['head']=Matrix.Translation(head.translation)@rot(math.radians(12*q),'Z').to_4x4()@head.to_3x3().to_4x4()
        bake(ob,src,'Probe',frames)
        set_frame(sc,12)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(d/'A_Probe.blend'),compress=True)
        sc,ob,_=load_sample(d/'A_Probe.blend',src)
    A=sample(sc,ob,src)
    # S already contains independent copies of the original rest matrices.
    sc,ob,mesh=load_sample(args.target,dst)
    B=rest(ob,dst)
    frames=[]
    for i,M in enumerate(A):
        try: frames.append(retarget_frame(dst,B,src,S,as_dict(M)))
        except ValueError as ex: raise ValueError('Retarget frame %d: %s'%(i,ex)) from ex
    key='Probe' if args.probe else 'Edited'
    bake(ob,dst,key,frames)
    set_frame(sc,12)
    bpy.context.preferences.filepaths.save_version=0
    name='B_'+key
    if ob.animation_data.action.name!=name: raise ValueError('Action name collision. Use a fresh B sample.')
    bpy.ops.wm.save_as_mainfile(filepath=str(d/(name+'.blend')),compress=True)
    sc,ob,mesh=load_sample(d/(name+'.blend'),dst)
    G=sample(sc,ob,dst)
    requested=np.stack([as_mats(x) for x in frames])
    pose_error=float(np.abs(G-requested).max())
    if pose_error>2e-5: raise ValueError('Target pose readback failed: %g'%pose_error)
    set_frame(sc,0)
    exporter(ob,mesh,name,d/(name+'.glb'))
    report=dict(action=args.action,target=name,probe=args.probe,samples=len(G),target_matrix_abs_max=pose_error)
    if args.probe:
        ob.animation_data.action=bpy.data.actions['B_Walk_RM']
        ref=sample(sc,ob,dst)
        foot=ROLES.index('footR'); head=ROLES.index('head')
        shift=(A[12,foot,:3,3]-before[12,foot,:3,3])*1000
        response=(G[12,foot,:3,3]-ref[12,foot,:3,3])*1000
        predicted=shift*dst['scale']
        source_angle=angle(A[12,head,:3,:3],before[12,head,:3,:3])
        target_angle=angle(G[12,head,:3,:3],ref[12,head,:3,:3])
        outside=float(np.abs(G[np.r_[0:9,16:41]]-ref[np.r_[0:9,16:41]]).max())
        if (np.linalg.norm(shift-[0,-20,0])>.002 or np.linalg.norm(response-predicted)>.002 or
            max(abs(source_angle-12),abs(target_angle-12))>.003 or outside>2e-5):
            raise ValueError('Causal probe diverged from expected displacement or angle')
        report.update(frame=12,edited_frames=[9,15],source_ankle_delta_mm=shift.tolist(),
                      target_ankle_delta_mm=response.tolist(),expected_ankle_delta_mm=predicted.tolist(),
                      source_yaw_change_deg=source_angle,target_yaw_change_deg=target_angle,
                      outside_window_matrix_abs_max=outside)
    dump(d/'rebake.json',report)
    print('REBAKE PASS',report)

if __name__=='__main__':
    if not bpy.app.background: raise RuntimeError('Use a new Blender background instance.')
    ap=argparse.ArgumentParser()
    ap.add_argument('source',type=Path);ap.add_argument('target',type=Path);ap.add_argument('output',type=Path)
    ap.add_argument('--action',default='A_Walk_RM')
    ap.add_argument('--probe',action='store_true',help='Known motion changes on pristine examples only')
    transfer(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
