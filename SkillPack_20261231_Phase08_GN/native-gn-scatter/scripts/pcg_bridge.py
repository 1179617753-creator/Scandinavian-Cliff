"""UE Data Table interchange, dry run and optional ISM/HISM comparison. Stdlib only."""
import argparse
import csv
import json
import math
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
from verify import need, read_table, accepted, xyz, transformed, xy_lock

FIELDS = ('Name PointKey VariantId GnPosition GnRotation GnScale RadiusCm RoadCm '
          'EditedRoadCm CutCm SlopeDeg BaseKeep CutKeep RouteKeep SpacingLock').split()
COLUMNS = 'VariantId Xcm Ycm Zcm Qx Qy Qz Qw Sx Sy Sz'.split()
MODES = ('base','cut','route')
HERE = Path(__file__).resolve().parents[1]
POS_CM, ANG_DEG, SCALE = .20, .05, .001

def vec(values,names='XYZ'):
    return '('+','.join(f'{name}={value:.9f}' for name,value in zip(names,values))+')'

def vector(text,names='XYZ'):
    parts=text[1:-1].split(',')
    need(text.startswith('(') and text.endswith(')') and len(parts)==len(names),'Struct format')
    need([p.split('=')[0] for p in parts]==list(names),'Wrong struct components')
    values=[float(src.split('=')[1]) for src in parts]
    need(all(math.isfinite(n) for n in values),'Non-finite component')
    return values

def reference(out):
    return {n:read_table(out/(n+'.csv')) for n in MODES}

def position(p):
    return (100*p[0],-100*p[1],100*p[2])

def write_points(out):
    cases=reference(out)
    minimum=json.loads((out/'scene.json').read_text(encoding='utf8'))['cases']['base']['settings']['Poisson m']
    lock=xy_lock(cases['base'],minimum)
    with (out/'P8_Points.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(FIELDS)
        for k,r in sorted(cases['base'].items()):
            nums=(r['radius']*100,r['path']*100,cases['route'][k]['path']*100,r['cut']*100,r['slope'])
            w.writerow([f'P8_{k&0xffffffff:08X}',k,r['variant'],vec(position(xyz(r))),
                        vec([0,-math.degrees(r['yaw']),0],('Pitch','Yaw','Roll')),vec([r['scale']]*3),
                        *(f'{n:.8f}' for n in nums),*(1-cases[n][k]['reject'] for n in MODES),int(k in lock)])

def single(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]

def parse(out):
    cases=reference(out)
    path=out/'P8_Points.csv'
    all_rows={}
    with path.open(newline='',encoding='utf8') as f:
        d=csv.DictReader(f)
        need(d.fieldnames==FIELDS,'Unexpected UE Data Table columns')
        for row in d:
            k=int(row['PointKey'])
            need(k in cases['base'] and k not in all_rows and row['Name']==f'P8_{k&0xffffffff:08X}',
                 'Duplicate, truncated or missing int32 PointKey')
            p=vector(row['GnPosition'])
            pitch,yaw,roll=vector(row['GnRotation'],('Pitch','Yaw','Roll'))
            scale=vector(row['GnScale'])
            src=cases['base'][k]
            need(int(row['VariantId'])==src['variant'],'Wrong variant')
            need(math.dist((p[0]/100,-p[1]/100,p[2]/100),xyz(src))<1e-8,'Handedness or unit error')
            need(max(abs(x-src['scale']) for x in scale)<1e-8,'Unexpected non-uniform scale')
            need(pitch==roll==0 and abs(math.radians(yaw)+src['yaw'])<1e-8,'Incorrect yaw mapping')
            # Non-axial local marker, reflected on both sides of the transform.
            y=math.radians(yaw)
            a,b,c=.43*scale[0]*100,-.27*scale[1]*100,.14*scale[2]*100
            result=(p[0]+a*math.cos(y)-b*math.sin(y),p[1]+a*math.sin(y)+b*math.cos(y),p[2]+c)
            need(math.dist(result,position(transformed(src,(.43,.27,.14))))<1e-5,'Transform basis test')
            targets = (src['radius']*100,src['path']*100,cases['route'][k]['path']*100,src['cut']*100,src['slope'])
            need(all(abs(float(row[key])-v)<1e-6 for key,v in zip(FIELDS[6:11],targets)),'Distance/angle changes')
            all_rows[k]=row
    need(all_rows.keys()==cases['base'].keys(),'Missing rows')
    return cases,all_rows

def dry_run(out):
    cases,rows=parse(out)
    cfg=json.loads((out/'scene.json').read_text(encoding='utf8'))['cases']['base']['settings']
    limits=[single((cfg['Half road m']+cfg['Verge m'])*100),
            single(cfg['Cut radius m']*100),single(cfg['Slope deg'])]
    counts={}
    lock=xy_lock(cases['base'],cfg['Poisson m'])
    need(all(int(r['SpacingLock'])==int(k in lock) for k,r in rows.items()),'Spacing lock changed')
    for mode,keep in zip(MODES,('BaseKeep','CutKeep','RouteKeep')):
        keys=set()
        for k,r in rows.items():
            width=single(float(r['RadiusCm']))
            distance=single(float(r['EditedRoadCm' if mode=='route' else 'RoadCm']))
            live=(single(distance-width)>=limits[0] and single(float(r['SlopeDeg']))<=limits[2]
                  and (mode!='cut' or single(single(float(r['CutCm']))-width)>=limits[1]))
            need(int(r[keep])==live, 'Dry-run filters differ from frozen decision')
            if live:
                keys.add(k)
        need(keys==accepted(cases[mode]).keys(),'Unexpected membership')
        counts[mode]=dict(kept=len(keys),with_optional_lock=len(keys&lock.keys()),by_variant=[sum(int(rows[k]['VariantId'])==v for k in keys) for v in range(3)])
    return dict(kind='Python CSV + float32 filter emulation',unreal_editor_executed=False,rows=len(rows),
                limits_cm_cm_deg=limits,scenarios=counts,verdict='PASS')

def expected_row(r):
    return [r['variant'],*position(xyz(r)),0.,0.,math.sin(-r['yaw']/2),math.cos(-r['yaw']/2),*([r['scale']]*3)]

def compare(kept,seen):
    need(len(kept)==len(seen) and len(kept)>0,'Missing or extra component instances')
    expected={k:expected_row(r) for k,r in kept.items()}
    matched=set()
    worst=[0.,0.,0.]
    for obs in seen:
        need(len(obs)==11 and all(math.isfinite(x) for x in obs),'Invalid readback row')
        dist,k=min((math.dist(row[1:4],obs[1:4]),k) for k,row in expected.items())
        need(k not in matched and dist<=POS_CM, 'Duplicate or unmatched world position')
        matched.add(k)
        want=expected[k]
        need(obs[0]==want[0],f'Wrong prototype near key {k}')
        n=math.hypot(*obs[4:8])
        need(abs(n-1.)<.005, 'Invalid quaternion')
        dot=abs(sum(a*b for a,b in zip(obs[4:8],want[4:8]))/n)
        angle=2*math.degrees(math.acos(min(1.,dot)))
        drift=max(abs(a-b) for a,b in zip(obs[8:],want[8:]))
        need(angle<=ANG_DEG and drift<=SCALE,f'Rotation or scale error near key {k}')
        worst=[max(a,b) for a,b in zip(worst,(dist,angle,drift))]
    return dict(matched=len(matched),max_cm=worst[0],max_angle_deg=worst[1],max_scale_delta=worst[2],
                matching='spatial bijection, not metadata proof',verdict='PASS')

def read_observed(path):
    with path.open(newline='',encoding='utf-8-sig') as f:
        rc=csv.DictReader(f)
        need(rc.fieldnames==COLUMNS,'Readback CSV fields mismatch')
        return [[float(row[k]) for k in COLUMNS] for row in rc]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=HERE/'results')
    p.add_argument('--observed',type=Path)
    p.add_argument('--case',choices=MODES,default='base')
    p.add_argument('--lock-xy',action='store_true',help='Compare against SpacingLock == 1 as well')
    args=p.parse_args()
    dry=dry_run(args.out)
    if args.observed:
        cases,rows=parse(args.out)
        live=accepted(cases[args.case])
        if args.lock_xy:
            live={k:r for k,r in live.items() if int(rows[k]['SpacingLock'])}
        data=compare(live,read_observed(args.observed))
        data['optional_xy_lock']=args.lock_xy
        data['kind']='comparison against supplied CSV'
        data['case']=args.case
    else:
        data=dry
    print(json.dumps(data,indent=2))

if __name__=='__main__':
    main()
