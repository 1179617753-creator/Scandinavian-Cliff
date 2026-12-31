"""Blender stress pass. Yaw phase shifted 22.5 degrees, route offsets and two new pitches."""
import sys
from pathlib import Path
import csv
import argparse
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from run_blender import (SCENE, VARIANTS, CAMERAS, Model, Camera, Geometry, inspect,
                         summarize, actor_position, stage, Vector)


def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    s=stage(argparse.Namespace(samples=1))
    records=[]
    base=list(SCENE['follow'])
    for variant in ('B','S','T'):
        m=Model(VARIANTS[variant]).build()
        trees=Geometry(m)
        del m
        for idx,(x,y) in enumerate(base):
            for offset in (-.33,0,.33):
                SCENE['follow'][idx]=[x+offset,y] if idx<14 else [x,y+offset]
                p=actor_position(idx)
                spec={**SCENE['probes']['hero'],'center':p}
                for k in range(8):
                    for pitch in (39,61):
                        yaw=22.5+45*k
                        CAMERAS['offset']={'yaw':yaw,'pitch':pitch}
                        cam=Camera(s,'offset',p-Vector((0,0,.07)))
                        rows=inspect(cam,trees,variant,'offset','walker',spec,idx)
                        records.append(dict(**summarize(rows),yaw=yaw,pitch=pitch,offset_m=offset,
                                            x=round(p.x,2),y=round(p.y,2),z=round(p.z,2),
                                            max_error_px=max(r['delta_px'] for r in rows)))
                SCENE['follow'][idx]=base[idx]
        v=[r for r in records if r['variant']==variant]
        print(variant,len(v),sum(r['clear'] for r in v),sum(r['clear']==0 for r in v),
              Counter(r['blockers'] for r in v if r['blockers']),flush=True)
        del trees
    with (folder/'stress_views.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,list(records[0]))
        w.writeheader()
        w.writerows(records)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]).out)
