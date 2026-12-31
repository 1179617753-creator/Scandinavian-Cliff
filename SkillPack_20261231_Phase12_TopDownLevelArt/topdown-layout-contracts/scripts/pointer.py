"""Offline click proxies and walking envelopes for the authored Mistford stills.
No engine code, network access, file picker or input device required.
"""
import argparse
from collections import deque
import csv
import json
from math import radians, cos, sin, floor, hypot, inf
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import navigation as nav

HERE=Path(__file__).resolve().parent
S=nav.SCENE
C=S['camera']
GRID=S['grid']
START=(0,-6)  # nearest grid point to the actor's actual 2D origin (0, -.56)
DIR=((1,0),(0,1),(-1,0),(0,-1))
SCENES='B_O0 K_O0 C_O0 E_O0 Q_O0 A_O0 B_O45 B_O90 B_O180 B_P0 B_Split B_Near B_Low B_Top B_Wide A_P0 K_O45 C_O45'.split()
POINTS={
    'hero':[0,-.56,.93],'sun':[0,6.01,3.67],'chest':[4.6,-.36,.35],'island':[-7.1,4.1,.30],
    'threat':[-1.87,.97,.15],'bridge':[-6.56,0,.16],'stair':[0,3.82,.4],
    'pinch':[0,2.55,.15],'east':[3.53,0,.14],'south':[0,-4.82,.14],
    'floor':[-2.8,.4,0],'water':[-5.95,2.0,0],'hud':None
}
OWNERS={'hero':'hero','sun':'sun','chest':'chest','threat':'threat','bridge':'bridge',
        'pinch':'neck','east':'east','south':'south'}
TARGETS={
    'hero':[-.39,-.86,.05,.39,-.26,1.75],
    'sun':[-.54,6.01,3.20,.54,6.01,4.14],
    'chest':[4.11,-.68,.06,5.09,-.07,.66],
    'island':[-7.41,3.85,.03,-6.79,4.35,.41]
}
GOALS={'hero':[0,-.6],'sun':S['nodes']['exit'],'chest':[3.6,-.4],'island':S['nodes']['bad_loot']}
RISK=[-1.87,.97,.84]

def basis(pose):
    spec={**C,**S['poses'][pose]}
    p,y=radians(spec['pitch']),radians(spec.get('yaw',0))
    f=[-sin(y)*cos(p),cos(y)*cos(p),-sin(p)]
    u=[-sin(y)*sin(p),cos(y)*sin(p),cos(p)]
    r=[cos(y),sin(y),0]
    d=spec['distance']
    e=[a-b*d for a,b in zip(spec['pivot'],f)]
    return dict(eye=e,f=f,u=u,r=r,res=spec['resolution'],width=spec['width'],
                persp=spec.get('perspective',False),d=d,clip=spec['clip'])

def project(q,pt):
    v=[x-y for x,y in zip(pt,q['eye'])]
    x,y,z=[sum(i*j for i,j in zip(v,q[k])) for k in 'ruf']
    w,h=q['res']
    scale=w/q['width']*(q['d']/z if q['persp'] else 1)
    return w/2+x*scale,h/2-y*scale,scale

def unproject(q,px,py):
    w,h=q['res']
    ox=(px-w/2)*q['width']/w
    oy=(h/2-py)*q['width']/w
    delta=[ox*i+oy*j for i,j in zip(q['r'],q['u'])]
    if q['persp']:
        return q['eye'],[x+y/q['d'] for x,y in zip(q['f'],delta)]
    return [x+y for x,y in zip(q['eye'],delta)],q['f']

def slab(o,d,b,limits):
    lo,hi=limits
    for i in range(3):
        if abs(d[i])<1e-10:
            if not b[i]-1e-8<=o[i]<=b[i+3]+1e-8:
                return None
        else:
            a,c=(b[i]-o[i])/d[i],(b[i+3]-o[i])/d[i]
            lo=max(lo,min(a,c))
            hi=min(hi,max(a,c))
        if hi<lo-1e-8:
            return None
    return lo

def nearest_index(x):
    return floor(x/GRID+.5+1e-7)

def render_state(variant,pose):
    q=basis(pose)
    flags=S['variants'][variant]
    boxes={}
    for o in nav.obstacles(flags):
        if o['id']=='test_wall':
            continue  # E is movement-only. No visual or click collider.
        a,b,c,d=o['rect']
        boxes[o['id']]=[a,b,o['z'][0],c,d,o['z'][1]]
    holes=[]
    if 'veil' in flags.get('cut',[]):
        for site,r in [('hero',C['aperture_m']),('threat',C['danger_radius_m'])]:
            if site=='threat' and not flags.get('danger'):
                continue
            x,y,s=project(q,POINTS[site])
            holes.append([x,y,s*r])
    walk='A' if variant=='A' else 'E' if variant=='E' else 'B'
    return dict(cam=q,blocks=boxes,holes=holes,walk=walk)

def surfaces():
    result={}
    for name,(l,b,r,t) in S['walk_rects'].items():
        if name=='steps':
            continue
        z=nav.floor_z((l+r)/2,(b+t)/2)
        result[name]=[l,b,z,r,t,z]
    a=S['stairs']
    for i in range(a['count']):
        b=a['y0']+a['run']*i
        z=(i+1)*a['rise']
        x=a['half_width']
        result['tread'+str(i+1)]=[-x,b,z,x,b+a['run'],z]
        result['riser'+str(i+1)]=[-x,b,z-a['rise'],x,b,z]
    return result

SURF=surfaces()

def click(v,x,y,through):
    q=v['cam']
    w,h=q['res']
    if not 0<=x<w or not 0<=y<h:
        return 'offscreen','offscreen',None,''
    for label,(a,b,c,e) in C['hud'].items():
        if a<=x/w<c and b<=y/h<e:
            return 'hud.'+label,'hud.'+label,None,''
    o,d=unproject(q,x,y)
    inside=any(hypot(x-u,y-l)<r for u,l,r in v['holes'])
    rows=[]
    for kind,items in enumerate((v['blocks'],TARGETS,SURF)):
        for key,box in items.items():
            if key=='sun' and d[1]<=1e-5:
                continue  # front-only sign
            depth=slab(o,d,box,q['clip'])
            if depth is not None:
                rows.append((round(depth,7),kind,key,depth))
    rows.sort()
    raw=rows[0][2] if rows else 'none'
    cut=''
    for _,kind,key,t in rows:
        if key=='canopy' and inside and through:
            cut=key
            continue
        if kind==0 or key.startswith('riser'):
            return raw,'block.'+key,None,cut
        if kind==1:
            return raw,key,tuple(map(nearest_index,GOALS[key])),cut
        return raw,'floor.'+key,tuple(nearest_index(o[i]+t*d[i]) for i in (0,1)),cut
    return raw,'none',None,cut

def graph(profile,v):
    """Independently rebuild the midpoint-tested edges and compare the entrance flood."""
    p=S['profiles'][profile]
    flags=S['variants'][v]
    field,ref,nodes=nav.grid_flood(p,flags,GRID)
    solids=nav.obstacles(flags)
    r=p['radius']**2-nav.EPS
    graph={k:0 for k in field}
    for k,(x,y,z) in field.items():
        for i,(dx,dy) in enumerate(DIR[:2]):
            q=(k[0]+dx,k[1]+dy)
            if q not in field:
                continue
            a,b,c=field[q]
            if abs(z-c)>p['step']+nav.EPS:
                continue
            u,w=(a+x)/2,(b+y)/2
            if any(nav.overlap_z(o,max(z,c),p['height']) and nav.gap_sq(u,w,o['rect'])<r for o in solids):
                continue
            if any(nav.gap_sq(u,w,t)<r for t in nav.BORDER):
                continue
            graph[k]|=1<<i
            graph[q]|=1<<(i+2)
    assert flood(graph,nodes['entry'],0)==ref
    assert START in graph
    return graph

def risk(a,b,extra):
    x,y,r=RISK
    box=[min(a[i],b[i])*GRID for i in (0,1)]+[max(a[i],b[i])*GRID for i in (0,1)]
    return nav.gap_sq(x,y,box)<=(r+extra)**2+1e-10

def flood(graph,start,radius):
    if start not in graph or (radius and risk(start,start,radius)):
        return {}
    q=deque([start])
    hops={start:0}
    while q:
        k=q.popleft()
        for i,(dx,dy) in enumerate(DIR):
            if not graph[k]&(1<<i):
                continue
            nxt=(k[0]+dx,k[1]+dy)
            if nxt in hops or (radius and risk(k,nxt,radius)):
                continue
            hops[nxt]=hops[k]+1
            q.append(nxt)
    return hops

def runs(graph):
    out=[]
    for x,y in sorted(graph,key=lambda p:(p[1],p[0])):
        m=graph[x,y]
        if out and out[-1][0]==y and out[-1][2]+1==x and out[-1][3]==m:
            out[-1][2]=x
        else:
            out.append([y,x,x,m])
    assert {(x,y):m for y,l,r,m in out for x in range(l,r+1)}==graph
    return out

def result(goal,graph,hops):
    if goal is None:
        return 'none'
    if goal not in graph:
        return 'invalid'
    if goal not in hops:
        return 'disconnected'
    return str(hops[goal])

def reference(data,views):
    clear={}
    errors=[]
    with (data/'screen_samples.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            key=row['variant']+'_'+row['pose']
            if key not in views:
                continue
            q=views[key]['cam']
            xyz=[float(row[k]) for k in 'xyz']
            px,py=float(row['px']),float(row['py'])
            ax,ay,_=project(q,xyz)
            o,d=unproject(q,px,py)
            from_depth=[a+float(row['depth'])*b for a,b in zip(o,d)]
            errors.append([max(abs(ax-px),abs(ay-py)),max(abs(a-b) for a,b in zip(xyz,from_depth))])
            if row['i']==row['j']=='0':
                clear.setdefault(key,{})[row['target']]=[row['state'],0,row['hit'],row['cut']]
    with (data/'visibility.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            key=row['variant']+'_'+row['pose']
            if key in views and row['station']=='-1':
                clear[key][row['target']][1]=int(row['clear'])
    assert len(errors)==len(views)*72
    pe,xe=map(max,zip(*errors))
    assert pe<.003 and xe<.0001
    print('POINTER_MATCH',len(errors),round(pe,8),'px',round(xe,9),'m')
    return clear

def tests(rows):
    probes={(r['view'],r['site'],r['policy'],r['agent']):r for r in rows}
    def one(view,site,policy='cut',agent='scout'):
        return probes[view,site,policy,agent]
    assert len(rows)==len(probes)==1872
    assert one('K_O0','hero','solid')['pick']=='block.canopy'
    assert one('K_O0','hero')['pick']=='hero' and one('K_O0','hero')['plain']=='0'
    assert one('C_O0','hero')['pick']=='block.canopy'
    assert one('B_O0','sun')['plain'].isdecimal() and one('E_O0','sun')['plain']=='disconnected'
    assert one('E_O0','sun')['pick']==one('B_O0','sun')['pick']=='sun'
    assert one('B_O0','island')['plain']=='disconnected'
    assert one('B_O0','chest')['plain'].isdecimal()
    assert one('Q_O0','threat')['plain'].isdecimal() and one('Q_O0','threat')['avoid']=='disconnected'
    assert one('B_O0','sun','cut','porter')['plain']=='disconnected'
    assert one('B_O0','hud')['pick']=='hud.tray'
    assert all(r['avoid'] in ('disconnected','invalid','none') or
               (r['plain'].isdecimal() and int(r['avoid'])>=int(r['plain'])) for r in rows)

def main(out,html):
    folder=out/'data'
    views={s:render_state(*s.split('_')) for s in SCENES}
    clear=reference(folder,views)
    masks={}
    rows=[]
    for layout in ('B','E','A'):
        masks[layout]={}
        for name,p in S['profiles'].items():
            g=graph(name,layout)
            if layout=='B':
                assert graph(name,'C')==g
            masks[layout][name]=runs(g)
            normal=flood(g,START,0)
            safe=flood(g,START,p['radius'])
            assert all(v>=normal[k] for k,v in safe.items())
            for view,v in views.items():
                if v['walk']!=layout:
                    continue
                w,h=v['cam']['res']
                for site,pt in POINTS.items():
                    x,y=project(v['cam'],pt)[:2] if pt else (w*.5,h*.94)
                    for policy in ('solid','cut'):
                        raw,selected,goal,removed=click(v,x,y,policy=='cut')
                        owner=OWNERS.get(site)
                        status,passed,_,_=clear[view][owner] if owner else ('','','','')
                        rows.append(dict(view=view,agent=name,site=site,policy=policy,
                            px=round(x,5),py=round(y,5),v_center=status,v_clear=passed,first=raw,
                            skip=removed,pick=selected,ix=goal[0] if goal else '',iy=goal[1] if goal else '',
                            plain=result(goal,g,normal),avoid=result(goal,g,safe),execution='Unknown'))
    tests(rows)
    nav.save_csv(folder,'pointer_cases',rows)
    if html:
        payload=dict(views=views,grid=GRID,start=START,profiles=S['profiles'],risk=RISK,
                     masks=masks,surfaces=SURF,goals=GOALS,targets=TARGETS,sites=POINTS,
                     hud=C['hud'],owners=OWNERS,visibility=clear,stairs=S['stairs'])
        template=(HERE.parent/'assets'/'picking.html').read_text(encoding='utf-8')
        raw=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
        assert template.count('__PICK_JSON__')==1
        (out/'Picking.html').write_text(template.replace('__PICK_JSON__',raw),encoding='utf-8')
    print('POINTER_OK',len(rows),'cases',len(views),'views',len(masks)*len(S['profiles']),'navigation graphs')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--results',type=Path,required=True)
    parser.add_argument('--html',action='store_true')
    args=parser.parse_args()
    main(args.results.resolve(),args.html)
