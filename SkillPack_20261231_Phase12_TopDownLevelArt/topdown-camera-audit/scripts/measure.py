"""Read-only PNG measurements and a synthetic combat track. Never edits renders."""
from pathlib import Path
import argparse
import csv
import math
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
from model import SCENE


def save(folder,name,rows):
    with (folder/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read(folder,name):
    with (folder/(name+'.csv')).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def project(pt):
    """O0 only. Square pixels, horizontal fit, origin top left."""
    cam=SCENE['camera']
    x,y,z=(a-b for a,b in zip(pt,cam['pivot']))
    t=math.radians(cam['pitch'])
    w,h=cam['resolution']
    k=w/cam['width']
    return w*.5+k*x,h*.5-k*(math.sin(t)*y+math.cos(t)*z)


def open_pixels(path):
    with Image.open(path) as im:
        assert im.size==tuple(SCENE['camera']['resolution'])
        return np.asarray(im.convert('RGB'))


def decode(encoded):
    s=encoded.astype(np.float64)/255
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)


def luminance(rgb):
    return .2126*rgb[...,0]+.7152*rgb[...,1]+.0722*rgb[...,2]


def circles():
    return {'sun':tuple(SCENE['probes']['sun']['center']),
            **{'decoy'+str(i):(x,y,2.12) for i,(x,y) in enumerate([
            (-3.55,1.6),(-3.82,-1.57),(3.6,1.59),(3.86,-1.6),(-2.45,-5.1),(2.45,-5.1)])}}


def rectangle(x0,y0,x1,y1):
    left,bottom=project((x0,y0,.07))
    right,top=project((x1,y1,.07))
    return tuple(round(i) for i in (left,top,right,bottom))


def visual(views,out,variants):
    rows=[]
    windows=[]
    baseline=open_pixels(views/'B_O0.png')
    match=[]
    for v in variants:
        shot=open_pixels(views/f'{v}_O0.png')
        delta=np.abs(shot.astype(np.int16)-baseline.astype(np.int16))
        match.append(dict(variant=v,baseline='B',pixels=delta.shape[0]*delta.shape[1],
                          changed_px=int(np.any(delta>0,axis=2).sum()),max_delta=int(delta.max()),
                          mean_abs_delta=round(float(delta.mean()),9)))
        rgb=decode(shot)
        y=luminance(rgb)
        for r in (27,37,47):
            energy=[]
            for name,c in circles().items():
                x0,y0=project(c)
                x1,y1=round(x0),round(y0)
                px,py=np.meshgrid(np.arange(x1-r,x1+r+1),np.arange(y1-r,y1+r+1))
                valid=(px+.5-x0)**2+(py+.5-y0)**2<=r*r
                sample=rgb[py[valid],px[valid]]
                Y=luminance(sample)
                e=float(np.mean(np.maximum(sample[:,0]-sample[:,2],0)*Y))
                energy.append(e)
                windows.append(dict(variant=v,r_px=r,window=name,px=round(x0,3),py=round(y0,3),
                                    count=len(Y),mean_y=round(float(Y.mean()),7),p95_y=round(float(np.percentile(Y,95)),7),
                                    warm=round(e,8),peak=round(float(Y.max()),6)))
            rows.append(dict(variant=v,r_px=r,sun=round(energy[0],8),side_max=round(max(energy[1:]),8),
                        side_sum=round(sum(energy[1:]),8),gate_fraction=round(energy[0]/sum(energy),7)))
    edges=[]
    for v in variants:
        shot=open_pixels(views/f'{v}_O0.png')
        Y=luminance(decode(shot))
        for name,zone in [('entry',(-1.34,-6.42,1.34,-5.12)),('court',(.76,-1.26,1.7,.38)),
                          ('foot',(-.73,.25,.73,1.45))]:
            l,t,r,b=rectangle(*zone)
            a=Y[t:b,l:r]
            dx,dy=np.diff(a,axis=1),np.diff(a,axis=0)
            g=np.concatenate((np.abs(dx).ravel(),np.abs(dy).ravel()))
            edges.append(dict(variant=v,roi=name,l=l,t=t,r=r,b=b,pixels=a.size,mean_y=round(float(a.mean()),7),
                              std_y=round(float(a.std()),7),mean_edge=round(float(g.mean()),7),
                              p90_edge=round(float(np.percentile(g,90)),7),edge_ge_004=round(float((g>=.04).mean()),7)))
    save(out,'art_proxy',rows)
    save(out,'art_windows',windows)
    save(out,'art_edges',edges)
    save(out,'pixel_comparison',match)
    return rows,edges,match


def fight(out):
    """A 30 Hz synthetic data trace. Damage/visual geometry and priority are invented."""
    vis={(r['variant'],r['target']):int(r['clear']) for r in read(out,'visibility')
         if r['pose']=='O0' and r['station']=='-1'}
    trace=[]
    results=[]
    for v in ('B','C','K','Q'):
        for mode,lag,loot in [('synced',0,False),('late',3,False),('loot_first',0,True)]:
            frames=[]
            for n in range(30):
                def radius(f):
                    return (.46+.06*(f-12)) if 12<=f<=19 else 0
                logic=radius(n)
                picture=radius(n-lag)
                # Warning 12 ticks, active 8, aftermath 10. Compact test, not game timing.
                phase='warning' if n<12 else 'active' if n<20 else 'aftermath'
                tp='loot' if (loot and n>=9) or n>=20 else 'danger'
                # IoU for circles with a shared centre. No overlap if a radius is zero.
                iou=(min(logic,picture)/max(logic,picture))**2 if max(logic,picture)>0 else None
                row=dict(variant=v,track=mode,frame=n,time_s=round(n/30,5),phase=phase,damage_r_m=round(logic,3),
                         visual_r_m=round(picture,3),area_iou=round(iou,5) if iou is not None else '',
                         priority=tp,hero=vis[v,'hero'],danger=vis[v,'threat'],
                         fully_hidden=int(vis[v,'threat']==0 and n<20),wrong_priority=int(tp=='loot' and n<20))
                trace.append(row)
                frames.append(row)
            active=[r for r in frames if r['phase']=='active']
            results.append(dict(variant=v,track=mode,visible_hero=vis[v,'hero'],visible_danger=vis[v,'threat'],
                                hidden_ticks=sum(r['fully_hidden'] for r in frames),
                                priority_errors=sum(r['wrong_priority'] for r in frames),
                                missed_damage_ticks=sum(r['visual_r_m']==0 for r in active),
                                late_visual_ticks=sum(r['damage_r_m']==0 and r['visual_r_m']>0 for r in frames),
                                mean_active_iou=round(sum(r['area_iou'] for r in active)/len(active),5)))
    save(out,'combat_track',trace)
    save(out,'combat_summary',results)


def main(folder,variants):
    out=folder/'data'
    rows,edges,match=visual(folder/'views',out,variants)
    fight(out)
    print('DIAGNOSTICS',len(rows),len(edges),len(match))
    for r in rows:
        if r['r_px']==37:
            print(r['variant'],r['gate_fraction'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,required=True)
    p.add_argument('--variants',default='A,B,C,D,E,F,G,K,Q')
    a=p.parse_args()
    main(a.results,a.variants.split(','))
