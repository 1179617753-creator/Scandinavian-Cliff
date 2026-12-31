"""Photometric and geometric visibility are separate. Here only sample moving ring edges."""
import argparse
from collections import Counter
import csv
from math import cos, sin, tau
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from run_blender import (SCENE, VARIANTS, Model, Camera, Geometry, stage, Vector,
                          aperture, danger_aperture)


def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    s=stage(argparse.Namespace(samples=1))
    records=[]
    samples=[]
    for v in ('A','B','C','K','Q'):
        m=Model(VARIANTS[v]).build()
        trees=Geometry(m)
        del m
        for pose in ('O0','O45','P0','O180'):
            cam=Camera(s,pose)
            x,y,r=aperture(cam,-1)
            a,b,d=danger_aperture(cam) if trees.dual else (0,0,0)
            centre=Vector(SCENE['probes']['threat']['center'])
            centre.z=.099
            for tick in [-1]+list(range(12,20)):
                radius=.84 if tick<0 else .46+.06*(tick-12)
                hit_names=[]
                states=[]
                for i in range(32):
                    arg=i*tau/32
                    p=centre+Vector((radius*cos(arg),radius*sin(arg),0))
                    u,w,z=cam.blender_project(p)
                    frame=cam.near<=z<=cam.far and 0<=u<cam.w and 0<=w<cam.h
                    raw,_=trees.first(cam,p,{'threat'}) if frame else ('',None)
                    hit=raw
                    if frame and raw in trees.cut and ((u-x)**2+(w-y)**2<r*r or (u-a)**2+(w-b)**2<d*d):
                        hit,_=trees.first(cam,p,{'threat'}|trees.cut)
                    state='clip' if not frame else 'solid' if hit else 'hud' if cam.hud(u,w) else 'clear'
                    if hit:
                        hit_names.append(hit)
                    states.append(state)
                    samples.append(dict(variant=v,pose=pose,tick=tick,point=i,x=round(p.x,5),y=round(p.y,5),
                          px=round(u,3),py=round(w,3),raw_first=raw,final_hit=hit,state=state))
                tally=Counter(states)
                records.append(dict(variant=v,pose=pose,tick=tick,radius_m=round(radius,3),
                    clear=tally['clear'],solid=tally['solid'],clip=tally['clip'],hud=tally['hud'],
                    blockers='|'.join(sorted(set(hit_names)))))
        del trees
    for name,rows in [('ring_boundary',records),('ring_rays',samples)]:
        with (folder/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print('RING',len(samples),'samples',len(records),'views')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]).out)
