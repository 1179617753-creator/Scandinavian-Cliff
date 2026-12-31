"""Screen-space framing search. Only orthographic O0 and the final 1.5 m before the fork.
No geometry results enter this search. Confirm the chosen candidates with Blender afterwards.
"""
from pathlib import Path
import argparse
import csv
import math
import sys
import numpy as np
sys.dont_write_bytecode=True
from model import SCENE

GOALS=('walker','sun','south','threat')
PADS=(0,12,24)
TICKS=31


def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def solve(folder):
    out=folder/'data'
    camera=SCENE['camera']
    w,h=camera['resolution']
    angle=math.radians(camera['pitch'])
    # Read actual world probes. Moving character has an unchanged vertical footprint here.
    refs={k:[] for k in GOALS}
    with (out/'approach_samples.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            key=row['target']
            if row['config']=='fixed' and row['pose']=='O0' and row['station']=='4' and key in refs:
                refs[key].append([float(row[a]) for a in 'xyz'])
    assert all(len(v)==9 for v in refs.values())
    origins=np.linspace(-1.5,0,TICKS)
    widths=np.arange(172,281,2)/10
    leads=np.arange(41)/10
    a,b=np.meshgrid(widths,leads,indexing='ij')
    ws,ls=a.ravel(),b.ravel()
    bins=[]
    choices=[]
    for pad in PADS:
        failures={}
        for key,pts in refs.items():
            dx,dy,dz=np.array(pts).T
            k=w/ws[:,None,None]
            # Shapes are candidate by timeline by 9 samples.
            ahead=dy[None,None,:]-(origins[None,:,None]+ls[:,None,None])
            if key=='walker':
                ahead=ahead+origins[None,:,None]+1.5
            x=w*.5+k*dx[None,None,:]
            y=h*.5-k*(np.sin(angle)*ahead+np.cos(angle)*(dz[None,None,:]-.86))
            lost=(x<pad)|(x>=w-pad)|(y<pad)|(y>=h-pad)
            for left,top,right,bottom in camera['hud'].values():
                lost|=(x>=w*left-pad)&(x<w*right+pad)&(y>=h*top-pad)&(y<h*bottom+pad)
            failures[key]=lost.sum(axis=(1,2))
        valid=[]
        for i,(width,lead) in enumerate(zip(ws,ls)):
            total=sum(int(a[i]) for a in failures.values())
            item=dict(pad_px=pad,width_m=width,lead_m=lead,
                      actor_span_y_px=round(1.24*math.cos(angle)*w/width,4),valid=int(total==0),
                      missed_probes=total,**{'miss_'+k:int(a[i]) for k,a in failures.items()})
            if total==0:
                valid.append(item)
            bins.append(item)
        valid.sort(key=lambda row:(row['width_m'],row['lead_m']))
        assert valid
        best=valid[0]
        choices.append(dict(pad_px=pad,candidates=len(ws),feasible=len(valid),width_m=best['width_m'],
                            lead_m=best['lead_m'],actor_span_y_px=best['actor_span_y_px']))
    write(out/'framing_search.csv',bins)
    write(out/'framing_choices.csv',choices)
    print('FRAMING_SCREEN_ONLY',len(bins),choices)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,required=True)
    solve(p.parse_args().results)
