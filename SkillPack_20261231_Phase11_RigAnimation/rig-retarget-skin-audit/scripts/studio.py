"""Blender worker. Always launch in a new --factory-startup background process."""
import sys, json, csv, os
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix,Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import *
from motion import rest,pose,bake,retarget_frame,source_frame,twist_frame
import io_scene_gltf2

def dump(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    sc.render.fps=FPS; sc.render.fps_base=1.
    sc.frame_start=0; sc.frame_end=N
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=1.
    return sc

def set_frame(sc,f):
    sc.frame_set(int(f),subframe=f-int(f))
    bpy.context.view_layer.update()

def flatten(m): return [list(v) for v in m]
def as_mats(d): return np.array([flatten(d[r]) for r in ROLES],dtype=np.float64)
def as_dict(m): return {r:Matrix(x.tolist()) for r,x in zip(ROLES,m)}
def put_view(sc,ob,z):
    # Keep authored actions easy to inspect without a camera, floor or lights in exports.
    view=Vector((-2.7,5.3,-1.85)).to_track_quat('-Z','Y')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D': continue
            space=area.spaces.active
            space.clip_start=.01
            space.shading.type='SOLID'; space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.overlay.show_relationship_lines=False
            space.region_3d.view_location=(0,0,z)
            space.region_3d.view_distance=3.18
            space.region_3d.view_rotation=view
            space.region_3d.view_perspective='ORTHO'
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True); bpy.context.view_layer.objects.active=ob

def construct(d,p):
    sc=setup()
    ob=new_rig(p); mesh,marks=new_skin(ob,p)
    B=rest(ob,p)
    clips=list(CLIPS)
    if p['tag']=='B': clips+=list(BAD)
    for clip in clips:
        if p['tag']=='A':
            frames=[source_frame(p,B,clip,i) for i in range(N+1)]
        elif clip=='NEG_Twist':
            frames=[twist_frame(B) for _ in range(N+1)]
        else:
            key='Walk_RM' if clip in BAD else clip
            # Read from the reopened, evaluated source file, never regenerate a target gait.
            with np.load(d/'telemetry'/('A_'+key+'.npz')) as a:
                S=as_dict(a['bind'])
                frames=[retarget_frame(p,B,spec(SOURCE),S,as_dict(M),clip if clip in BAD else 'IK') for M in a['joints'][::2]]
        action=bake(ob,p,clip,frames)
        assert len(action.fcurves)==4*len(ROLES)+6
    ob.animation_data.action=bpy.data.actions[p['tag']+'_Walk_IP']
    set_frame(sc,0)
    put_view(sc,ob,p['hip']-.12)
    for i,label in [(0,'L contact'),(4,'R release'),(20,'R contact'),(24,'L release'),(40,'Loop endpoint')]:
        sc.timeline_markers.new(label,frame=i)
    ob['notes']='Walk_IP is active. Walk_RM advances. NEG_* are deliberate failures.'
    for mark,values in marks.items(): mesh[mark]=values
    dest=d/'Blender'/('Moss_'+p['tag']+'.blend')
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)

def ids(mesh):
    gids=next((a for a in mesh.data.attributes if a.name.upper()=='_GID'),None)
    assert gids is not None,[a.name for a in mesh.data.attributes]
    ar=np.zeros(len(mesh.data.vertices),np.float32)
    gids.data.foreach_get('value',ar)
    assert np.all(np.isfinite(ar)) and np.array_equal(ar,ar.round())
    return ar.astype(int)

def weights(mesh,p):
    nm=names(p); lookup={nm[r]:i for i,r in enumerate(ROLES)}
    w=np.zeros((len(mesh.data.vertices),len(ROLES)),np.float64)
    for v in mesh.data.vertices:
        for g in v.groups:
            if g.weight>0:
                key=mesh.vertex_groups[g.group].name
                assert key in lookup, key
                w[v.index,lookup[key]]=g.weight
    return w

def evalverts(mesh):
    dg=bpy.context.evaluated_depsgraph_get()
    obj=mesh.evaluated_get(dg)
    v=np.empty(len(obj.data.vertices)*3,np.float32)
    obj.data.vertices.foreach_get('co',v)
    mat=np.array(obj.matrix_world,dtype=float)
    return v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]

def exporter(ob,mesh,clip,path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in (ob,mesh): o.select_set(True)
    bpy.context.view_layer.objects.active=ob
    args=dict(filepath=str(path),check_existing=False,export_format='GLB',use_selection=True,
              export_animations=True,export_animation_mode='ACTIVE_ACTIONS',export_anim_single_armature=False,
              export_nla_strips_merged_animation_name=clip,export_anim_slide_to_zero=True,
              export_frame_range=True,export_frame_step=1,export_rest_position_armature=True,
              export_optimize_animation_size=False,export_force_sampling=True,export_yup=True,
              export_apply=False,export_current_frame=False,export_skins=True,export_extras=True,
              export_influence_nb=4,export_all_influences=False,export_attributes=True,
              export_leaf_bone=False,export_def_bones=False,export_armature_object_remove=True,
              export_normals=True,export_morph=False)
    result=bpy.ops.export_scene.gltf(**args)
    if 'FINISHED' not in result: raise RuntimeError(str(result))
    return {k:v for k,v in args.items() if k!='filepath'}

def measure(d,p):
    tag=p['tag']
    bpy.ops.wm.open_mainfile(filepath=str(d/'Blender'/('Moss_'+tag+'.blend')),load_ui=False)
    sc=bpy.context.scene
    ob=bpy.data.objects['Moss_'+tag]; mesh=bpy.data.objects['Moss_Skin_'+tag]
    B=rest(ob,p); nm=names(p)
    marks={k:list(mesh[k]) for k in ('soleL','soleR','waist','kneeL','kneeR')}
    me=mesh.data
    me.calc_loop_triangles()
    tri=np.array([list(t.vertices) for t in me.loop_triangles],dtype=np.int32)
    W=weights(mesh,p); V=np.array([list(v.co) for v in me.vertices])
    assert np.array_equal(ids(mesh),np.arange(len(V)))
    mod=mesh.modifiers[0]
    assert mod.type=='ARMATURE' and mod.object==ob and not mod.use_deform_preserve_volume and mod.use_vertex_groups
    assert np.allclose(np.array(ob.matrix_world),np.eye(4)) and np.allclose(np.array(mesh.matrix_world),np.eye(4))
    assert (sc.frame_start,sc.frame_end,sc.render.fps,sc.render.fps_base)==(0,N,FPS,1.)
    ob.data.pose_position='REST'
    set_frame(sc,10)
    rest_error=float(np.linalg.norm(evalverts(mesh)-V,axis=1).max())
    ob.data.pose_position='POSE'
    records={}
    for role,n in nm.items():
        bone=ob.data.bones[n]
        axis=np.array(bone.matrix_local)[:3,:3]
        parent,h,t,roll=plan(p)[role]
        length=float(bone.length)
        assert (bone.parent.name if bone.parent else None)==nm.get(parent)
        assert np.allclose(bone.head_local,h,atol=1e-6) and np.allclose(bone.tail_local,t,atol=1e-6)
        assert bone['p11_id']==UID[role] and bone['p11_role']==role
        assert np.allclose(axis[:,1],(np.array(t)-np.array(h))/length,atol=1e-5)
        assert np.allclose(axis.T@axis,np.eye(3),atol=1e-6) and np.linalg.det(axis)>.99999
        records[role]=dict(uid=UID[role],name=n,parent=parent,head=list(bone.head_local),tail=list(bone.tail_local),
                           length=length,roll_deg=roll,connected=bone.use_connect,bind=flatten(bone.matrix_local))
    np.savez_compressed(d/'telemetry'/(tag+'_rest.npz'),V=V,W=W,tri=tri)
    info=dict(params=p,blender=bpy.app.version_string,addon=list(io_scene_gltf2.bl_info['version']),fps=FPS,
              start=0,end=N,duty=DUTY,roles=ROLES,bones=records,marks=marks,rest_error=rest_error,actions={})
    clips=list(CLIPS)+(list(BAD) if tag=='B' else [])
    for clip in clips:
        key=tag+'_'+clip
        action=bpy.data.actions[key]
        ob.animation_data.action=action
        verts=[]; joints=[]
        for j in range(2*N+1):
            set_frame(sc,j*.5)
            verts.append(evalverts(mesh))
            joints.append(as_mats(pose(ob,p)))
        np.savez_compressed(d/'telemetry'/(key+'.npz'),verts=np.array(verts,dtype=np.float32),joints=joints,bind=as_mats(B))
        info['actions'][clip]=dict(curves=len(action.fcurves),range=list(action.frame_range),
                    keys=sum(len(fc.keyframe_points) for fc in action.fcurves))
        assert all(k.interpolation=='LINEAR' for fc in action.fcurves for k in fc.keyframe_points)
        if clip in CLIPS:
            set_frame(sc,0)
            args=exporter(ob,mesh,key,d/'GLB'/(key+'.glb'))
            info['actions'][clip]['export']=args
    dump(d/'telemetry'/(tag+'.json'),info)

def roundtrip(d,p):
    tag=p['tag']
    data=json.loads((d/'telemetry'/(tag+'.json')).read_text())
    with np.load(d/'telemetry'/(tag+'_rest.npz')) as ref:
        V=ref['V']; W=ref['W']
    for clip in CLIPS:
        key=tag+'_'+clip
        sc=setup()
        result=bpy.ops.import_scene.gltf(filepath=str(d/'GLB'/(key+'.glb')),bone_heuristic='BLENDER',
                                         guess_original_bind_pose=True,merge_vertices=False,disable_bone_shape=True)
        assert 'FINISHED' in result
        ob,=[x for x in sc.objects if x.type=='ARMATURE']
        mesh,=[x for x in sc.objects if x.type=='MESH']
        assert any(m.type=='ARMATURE' and m.object==ob for m in mesh.modifiers)
        action=ob.animation_data.action
        assert action is not None and np.allclose(action.frame_range,[0,N],atol=.001),str(action and list(action.frame_range))
        G=ids(mesh); assert np.array_equal(np.unique(G),np.arange(len(V)))
        w=weights(mesh,p)
        error_w=float(np.abs(w-W[G]).max())
        ob.data.pose_position='REST'; set_frame(sc,0)
        rest_error=float(np.linalg.norm(evalverts(mesh)-V[G],axis=1).max())
        ob.data.pose_position='POSE'
        with np.load(d/'telemetry'/(key+'.npz')) as ref:
            vertices=ref['verts']; joints=ref['joints']
        byframe=[]; nm=names(p)
        for i in range(len(vertices)):
            set_frame(sc,i*.5)
            point_error=np.linalg.norm(evalverts(mesh)-vertices[i,G],axis=1)
            glob=np.array(ob.matrix_world)@as_mats(pose(ob,p))
            jerror=np.linalg.norm(glob[:,:3,3]-joints[i,:,:3,3],axis=1)
            byframe.append([i*.5,float(point_error.max()),float(jerror.max())])
        rollids={r:ob.data.bones[nm[r]].get('p11_id') for r in ROLES}
        summary=dict(key=key,active_action=action.name,range=list(action.frame_range),fps=sc.render.fps,
                     bones=len(ob.data.bones),vertices=len(G),unique_ids=len(np.unique(G)),
                     import_weight_max=error_w,rest_m=rest_error,
                     max_position_m=max(r[1] for r in byframe),max_joint_m=max(r[2] for r in byframe),
                     ids=rollids,frames=byframe)
        dump(d/'telemetry'/(key+'_reimport.json'),summary)
        set_frame(sc,0)
        exporter(ob,mesh,key,d/'reexport'/(key+'.glb'))

def main():
    if not bpy.app.background: raise RuntimeError('Use Blender --background --factory-startup only.')
    task,folder=sys.argv[sys.argv.index('--')+1:]
    d=Path(folder).resolve()
    if task=='build':
        for name in ('Blender','telemetry','GLB','reexport'):
            (d/name).mkdir(exist_ok=False,parents=True)
        for params in (SOURCE,TARGET):
            p=spec(params)
            construct(d,p)
            measure(d,p)
    elif task=='roundtrip':
        for params in (SOURCE,TARGET): roundtrip(d,spec(params))
    else: raise ValueError(task)

if __name__=='__main__': main()
