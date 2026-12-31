"""Create an offline per-triangle reviewer. Embed derived measurements, never raw external scripts."""
from pathlib import Path
import csv
import json
import sys
from audit import inspect,CFG
from report import load


def trim_numbers(x):
    if isinstance(x,(list,tuple)):
        return [trim_numbers(i) for i in x]
    if isinstance(x,dict):
        return {k:trim_numbers(i) for k,i in x.items()}
    if isinstance(x,float):
        return round(x,7)
    return x


def build(out):
    assets=load(out/'reopened.json')['objects']
    bad=load(out/'fault_reopened.json')['objects']
    cases=load(out/'fault_recipe.json')
    displayed={}
    for name,mesh in (assets|bad).items():
        evidence=inspect(mesh,cases.get(name,{}).get('source'))
        case={'mesh':evidence['mesh'],'issues':[e['scope']+'.'+e['code'] for e in evidence['errors']]}
        for key in ('texture','lightmap'):
            if key not in evidence:
                continue
            ch=evidence[key]
            spec=CFG[key]
            triangles=[]
            red={idx for hit in ch['hits'] if hit['kind'] in ('self','forbidden') for idx in (hit['i'],hit['j'])}
            active=[]
            for island in ch['islands']:
                i=island['id']
                peers=[q['id'] for q in ch['islands'] if q['owner']==island['owner']]
                active.append(peers)
            for t in ch['triangles']:
                fail=(t['index'] in red or t['signed_px2']<=0 or t['ratio'] is None or
                      t['ratio']>spec['max_anisotropy'] or t['angle_deg']>spec['max_angle_deg'] or
                      (key=='texture' and abs(t['px_m']/spec['target']-1)>spec['density_rel_tol']) or
                      any(min(x,y,spec['res']-x,spec['res']-y)<spec['border_px']-.001 for x,y in t['points']))
                triangles.append([t['face'],t['island'],t['points'],t['px_m'],t['ratio'],t['angle_deg'],fail])
            case[key]=dict(stats=ch['stats'],triangles=triangles,peers=active)
        displayed[name]=case
    mip={}
    if (out/'gles.csv').exists():
        for row in csv.DictReader((out/'gles.csv').open(encoding='utf8')):
            name=row['asset']+'_'+row['fill_px']+'_'+str(round(float(row['lod'])*2))
            v=[float(row[k]) for k in ('max_loss','max_other','max_empty')]
            mip[name]=[max(a,b) for a,b in zip(v,mip.get(name,[0,0,0]))]
    data=json.dumps(trim_numbers(dict(cases=displayed,mips=mip)),ensure_ascii=False,separators=(',',':'))
    template=Path(__file__).with_name('explorer.html').read_text(encoding='utf8')
    with (out/'review.html').open('x',encoding='utf8') as f:
        f.write(template.replace('/*P10_DATA*/',data.replace('<',r'\u003c')))


if __name__=='__main__':
    build(Path(sys.argv[1]))
