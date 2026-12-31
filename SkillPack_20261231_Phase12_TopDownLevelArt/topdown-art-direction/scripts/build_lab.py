"""Build a self-contained data view. All images are relative, no network or web server."""
import argparse
import csv
import json
from pathlib import Path

HOME=Path(__file__).resolve().parents[1]
CONFIG=HOME.parent/'topdown-camera-audit'/'assets'/'mistford.json'


def compile_lab(folder):
    scene=json.loads(CONFIG.read_text(encoding='utf-8'))
    def rows(name):
        with (folder/'data'/(name+'.csv')).open(encoding='utf-8') as f:
            yield from csv.DictReader(f)
    def shot(v,p):
        return v+'_'+p
    views={shot(v,p):{} for v,poses in scene['render_sets'].items() for p in poses}
    for name in ['screen_samples','follow_samples']:
        for r in rows(name):
            key=shot(r['variant'],r['pose'])
            if key not in views or (name=='follow_samples' and not r['pose'].startswith('Walk')):
                continue
            pt=[float(r['px']),float(r['py']),r['state'],r['hit'] or r['hud'],r['cut']]
            views[key].setdefault(r['target'],[]).append(pt)
    for r in rows('ring_rays'):
        key=shot(r['variant'],r['pose'])
        if key in views and r['tick']=='-1':
            views[key].setdefault('ring',[]).append([float(r['px']),float(r['py']),r['state'],r['final_hit'],r['raw_first'] if r['raw_first']!=r['final_hit'] else ''])
    routes={r['variant']+'_'+r['agent']+'_'+r['route']:
            [int(r['end_reached']),float(r['min_section']),int(r['all_nodes_reached'])] for r in rows('traversal')}
    def art(name):
        path=folder/'data'/(name+'.csv')
        return list(rows(name)) if path.is_file() else []
    stress={}
    for r in rows('stress_views'):
        s=stress.setdefault(r['variant'],[0,0,0,0,0])
        n=int(r['clear'])
        s[0]+=1
        s[1]+=int(n==0)
        s[2]+=n
        s[3]+=9
        s[4]+=int(n!=9)
    follow={}
    for r in rows('visibility'):
        if r['target']=='walker' and not r['pose'].startswith('Walk'):
            follow.setdefault(r['variant']+'_'+r['pose'],[None]*20)[int(r['station'])]=int(r['clear'])
    contract=json.loads((HOME.parent/'topdown-layout-contracts'/'assets'/'contract.json').read_text(encoding='utf-8'))
    maps=list(rows('map_projection'))
    truth=[[int(r['mask']),r['start'],r['end'],int(r['reached'])] for r in rows('floor_combinations')]
    assets=json.loads((folder/'data'/'pcg_assets.json').read_text(encoding='utf-8'))
    assert len(assets)==384 and len(truth)==288
    additional={k:[] for k in ('fixed','lead','wide','blend','fit','blend_fork','fit_fork')}
    for r in rows('approach_samples'):
        if r['pose']=='O0' and r['station']=='4' and r['target'] in ('walker','sun','south','threat'):
            additional[r['config']].append([r['target'],float(r['px']),float(r['py']),r['state']])
    for r in rows('framing_center'):
        if r['tick']=='30' or (r['config']=='fit' and r['tick']=='0'):
            key=r['config']+('_fork' if r['tick']=='30' else '')
            additional[key].append([r['target'],float(r['px']),float(r['py']),r['state']])
    assert all(len(v)==36 for v in additional.values())
    sweeps={int(r['pad_px']):[r['width_m'],r['lead_m'],int(r['feasible']),[]] for r in rows('framing_choices')}
    for r in rows('framing_search'):
        if int(r['valid']):
            sweeps[int(r['pad_px'])][3].append([float(r['width_m']),float(r['lead_m'])])
    summary=list(rows('framing_summary'))
    cues={}
    for r in rows('compass_shots'):
        key='_'.join([r['kind'],r['site'],r['yaw']])+('_P' if r['projection']=='P' else '')
        detail=' / '.join(filter(bool,[r['original_blocker'],r['add_blocker'],r['ui']]))
        extra=bool(r['add_blocker'] and not (r['original_blocker'] or r['ui'] or int(r['moving_actor'])))
        cues.setdefault(key,[]).append([r['target'],float(r['u']),float(r['v']),r['state'],detail,int(extra)])
    assert len(cues)==10 and sum(map(len,cues.values()))==716
    turns={}
    reasons={}
    for r in rows('yaw_sweep'):
        key='_'.join([r['pitch'],r['projection'],r['site']])
        seq=turns.setdefault(key,dict(s='',t='',c=[]))
        assert len(seq['s'])==int(r['yaw'])
        seq['s']+=r['sun']
        seq['t']+=r['thin']
        reason=(r['sun_why'],r['thin_why'])
        seq['c'].append(reasons.setdefault(reason,len(reasons)))
    assert len(turns)==54 and all(len(t['s'])==360 for t in turns.values())
    masks=json.loads((folder/'data'/'silhouette_masks.json').read_text(encoding='utf-8'))
    assert len(masks)==31
    data=dict(silMasks=masks,silEdges=list(rows('silhouette_contrast')),silCurve=list(rows('aperture_curve')),
              turns=turns,turnCauses=list(reasons),cues=cues,cueGroups=list(rows('compass_summary')),cueFailures=list(rows('compass_failures')),
              guide=additional,sweeps=sweeps,framings=summary,links=contract['links'],anchors=contract['anchors'],mini=maps,truth=truth,assets=assets,
              walk=scene['walk_rects'],mask=list(rows('candidate_mask')),views=views,poses=scene['poses'],camera=scene['camera'],routes=routes,profiles=scene['profiles'],
              proxy=art('art_proxy'),windows=art('art_windows'),edges=art('art_edges'),stress=stress,follow=follow,stations=scene['follow'])
    assert all(len(points)==(32 if name=='ring' else 9)
               for targets in views.values() for name,points in targets.items())
    assert all(targets or k.startswith('W_') for k,targets in views.items())
    text=(HOME/'assets'/'lab.html').read_text(encoding='utf-8')
    assert text.count('__DATA__')==1
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    (folder/'Lab.html').write_text(text.replace('__DATA__',payload),encoding='utf-8')
    print('LAB',len(views),'images',len(routes),'routes',len(follow),'follow groups')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,required=True)
    compile_lab(p.parse_args().results)
