"""Additional numeric regressions on copies in Python. These do not create more Blender fixtures."""
from copy import deepcopy
from pathlib import Path
import json
import math
import sys
from audit import inspect,pair_gaps,summarize,CFG
from geometry import intersection,ring
from report import require,load


def run(data):
    clean=load(data/'reopened.json')['objects']
    t=clean['B_Trim']
    out={}
    # Undeclared stacks must all be reported by the unique policy.
    r=inspect(t,'B_Screen')
    require(not r['pass'] and r['texture']['stats']['illegal_island_pairs']==36,'missing policy should reject every stack')
    out['stack_denied_without_contract']=r['texture']['stats']['illegal_island_pairs']
    # Same footprint but rotated corner correspondence must lose its exemption.
    rotated=deepcopy(t)
    ids=t['faces'][0]
    lay=rotated['uv'][CFG['texture']['name']]
    original=deepcopy(lay)
    for a,b in zip(ids,ids[2:]+ids[:2]):
        lay[a]=original[b]
    r=inspect(rotated,'B_Trim')
    require('stack_contract' in [e['code'] for e in r['errors']] and
            r['texture']['stats']['approved_island_pairs']==30,'orientation mismatch was ignored')
    out['rotated_same_footprint_denied_pairs']=r['texture']['stats']['illegal_island_pairs']
    # The world matrix and scene units cancel each other, including translation.
    b=deepcopy(clean['B_Screen'])
    b['unit_m']=.5
    for row in b['matrix'][:3]:
        row[:]=[2*x for x in row]
    before=inspect(clean['B_Screen'])
    after=inspect(b)
    require(before['texture']['stats']==after['texture']['stats'] and after['pass'],'unit conversion')
    out['matrix_2x_unit_half_equal']=True
    # Here the determinant stays one while the physical dimensions change.
    b=deepcopy(clean['B_Screen'])
    b['matrix'][0][0]=2.
    b['matrix'][1][1]=.5
    codes=sorted(set(e['code'] for e in inspect(b)['errors']))
    require({'size','stretch','density'}<=set(codes),'nonuniform world scale')
    out['nonuniform_rejections']=codes
    # Fully enclosed triangle with no crossing edges. Boundary gap is positive but occupied gap is zero.
    big=[(0,0),(10,0),(0,10)]
    small=[(1,1),(2,1),(1,2)]
    hit=intersection(big,small)
    pairs=pair_gaps({0:list(ring(big)),1:list(ring(small))},{},[dict(islands=[0,1],px2=hit)])
    require(hit==.5 and pairs[0]['boundary_px']==1 and pairs[0]['gap_px']==0,'strict containment')
    out['contained_px2']=hit
    out['contained_distances']=pairs[0]
    # Zero-area edge contact still needs a padding failure.
    other=[(0,0),(0,10),(-10,0)]
    touch=pair_gaps({0:list(ring(big)),1:list(ring(other))},{},[])
    require(intersection(big,other)==0 and touch[0]['gap_px']==0,'touching boundary')
    out['contact_area_and_gap']=[0,0]
    # A tiny low-resolution patch is easily hidden by an aggregate.
    rows=[dict(m2=area,signed_px2=area*td**2,px_m=td,ratio=1,angle_deg=0) for area,td in [(99.,512.),(1.,256.)]]
    stats=summarize(rows)
    require(abs(stats['weighted_mean_px_m']-509.44)<1e-10 and
            abs(stats['rms_px_m']-math.sqrt((99*512**2+256**2)/100))<1e-10 and
            stats['min_px_m']==256 and stats['p05_px_m']==512,'weighting')
    out['area_weighted_control']={k:stats[k] for k in ('weighted_mean_px_m','rms_px_m','min_px_m','p05_px_m')}
    return dict(status='PASS',category='additional synthetic calculations, not Blender runs',observations=out)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,allow_nan=False))
