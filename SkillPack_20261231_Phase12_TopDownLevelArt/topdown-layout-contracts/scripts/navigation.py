"""Planar walk masks, local widths and a labelled negative control. Standard library only."""
from collections import deque
from functools import lru_cache
import argparse
import csv
import json
from math import hypot, atan2, degrees
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / 'topdown-camera-audit' / 'scripts'))
from model import SCENE, elevation, obstacles  # noqa: E402

RECTS = SCENE['walk_rects']
EPS = 1e-8


def save_csv(folder, name, rows):
    with (folder / (name+'.csv')).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def inside(pt, box):
    x,y=pt
    a,b,c,d=box
    return a-EPS<=x<=c+EPS and b-EPS<=y<=d+EPS


def mask_boundary(rects):
    """Planar rectangle union. Return only exterior edges including hole boundaries."""
    xs=sorted({r[i] for r in rects for i in (0,2)})
    ys=sorted({r[i] for r in rects for i in (1,3)})
    edges=set()
    for i,x in enumerate(xs[:-1]):
        for j,y in enumerate(ys[:-1]):
            r,t=xs[i+1],ys[j+1]
            if not any(inside(((r+x)/2,(t+y)/2),q) for q in rects):
                continue
            for side in ((x,y,r,y),(x,t,r,t),(x,y,x,t),(r,y,r,t)):
                if side in edges:
                    edges.remove(side)
                else:
                    edges.add(side)
    return sorted(edges)


BORDER=mask_boundary(list(RECTS.values()))


def gap_sq(x,y,b):
    dx=max(b[0]-x,x-b[2],0)
    dy=max(b[1]-y,y-b[3],0)
    return dx*dx+dy*dy


def floor_z(x,y):
    return elevation(y) if abs(x)<=1.85 else 0


@lru_cache(maxsize=4)
def candidates(grid):
    x0=int(min(r[0] for r in RECTS.values())/grid)-1
    x1=int(max(r[2] for r in RECTS.values())/grid)+2
    y0=int(min(r[1] for r in RECTS.values())/grid)-1
    y1=int(max(r[3] for r in RECTS.values())/grid)+2
    out={}
    for i in range(x0,x1):
        for j in range(y0,y1):
            x,y=round(i*grid,6),round(j*grid,6)
            if any(inside((x,y),r) for r in RECTS.values()):
                out[i,j]=(x,y,floor_z(x,y),min(gap_sq(x,y,b) for b in BORDER))
    return out


def overlap_z(o,z,h):
    return o['z'][0]<z+h-EPS and o['z'][1]>z+EPS


def grid_flood(profile, flags, grid=.1):
    """Erode the walk domain and inflate each active blocker by a circular footprint.
    4-neighbour flood with midpoint checks. Hops count planar L1 distance, not travel time.
    """
    r,h,step=profile['radius'],profile['height'],profile['step']
    solids=obstacles(flags)
    def free(x,y,z):
        return all(not overlap_z(o,z,h) or gap_sq(x,y,o['rect'])>=r*r-EPS for o in solids)
    field={k:(x,y,z) for k,(x,y,z,d) in candidates(grid).items() if d>=r*r-EPS and free(x,y,z)}
    nodes={k:tuple(round(v/grid) for v in p) for k,p in SCENE['nodes'].items()}
    start=nodes['entry']
    queue=deque([start]) if start in field else deque()
    hops={start:0} if queue else {}
    while queue:
        p=queue.popleft()
        i,j=p
        x,y,z=field[p]
        for q in [(i+1,j),(i-1,j),(i,j+1),(i,j-1)]:
            if q not in field or q in hops:
                continue
            u,v,w=field[q]
            if abs(w-z)>step+EPS:
                continue
            a,b=(u+x)/2,(v+y)/2
            if not free(a,b,max(z,w)) or any(gap_sq(a,b,t)<r*r-EPS for t in BORDER):
                continue
            hops[q]=hops[p]+1
            queue.append(q)
    return field,hops,nodes


def intervals_at(x,y,along_y,rects):
    intervals=[]
    for a,b,c,d in rects:
        if along_y and b-EPS<=y<=d+EPS:
            intervals.append((a,c))
        if not along_y and a-EPS<=x<=c+EPS:
            intervals.append((b,d))
    ans=[]
    for l,r in sorted(intervals):
        if not ans or l>ans[-1][1]+EPS:
            ans.append([l,r])
        else:
            ans[-1][1]=max(ans[-1][1],r)
    return ans


def aperture(x,y,flags,height,vertical=True):
    """Width of free cross-section containing the route spine. Also report other openings."""
    solids=[o for o in obstacles(flags) if overlap_z(o,floor_z(x,y),height)]
    free=intervals_at(x,y,vertical,RECTS.values())
    for l,r in intervals_at(x,y,vertical,[o['rect'] for o in solids]):
        remaining=[]
        for a,b in free:
            if b<=l or a>=r:
                remaining.append([a,b])
            else:
                if a<l:
                    remaining.append([a,l])
                if b>r:
                    remaining.append([r,b])
        free=remaining
    coord=x if vertical else y
    widths=[r-l for l,r in free if l-EPS<=coord<=r+EPS]
    return round(max(widths,default=0),5),round(max((r-l for l,r in free),default=0),5)


def route_slices(flags,variant,agent='scout',step=.1):
    profile=SCENE['profiles'][agent]
    for route,names in SCENE['routes'].items():
        x,y=SCENE['nodes'][names[0]]
        dx,dy=SCENE['nodes'][names[-1]]
        count=round(hypot(dx-x,dy-y)/step)
        for i in range(count+1):
            a,b=round(x+(dx-x)*i/count,5),round(y+(dy-y)*i/count,5)
            width,widest=aperture(a,b,flags,profile['height'],x==dx)
            role=('plaza' if inside((a,b),RECTS['plaza']) else
                  next(k for k,r in RECTS.items() if inside((a,b),r)))
            r=RECTS[role]
            design=r[2]-r[0] if x==dx else r[3]-r[1]
            yield dict(variant=variant,route=route,agent=agent,index=i,x=a,y=b,z=floor_z(a,b),zone=role,
                       raw_cross_m=width,widest_m=widest,local_cross_m=round(min(design,width),5),
                       residual_m=round(min(design,width)-profile['radius']*2,5))


def main(out):
    out.mkdir(parents=True,exist_ok=True)
    data=[]
    rows=[]
    resolution=[]
    memo={}
    for v,flags in SCENE['variants'].items():
        if v=='W':
            continue
        local=list(route_slices(flags,v))
        data+=local
        for name,profile in SCENE['profiles'].items():
            # Cache identical geometry across visual-only variants.
            key=name,json.dumps(obstacles(flags),sort_keys=True)
            if key not in memo:
                memo[key]=grid_flood(profile,flags,SCENE['grid'])
            field,hops,nodes=memo[key]
            for route,names in SCENE['routes'].items():
                dest=nodes[names[-1]]
                w=min((a for a in local if a['route']==route),key=lambda r:r['local_cross_m'])
                # Cross-section solids use the same z mask for these four supplied profiles.
                assert max(p['height'] for p in SCENE['profiles'].values())<2.94
                rows.append(dict(variant=v,agent=name,route=route,grid=SCENE['grid'],diameter=round(profile['radius']*2,4),
                                 step=profile['step'],min_section=w['local_cross_m'],min_x=w['x'],min_y=w['y'],
                                 entry_valid=int(nodes['entry'] in field),dest_valid=int(dest in field),
                                 all_nodes_reached=int(all(nodes[n] in hops for n in names)),end_reached=int(dest in hops),
                                 l1_m=round(hops[dest]*SCENE['grid'],3) if dest in hops else None,
                                 island_standable=int(nodes['bad_loot'] in field),island_reached=int(nodes['bad_loot'] in hops),
                                 reachable_nodes=sum(p in hops for p in nodes.values())))
    # Secondary sample grids use the same endpoint coordinates. For .20 m, entry snaps and
    # exit can shift by .10 m, so save the displacement instead of implying exact alignment.
    for v in ('A','B','C','E'):
        for grid in (.2,.1,.05):
            field,hops,nodes=grid_flood(SCENE['profiles']['scout'],SCENE['variants'][v],grid)
            target=nodes['exit']
            resolution.append(dict(variant=v,grid=grid,start_y=round(nodes['entry'][1]*grid,3),
                                   exit_y=round(target[1]*grid,3),entry_valid=int(nodes['entry'] in field),
                                   exit_valid=int(target in field),exit_reached=int(target in hops),
                                   island_reached=int(nodes['bad_loot'] in hops)))
    save_csv(out,'width_slices',data)
    save_csv(out,'traversal',rows)
    save_csv(out,'resolution',resolution)
    a=SCENE['stairs']
    ramp=degrees(atan2(a['rise'],a['run']))
    save_csv(out,'stair_cases',[dict(agent=k,step_limit_m=p['step'],step_m=a['rise'],
             per_step_pass=int(a['rise']<=p['step']),ramp_deg=round(ramp,4),slope_limit_deg=p['slope'],
             smooth_ramp_pass=int(ramp<=p['slope'])) for k,p in SCENE['profiles'].items()])
    print('NAV',len(rows),'cases',len(data),'slices',len(resolution),'resolutions')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    main(parser.parse_args().out)
