#!/usr/bin/env python3
"""Filter measured lossless candidates, then emit an explicit reversible proposal. Never edit a project."""
import argparse, csv, hashlib, json
from pathlib import Path
from jsonschema import Draft202012Validator

def choose(out,views=('main',),calls=None,tris=None,bytes_per_frame=0,preference='triangles'):
    report=(Path(out)/'budget.json').read_bytes()
    b=json.loads(report)
    schema=Path(__file__).resolve().parent.parent/'assets'/'budget.schema.json'
    Draft202012Validator(json.loads(schema.read_text(encoding='utf8'))).validate(b)
    limits=b['limitsExampleOnly']
    if calls is None:calls=limits['mainMaxCalls']
    if tris is None:tris=limits['mainMaxTriangles']
    if not all(type(x) is int and x>=0 for x in (calls,tris,bytes_per_frame)):raise ValueError('nonnegative integral limits required')
    if not views or len(set(views))!=len(views) or not set(views)<=set(b['cameraChecks']):raise ValueError('camera list')
    if preference not in ('calls','triangles'):raise ValueError('preference')
    allowed={r['method'] for r in b['mainBudget']}
    # Take the source in the generated table. Exclude bad controls and all lossy LOD variants.
    raw=(Path(out)/'views.csv').read_bytes()
    rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    opts=[]
    for method in sorted(allowed):
        rs=[r for r in rows if r['method']==method and r['camera'] in views]
        if len(rs)!=len(views) or set(r['camera'] for r in rs)!=set(views):raise ValueError('missing or duplicate view '+method)
        if any(r['identical']!='True' or int(r['changedRgbPx']) or int(r['idDeltaPx']) for r in rs):
            raise ValueError('lossless contract broken '+method)
        d={k:max(int(r[k]) for r in rs) for k in ('calls','triangles','streamedBytes')}
        reasons=[k for k,limit in [('calls',calls),('triangles',tris),('streamedBytes',bytes_per_frame)] if d[k]>limit]
        opts.append({'method':method,**d,'rejectedFor':reasons})
    rank=lambda r:(r[preference],r['triangles' if preference=='calls' else 'calls'],r['streamedBytes'],r['method'])
    pick=min((r for r in opts if not r['rejectedFor']),key=rank,default=None)
    old=next(v['current'] for v in b['controls'] if v['key']=='submission')
    def ops(a,z):
        if a==z:return []
        return [{'op':'test','path':'/submission','value':a},{'op':'replace','path':'/submission','value':z}]
    return {'schemaVersion':'1.0','kind':'fixture_plan_only','projectMutation':False,'targetAcceptance':'pending',
            'evidenceSha256':{'budget.json':hashlib.sha256(report).hexdigest(),'views.csv':hashlib.sha256(raw).hexdigest()},
            'views':list(views),'limits':dict(calls=calls,triangles=tris,streamedBytes=bytes_per_frame),
            'priority':preference,'evaluated':opts,'selection':pick,
            'state':{'submission':old},'patch':ops(old,pick['method']) if pick else [],
            'rollback':ops(pick['method'],old) if pick else [],
            'decision':'no_candidate' if not pick else ('keep' if old==pick['method'] else 'review_change'),
            'caution':'Worst submitted counts over selected views. Limits exclude overlay. Counts are not timing or UE predictions.'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('evidence',type=Path)
    p.add_argument('--views',nargs='+',default=['main'])
    p.add_argument('--calls',type=int);p.add_argument('--triangles',type=int)
    p.add_argument('--stream-bytes',type=int,default=0);p.add_argument('--priority',choices=['calls','triangles'],default='triangles')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    result=choose(a.evidence,a.views,a.calls,a.triangles,a.stream_bytes,a.priority)
    with a.out.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(result['decision'],result['selection'])
if __name__=='__main__':main()
