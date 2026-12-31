"""Blender confirmation of the constrained framing candidate, including out-of-design views."""
import argparse
import csv
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import (SCENE, VARIANTS, CAMERAS, Model, Camera, Geometry, inspect, summarize,
                         actor_position, stage, Vector, add_meshes, update_masks, bpy)
from decisions import CONFIGS, PROJECTIONS, TARGETS, save, view

PRIORITY=('walker','sun','south','threat')


def within_margin(cam,row,m):
    x,y=row['px'],row['py']
    if not (m<=x<cam.w-m and m<=y<cam.h-m):
        return False
    return not any(cam.w*l-m<=x<cam.w*r+m and cam.h*t-m<=y<cam.h*b+m
                   for l,t,r,b in cam.spec['hud'].values())


def main(args):
    root=args.out.resolve()
    with (root/'data'/'framing_choices.csv').open(encoding='utf-8') as f:
        fit=next(r for r in csv.DictReader(f) if int(r['pad_px'])==12)
    CONFIGS['fit']=(float(fit['width_m']),float(fit['lead_m']))
    scene=stage(argparse.Namespace(samples=48))
    model=Model(VARIANTS['B']).build()
    trees=Geometry(model)
    trials=[]
    center=[]
    summary=[]
    idx=4
    # These are independent camera poses, measured by distance, not simulation time.
    original=SCENE['follow'][idx]
    for name in ('blend','fit'):
        for pose in PROJECTIONS:
            for x in (-.33,0,.33):
                group=[]
                for frame in range(31):
                    y=round(-1.50+.05*frame,2)
                    SCENE['follow'][idx]=[x,y]
                    cam=view(scene,idx,name,pose)
                    for target in PRIORITY:
                        spec={**SCENE['probes']['hero'],'center':actor_position(idx)} if target=='walker' else SCENE['probes'][target]
                        pts=inspect(cam,trees,'B',pose,target,spec,idx)
                        values=summarize(pts)
                        values.pop('station')
                        fields=dict(config=name,tick=frame,lateral_m=x,ground_y=y)
                        item=dict(**fields,**values,margin_clear=sum(p['state']=='clear' and within_margin(cam,p,12) for p in pts),
                                  max_error_px=max(p['delta_px'] for p in pts))
                        trials.append(item)
                        group.append(item)
                        if x==0 and pose=='O0':
                            for p in pts:
                                p.pop('station')
                                center.append(dict(**fields,**p))
                for target in PRIORITY:
                    sub=[r for r in group if r['target']==target]
                    summary.append(dict(config=name,pose=pose,lateral_m=x,target=target,samples=len(sub)*9,
                                    clear=sum(r['clear'] for r in sub),margin_clear=sum(r['margin_clear'] for r in sub),
                                    first_loss=next((r['tick'] for r in sub if r['clear']<9),''),
                                    full_loss=sum(r['clear']==0 for r in sub),
                                    **{c:sum(r[c] for r in sub) for c in ['clip','solid','hud','back']}))
    SCENE['follow'][idx]=original
    save(root,'framing_views',trials)
    save(root,'framing_center',center)
    save(root,'framing_summary',summary)
    print('FRAMING_BLENDER',len(trials)*9,'probes',len(summary),'groups',flush=True)
    assert all(r['margin_clear']==r['n'] for r in trials
               if r['config']=='fit' and r['pose']=='O0' and r['lateral_m']==0)
    if args.render=='off':
        return
    add_meshes(scene,model)
    for name,station in [('fit',4),('fit',5),('blend',5)]:
        label=name+('_fork' if station==5 else '')
        if args.only and label not in args.only.split(','):
            continue
        cam=view(scene,station,name,'O0')
        scene.objects['hero'].location=actor_position(station)-actor_position(-1)
        update_masks(cam,station)
        scene.render.filepath=str(root/'guidance'/f'B_{label}.png')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--render',choices=['off','selected'],default='selected')
    p.add_argument('--only',default='')
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
