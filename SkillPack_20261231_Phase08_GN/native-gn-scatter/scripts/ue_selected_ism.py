"""Optional read-only Unreal Editor probe. Select ONLY the owners of the test ISM/HISMs.
Run from Unreal Python as a file, with a new local CSV filename as the one argument.
The only write is that new CSV. Engine execution is not required by the offline tests.
"""
import csv
import sys
from pathlib import Path

MODELS = {'P8_00_Pine':0, 'P8_01_Shale':1, 'P8_02_Bamboo':2}
COLUMNS = 'VariantId Xcm Ycm Zcm Qx Qy Qz Qw Sx Sy Sz'.split()

def capture(unreal):
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_selected_level_actors()
    if not actors:
        raise RuntimeError('Select only the test output actors first')
    rows=[]
    for actor in actors:
        for comp in actor.get_components_by_class(unreal.InstancedStaticMeshComponent):
            asset=comp.get_editor_property('static_mesh')
            if asset is None or asset.get_name() not in MODELS:
                raise RuntimeError('Unknown mesh on selection. Isolate the test owners or update MODELS.')
            v=MODELS[asset.get_name()]
            for i in range(comp.get_instance_count()):
                t=comp.get_instance_transform(i,world_space=True)
                if t is None:
                    raise RuntimeError('Failed to read world transform')
                p,q,s=t.translation,t.rotation,t.scale3d
                rows.append([v,p.x,p.y,p.z,q.x,q.y,q.z,q.w,s.x,s.y,s.z])
    if not rows:
        raise RuntimeError('No ISM/HISM instances on selected actors')
    return rows

def export(path,rows):
    with Path(path).open('x',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(COLUMNS)
        w.writerows(rows)

def main():
    import unreal
    if len(sys.argv)!=2:
        raise RuntimeError('Pass one new local CSV path, or import this module and call export(path,capture(unreal)).')
    rows=capture(unreal)
    export(sys.argv[1],rows)
    unreal.log('P8 component world-transform rows: '+str(len(rows)))

if __name__=='__main__':
    main()
