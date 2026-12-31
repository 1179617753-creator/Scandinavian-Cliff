#!/usr/bin/env python3
"""Create a neutral, centimetre-based placement table and deterministic transaction from fixture data.
No Unreal project is opened. All mesh tags are symbolic, no asset path is inferred.
"""
import argparse,csv,hashlib,json,math
from pathlib import Path
from collections import defaultdict
def load(p):return json.loads(p.read_text(encoding='utf8'))
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise ValueError(reason)
def point(o,n):
    x,z,cs,sn,s,i,t,w=o['pose']
    need(i==o['id'] and s>0 and math.isclose(math.hypot(cs,sn),s,rel_tol=2e-6),'pose')
    angle=math.atan2(sn,cs)
    # Map fixture (X,Y,Z) metres to UE-style coordinates (X,Z,Y) centimetres.
    cx,cy=math.floor(x/n),math.floor(z/n)
    return dict(stable_key=o['key'],id=o['id'],mesh_key=o['species'],cell_x=cx,cell_y=cy,
        tx_cm=100*x,ty_cm=100*z,tz_cm=0,yaw_deg=math.degrees(angle),uniform_scale=s,
        tint=t,warmth=w,material_key='opaque_ecology',lod0_key=o['species']+'0')
def make(rows,n):
    by={}
    ids=set()
    for o in rows:
        q=point(o,n)
        need(q['id'] not in ids and q['stable_key'] not in by,'duplicate stable key or numeric ID')
        by[q['stable_key']]=q;ids.add(q['id'])
    return dict(sorted(by.items()))
def groups(points,meshes):
    g=defaultdict(list)
    for v in points.values():
        g[v['cell_x'],v['cell_y'],v['mesh_key'],v['material_key']].append(v)
    result=[]
    for (x,y,tag,mat),items in sorted(g.items()):
        m=meshes[tag+'0']
        result.append(dict(cell_x=x,cell_y=y,mesh_key=tag,material_key=mat,count=len(items),
            pose_bytes_webgl=len(items)*32,triangles_if_all_submitted=len(items)*m['triangles'],
            members_sha256=sha(json.dumps(sorted(v['stable_key'] for v in items),separators=(',',':')).encode())))
    return result
def apply(data,edit):
    k=edit['key']
    need(data.get(k)==edit['expected'],'stale key or old value')
    q=edit['desired']
    need(q['stable_key']==k and q['id']==edit['expected']['id'],'identity mutation')
    return {**data,k:q}
def derive(run):
    scene=load(run/'raw'/'scene.json');swap=load(run/'raw'/'swap.json')
    n=load(run/'config.json')['mainTileMetres']
    meshes={a['name']:a for a in load(run/'raw'/'metadata.json')['meshes']}
    base=make(scene,n);rev=make(reversed(scene),n)
    need(list(base.items())==list(rev.items()),'source order leaked')
    nextrow=swap[1]['diffRecords'][0];key=nextrow['key'];new=point(nextrow,n)
    action={'key':key,'expected':base[key],'desired':new}
    rollback={'key':key,'expected':new,'desired':base[key]}
    changed=apply(base,action)
    need(apply(changed,rollback)==base,'rollback mismatch')
    for fn,error in [(lambda:make([*scene,scene[0]],n),'duplicate'),(lambda:apply(changed,action),'stale')]:
        try:fn()
        except ValueError as exc:need(error in str(exc),'wrong rejection')
        else:raise ValueError('negative control failed')
    gs=groups(base,meshes)
    def membership(v):return {(g['cell_x'],g['cell_y'],g['mesh_key'],g['material_key']):g for g in v}
    left,right=membership(gs),membership(groups(changed,meshes))
    touched=[k for k in sorted(left.keys()|right.keys()) if left.get(k)!=right.get(k)]
    need(len({(x,y) for x,y,_,_ in touched})==1 and len(touched)==2,'non-local grouping')
    cells={(g['cell_x'],g['cell_y']) for g in gs}
    need(sum(g['count'] for g in gs)==len(scene),'instance conservation')
    require_total=sum(g['triangles_if_all_submitted'] for g in gs)+meshes['ground']['triangles']
    need(require_total==load(run/'raw'/'main.json')[0]['stats']['triangles'],'geometry allocation changed')
    payload=dict(kind='fixture_pcg_preview',schemaVersion='1.0',unit='cm',projectMutation=False,
        tileWidthCm=100*n,sourceSha256=sha((run/'raw'/'scene.json').read_bytes()),
        stableKeys=len(base),cells=len(cells),nonemptyMeshGroups=len(gs),changedGroups=touched,
        change=action,rollback=rollback,verified=['reverse-input','duplicate-id-blocked','stale-write-blocked','restore-equality','triangle-recount'])
    return list(base.values()),gs,payload
def write(run,folder):
    points,gs,tx=derive(run)
    folder.mkdir(parents=True,exist_ok=True)
    for name,rows in [('points.csv',points),('groups.csv',gs)]:
        with (folder/name).open('x',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    with (folder/'replace.json').open('x',encoding='utf8') as f:json.dump(tx,f,ensure_ascii=False,indent=2,allow_nan=False)
    print('PASS',tx['stableKeys'],'points',tx['cells'],'cells',tx['nonemptyMeshGroups'],'mesh groups',tx['changedGroups'])
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('evidence',type=Path);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();write(args.evidence,args.out)
