"""Turn measurements into independent R/V/G/interaction evidence. No overall score."""
from pathlib import Path
import argparse
import csv
import json

import jsonschema

ASSETS=Path(__file__).resolve().parents[1]/'assets'
SCENE=ASSETS.parents[1]/'topdown-camera-audit'/'assets'/'mistford.json'


def doc(p):
    return json.loads(p.read_text(encoding='utf-8'))


def index(folder,name,fields,keep=None):
    dst={}
    with (folder/(name+'.csv')).open(encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if keep and not keep(r):
                continue
            k=tuple(r[c] for c in fields)
            if k in dst:
                raise ValueError(f'non-unique evidence selector {name} {k}')
            dst[k]=r
    return dst


def inspect(folder):
    scene=doc(SCENE)
    policy=doc(ASSETS/'review-policy.json')
    role=policy['role']
    routes=index(folder,'traversal',['variant','agent','route'])
    probes=index(folder,'visibility',['variant','pose','station','target'])
    rings=index(folder,'ring_boundary',['variant','pose'],lambda r:r['tick']=='-1')
    art=index(folder,'art_proxy',['variant'],lambda r:int(r['r_px'])==policy['warm_window_radius_px'])
    rows=[]
    for v,poses in scene['render_sets'].items():
        for p in poses:
            r=policy['profiles'].get(p,'main')
            idx=scene['poses'][p].get('station',-1)
            phase='follow' if idx!=-1 else 'overview'
            if v=='W':
                phase='blockout'
            expected=dict(policy['targets']['follow' if idx!=-1 else 'overview'])
            if v in ('B','C','K','Q','A') and p in ('O0','O45','O180','P0'):
                expected.update(policy['targets']['warning'])
            state='NotApplicable' if phase=='blockout' else 'Unknown'
            a=routes.get((v,role,r))
            reach=dict(state=('Pass' if a['end_reached']=='1' else 'Fail') if a else state,required=r,
                       min_section_m=float(a['min_section']) if a else None,entry_valid=bool(int(a['entry_valid'])) if a else None,
                       dest_valid=bool(int(a['dest_valid'])) if a else None,evidence='traversal.csv')
            targets=[]
            for target,minimum in expected.items():
                is_ring=target=='ring'
                s=rings.get((v,p)) if is_ring else probes.get((v,p,str(idx),target))
                evidence='ring_boundary.csv#tick=-1' if is_ring else 'visibility.csv'
                entry=dict(target=target,state=state,clear=None,samples=None,minimum=minimum,reason=[],evidence=evidence)
                if s:
                    n=32 if is_ring else int(s['n'])
                    reasons=[f'{k}={s[k]}' for k in ('clip','solid','hud','back','masked') if int(s.get(k,0))]
                    reasons.extend(s['blockers'].split('|') if s['blockers'] else [])
                    entry.update(clear=int(s['clear']),samples=n,reason=reasons,
                                 state='Pass' if int(s['clear'])>=minimum else 'Fail')
                targets.append(entry)
            # Guidance is not measured for this view unless the actual measurement matches.
            color=art.get((v,)) if p=='O0' else None
            g=dict(state='NotApplicable' if phase=='blockout' else 'Unknown',
                   feature='warm_gate_fraction',warm_fraction=float(color['gate_fraction']) if color else None,
                   reference=f'{v}_O0' if color else None,
                   interpretation='局部暖色份额，仅供复核。没有玩家行为证据。' if color else '本机位没有暖色量测。',
                   evidence='art_proxy.csv#r_px='+str(policy['warm_window_radius_px']))
            rows.append(dict(id=v+'_'+p,variant=v,pose=p,station=idx,shot=f'views/{v}_{p}.png',role=role,
                             phase=phase,route=r,reachability=reach,visibility=targets,guidance=g,
                             input=dict(state='Unknown',reason='没有引擎光标、权限或执行结果。')))
    return dict(version=1,fixture='mistford',policy=policy['key'],units='m',views=rows)


def tests(packet):
    by={r['id']:r for r in packet['views']}
    v=lambda k,t:next(x for x in by[k]['visibility'] if x['target']==t)
    r=lambda k:by[k]['reachability']['state']
    g=lambda k:by[k]['guidance']
    assert len(by)==len(packet['views'])==33
    assert r('C_O0')=='Pass' and v('C_O0','hero')['state']=='Fail'
    assert r('E_O0')=='Fail' and v('E_O0','sun')['state']=='Pass'
    assert r('B_O0')=='Pass' and v('B_O0','sun')['state']=='Pass'
    assert r('D_O0')=='Fail' and v('D_O0','hero')['state']=='Pass'
    assert v('K_O0','hero')['state']=='Pass' and v('K_O0','ring')['state']=='Fail'
    assert v('Q_O0','ring')['state']=='Pass'
    assert v('R_Walk12','walker')['state']=='Pass' and 'masked=6' in v('R_Walk12','sun')['reason']
    assert r('W_O0')=='NotApplicable' and v('W_O0','hero')['state']=='NotApplicable'
    assert g('B_O0')['warm_fraction'] is not None and g('E_O0')['warm_fraction'] is not None
    assert g('B_O45')['warm_fraction'] is None
    assert all(x['guidance']['state'] in ('Unknown','NotApplicable') and x['input']['state']=='Unknown' for x in by.values())
    assert by['T_Walk16']['route']=='west' and by['T_Walk19']['route']=='east'
    validator=jsonschema.Draft202012Validator(doc(ASSETS/'review.schema.json'))
    validator.validate(packet)
    # Even a syntactically convenient total would collapse independent axes.
    assert not validator.is_valid(dict(**packet,overall_score=1))
    assert not validator.is_valid(dict(**packet,auto_fix=True))


def main(folder):
    packet=inspect(folder)
    tests(packet)
    (folder/'review_cases.json').write_text(json.dumps(packet,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('REVIEW_OK',len(packet['views']),'snapshots',sum(len(x['visibility']) for x in packet['views']),'target judgements')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True,help='Directory already containing measured tables')
    main(p.parse_args().out)
