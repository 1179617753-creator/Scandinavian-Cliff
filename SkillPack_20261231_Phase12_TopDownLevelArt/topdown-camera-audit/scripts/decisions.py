"""Blender experiment: can an approaching player see a choice before committing?
Moves the view along the incoming road. The pivot is lowered/raised with the player.
The four outputs are additional route trials, not part of the original 33-image gallery.
"""
import argparse
import csv
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import (SCENE, VARIANTS, CAMERAS, Model, Camera, Geometry, inspect, summarize,
                         actor_position, stage, Vector, add_meshes, update_masks, bpy)

CONFIGS={'fixed':(17.2,0.0),'lead':(17.2,3.8),'wide':(26.,0.),'blend':(24.,2.2)}
PROJECTIONS={'O0':(0,False),'O45':(45,False),'O90':(90,False),'O180':(180,False),'P0':(0,True)}
TARGETS=('walker','sun','neck','bridge','east','chest','south','threat')


def save(root,name,records):
    with (root/'data'/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def view(scene,idx,config,pose):
    yaw,is_persp=PROJECTIONS[pose]
    width,lead=CONFIGS[config]
    p=actor_position(idx)
    pivot=p+Vector((0,lead,-.07))
    CAMERAS['approach']=dict(width=width,yaw=yaw,perspective=is_persp)
    return Camera(scene,'approach',pivot)


def main(args):
    root=args.out.resolve()
    (root/'data').mkdir(parents=True,exist_ok=True)
    (root/'guidance').mkdir(exist_ok=True)
    s=stage(argparse.Namespace(samples=48))
    model=Model(VARIANTS['B']).build()
    trees=Geometry(model)
    records,probes,summary=[],[],[]
    for pose in PROJECTIONS:
        for cfg,(w,lead) in CONFIGS.items():
            for idx in range(8):
                cam=view(s,idx,cfg,pose)
                p=actor_position(idx)
                for target in TARGETS:
                    spec={**SCENE['probes']['hero'],'center':p} if target=='walker' else SCENE['probes'][target]
                    rows=inspect(cam,trees,'B',pose,target,spec,idx)
                    records.append(dict(config=cfg,width=w,lead=lead,ground_y=round(p.y,2),
                                        **summarize(rows),max_error_px=max(r['delta_px'] for r in rows)))
                    probes.extend(dict(config=cfg,**r) for r in rows)
            for target in TARGETS:
                series=[r for r in records if r['config']==cfg and r['pose']==pose and r['target']==target]
                assert len(series)==8
                first=lambda n: next((r['station'] for r in series if r['clear']>=n),'')
                summary.append(dict(config=cfg,pose=pose,target=target,first_any=first(1),first_five=first(5),
                       first_full=first(9),at_entry=series[0]['clear'],before=series[4]['clear'],
                       at_choice=series[5]['clear'],beyond=series[7]['clear'],n_clear=sum(r['clear'] for r in series),
                       span_before=series[4]['span_x'],height_before=series[4]['span_y']))
    save(root,'approach_summary',summary)
    save(root,'approach_views',records)
    save(root,'approach_samples',probes)
    print('APPROACH_OK',len(probes),len(records),len(summary),flush=True)
    if args.render=='off':
        return
    add_meshes(s,model)
    s.objects['hero'].location=actor_position(4)-actor_position(-1)
    for cfg in args.configs.split(','):
        cam=view(s,4,cfg,'O0')
        update_masks(cam,4)
        s.render.filepath=str(root/'guidance'/f'B_{cfg}.png')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--render',choices=['off','selected'],default='selected')
    p.add_argument('--configs',default=','.join(CONFIGS))
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
