"""Read-only audit of a selected Blender armature. No Moss IDs or GLBs required."""
import argparse,json,sys,math
from pathlib import Path
import bpy
import numpy as np

def inspect_weights(obj,rig,cap=4,tolerance=1e-5):
    deform={b.name for b in rig.data.bones if b.use_deform}
    groups={g.index:g.name for g in obj.vertex_groups if g.name in deform}
    errors={}; histogram={}; worst_sum=0.
    def defect(key,v):
        slot=errors.setdefault(key,{'count':0,'first_indices':[]})
        slot['count']+=1
        if len(slot['first_indices'])<24: slot['first_indices'].append(v.index)
    for v in obj.data.vertices:
        values=[g.weight for g in v.groups if g.group in groups]
        n=sum(x>0 for x in values)
        histogram[str(n)]=histogram.get(str(n),0)+1
        if not all(math.isfinite(x) and 0<=x<=1 for x in values):
            defect('WEIGHT_RANGE',v)
            continue
        if n==0: defect('UNBOUND',v)
        if n>cap: defect('INFLUENCE_CAP',v)
        e=abs(sum(values)-1.)
        if e>tolerance: defect('WEIGHT_SUM',v)
        worst_sum=max(worst_sum,e)
    if len(obj.data.vertices)==0: errors['EMPTY_MESH']={'count':1}
    return dict(mesh=obj.name,vertices=len(obj.data.vertices),histogram=histogram,max_sum_error=worst_sum,
                excluded_groups=[g.name for g in obj.vertex_groups if g.index not in groups],
                issues=errors)

def audit(rig,cap,travel):
    sc=bpy.context.scene
    frame,sub=sc.frame_current,sc.frame_subframe
    issues=[]; warnings=[]; meshes=[]; bone_data=[]
    roots=[b.name for b in rig.data.bones if not b.parent]
    if len(roots)!=1: issues.append('ROOT_COUNT')
    if not math.isclose(sc.unit_settings.scale_length,1.): warnings.append('CHECK_UNIT_SCALE')
    def check_space(o):
        M=np.array(o.matrix_world)[:3,:3]
        if np.linalg.det(M)<=1e-9: issues.append('SINGULAR_OR_REFLECTED:'+o.name)
        elif not np.allclose(M.T@M,np.eye(3),atol=1e-5): warnings.append('OBJECT_SCALE_OR_SHEAR:'+o.name)
    check_space(rig)
    for b in rig.data.bones:
        B=np.asarray(b.matrix_local)
        y=B[:3,1]
        if not np.all(np.isfinite(B)) or b.length<1e-7 or not np.allclose(y*b.length,np.asarray(b.tail_local)-np.asarray(b.head_local),atol=1e-5) or np.linalg.det(B[:3,:3])<.9999:
            issues.append('BIND_AXES:'+b.name)
        bone_data.append(dict(name=b.name,parent=b.parent.name if b.parent else None,connected=b.use_connect,
                              use_deform=b.use_deform,length_bu=b.length,rest=B.tolist(),local_y=y.tolist(),
                              id=b.get('p11_id'),roll_tag=b.get('p11_roll_deg')))
    for obj in sc.objects:
        if obj.type!='MESH': continue
        mods=[q for q in obj.modifiers if q.type=='ARMATURE' and q.object==rig]
        if not mods: continue
        check_space(obj)
        if len(mods)>1: warnings.append('MULTIPLE_ARMATURE_MODIFIERS:'+obj.name)
        if not all(q.show_viewport and q.use_vertex_groups for q in mods): issues.append('GROUP_SKIN_DISABLED:'+obj.name)
        if any(q.use_deform_preserve_volume for q in mods): warnings.append('PRESERVE_VOLUME_VS_LBS:'+obj.name)
        if any(q.use_bone_envelopes for q in mods): warnings.append('ENVELOPES:'+obj.name)
        rec=inspect_weights(obj,rig,cap)
        meshes.append(rec)
        issues.extend(code+':'+obj.name for code in rec['issues'])
    if not meshes: issues.append('NO_SKIN')
    path=None
    if len(roots)==1:
        if rig.data.pose_position=='REST': warnings.append('REST_MODE_ACTIVE')
        try:
            pose=rig.pose.bones[roots[0]]
            values=[]
            for f in (sc.frame_start,sc.frame_end):
                sc.frame_set(f)
                root_t=pose.matrix.translation.copy()
                world_t=rig.matrix_world@root_t
                values.append((root_t,world_t,rig.matrix_world.translation.copy()))
            local,world,object_motion=[b-a for a,b in zip(values[0],values[1])]
            delta_m=local.length*sc.unit_settings.scale_length
            path=dict(root=roots[0],armature_delta_bu=list(local),world_delta_bu=list(world),
                      object_delta_bu=list(object_motion),local_distance_m=delta_m,expected_m=travel)
            if travel is not None and abs(delta_m-travel)>2e-5: issues.append('ROOT_TRAVEL')
        finally: sc.frame_set(frame,subframe=sub)
    action=rig.animation_data.action if rig.animation_data else None
    if not action: warnings.append('NO_ACTIVE_ACTION_CHECK_NLA')
    return dict(status='FAIL' if issues else 'PASS',blender=bpy.app.version_string,armature=rig.name,
                fps=sc.render.fps/sc.render.fps_base,range=[sc.frame_start,sc.frame_end],
                unit_scale=sc.unit_settings.scale_length,max_influences=cap,
                active_action=action.name if action else None,roots=roots,root_motion=path,bones=bone_data,
                meshes=meshes,issues=issues,warnings=warnings)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--armature',help='Exact armature object name. May be omitted for a single rig.')
    ap.add_argument('--cap',type=int,default=4)
    ap.add_argument('--travel-m',type=float,help='Expected root displacement length in armature space * scene scale')
    ap.add_argument('--out',required=True,type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not bpy.app.background or args.cap<1: ap.error('Run in background with positive cap')
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE' and (not args.armature or o.name==args.armature)]
    if len(rigs)!=1: ap.error('Choose exactly one armature with --armature')
    r=audit(rigs[0],args.cap,args.travel_m)
    with args.out.open('x',encoding='utf8') as f: json.dump(r,f,indent=2,ensure_ascii=False,allow_nan=False)
    if r['issues']: raise RuntimeError(r['issues'])
    print(r['status'],r['armature'],r['active_action'])
