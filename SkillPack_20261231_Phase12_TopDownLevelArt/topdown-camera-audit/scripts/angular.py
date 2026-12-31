"""Sweep true Blender cameras around nine poses. Contrast uniform sampling phases.
Unit-degree yaw is a finite reference, not a continuous visibility certificate.
"""
import argparse
from collections import Counter
import csv
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compass import VARIANTS, Model, Geometry, stage, Vector, unit, target_points, view, SITES

FOCUS=['X0','S3','S6','E3','E6','N3','N6','W3','W6']
PITCHES={38:'tilt38',48:'fit',58:'tilt58'}
STRIDES=(45,30,15,10,5,2,1)


def intervals(failed):
    """Runs of true values on a circular index, including the 359 -> 0 edge."""
    n=len(failed)
    if not any(failed):
        return []
    if all(failed):
        return [(0,n)]
    runs=[]
    for i in range(n):
        if failed[i] and not failed[i-1]:
            size=1
            while failed[(i+size)%n]:
                size+=1
            runs.append((i,size))
    assert sum(r[1] for r in runs)==sum(failed)
    return runs


def write(d,k,rows):
    with (d/(k+'.csv')).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main(folder):
    assert intervals([1,1,0,0,1])==[(4,3)] and intervals([0,0,0])==[]
    assert intervals([1,1,1])==[(0,3)] and intervals([0,1,0,1])==[(1,1),(3,1)]
    folder.mkdir(parents=True,exist_ok=True)
    scene=stage(argparse.Namespace(samples=1))
    base=Geometry(Model(VARIANTS['B']).build())
    base.trees['cue_thin']=Geometry(unit('thin')).trees['cue_thin']
    actor=base.trees.pop('hero')
    series,arcs,summary,phase=[],[],[],[]
    samples=0
    for pitch,cfg in PITCHES.items():
        for proj in ('O','P'):
            for site in FOCUS:
                x,y=SITES[site]
                offset=Vector((x,y+.56,0))
                meta=dict(pitch=pitch,projection=proj,site=site)
                # The sun face and the inlay use world-axis sample layouts, independent of yaw.
                targets=[(n,pts) for n,pts in target_points(view(scene,cfg,proj,0,site),x,y) if n in ('sun','thin')]
                assert len(targets)==2
                group=[]
                maxdiff=0.
                for yaw in range(360):
                    cam=view(scene,cfg,proj,yaw,site)
                    values={}
                    for name,pts in targets:
                        tally=Counter()
                        ignore={'sun' if name=='sun' else 'cue_thin'}
                        for p in pts:
                            samples+=1
                            pt=Vector(p)
                            u,v,z=cam.blender_project(pt)
                            ax,ay,ad=cam.project(pt)
                            maxdiff=max(maxdiff,abs(u-ax),abs(v-ay))
                            inside=cam.near<=z<=cam.far and 0<=u<cam.w and 0<=v<cam.h
                            if not inside:
                                reason='clip'
                            else:
                                hit=base.first(cam,pt,ignore)[0]
                                origin,direction,length=cam.ray(pt)
                                reason=(hit or ('back' if name=='sun' and direction.y<=1e-5 else '') or
                                        ('hud' if cam.hud(u,v) else '') or
                                        ('actor' if actor.ray_cast(origin-offset,direction,length-.004)[3] is not None else '') or 'clear')
                            tally[reason]+=1
                        values[name]=tally['clear']
                        values[name+'_why']='|'.join(f'{k}={tally[k]}' for k in sorted(tally) if k!='clear')
                    group.append(dict(**meta,yaw=yaw,**values,best=max(values['sun'],values['thin'])))
                assert maxdiff<.002
                series+=group
                failed=[r['best']<9 for r in group]
                runs=intervals(failed)
                n=sum(failed)
                for start,count in runs:
                    seg=[group[i%360] for i in range(start,start+count)]
                    arcs.append(dict(**meta,start_deg=start,last_deg=(start+count-1)%360,n=count,
                                wraps=int(start+count>360),blind=sum(r['best']==0 for r in seg),
                                min_clear=min(r['best'] for r in seg)))
                summary.append(dict(**meta,n=360,full=360-n,partial=sum(0<r['best']<9 for r in group),
                          blind=sum(r['best']==0 for r in group),runs=len(runs),
                          longest=max((t[1] for t in runs),default=0),max_delta_px=round(maxdiff,7)))
                for step in STRIDES:
                    for origin in range(step):
                        selected=group[origin::step]
                        misses=sum(r['best']<9 for r in selected)
                        phase.append(dict(**meta,step_deg=step,offset_deg=origin,reference_fail=n,
                                   sampled=len(selected),sampled_fail=misses,false_pass=int(n>0 and misses==0),
                                   rate_error_pp=round(100*(misses/len(selected)-n/360),5)))
                print('ARC',pitch,proj,site,'fail',n,'runs',runs,flush=True)
    assert samples==349920 and len(series)==19440 and len(phase)==5832
    for name,rows in [('yaw_sweep',series),('yaw_summary',summary),('yaw_intervals',arcs),('yaw_sampling',phase)]:
        write(folder,name,rows)
    print('YAW_OK',samples,len(series),len(summary),len(arcs),len(phase),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]).out)
