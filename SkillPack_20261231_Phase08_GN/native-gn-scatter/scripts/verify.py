"""Portable audit, stdlib only. Blender API and GN builder deliberately not imported."""
import csv
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

TOL_M = 2e-5
TOL_DEG = 2e-3
COLUMNS = 'key x y z face slope variant scale yaw radius path cut bad_road bad_cut bad_slope reject id_roll index_roll'.split()
INTS = set('key face variant bad_road bad_cut bad_slope reject id_roll index_roll'.split())
FIXED = ('x','y','z','face','slope','variant','scale','yaw','radius','id_roll')
XYZ = ('x','y','z')
CASES = ('base','cut','route','layout','style','wider')

def need(ok, reason):
    if not ok:
        raise AssertionError(reason)

def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+'\n',encoding='utf8')

def write_table(path, rows):
    with path.open('w',newline='',encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS,lineterminator='\n')
        w.writeheader()
        for key,r in sorted(rows.items()):
            w.writerow({k:int(v) if k in INTS and v is not None else v for k,v in r.items()})

def read_table(path):
    rows = {}
    with path.open(newline='',encoding='utf8') as f:
        reader = csv.DictReader(f)
        need(reader.fieldnames == COLUMNS,'Unexpected CSV schema')
        for src in reader:
            row = {k:(int(v) if k in INTS else float(v)) if v else None for k,v in src.items()}
            need(all(v is not None and math.isfinite(v) for k,v in row.items() if k not in ('id_roll','index_roll')),
                 'Missing/non-finite values')
            need(row['key'] not in rows, 'Duplicate point ID')
            rows[row['key']] = row
    need(rows,'Empty candidate set')
    return rows

def xyz(r):
    return tuple(r[k] for k in XYZ)

def accepted(rows):
    return {k:r for k,r in rows.items() if not r['reject']}

def digest(rows, fields=FIXED):
    serial = [[k]+[r[s] for s in fields] for k,r in sorted(rows.items())]
    return hashlib.sha256(json.dumps(serial,allow_nan=False,separators=(',',':')).encode()).hexdigest()

def point_line(p, a, b):
    x,y = p[:2]
    ax,ay = a[:2]
    vx,vy = b[0]-ax,b[1]-ay
    n = vx*vx+vy*vy
    s = min(1.,max(0.,((x-ax)*vx+(y-ay)*vy)/n)) if n else 0.
    return math.hypot(x-ax-s*vx,y-ay-s*vy)

def path_dist(p,path):
    return min(point_line(p,a,b) for a,b in zip(path,path[1:]))

def nearest(rows, axes=3, subtract=False):
    def distance(pair):
        a,b = pair
        d = math.dist(xyz(a)[:axes],xyz(b)[:axes])
        if subtract:
            d -= a['radius'] + b['radius']
        return d
    return min(distance(pair) for pair in itertools.combinations(rows.values(),2))

def facet_at(r, ground):
    # Check the transferred face index against the actual closed triangle, not an analytic hill.
    nx, step, w, h = ground['nx'],ground['step'],ground['w'],ground['h']
    j,i = divmod(r['face']//2,nx)
    need(0 <= j < ground['ny'], 'Face outside grid')
    u,v = (r['x']+w/2)/step-i, (r['y']+h/2)/step-j
    a = j*(nx+1)+i
    z = ground['heights']
    z00,z10,z01,z11 = z[a],z[a+1],z[a+nx+1],z[a+nx+2]
    if r['face'] % 2 == 0:
        weights,dx,dy = (1-u,u-v,v),z10-z00,z11-z10
    else:
        weights,dx,dy = (1-v,u,v-u),z11-z01,z01-z00
    need(min(weights)>=-TOL_M/step, 'Point outside transferred source triangle')
    need(abs(z00+u*dx+v*dy-r['z'])<=TOL_M, 'Point projected off terrain')
    return math.degrees(math.atan2(math.hypot(dx,dy),step))

def transformed(row,local):
    co,si = math.cos(row['yaw']),math.sin(row['yaw'])
    s = row['scale']
    x,y,z = local
    return (row['x']+s*(co*x-si*y),row['y']+s*(si*x+co*y),row['z']+s*z)

def xy_lock(rows, minimum):
    """Optional offline XY packing. Compute once before the two editable masks, no backfill."""
    packed={}
    for k in sorted(rows,key=lambda k:k & 0xffffffff):
        r=rows[k]
        if r['bad_slope']:
            continue
        if all(math.dist(xyz(r)[:2],xyz(q)[:2])>=max(minimum,r['radius']+q['radius'])
               for q in packed.values()):
            packed[k]=r
    return packed

def pairs_report(rows,minimum):
    all_kept=accepted(rows)
    pre=xy_lock(rows,minimum)
    need(list(pre)==list(xy_lock(dict(reversed(list(rows.items()))),minimum)),'Packing depends on row order')
    post=accepted(pre)
    xy=nearest(post,2)
    gap=nearest(post,2,True)
    need(xy>=minimum-TOL_M and gap>=-TOL_M,'Optional XY or pairwise packing violated')
    clashes=[]
    short=[]
    for a,b in itertools.combinations(all_kept.values(),2):
        d=math.dist(xyz(a)[:2],xyz(b)[:2])
        if d<minimum-TOL_M:
            short.append([a['key'],b['key']])
        if d<a['radius']+b['radius']-TOL_M:
            clashes.append([a['key'],b['key']])
    return dict(native_short_xy_pairs=short,native_disk_conflicts=clashes,locked_pre_mask=len(pre),
                after_optional_lock=len(post),locked_min_xy_m=xy,locked_disk_gap_m=gap,
                removed_by_optional_lock=sorted(all_kept.keys()-post.keys()))

def check_case(rows, scene, case):
    cfg, path, center = case['settings'],case['route'],case['center']
    originals = scene['originals']
    radii = [max(math.hypot(x,y) for x,y,z in obj['vertices']) for obj in originals]
    radii[1] *= case['shale_factor']
    min3d = nearest(rows)
    need(min3d+TOL_M >= cfg['Poisson m'],'Poisson 3D spacing below declared distance')
    actual = accepted(rows)
    need(len(actual)>1 and len(actual)<len(rows),'Degenerate acceptance sample')
    path_width = cfg['Half road m'] + cfg['Verge m']
    errs, gaps, cut_gaps, missed, intrusions, inside_road = [], [], [], [], [], []
    for k,r in rows.items():
        v = r['variant']
        need(v in (0,1,2) and -2147483648<=k<=2147483647,'Invalid prototype or int32 key')
        need(1-cfg['Scale spread']-1e-6 <= r['scale'] <= 1+cfg['Scale spread']+1e-6, 'Scale bound')
        need(abs(r['yaw'])<=math.pi+1e-6,'Yaw range')
        radius = radii[v]*r['scale']
        p = xyz(r)
        d = path_dist(p,path)
        local = math.dist(p[:2], center[:2])
        slope = facet_at(r,scene['ground'])
        errs.append(abs(r['slope']-slope))
        need(errs[-1] <= TOL_DEG, f'Wrong face normal at {k}')
        need(abs(radius-r['radius']) <= TOL_M, f'Incorrect asset radius at {k}')
        need(abs(d-r['path'])<=TOL_M and abs(local-r['cut'])<=TOL_M, f'XY distance error at {k}')
        flags = (d < path_width + radius, cfg['Enable cut'] and local<cfg['Cut radius m']+radius, slope>cfg['Slope deg'])
        need(tuple(r[t] for t in ['bad_road','bad_cut','bad_slope','reject']) == (*flags,any(flags)),f'Mask mismatch at {k}')
        if k in actual:
            need(r['id_roll']==v and r['index_roll'] in (0,1,2),'Random ID witness mismatch')
            gaps.append(d-path_width-radius)
            if cfg['Enable cut']:
                cut_gaps.append(local-cfg['Cut radius m']-radius)
        else:
            need(r['id_roll'] is None and r['index_roll'] is None,'Rejected instance survived')
        if flags[0] and not any(flags[1:]) and d>=path_width:
            # Counterfactual: what would treating the pivot as the whole mesh miss?
            missed.append(k)
            f = case['shale_factor'] if v==1 else 1.
            nearest_vertex = min(path_dist(transformed(r,(x*f,y*f,z)),path)
                                 for x,y,z in originals[v]['vertices'])
            if nearest_vertex < path_width:
                intrusions.append(k)
            if nearest_vertex < cfg['Half road m']:
                inside_road.append(k)
    need(min(gaps)>=-TOL_M and (not cut_gaps or min(cut_gaps)>=-TOL_M),'Clearance violated')
    counts = [sum(r['variant']==v for r in actual.values()) for v in range(3)]
    need(all(counts),'Missing a variant')
    return dict(candidates=len(rows),kept=len(actual),rejected=len(rows)-len(actual),
                horizontal_diagnostics=pairs_report(rows,cfg['Poisson m']),
                slope_rejects=sum(r['bad_slope'] for r in rows.values()),
                route_rejects=sum(r['bad_road'] for r in rows.values()),
                cut_rejects=sum(r['bad_cut'] for r in rows.values()),
                slope_route_overlap=sum(r['bad_road'] and r['bad_slope'] for r in rows.values()),
                variants=counts, candidate_min_3d_m=min3d,candidate_min_xy_m=nearest(rows,2),
                kept_min_3d_m=nearest(actual),kept_min_xy_m=nearest(actual,2),
                disk_pair_margin_m=nearest(actual,2,True),road_margin_after_verge_m=min(gaps),
                cut_margin_m=min(cut_gaps) if cut_gaps else None,max_kept_slope_deg=max(r['slope'] for r in actual.values()),
                max_slope_error_deg=max(errs),pivot_only_extra=len(missed),
                pivot_only_vertex_in_verge_or_road=len(intrusions),pivot_only_vertex_in_road=len(inside_road),
                pivot_only_intruding_keys=sorted(intrusions),kept_sha256=digest(actual))

def delta(old, new):
    a,b = accepted(old),accepted(new)
    need(set(old)==set(new),'Candidate membership changed on a local edit')
    for k in old:
        need(all(old[k][s]==new[k][s] for s in FIXED if s!='id_roll'),f'Candidate drift at {k}')
    survivors = a.keys()&b.keys()
    lost,gained = sorted(a.keys()-b.keys()),sorted(b.keys()-a.keys())
    need(lost or gained,'Local edit was a no-op')
    need(survivors,'Missing control group')
    changed = [k for k in survivors if any(a[k][s]!=b[k][s] for s in FIXED)]
    need(not changed,'Unselected control changed')
    return dict(removed=lost,added=gained,common=len(survivors),moved_or_restyled=len(changed),
                max_displacement_m=max(math.dist(xyz(a[k]),xyz(b[k])) for k in survivors),
                id_roll_changes=sum(a[k]['id_roll']!=b[k]['id_roll'] for k in survivors),
                index_roll_changes=sum(a[k]['index_roll']!=b[k]['index_roll'] for k in survivors))

def inspect(out):
    scene = json.loads((out/'scene.json').read_text(encoding='utf8'))
    cases = {n:read_table(out/(n+'.csv')) for n in CASES}
    results = {n:check_case(cases[n],scene,scene['cases'][n]) for n in CASES}
    base=cases['base']
    edits = {n:delta(base,cases[n]) for n in ('cut','route')}
    for n in ('cut','route'):
        step=scene['cases']['base']['settings']['Poisson m']
        need(xy_lock(base,step).keys()==xy_lock(cases[n],step).keys(),'A local mask changed pre-mask XY eligibility')
    need(not edits['cut']['added'] and edits['cut']['removed'],'Cut created points')
    need(edits['cut']['index_roll_changes']>0, 'Negative index control did not detect drift')
    need(results['base']['pivot_only_vertex_in_road']>0,'Missing actual vertex counterexample')
    need(results['base']['route_rejects'] and results['base']['slope_rejects'],'Untested masks')
    style,layout,wider = [cases[k] for k in ('style','layout','wider')]
    need(digest(base, XYZ)==digest(style,XYZ)==digest(wider,XYZ), 'Style or mesh changed candidates')
    need(digest(base,XYZ)!=digest(layout,XYZ),'Layout seed ignored')
    changes = sum(base[k]['variant']!=style[k]['variant'] for k in base)
    need(changes and any(base[k]['scale']!=style[k]['scale'] for k in base)
         and any(base[k]['yaw']!=style[k]['yaw'] for k in base), 'Style seed ignored')
    non_rock = [k for k,r in base.items() if r['variant']!=1]
    need(all(base[k][s]==wider[k][s] for k in non_rock for s in COLUMNS if s!='index_roll'),
         'Unrelated prototype changed')
    need(all(base[k][s]==wider[k][s] for k in base for s in ('scale','yaw','variant')), 'Re-roll on source edit')
    lost = accepted(base).keys()-accepted(wider).keys()
    need(lost and all(base[k]['variant']==1 for k in lost) and not accepted(wider).keys()-accepted(base).keys(),
         'Wider prototype should only reject new shale overlaps')
    return dict(cases=results, edits=edits, style_variants_changed=changes, wider_shale_dropped=sorted(lost),
                layout_xyz_sha256=[digest(r,XYZ) for r in (base,layout)],tolerance_m=TOL_M,
                tolerance_deg=TOL_DEG, verdict='PASS')

def main():
    out = Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'results')
    report = inspect(out)
    need(relaxed_equal(report,json.loads((out/'checks.json').read_text(encoding='utf8'))), 'Stored metrics differ')
    print('PASS | six candidate tables, facet/XY/spacing checks, two local edits and negative controls')
    print(json.dumps(report['cases']['base'], indent=2))

def relaxed_equal(a,b):
    if isinstance(a,dict):
        return type(b) is dict and a.keys()==b.keys() and all(relaxed_equal(a[k],b[k]) for k in a)
    if isinstance(a,list):
        return type(b) is list and len(a)==len(b) and all(relaxed_equal(x,y) for x,y in zip(a,b))
    if isinstance(a,float):
        return isinstance(b,(int,float)) and abs(a-b)<1e-9
    return a==b

if __name__=='__main__':
    main()
