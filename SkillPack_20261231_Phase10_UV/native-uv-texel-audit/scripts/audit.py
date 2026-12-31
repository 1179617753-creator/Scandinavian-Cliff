"""Independent acceptance. No Blender, NumPy, rendering or construction module is imported."""
from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import sys

from geometry import bounds,box_dist,closest,intersection,singular_metrics,weighted_quantile
from topology import observations,channels,stack_groups,basis_errors

CFG=json.loads(Path(__file__).with_name('recipe.json').read_text(encoding='utf8'))


def collisions(tris,allow,area_eps):
    hits=[]
    shapes=[bounds(t['points']) for t in tris]
    for i,a in enumerate(tris):
        for j in range(i+1,len(tris)):
            b=tris[j]
            if box_dist(shapes[i],shapes[j])>0:
                continue
            amount=intersection(a['points'],b['points'])
            if amount<=area_eps:
                continue
            pair=tuple(sorted((a['island'],b['island'])))
            hits.append(dict(i=i,j=j,faces=[a['face'],b['face']],islands=list(pair),
                        kind=allow.get(pair,'self' if pair[0]==pair[1] else 'forbidden'),
                        px2=amount))
    return hits


def pair_gaps(boundaries,allow,hits):
    bounds_by_chart={i:[(bounds(x),x) for x in segs] for i,segs in boundaries.items()}
    overlaps={tuple(h['islands']) for h in hits}
    rows=[]
    for a,b in itertools.combinations(sorted(boundaries),2):
        if (a,b) in allow:
            continue
        best=(float('inf'),None,None)
        for box1,e1 in bounds_by_chart[a]:
            for box2,e2 in bounds_by_chart[b]:
                if box_dist(box1,box2)>=best[0]:
                    continue
                trial=closest(e1,e2)
                if trial[0]<best[0]:
                    best=trial
        rows.append(dict(a=a,b=b,gap_px=0. if (a,b) in overlaps else best[0],
                         boundary_px=best[0],p=best[1],q=best[2]))
    return sorted(rows,key=lambda x:(x['gap_px'],x['a'],x['b']))


def summarize(rows):
    surface=sum(t['m2'] for t in rows)
    paid=sum(abs(t['signed_px2']) for t in rows)
    td=[(t['px_m'],t['m2']) for t in rows]
    mean=sum(x*w for x,w in td)/max(surface,1.e-20)
    sd=math.sqrt(sum(w*(x-mean)**2 for x,w in td)/max(surface,1.e-20))
    aniso=[(t['ratio'],t['m2']) for t in rows if t['ratio'] is not None]
    angles=[t['angle_deg'] for t in rows if t['angle_deg'] is not None]
    return dict(world_m2=surface,face_px2=paid,rms_px_m=math.sqrt(paid/max(surface,1.e-20)),
                weighted_mean_px_m=mean,weighted_cv=sd/max(mean,1.e-20),
                min_px_m=min(td)[0],p05_px_m=weighted_quantile(td,.05),p95_px_m=weighted_quantile(td,.95),
                max_px_m=max(td)[0],ratio_p95=weighted_quantile(aniso,.95),
                ratio_max=max((x for x,w in aniso),default=None),angle_max_deg=max(angles,default=None))


def analyze_channel(obj,points,edges,asset,channel,cfg,fail):
    spec=cfg[channel]
    ctrl=cfg['controls']
    res=spec['res']
    coords=[tuple(x*res for x in uv) for uv in obj['uv'][spec['name']]]
    if len(coords)!=len(obj['loops']) or any(not math.isfinite(x) for q in coords for x in q):
        raise ValueError('UV shape or number invalid')
    eps=ctrl['position_tol_px']
    cuts,chart,members,boundaries=channels(obj,edges,coords,eps)
    if len(boundaries)!=len(members):
        fail('closed_uv_chart',channel)
    groups=cfg['allow_full_stack'] if asset['mode']=='trim' and channel=='texture' else []
    allow,canonical,problems=stack_groups(groups,obj,points,coords,chart,members,eps)
    if problems:
        fail('stack_contract',channel,problems)
    hard_weld=[e['id'] for e in edges if (e['split'] or e['sharp']) and not cuts[e['id']]]
    if hard_weld:
        fail('hard_weld',channel,hard_weld)
    if channel=='texture':
        seam_mismatch=[e['id'] for e in edges if bool(e['seam'])!=cuts[e['id']]]
        if seam_mismatch:
            fail('seam_uv_mismatch',channel,seam_mismatch)
    tris=[]
    per_island=defaultdict(list)
    for i,(face,*ids) in enumerate(obj['tris']):
        p=[points[obj['loops'][k]] for k in ids]
        xy=[coords[k] for k in ids]
        area,pix,td,ratio,angle_deg,smin,smax=singular_metrics(p,xy)
        t=dict(index=i,face=face,island=chart[face],points=xy,m2=area,signed_px2=pix,px_m=td,
               ratio=ratio,angle_deg=angle_deg,smin=smin,smax=smax)
        tris.append(t)
        per_island[chart[face]].append(t)
    for label,pred in [('degenerate',lambda t:t['ratio'] is None),
                       ('flipped',lambda t:t['signed_px2']<0),
                       ('stretch',lambda t:t['ratio'] is not None and t['ratio']>spec['max_anisotropy']),
                       ('angle',lambda t:t['angle_deg'] is not None and t['angle_deg']>spec['max_angle_deg']),
                       ('density',lambda t:'target' in spec and abs(t['px_m']/spec['target']-1)>spec['density_rel_tol'])]:
        bad=[t['index'] for t in tris if pred(t)]
        if bad:
            fail(label,channel,bad)
    hits=collisions(tris,allow,ctrl['overlap_tol_px2'])
    gaps=pair_gaps(boundaries,allow,hits)
    illegal=[h for h in hits if h['kind'] in ('self','forbidden')]
    approved=[h for h in hits if h['kind'] not in ('self','forbidden')]
    if illegal:
        fail('overlap',channel,[[h['i'],h['j']] for h in illegal])
    if any(h['kind']=='self' for h in hits):
        fail('self_overlap',channel,[h['i'] for h in hits if h['kind']=='self'])
    if len({tuple(h['islands']) for h in approved})!=len(allow):
        fail('stack_missing',channel)
    if gaps and gaps[0]['gap_px']+eps<spec['min_gap_px']:
        fail('gap',channel,[[r['a'],r['b']] for r in gaps if r['gap_px']+eps<spec['min_gap_px']])
    border=min(min(x,y,res-x,res-y) for x,y in coords)
    if border+eps<spec['border_px']:
        fail('border',channel,[i for i,(x,y) in enumerate(coords) if min(x,y,res-x,res-y)+eps<spec['border_px']])
    if border<-eps:
        fail('out_of_tile',channel)
    islands=[]
    for i,fs in members.items():
        pts=[coords[q] for f in fs for q in obj['faces'][f]]
        left,bottom,right,top=bounds(pts)
        stat=summarize(per_island[i])
        near=next((r for r in gaps if i in (r['a'],r['b'])),None)
        islands.append(dict(id=i,faces=fs,owner=canonical.get(i,i),**stat,
                   bbox_px=[left,bottom,right,top],min_axis_px=min(top-bottom,right-left),
                   nearest_px=near['gap_px'] if near else None))
    min_axis=min(i['min_axis_px'] for i in islands)
    if min_axis+eps<spec.get('min_chart_axis_px',0):
        fail('small_chart_bbox',channel,[r['id'] for r in islands if r['min_axis_px']+eps<spec['min_chart_axis_px']])
    stats=summarize(tris)
    stats.update(name=spec['name'],res=res,island_count=len(members),
        owner_count=len(set(canonical.get(i,i) for i in members)),
        border_px=border,closest=gaps[0] if gaps else None,min_axis_px=min_axis,
        paid_pct=100*stats['face_px2']/res**2,
        distinct_pct=100*sum(i['face_px2'] for i in islands if i['id']==i['owner'])/res**2
                     if not illegal and border>=-eps else None,
        approved_island_pairs=len(allow),approved_triangle_pairs=len(approved),
        illegal_island_pairs=len({tuple(h['islands']) for h in illegal if h['kind']!='self'}),
        illegal_triangle_pairs=len(illegal),illegal_self_pairs=sum(h['kind']=='self' for h in illegal),
        illegal_pair_sum_px2=sum(h['px2'] for h in illegal),hard_weld_count=len(hard_weld),
        cut_count=sum(cuts.values()),permitted_stack_labels=sorted(set(allow.values())))
    return dict(stats=stats,triangles=tris,hits=hits,gaps=gaps,islands=islands,
                face_chart=chart,cuts=[int(cuts[e['id']]) for e in edges])


def inspect(obj,asset_name=None,cfg=CFG):
    asset=cfg['assets'][asset_name or obj['name']]
    ctrl=cfg['controls']
    errors=[]
    def fail(code,scope='mesh',details=None):
        errors.append(dict(code=code,scope=scope,count=len(details) if details else 0,
                           examples=details[:8] if details else []))
    points,edges=observations(obj,ctrl)
    dims=[max(q)-min(q) for q in zip(*points)]
    if max(abs(a-b) for a,b in zip(dims,asset['size_m']))>ctrl['size_tol_m']:
        fail('size')
    if obj['order']!=[cfg[k]['name'] for k in ('texture','lightmap')] or obj['active']!=0 or obj['render']!=[0]:
        fail('uv_order')
    for code,test in [('hard_without_seam',lambda e:(e['sharp'] or e['split']) and not e['seam']),
                      ('corner_flag',lambda e:e['split']!=bool(e['sharp'])),
                      ('unmarked_crease',lambda e:e['dihedral_deg']>ctrl['hard_angle_deg'] and not e['sharp'])]:
        ids=[e['id'] for e in edges if test(e)]
        if ids:
            fail(code,'mesh',ids)
    bad_basis=basis_errors(obj)
    if bad_basis:
        fail('tangent_basis','mesh',bad_basis)
    smooth=sum(e['seam'] and not e['split'] for e in edges)
    if smooth<asset.get('min_smooth_seams',0):
        fail('smooth_seam_missing')
    mesh=dict(size_m=dims,vertices=len(points),faces=len(obj['faces']),triangles=len(obj['tris']),
              loops=len(obj['loops']),edges=len(edges),seams=sum(e['seam'] for e in edges),
              sharp=sum(e['sharp'] for e in edges),normal_splits=sum(e['split'] for e in edges),
              smooth_seams=smooth,tangent_errors=len(bad_basis),
              negative_tangent_signs=sum(t[3]<0 for t in obj['tangents']))
    result=dict(name=obj['name'],mesh=mesh,edges=edges,errors=errors)
    for chan in ('texture','lightmap'):
        if cfg[chan]['name'] not in obj['uv']:
            fail('missing_channel',chan)
        else:
            result[chan]=analyze_channel(obj,points,edges,asset,chan,cfg,fail)
    result['pass']=not errors
    return result


def compact(result):
    return {k:result[k] for k in ('mesh','errors','pass')} | {k:result[k]['stats']
             for k in ('texture','lightmap') if k in result}


if __name__=='__main__':
    scene=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    outcomes={k:compact(inspect(v)) for k,v in scene['objects'].items()}
    print(json.dumps(outcomes,ensure_ascii=False,indent=2,allow_nan=False))
    sys.exit(0 if all(r['pass'] for r in outcomes.values()) else 1)
