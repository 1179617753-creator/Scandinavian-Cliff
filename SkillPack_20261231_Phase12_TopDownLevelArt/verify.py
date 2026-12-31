"""Release checks for the original Mistford research pack. Read-only by default."""
import argparse
import ast
from collections import Counter, defaultdict
import csv
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import struct
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'Results'
SRC=ROOT/'topdown-art-direction'/'references'/'Sources.csv'
SCENE=json.loads((ROOT/'topdown-camera-audit'/'assets'/'mistford.json').read_text(encoding='utf-8'))
CLASSES=('clear','solid','hud','back','masked','clip')
COUNT={
 'screen_samples':15552,'follow_samples':22464,'visibility':4224,'camera_checks':216,
 'approach_samples':11520,'approach_views':1280,'approach_summary':160,
 'framing_center':2232,'framing_views':3720,'framing_choices':3,'framing_search':6765,
 'framing_summary':120,'stress_views':2880,'ring_rays':5760,'ring_boundary':180,
 'traversal':144,'resolution':12,'width_slices':4512,'stair_cases':4,'map_projection':40,
 'contract_tests':88,'floor_paths':180,'floor_combinations':288,'seed_sweep':384,
 'transaction_trace':8,'candidate_mask':22,'fade_timeline':12,
 'compass_views':13776,'compass_summary':70,'compass_shots':716,'compass_failures':61,
 'yaw_sweep':19440,'yaw_summary':54,'yaw_intervals':100,'yaw_sampling':5832,'pointer_cases':1872,'silhouette':31,'aperture_curve':242
}
COLOR={'silhouette_contrast':99,'aperture_pixels':12,'art_proxy':27,'art_windows':189,'art_edges':27,'pixel_comparison':9,'combat_track':360,'combat_summary':12}


def rows(f):
    with Path(f).open(encoding='utf-8') as s:
        return list(csv.DictReader(s))


def require(test,context):
    if not test:
        raise ValueError(context)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory():
    all_files=list(ROOT.rglob('*'))
    for p in all_files:
        require(not p.is_symlink(),f'symlink in release {p}')
    return sorted(p for p in all_files if p.is_file() and p.name!='SHA256SUMS')


def integrity():
    lines=[]
    for p in inventory():
        lines.append(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}')
    return '\n'.join(lines)+'\n'


def projection(d):
    raw=d['screen_samples']+d['follow_samples']
    key=lambda r:(r['variant'],r['pose'],r['station'],r['target'])
    groups=defaultdict(list)
    for r in raw:
        groups[key(r)].append(r)
        require(r['state'] in CLASSES,('state',key(r)))
        require(all(math.isfinite(float(r[t])) for t in ('px','py','depth','delta_px')),key(r))
        frame=r['in_view']=='1'
        require(frame==(r['state']!='clip'),('clip',key(r)))
        if r['state']=='clear':
            require(not (r['hit'] or r['hud'] or int(r['back'])),('invalid clear',key(r)))
    expected={key(r):r for r in d['visibility']}
    require(len(expected)==len(groups)==len(d['visibility']),'missing or duplicate groups')
    for k,pts in groups.items():
        require(len(pts)==9 and len({(p['i'],p['j']) for p in pts})==9,('probe grid',k))
        states=Counter(p['state'] for p in pts)
        row=expected[k]
        require(all(int(row[t])==states[t] for t in CLASSES),('state summary',k))
        require(int(row['cut'])==sum(bool(r['cut']) for r in pts),('cut summary',k))
        require(int(row['unobstructed'])==sum(r['in_view']=='1' and not r['hit'] for r in pts),('ray summary',k))
    maximum=max(float(r['delta_px']) for r in raw)
    require(maximum<.002,('projection drift',maximum))
    checks={(r['variant'],r['pose']):r for r in d['camera_checks']}
    ortho=checks['B','O0']
    persp=checks['B','P0']
    require(ortho['ppm_near4']==ortho['ppm_far4']==persp['ppm_pivot'],'pivot')
    require(float(persp['ppm_near4'])>float(persp['ppm_pivot'])>float(persp['ppm_far4']),'depth scaling')
    require(abs(float(persp['axis_drift_px'])-20.394)<.02,'lateral perspective effect')
    def clear(v,p,t,idx=-1):
        return int(expected[v,p,str(idx),t]['clear'])
    require([clear(v,'O0','hero') for v in 'ABCEKQ']==[0,9,0,9,9,9],'hero')
    require([clear(v,'O0','threat') for v in 'BCKQ']==[9,0,0,9],'danger')
    require([clear(v,'Walk12','sun',12) for v in 'BR']==[9,3],'lost landmark')
    require([clear(v,'Walk12Yaw','walker',12) for v in 'BRS']==[1,2,9],'nested blockers')
    counts={}
    for v,n,b in [('B',7166,76),('S',8436,10),('T',8634,0)]:
        sub=[r for r in d['stress_views'] if r['variant']==v]
        require((len(sub),sum(int(r['clear']) for r in sub),sum(r['clear']=='0' for r in sub))==(960,n,b),('stress',v))
        require(all(sum(int(r[t]) for t in CLASSES)==9 for r in sub),('stress totals',v))
        counts[v]=n
    return dict(point_records=len(raw),groups=len(expected),max_delta_px=maximum,stress_clear=counts)


def approach(d):
    keys=lambda r:(r['config'],r['pose'],r['station'],r['target'])
    counts=Counter(keys(r) for r in d['approach_samples'] if r['state']=='clear')
    for r in d['approach_views']:
        require(int(r['clear'])==counts[keys(r)],('approach',keys(r)))
    count=Counter((r['config'],r['tick'],r['target']) for r in d['framing_center'] if r['state']=='clear')
    for r in d['framing_views']:
        if r['pose']=='O0' and float(r['lateral_m'])==0:
            k=r['config'],r['tick'],r['target']
            require(count[k]==int(r['clear']),('frame',k))
    for pad,n in [(0,258),(12,159),(24,79)]:
        sub=[r for r in d['framing_search'] if int(r['pad_px'])==pad]
        feasible=[r for r in sub if r['valid']=='1']
        require(len(sub)==2255 and len(feasible)==n,('screen feasible',pad))
        best=min((float(r['width_m']),float(r['lead_m'])) for r in feasible)
        winner=next(r for r in d['framing_choices'] if int(r['pad_px'])==pad)
        require(best==(float(winner['width_m']),float(winner['lead_m'])),('winner',pad))
    ret={}
    for p,want in [('O0',3348),('O45',3348),('O90',2511),('O180',2325),('P0',3186)]:
        sub=[r for r in d['framing_views'] if r['pose']==p and r['config']=='fit']
        require(sum(int(r['clear']) for r in sub)==want,('off-axis',p))
        require(sum(int(r['n']) for r in sub)==3348,('axis count',p))
        ret[p]=want
    summed=defaultdict(Counter)
    k=lambda r:(r['variant'],r['pose'],r['tick'])
    for r in d['ring_rays']:
        summed[k(r)][r['state']]+=1
    for r in d['ring_boundary']:
        hist=summed[k(r)]
        require(sum(hist.values())==32 and all(hist[t]==int(r[t]) for t in ('clear','solid','clip','hud')),k(r))
    require([summed[(v,p,'-1')]['clear'] for v,p in [('C','O0'),('K','O0'),('Q','O0'),('Q','O45'),('Q','O180')]]==[0,0,32,31,23],'ring')
    return dict(approach_samples=len(d['approach_samples']),parameter_tests=len(d['framing_search']),
                geometry_checks=sum(int(r['n']) for r in d['framing_views']),candidate_clear=ret)


def layout(d,folder):
    cases={(r['variant'],r['agent'],r['route']):r for r in d['traversal']}
    for v,expected in [('A',0),('B',1),('C',1),('D',0),('E',0)]:
        r=cases[v,'scout','main']
        require(int(r['end_reached'])==expected and r['island_standable']=='1' and r['island_reached']=='0',('R',v))
    require([float(cases[v,'scout','main']['min_section']) for v in 'ABE']==[.76,2.78,0.],'pinch')
    require(cases['B','porter','main']['end_reached']=='0','stairs')
    require(all(int(r['exit_reached'])==int(r['variant'] in ('B','C')) for r in d['resolution']),'grid')
    require(all(r['outcome']=='pass' for r in d['contract_tests']),'contract')
    floor={(int(r['mask']),r['start'],r['end']):int(r['reached']) for r in d['floor_combinations']}
    require(len(floor)==288 and floor[0,'tea','balcony']==0 and floor[0,'balcony','escape']==1
            and floor[0,'escape','balcony']==0 and floor[3,'tea','balcony']==1 and floor[5,'tea','stash']==1,'floor')
    require(max(float(r['inverse_error_m']) for r in d['map_projection'])<1e-10,'map reverse')
    require(all(r['move_changed']=='0' for r in d['fade_timeline']),'visibility affected movement')
    seeds=d['seed_sweep']
    pcg=json.loads((folder/'pcg_assets.json').read_text(encoding='utf-8'))
    for row in seeds:
        values=pcg[row['biome']+'-'+row['seed']]
        require('|'.join(sorted(values))==row['slots'],'slot identity')
        require(values.get('m0')=='heritage_pine' and 'v2' in values and 'v0' not in values and 'island' not in values,'overrides')
    examples=json.loads((folder/'pcg_examples.json').read_text(encoding='utf-8'))
    require(set(examples)=={'drought','rain','mist'},'biomes')
    for biome,values in examples.items():
        require({slot:row['asset'] for slot,row in values.items()}==pcg[biome+'-17'],('pcg example',biome))
    nums=[len({r[k] for r in seeds}) for k in ('slots','layout_assets','plan_id')]
    require(nums==[96,382,384],'asset diversity')
    return dict(routes=len(cases),floor_pairs=len(floor),assertions=len(d['contract_tests']),occupancy_sets=nums[0],asset_sets=nums[1],plans=nums[2])


def silhouettes(d,folder):
    data=json.loads((folder/'silhouette_masks.json').read_text(encoding='utf-8'))
    base={r['view']:r for r in d['silhouette']}
    expected={v+'_'+k for v,poses in SCENE['render_sets'].items() if v!='W' for k in poses}
    require(set(data)==set(base)==expected and len(data)==31,'silhouette coverage')
    split={view:[] for view in ['K_O0','K_O45']}
    for r in d['aperture_curve']:
        split[r['view']].append(r)
    total=0
    for name,m in data.items():
        row=base[name]
        w,h=m['res']
        u,v=m['center']
        a,b,r=m['second']
        cells={}
        for y,l,k,part,state in m['runs']:
            require(0<=y<h and 0<=l<=k<w and part in (0,1) and state in (0,1,2,3),'bad mask run')
            for x in range(l,k+1):
                require((x,y) not in cells,'overlapping runs')
                cells[x,y]=(part,state)
        counts=Counter(p[0] for p in cells.values())
        raw=Counter(s for _,s in cells.values())
        require([raw[i] for i in range(4)]==[int(row[k]) for k in ['native','removable','fixed','hud']],name)
        require((counts[0],counts[1],len(cells))==tuple(int(row[k]) for k in ['body','foot','total']),name)
        total+=len(cells)
        def recheck(q,cm):
            z=m['ppm']*(cm/100)
            active=Counter()
            for (i,j),(part,state) in cells.items():
                if state==0 or (state==1 and (math.hypot(i+.5-u,j+.5-v)<z or math.hypot(i+.5-a,j+.5-b)<r)):
                    active[part]+=1
            require([active[0],active[1]]==[int(q[k]) for k in ('body_visible','foot_visible')],(name,cm))
            for k,part in [('body',0),('foot',1)]:
                require(abs(float(q[k+'_rate'])-active[part]/counts[part])<1e-7,(name,k,cm))
            if 'samples' in m:
                require(sum(math.hypot(i-u,j-v)<z for i,j in m['samples'])==int(q['nine']),(name,'nine',cm))
        recheck(row,94)
        for q in split.get(name,[]):
            recheck(q,int(q['radius_cm']))
    require(total==127223,'mask domain')
    first={}
    for view,table in split.items():
        require([int(r['radius_cm']) for r in table]==list(range(121)),'mask radius step')
        final=table[-1]
        first[view]=[]
        for k,p in [('nine','9'),('body_visible',final['body']),('foot_visible',final['foot'])]:
            values=[int(r[k]) for r in table]
            require(values==sorted(values),'non-monotone threshold curve')
            first[view].append(values.index(int(p)))
    require(first=={'K_O0':[47,78,100],'K_O45':[47,83,100]},'aperture first full')
    require(split['K_O0'][47]['body_visible']=='1362' and split['K_O0'][47]['foot_visible']=='5','small hole')
    require(base['S_Walk19']['nine']=='0' and base['S_Walk19']['body_visible']=='808','partial body')
    return dict(views=len(data),sampled_centres=total,first_full_cm=first)


def silhouette_color(d):
    paired={(r['frame'],int(r['offset'])):r for r in d['silhouette_contrast']}
    expected={r['view'] for r in d['silhouette']}|{'K_O0_047','K_O45_047'}
    require(set(paired)=={(k,n) for k in expected for n in (1,2,4)},'edge cases')
    for (name,k),r in paired.items():
        require(int(r['separation_px'])==2*k-1 and bool(int(r['pairs']))==bool(r['median_abs_y']),'no invented color')
        if r['median_abs_y']:
            require(0<=float(r['q10_abs_y'])<=float(r['median_abs_y'])<=float(r['q90_abs_y'])<=1,'edge percentiles')
    for k in [1,2,4]:
        require({n:v for n,v in paired['B_O0',k].items() if n!='frame'}==
                {n:v for n,v in paired['E_O0',k].items() if n!='frame'},'edge B/E')
    sample={(r['view'],r['scope']):r for r in d['aperture_pixels']}
    for name in ['K_O0','K_O45']:
        r47,r94=[next(r for r in d['aperture_curve'] if r['view']==name and int(r['radius_cm'])==c) for c in (47,94)]
        require(int(sample[name,'body_retained']['n'])==int(r47['body_visible']),'body retained')
        for k in ('body','foot'):
            require(int(sample[name,k+'_removed']['n'])==int(r94[k+'_visible'])-int(r47[k+'_visible']),'removed centres')
        require(float(sample[name,'annulus']['mean_abs_code'])>float(sample[name,'outer']['mean_abs_code']),'aperture effect')
    return dict(rendered_samples=len(expected),edge_windows=len(paired),crosschecks=len(sample))


def pointers(d):
    records=d['pointer_cases']
    frozen={(r['variant']+'_'+r['pose'],r['target']):r for r in d['visibility'] if r['station']=='-1'}
    centres={(r['variant']+'_'+r['pose'],r['target']):r for r in d['screen_samples'] if r['i']==r['j']=='0'}
    owners=dict(hero='hero',sun='sun',chest='chest',bridge='bridge',east='east',pinch='neck',south='south',threat='threat')
    idx={(r['view'],r['agent'],r['site'],r['policy']):r for r in records}
    require(len(idx)==len(records)==1872,'pointer duplicate or missing test')
    views={k[0] for k in idx}
    require(len(views)==18 and len({k[2] for k in idx})==13,'pointer domain')
    detours=lost=0
    for k,r in idx.items():
        require(k[1] in SCENE['profiles'] and k[3] in ('solid','cut'),'unknown pointer input')
        require(r['execution']=='Unknown','proxy permission inferred')
        target=owners.get(k[2])
        if target:
            probe=centres[k[0],target]
            require(r['v_center']==probe['state'] and r['v_clear']==frozen[k[0],target]['clear'],'V mismatch')
            require(max(abs(float(probe[f])-float(r[f])) for f in ['px','py'])<.003,'pointer projection mismatch')
        else:
            require(r['v_center']==r['v_clear']=='','invented visibility')
        a,b=r['plain'],r['avoid']
        if b.isdecimal():
            require(a.isdecimal() and int(b)>=int(a),'avoidance improved an unconstrained shortest path')
            detours+=int(b)>int(a)
        else:
            require(b in ('none','invalid','disconnected'),'walk code')
            lost+=a.isdecimal() and b=='disconnected'
        if k[3]=='solid':
            cut=idx[k[:3]+('cut',)]
            require(r['first']==cut['first'],'policy changed first proxy')
            if r['pick']!=cut['pick']:
                require(r['first']==cut['skip']=='canopy' and r['pick']=='block.canopy','arbitrary pass-through')
    def case(view,site,agent='scout',policy='cut'):
        r=idx[view,agent,site,policy]
        return r['pick'],r['plain'],r['avoid']
    require(case('K_O0','hero',policy='solid')==('block.canopy','none','none'),'K blocked')
    require(case('K_O0','hero')==('hero','0','0'),'K cut')
    require(case('B_O0','sun')==('sun','101','101') and case('E_O0','sun')==('sun','disconnected','disconnected'),'B/E')
    require(case('Q_O0','threat')==('floor.plaza','36','disconnected'),'Q safe walk')
    require(case('B_O0','pinch','cart')==('floor.north','33','35'),'clearance detour')
    require(case('B_O0','chest','cart')==('chest','invalid','invalid'),'no interaction floor space')
    require((detours,lost)==(26,165),'risk cases changed')
    return dict(cases=len(records),views=len(views),longer_with_avoidance=detours,no_safe_path=lost)


def compass(d):
    kinds=dict(base=[],paving=['paving'],crown=['crown'],west=['west'],east=['east'],pair=['west','east'],thin=['thin'])
    keys=('profile','projection','yaw','site')
    outcomes=defaultdict(dict)
    for row in d['compass_views']:
        key=tuple(row[x] for x in keys)
        name=row['kind']
        require(name in kinds and name not in outcomes[key],('duplicate compass trial',key,name))
        outcomes[key][name]=row
        require(int(row['best'])==max(int(row[k]) for k in ['sun',*kinds[name]]),('cue max',key))
        require(int(row['best_no_actor'])==max(int(row[k])+int(row[k+'_actor']) for k in ['sun',*kinds[name]]),('exclude actor',key))
        require((row['any_full']=='1')==(row['best']=='9'),('criterion',key))
        for c in kinds[name]:
            require(sum(int(row[c+suffix]) for suffix in ('','_actor','_clip','_solid','_back','_hud'))==9,('cue sum',key,c))
    require(len(outcomes)==1968,'compass coverage')
    grouped=defaultdict(list)
    for key,values in outcomes.items():
        require(set(values)==set(kinds),('missing scheme',key))
        for name,row in values.items():
            grouped[(key[0],key[1],name)].append(row)
            for target in ['walker','neck','ring','sun']:
                require(int(row[target])+int(row[target+'_lost'])==int(values['base'][target]),('loss',key,name,target))
            require(int(row['new_full'])==(row['any_full']=='1' and values['base']['sun']!='9'),('gain',key,name))
    stats={}
    for s in d['compass_summary']:
        k=s['profile'],s['projection'],s['kind']
        members=grouped[k]
        require(k not in stats and len(members)==int(s['n'])==(192 if k[0].startswith('tilt') else 200),('sweep',k))
        stats[k]=s
        n=lambda field:sum(int(r[field]) for r in members)
        require(n('any_full')==int(s['full']) and n('new_full')==int(s['additions']),('sweep full',k))
        require(int(s['full'])+int(s['partial'])+int(s['absent'])==len(members),('sweep parts',k))
        require(sum(int(r['best'])>=5 for r in members)==int(s['at_least_five']),('sweep five',k))
        require(sum(int(r['best'])>=1 for r in members)==int(s['at_least_one']),('sweep any',k))
        require(sum(r['best_no_actor']=='9' for r in members)==int(s['without_actor']),('no actor',k))
        for t in ['walker','neck','ring','sun']:
            require(n(t+'_lost')==int(s[t+'_lost']),('loss sum',t))
    require([int(stats['fit','O',k]['full']) for k in kinds]==[75,155,200,200,175,200,200],'orthographic exposure')
    require(int(stats['fit','O','paving']['without_actor'])==175,'character blocking floor')
    require([int(stats['fit','P',k]['ring_lost']) for k in ['east','west','pair','thin']]==[0,14,14,0],'added occlusion')
    require([int(stats[c,p,'thin']['full']) for c in ['tilt38','tilt58'] for p in ('O','P')]==[168,155,192,192],'holdout')
    failures={tuple(r[t] for t in keys):r for r in d['compass_failures']}
    require(set(failures)=={k for k,v in outcomes.items() if v['thin']['best']!='9'},'failure witness')
    require(Counter(t['thin_reasons'] for t in failures.values() if t['projection']=='P')==dict(gate=24,bamboo=13),'witness reasons')
    shotgroups=defaultdict(list)
    for r in d['compass_shots']:
        k='fit',r['projection'],r['yaw'],r['site']
        shotgroups[(k,r['kind'],r['target'])].append(r)
    unique=set()
    for (key,kind,target),items in shotgroups.items():
        unique.add((key,kind))
        require({int(r['sample']) for r in items}==set(range(32 if target=='ring' else 9)),('missing point',key,kind,target))
        require(sum(r['state']=='clear' for r in items)==int(outcomes[key][kind][target]),('shot tally',key,kind,target))
    require(len(unique)==10,'landmark renders')
    return dict(camera_sites=len(outcomes),schemes=len(kinds),rendered_frame_probes=len(d['compass_shots']),
                views=len(d['compass_views']),heldout_thin_failures=len(failures))


def angular(d):
    key=lambda r:(r['pitch'],r['projection'],r['site'])
    grouped=defaultdict(dict)
    trial={(r['projection'],r['site'],int(r['yaw'])):r for r in d['compass_views']
           if r['profile']=='fit' and r['kind']=='thin'}
    common=0
    for r in d['yaw_sweep']:
        g=grouped[key(r)]
        a=int(r['yaw'])
        require(0<=a<360 and a not in g,('yaw index',key(r),a))
        require(int(r['best'])==max(int(r['sun']),int(r['thin'])),('combined cue',key(r)))
        for t in ['sun','thin']:
            blocked=sum(int(s.split('=')[1]) for s in r[t+'_why'].split('|') if s)
            require(int(r[t])+blocked==9,('angle reasons',t,key(r)))
        if r['pitch']=='48' and a%45==0:
            older=trial[(r['projection'],r['site'],a)]
            require(all(older[k]==r[k] for k in ['best','sun','thin']),('common angle',key(r),a))
            common+=1
        g[a]=int(r['best'])
    require(len(grouped)==54 and all(len(g)==360 for g in grouped.values()) and common==144,'turn matrix')
    arcs=defaultdict(list)
    for r in d['yaw_intervals']:
        start=int(r['start_deg'])
        n=int(r['n'])
        keys=[(start+i)%360 for i in range(n)]
        require(keys[-1]==int(r['last_deg']) and (r['wraps']=='1')==(start+n>360),'circular angle')
        g=grouped[key(r)]
        require(min(g[i] for i in keys)==int(r['min_clear']) and sum(g[i]==0 for i in keys)==int(r['blind']),'interval values')
        require(n==360 or g[(start-1)%360]==g[(start+n)%360]==9,'non-maximal interval')
        arcs[key(r)].append(keys)
    for r in d['yaw_summary']:
        g=grouped[key(r)]
        runs=arcs[key(r)]
        require(len(runs)==int(r['runs']) and max(map(len,runs),default=0)==int(r['longest']),'interval count')
        require(sorted(i for run in runs for i in run)==sorted(i for i in g if g[i]<9),'missing/overlapping interval')
        require(sum(n==9 for n in g.values())==int(r['full']) and sum(n==0 for n in g.values())==int(r['blind']),'turn summary')
        require(int(r['full'])+int(r['partial'])+int(r['blind'])==360 and float(r['max_delta_px'])<.002,'turn total')
    faults=Counter()
    seen=set()
    for r in d['yaw_sampling']:
        g=grouped[key(r)]
        step=int(r['step_deg'])
        offset=int(r['offset_deg'])
        ident=(key(r),step,offset)
        require(0<=offset<step and step in (45,30,15,10,5,2,1) and ident not in seen,'offset')
        seen.add(ident)
        sub=[g[i] for i in range(offset,360,step)]
        n=sum(v<9 for v in g.values())
        misses=sum(v<9 for v in sub)
        false_pass=n>0 and misses==0
        require(int(r['reference_fail'])==n and int(r['sampled'])==len(sub) and int(r['sampled_fail'])==misses,('phase',key(r)))
        require(int(r['false_pass'])==false_pass and abs(float(r['rate_error_pp'])-100*(misses/len(sub)-n/360))<.000006,'rate')
        if false_pass:
            faults[step]+=1
    require([faults[k] for k in (45,30,15,10,5,2,1)]==[349,199,58,17,3,1,0],'miss counts')
    require([len(v) for v in arcs['48','O','X0']]==[1,1,9],'narrow arc')
    return dict(cameras=len(d['yaw_sweep']),probes=18*len(d['yaw_sweep']),overlap_checks=common,
                intervals=len(d['yaw_intervals']),reference_groups_with_failures=sum(bool(t) for t in arcs.values()),
                step45_missed_group_offsets=faults[45])


def appearance(d,folder):
    from PIL import Image
    import numpy as np
    shots={f'{k}_{p}':tuple(SCENE['poses'][p].get('resolution',SCENE['camera']['resolution']))
           for k,poses in SCENE['render_sets'].items() for p in poses}
    more={k:(1440,810) for k in ('B_fixed','B_lead','B_wide','B_blend','B_fit','B_blend_fork','B_fit_fork')}
    marks={'_'.join([r['kind'],r['site'],r['yaw']])+('_P' if r['projection']=='P' else ''):(1440,810)
           for r in d['compass_shots']}
    small={k:(1440,810) for k in ('K_O0_047','K_O45_047')}
    for name,checks in [('views',shots),('guidance',more),('compass',marks),('aperture',small)]:
        root=folder.parent/name
        require({f.stem for f in root.glob('*.png')}==set(checks),('render_set',name))
        for k,size in checks.items():
            with Image.open(root/(k+'.png')) as img:
                require(img.size==size and img.mode=='RGB',('image geometry',k,img.size))
                img.verify()
    pixels={}
    for k in ['B','E']:
        with Image.open(folder.parent/'views'/(k+'_O0.png')) as img:
            pixels[k]=np.asarray(img)
    true_changed=int(np.any(pixels['B']!=pixels['E'],axis=2).sum())
    r=next(r for r in d['pixel_comparison'] if r['variant']=='E')
    require(true_changed==int(r['changed_px']),'pixel control')
    for r in d['art_proxy']:
        sub=[q for q in d['art_windows'] if q['variant']==r['variant'] and q['r_px']==r['r_px']]
        require(len(sub)==7 and len({t['window'] for t in sub})==7,'missing window')
        value=float(next(t['warm'] for t in sub if t['window']=='sun'))/sum(float(t['warm']) for t in sub)
        require(abs(value-float(r['gate_fraction']))<1e-5,('fraction',r))
    q={r['track']:r for r in d['combat_summary'] if r['variant']=='Q'}
    require(int(q['late']['missed_damage_ticks'])==3 and int(q['loot_first']['priority_errors'])==11,'combat')
    require(abs(float(q['late']['mean_active_iou'])-.36159)<1e-5,'combat IoU')
    from jsonschema import Draft202012Validator
    schema=ROOT/'topdown-layout-contracts'/'assets'/'review.schema.json'
    packet=json.loads((folder/'review_cases.json').read_text(encoding='utf-8'))
    Draft202012Validator(json.loads(schema.read_text(encoding='utf-8'))).validate(packet)
    require({r['id'] for r in packet['views']}==set(shots),'snapshot coverage')
    return dict(original_png=len(shots)+len(more)+len(marks)+len(small),B_E_different_pixels=true_changed,review_views=len(packet['views']))


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files=[]
        self.links=[]
    def handle_starttag(self,tag,attrs):
        val=dict(attrs)
        if 'src' in val:
            self.files.append(val['src'])
        if tag=='image' and 'href' in val:
            self.files.append(val['href'])
        if tag=='a' and 'href' in val:
            self.links.append(val['href'])


def close_link(file,href):
    parsed=urlsplit(href)
    if parsed.scheme=='https':
        require(parsed.netloc and not parsed.username and not parsed.password,'source URL')
        return
    require(not parsed.scheme and not parsed.netloc,(file.name,href))
    t=(file.parent/unquote(parsed.path)).resolve() if parsed.path else file
    require(t.is_relative_to(ROOT) and t.is_file(),('missing local reference',file,href))


def references(building=False):
    items=rows(SRC)
    sources={r['id']:r for r in items}
    require(len(sources)==len(items)==78 and len({t['url'] for t in items})==77,'citation count')
    require(Counter(t['evidence'][0] for t in items)==dict(D=56,I=5,P=9,V=8),'evidence mix')
    for t in items:
        require(all(t[k].strip() for k in t if k!='companion_url'),('source fields',t['id']))
        close_link(SRC,t['url'])
        if t['companion_url']:
            close_link(SRC,t['companion_url'])
    all_files=inventory()
    for p in all_files:
        require(p.suffix.lower() in {'.md','.html','.csv','.json','.py','.png','.pdf','.svg','.css','.txt','.blend'},('file type',p))
        if p.suffix=='.blend':
            require(p==OUT/'Mistford.blend' and p.read_bytes().startswith(b'BLENDER'),('scene',p.name))
        if p.suffix=='.py':
            ast.parse(p.read_text(encoding='utf-8'))
        if p.suffix=='.json':
            json.loads(p.read_text(encoding='utf-8'))
        if p.suffix=='.svg':
            ET.parse(p)
        if p.suffix=='.md':
            body=p.read_text(encoding='utf-8')
            require(not re.search(r'\{\{[A-Z0-9]+\}\}',body),('source alias left',p.name))
            for href in re.findall(r'\]\(([^)\s]+)\)',body):
                if building and (p.parent/href).resolve()==OUT/'verification.json':
                    continue
                close_link(p,href)
            for label,href in re.findall(r'^\[([A-Z0-9]+)\]:\s*(\S+)',body,flags=re.M):
                require(label in sources and sources[label]['url']==href,('citation mismatch',p,label))
        if p.suffix=='.png':
            require(p.parent in [OUT/'views',OUT/'guidance',OUT/'compass',OUT/'aperture'],('untracked image folder',p))
        require(not p.name.startswith('.') and '__pycache__' not in p.parts,('hidden file',p))
    for path in [OUT/'Picking.html',OUT/'Lab.html',OUT/'report'/'Mistford.html']:
        body=path.read_text(encoding='utf-8')
        require(not any(x in body for x in ['__DATA__','__PICK_JSON__','__PIXEL__','__COUNT__','预检占位','待测','待装配']),('unfinished page',path))
        ref=Refs()
        ref.feed(body)
        for href in ref.files+ref.links:
            close_link(path,href)
        require(all(not urlsplit(href).scheme for href in ref.files),('remote resource',path))
        if path.stem=='Mistford':
            ids=re.findall(r'<a [^>]*>([A-Z0-9]+)</a>',body)
            require(len(ids)==len(ref.links) and set(ids)==set(sources),'report coverage')
            require(all(href==sources[k]['url'] for href,k in zip(ref.links,ids)), 'report hyperlink')
            nlinks=len(ids)
    return dict(entries=len(items),distinct_urls=len({s['url'] for s in items}),references=nlinks)


def pdf():
    import fitz
    p=OUT/'report'/'Mistford.pdf'
    doc=fitz.open(p)
    urls=[link.get('uri','') for page in doc for link in page.get_links()]
    text='\n'.join(page.get_text() for page in doc)
    require(len(doc)==56 and len(urls)==110 and len(doc.get_toc())>=56,('PDF contents',len(doc),len(urls)))
    require(all(u.startswith('https://') for u in urls),'non-public PDF link')
    body=Refs()
    body.feed((OUT/'report'/'Mistford.html').read_text(encoding='utf-8'))
    require(Counter(unquote(u) for u in body.links)==Counter(unquote(u) for u in urls),'PDF source list differs from HTML')
    require('雾渡关' in text and '三条进入研究包的路径' in text and '预检占位' not in text and '待测' not in text,'PDF text')
    require(all(len(page.get_text().strip())>30 for page in doc),'empty page')
    return dict(pages=len(doc),clickable_references=len(urls),bookmarks=len(doc.get_toc()))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--geometry',action='store_true',help='Only projection, path, floor and placement tests')
    p.add_argument('--results',type=Path,default=OUT,help='Optional replay results for geometry-only validation')
    p.add_argument('--write-record',action='store_true',help='Release builder only. Refresh report and file hashes.')
    p.add_argument('--hash-only',action='store_true',help='Check the package with Python standard library only')
    args=p.parse_args()
    manifest=ROOT/'SHA256SUMS'
    if args.hash_only:
        require(integrity()==manifest.read_text(encoding='utf-8'),'SHA256SUMS mismatch')
        print('HASH_OK',len(inventory()),'files')
        return
    require(args.geometry or args.results.resolve()==OUT,'Document checks require the published Results')
    folder=args.results.resolve()/'data'
    expected=COUNT if args.geometry else {**COUNT,**COLOR}
    d={k:rows(folder/(k+'.csv')) for k in expected}
    for k,n in expected.items():
        require(len(d[k])==n,(k,len(d[k]),n))
    report=dict(projection=projection(d),framing=approach(d),compass=compass(d),rotation=angular(d),layout=layout(d,folder),pointer=pointers(d),silhouette=silhouettes(d,folder))
    if not args.geometry:
        report.update(appearance=appearance(d,folder),edge=silhouette_color(d),sources=references(args.write_record),pdf=pdf())
        if args.write_record:
            (OUT/'verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
            manifest.write_text(integrity(),encoding='utf-8')
        else:
            require(report==json.loads((OUT/'verification.json').read_text(encoding='utf-8')),'reported metrics do not match')
        require((OUT/'verification.json').is_file(),'missing validation record')
        require(manifest.read_text(encoding='utf-8')==integrity(),'manifest mismatch')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    print('VERIFIED',len(expected),'tables')


if __name__=='__main__':
    main()
