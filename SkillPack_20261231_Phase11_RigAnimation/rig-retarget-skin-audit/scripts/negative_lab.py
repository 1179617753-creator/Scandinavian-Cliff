"""Make a real pelvis-only motion negative and in-memory Blender weight faults."""
import sys
from pathlib import Path
import numpy as np
import bpy
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import spec,TARGET
from studio import dump,as_dict,set_frame,evalverts
from motion import bake
from preflight import audit,inspect_weights

def main(d):
    if not bpy.app.background: raise RuntimeError('Run in a fresh Blender background process')
    p=spec(TARGET)
    src=d/'Blender'/'Moss_B.blend'
    neg=d/'negative'/'NEG_PelvisTravel.blend'
    if neg.exists(): raise FileExistsError(str(neg))
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    ob=bpy.data.objects['Moss_B']; mesh=bpy.data.objects['Moss_Skin_B']
    sc=bpy.context.scene
    if ob.get('asset')!='Moss-11 / B' or len(mesh.data.vertices)!=3036: raise ValueError('Fixture mismatch')
    ob.animation_data.action=bpy.data.actions['B_Walk_RM']
    good=audit(ob,4,p['stride'])
    assert good['status']=='PASS',good['issues']
    with np.load(d/'telemetry'/'B_Walk_RM.npz') as a:
        original=a['verts']; joints=a['joints']; B=as_dict(a['bind'])
    frames=[]
    for J in joints[::2]:
        G=as_dict(J)
        G['root']=B['root'].copy()  # Preserve global child motion, remove travel only from the root.
        frames.append(G)
    bake(ob,p,'NEG_PelvisTravel',frames)
    set_frame(sc,0)
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(neg),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(neg),load_ui=False)
    ob=bpy.data.objects['Moss_B']; mesh=bpy.data.objects['Moss_Skin_B']
    sc=bpy.context.scene
    bad=audit(ob,4,p['stride'])
    assert bad['issues']==['ROOT_TRAVEL'],bad['issues']
    max_v=0.; path=[]
    for i,ref in enumerate(original):
        set_frame(sc,i/2)
        e=float(np.linalg.norm(evalverts(mesh)-ref,axis=1).max())
        max_v=max(max_v,e)
        y=float((ob.pose.bones['pelvis'].matrix.translation-ob.pose.bones['root'].matrix.translation).y)
        path.append([i/2,y,e])
    assert max_v<2e-5 and abs(path[-1][1]-path[0][1]+p['stride'])<2e-5
    # Negative weight tests on a temporary object and its own mesh. Never save these edits.
    probe=mesh.copy();probe.data=mesh.data.copy()
    bpy.context.scene.collection.objects.link(probe)
    lists=[]
    for label,values,expected in [('FiveInfluences',[.2]*5,{'INFLUENCE_CAP'}),
                                   ('Unbound',[],{'UNBOUND','WEIGHT_SUM'}),
                                   ('QuarterWeight',[.25],{'WEIGHT_SUM'})]:
        for g in probe.vertex_groups: g.remove([0])
        for i,v in enumerate(values): probe.vertex_groups[i].add([0],v,'REPLACE')
        result=inspect_weights(probe,ob)
        assert set(result['issues'])==expected and all(item['first_indices']==[0] for item in result['issues'].values())
        lists.append(dict(case=label,values=values,actual=result))
    assert not inspect_weights(mesh,ob)['issues']
    data=dict(clip='B_NEG_PelvisTravel',reference=good['root_motion'],altered=bad['root_motion'],
              detected=bad['issues'],pelvis_local_y_delta_m=path[-1][1]-path[0][1],
              max_mesh_difference_m=max_v,by_frame_frame_pelvis_y_max_error=path,temporary_weights=lists)
    dump(d/'telemetry'/'negative_lab.json',data)
    print('PASS: pelvis-only motion caught. Maximum vertex discrepancy',max_v,'m. Three native weight failures caught.')

if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]).resolve())
