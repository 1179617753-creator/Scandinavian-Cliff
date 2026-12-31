"""Read one named static, closed mesh from a .blend and check it against a declared policy."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode=True
from audit import inspect,compact,CFG
from report import load
from run import blender
from geometry import cross,dot


def options():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('name',help='One exact mesh object name')
    p.add_argument('--size-m',nargs=3,type=float,metavar=('X','Y','Z'),required=True,
                   help='Expected world axis-aligned bounds in metres')
    p.add_argument('--target',type=float,default=512)
    p.add_argument('--res',type=int,default=2048)
    p.add_argument('--light-res',type=int,default=256)
    p.add_argument('--uv0',default='UV0_Surface')
    p.add_argument('--uv1',default='UV1_Lightmap')
    p.add_argument('--gap',type=float,default=24)
    p.add_argument('--border',type=float,default=12)
    p.add_argument('--light-gap',type=float,default=4)
    p.add_argument('--policy',type=Path,help='Optional JSON with detailed tolerance blocks (see recipe.json)')
    p.add_argument('--trim',type=Path,help='Explicit JSON contract containing allow_full_stack')
    p.add_argument('--json-out',type=Path,help='Write detailed diagnostics to one new file')
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=4)
    a=p.parse_args()
    if not a.file.is_file() or a.file.suffix.lower()!='.blend':
        p.error('Input must be an existing static .blend copy')
    if a.json_out and a.json_out.exists():
        p.error('Choose an unused JSON output path')
    values=[*a.size_m,a.target,a.res,a.light_res,a.threads]
    if not all(math.isfinite(x) and x>0 for x in values) or not all(
            math.isfinite(x) and x>=0 for x in [a.gap,a.light_gap,a.border]):
        p.error('Invalid dimensions, thresholds or resolution')
    if not a.uv0 or not a.uv1 or a.uv0==a.uv1:
        p.error('The two layers must have distinct names')
    return a


def policy(a):
    cfg=copy.deepcopy(CFG)
    if a.policy:
        settings=load(a.policy)
        for k in ('texture','lightmap','controls'):
            block=settings.get(k,{})
            extra=set(block)-set(cfg[k])
            if extra:
                raise ValueError('Unknown '+k+' setting(s): '+', '.join(sorted(extra)))
            cfg[k].update(block)
    cfg['assets']={a.name:dict(size_m=a.size_m,mode='trim' if a.trim else 'unique')}
    cfg['texture'].update(name=a.uv0,res=a.res,target=a.target,min_gap_px=a.gap,border_px=a.border)
    cfg['lightmap'].update(name=a.uv1,res=a.light_res,min_gap_px=a.light_gap)
    for section in ('texture','lightmap','controls'):
        for key,value in cfg[section].items():
            if key=='name':
                continue
            minimum=1.0 if key=='max_anisotropy' else 0.0
            if type(value) not in (int,float) or not math.isfinite(value) or value<minimum:
                raise ValueError('Invalid threshold: '+section+'.'+key)
            if key.endswith('_deg') and value>180:
                raise ValueError('Angle exceeds 180 degrees')
    cfg['allow_full_stack']=load(a.trim)['allow_full_stack'] if a.trim else []
    if a.trim:
        labels=set()
        faces=set()
        for group in cfg['allow_full_stack']:
            label=group['label']
            ids=group['faces']
            if (not isinstance(label,str) or not label.strip() or len(group['origin_px'])!=2 or
                len(group['size_px'])!=2 or len(ids)<2 or len(set(ids))!=len(ids) or set(ids)&faces or label in labels or
                label in ('self','forbidden') or not all(type(f)==int and f>=0 for f in ids) or
                not all(math.isfinite(y) and y>0 for y in group['size_px']) or
                not all(math.isfinite(y) for y in group['origin_px'])):
                raise ValueError('Invalid stack declaration')
            labels.add(label)
            faces.update(ids)
    return cfg


def main():
    a=options()
    cfg=policy(a)
    with tempfile.TemporaryDirectory(prefix='uv-read-') as temp:
        raw=Path(temp)/'mesh.json'
        blender(a,'blender_io.py',(raw,a.name),a.file.resolve())
        obj=load(raw)
    axes=[row[:3] for row in obj['matrix'][:3]]
    determinant=dot(axes[0],cross(axes[1],axes[2]))
    if not math.isfinite(determinant) or determinant<=0:
        raise ValueError('Mirrored or singular transforms require a separately evaluated, oriented mesh')
    result=inspect(obj,cfg=cfg)
    print(json.dumps(compact(result),indent=2,ensure_ascii=False,allow_nan=False))
    if a.json_out:
        with a.json_out.open('x',encoding='utf8') as f:
            json.dump(dict(policy=cfg,diagnostics=result),f,ensure_ascii=False,allow_nan=False,indent=2)
    return 0 if result['pass'] else 1


if __name__=='__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print('Check could not complete:',exc,file=sys.stderr)
        sys.exit(2)
