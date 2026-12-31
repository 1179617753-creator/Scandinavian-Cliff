"""Blender pixel-centre silhouette audit for the authored avatar. No source images are used.
The masks are ray tests, not alpha coverage and not the Cycles object index.
"""
import argparse
from collections import Counter
import csv
import gc
import json
from math import floor,ceil,hypot
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import (Model, VARIANTS, SCENE, CAM_BASE, Vector, Geometry, stage, actor_position,
                         aperture, danger_aperture, for_pose, BVHTree, inspect, bpy)

def write(folder,key,rows):
    with (folder/(key+'.csv')).open('w',newline='',encoding='utf-8') as f:
        tx=csv.DictWriter(f,list(rows[0]))
        tx.writeheader()
        tx.writerows(rows)

def separate(m):
    vertices,faces,col=m.parts['hero']
    ring=[f for f,c in zip(faces,col) if c in ('82efe8+.98','165e6b')]
    body=[f for f,c in zip(faces,col) if c not in ('82efe8+.98','165e6b')]
    assert len(ring)==60 and len(body)>100
    return [BVHTree.FromPolygons(vertices,group) for group in [body,ring]]

def trace(q,items,offset,groups,points):
    projected=[q.project(Vector(p)+offset) for p in points]
    left,top=[floor(min(p[k] for p in projected))-1 for k in [0,1]]
    right,bottom=[ceil(max(p[k] for p in projected))+1 for k in [0,1]]
    assert left>=0 and top>=0 and right<=q.w and bottom<=q.h
    a,b=items
    static=[(name,t) for name,t in groups.trees.items() if name!='hero']
    cut=groups.cut
    for y in range(top,bottom):
        for x in range(left,right):
            dx=(x+.5-q.w/2)*q.width/q.w
            dy=(q.h/2-y-.5)*q.width/q.w
            uv=q.right*dx+q.up*dy
            heading=q.fwd+uv/q.d if q.perspective else q.fwd
            start=(q.eye if q.perspective else q.eye+uv)+heading*q.near
            unit=heading.normalized()
            limit=(q.far-q.near)/unit.dot(q.fwd)
            ha=a.ray_cast(start-offset,unit,limit)[3]
            hb=b.ray_cast(start-offset,unit,limit)[3]
            if ha is None and hb is None:
                continue
            if ha is not None and (hb is None or ha<=hb):
                part,chosen=0,ha
            else:
                part,chosen=1,hb
            u,v,z=q.blender_project(start+unit*chosen)
            assert abs(u-x-.5)<.003 and abs(v-y-.5)<.003 and q.near<=z<=q.far
            hits=[]
            for name,tree in static:
                distance=tree.ray_cast(start,unit,chosen-.004)[3]
                if distance is not None:
                    hits.append((distance,name))
            hits.sort()
            # 0 always clear. 1 blocked only by removable members. 2 fixed hit. 3 HUD.
            code=3 if q.hud(x+.5,y+.5) else 0 if not hits else 1 if all(k in cut for _,k in hits) else 2
            yield x,y,part,code

def runlength(data):
    out=[]
    for x,y,k,status in data:
        if out and out[-1][0]==y and out[-1][2]+1==x and out[-1][3:]==[k,status]:
            out[-1][2]=x
        else:
            out.append([y,x,x,k,status])
    assert [(x,y,k,v) for y,l,r,k,v in out for x in range(l,r+1)]==data
    return out

def tally(mask,r):
    x,y=mask['center']
    px=r*mask['ppm']
    a,b,r2=mask['second']
    counts=[0,0]
    for j,l,h,k,status in mask['runs']:
        if status==0:
            counts[k]+=h-l+1
        elif status==1:
            for i in range(l,h+1):
                if (i+.5-x)**2+(j+.5-y)**2<px**2 or (i+.5-a)**2+(j+.5-b)**2<r2**2:
                    counts[k]+=1
    return counts

def main(folder):
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'visibility.csv').open(encoding='utf-8') as f:
        nine={(r['variant'],r['pose'],int(r['station'])):int(r['clear'])
              for r in csv.DictReader(f) if r['target'] in ('hero','walker')}
    masks={}
    totals=[]
    sweep=[]
    for version,poses in SCENE['render_sets'].items():
        if version=='W':
            continue
        scene=stage(argparse.Namespace(samples=1))
        m=Model(VARIANTS[version]).build()
        body=separate(m)
        groups=Geometry(m)
        for pose in poses:
            q,station=for_pose(scene,pose)
            shift=actor_position(station)-actor_position(-1)
            data=list(trace(q,body,shift,groups,m.parts['hero'][0]))
            assert len(data)>500
            x,y,r=aperture(q,station)
            ppm=r/CAM_BASE['aperture_m']
            key=version+'_'+pose
            mask=dict(center=[x,y],ppm=ppm,second=list(danger_aperture(q)) if groups.dual else [0,0,0],
                      res=[q.w,q.h],runs=runlength(data))
            masks[key]=mask
            nbody=sum(k==0 for _,_,k,_ in data)
            nfoot=len(data)-nbody
            assert nfoot>0
            clear,foot=tally(mask,CAM_BASE['aperture_m'])
            pressure=Counter(code for _,_,_,code in data)
            probes=nine[version,pose,station]
            totals.append(dict(view=key,station=station,nine=probes,body=nbody,body_visible=clear,foot=nfoot,
                               foot_visible=foot,total=len(data),native=pressure[0],removable=pressure[1],
                               fixed=pressure[2],hud=pressure[3],body_rate=round(clear/nbody,7),foot_rate=round(foot/nfoot,7)))
            print('MASK',key,probes,clear,nbody,foot,nfoot,flush=True)
            if version=='K':
                points=inspect(q,groups,version,pose,'hero',SCENE['probes']['hero'])
                assert len(points)==9 and all(t['cut']=='veil' and t['state']=='clear' for t in points)
                assert not pressure[2] and not pressure[3]
                cuts=[hypot(t['px']-x,t['py']-y)/ppm for t in points]
                mask['samples']=[[t['px'],t['py']] for t in points]
                for cm in range(121):
                    radius=cm/100
                    body_v,foot_v=tally(mask,radius)
                    nine_v=sum(d<radius for d in cuts)
                    sweep.append(dict(view=key,radius_cm=cm,nine=nine_v,body_visible=body_v,body=nbody,
                                      foot_visible=foot_v,foot=nfoot,body_rate=round(body_v/nbody,7),
                                      foot_rate=round(foot_v/nfoot,7)))
        del m,groups,body
        gc.collect()
    assert len(totals)==31 and len(sweep)==242
    for view in ['K_O0','K_O45']:
        rows=[r for r in sweep if r['view']==view]
        for k,n in [('nine',9),('body_visible',rows[0]['body']),('foot_visible',rows[0]['foot'])]:
            assert [a[k] for a in rows]==sorted(a[k] for a in rows)
            print('FIRST',view,k,next((r['radius_cm'] for r in rows if r[k]==n),None))
    write(folder,'silhouette',totals)
    write(folder,'aperture_curve',sweep)
    (folder/'silhouette_masks.json').write_text(json.dumps(masks,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print('SILHOUETTE_OK',len(totals),len(sweep),sum(q['total'] for q in totals))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]).out)
