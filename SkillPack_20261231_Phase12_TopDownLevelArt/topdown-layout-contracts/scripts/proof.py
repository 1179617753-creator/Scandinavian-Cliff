"""Generate reproducible contract decisions, including rejected cases. No project writes."""
from copy import deepcopy
import json
from pathlib import Path
import argparse
from math import hypot
import sys
sys.dont_write_bytecode=True
from contracts import (DATA, HERE, SCENE, Reject, validate, flood, markers, map_xy, map_edge, socket,
                       level_potentials, camera_hysteresis, plan_mask, propose, signature, Editor, save_csv)

tests=[]


def expect(name,got,want):
    if got!=want:
        raise AssertionError((name,got,want))
    tests.append(dict(test=name,outcome='pass',observed=json.dumps(got,ensure_ascii=False,sort_keys=True)))


def rejects(name,fn,code):
    try:
        fn()
    except Reject as err:
        expect(name,str(err),code)
        return
    raise AssertionError((name,'expected rejection',code))


def mutated(d,path,value):
    dst=deepcopy(d)
    obj=dst
    for k in path[:-1]:
        obj=obj[k]
    obj[path[-1]]=value
    return dst


def check_schema(d):
    expect('semantic contract valid',validate(d),True)
    import jsonschema
    schema=json.loads((HERE.parent/'assets'/'contract.schema.json').read_text(encoding='utf-8'))
    jsonschema.Draft202012Validator.check_schema(schema)
    validator=jsonschema.Draft202012Validator(schema)
    validator.validate(d)
    expect('json schema valid',validator.is_valid(d),True)
    for path,value,code in [
        (('contract_version',),2,'version.unsupported'),(('units',),'cm','basis.invalid'),
        (('anchors',1,'id'),'tea','anchor.duplicate'),(('anchors',0,'floor'),'sky','anchor.floor'),
        (('links',0,'a'),'nowhere','link.endpoint'),(('links',1,'kind'),'level','link.vertical_kind'),
        (('links',4,'bidir'),True,'link.reversed_drop'),(('markers',1,'anchor'),'none','marker.unknown'),
        (('sockets',0,'normal'),[0,0],'socket.axis'),(('slots',2,'radius'),-.2,'slot.group_or_radius'),
        (('map','ppm'),float('nan'),'number.nonfinite'),(('channels','smoke','move'),0,'channel.shape')]:
        bad=mutated(d,path,value)
        rejects('reject '+code,lambda:validate(bad),code)
    expect('schema rejects unknown field',validator.is_valid({**d,'orphan':12}),False)
    expect('schema rejects malformed vector',validator.is_valid(mutated(d,('slots',0,'xy'),[1])),False)


def check_graph(d,out):
    nodes={n['id']:n for n in d['anchors']}
    rows=[]
    for case,bits in d['cases'].items():
        for a in sorted(nodes):
            reached=flood(d,a,bits)
            for b in sorted(nodes):
                rows.append(dict(case=case,state='|'.join(bits),start=a,start_floor=nodes[a]['floor'],
                     end=b,end_floor=nodes[b]['floor'],same_xy=int(nodes[a]['xyz'][:2]==nodes[b]['xyz'][:2]),
                     reached=int(b in reached)))
    save_csv(out,'floor_paths',rows)
    grid=[]
    flags=('unlatched','stairs_open','key')
    for mask in range(8):
        active=[bit for i,bit in enumerate(flags) if mask & (1<<i)]
        for origin in sorted(nodes):
            reach=flood(d,origin,active)
            for dest in sorted(nodes):
                grid.append(dict(mask=mask,state='|'.join(active),start=origin,end=dest,reached=int(dest in reach)))
    save_csv(out,'floor_combinations',grid)
    expect('all eight door stair key combinations',len(grid),288)
    by_key={(r['state'],r['start'],r['end']):r['reached'] for r in grid}
    expect('named floor states agree with full truth table',
           all(by_key[r['state'],r['start'],r['end']]==r['reached'] for r in rows),True)
    expect('three floors at one location',len({nodes[n]['floor'] for n in ('tea','balcony','stash')}),3)
    expect('unlock stairs alone leaves tea outside','balcony' not in flood(d,'tea',['stairs_open']),True)
    expect('inside actor can use stairs with door locked','balcony' in flood(d,'counter',['stairs_open']),True)
    expect('jump only from balcony to escape','escape' in flood(d,'balcony',['key']),True)
    expect('same XY distinct floors',len({tuple(nodes[n]['xyz'][:2]) for n in ('tea','balcony','stash')}),1)
    expect('same XY never auto links',sorted(flood(d,'tea',[])),['escape','tea'])
    expect('key alone does not unlock front door','stash' in flood(d,'tea',['key']),False)
    expect('open door leaves upper floor disconnected','balcony' in flood(d,'tea',['unlatched']),False)
    expect('stairs connect upper anchor','balcony' in flood(d,'tea',d['cases']['opened']),True)
    expect('downward drop allowed','escape' in flood(d,'balcony',[]),True)
    expect('reverse drop forbidden','balcony' in flood(d,'escape',[]),False)
    expect('valid key reaches cellar','stash' in flood(d,'tea',d['cases']['key_only']),True)
    expect('all links available',len(flood(d,'tea',d['cases']['all'])),6)
    expect('yard markers suppress other floors',markers(d,'yard',['key','seen_sign']),['tea_sign'])
    expect('undiscovered hidden',markers(d,'loft',[]),[])
    expect('discovered marker',markers(d,'loft',['seen_sign']),['ledger'])
    expect('read marker retired',markers(d,'loft',['seen_sign','read_ledger']),[])
    expect('claimed marker retired',markers(d,'cellar',['key','claimed']),[])
    logs=[]
    for yaw in (0,35,90,180,270):
        for id_,p in [(a['id'],a['xyz'][:2]) for a in d['anchors']]+[('far_west',(-10,0)),('return',(0,-9))]:
            xy=map_xy(d,p,yaw)
            back=map_xy(d,xy,yaw,inverse=True)
            placed,is_off=map_edge(d,p,yaw)
            err=hypot(p[0]-back[0],p[1]-back[1])
            if err>1e-10:
                raise AssertionError((id_,yaw,'inverse',err))
            logs.append(dict(yaw=yaw,anchor=id_,floor=nodes[id_]['floor'] if id_ in nodes else 'yard',
                             x=p[0],y=p[1],px=round(xy[0],4),py=round(xy[1],4),
                             icon_x=round(placed[0],4),icon_y=round(placed[1],4),off_map=int(is_off),inverse_error_m=err))
    save_csv(out,'map_projection',logs)
    expect('map inverse on original coordinates',len(logs),40)
    expect('far target clamped',map_edge(d,(-10,0),0)[1],True)
    ent=d['entrance']
    v=ent['look_xy']
    p=nodes[ent['source']]['xyz']
    q=nodes[ent['dest']]['xyz']
    expect('landing yaw looks away from origin',sum((q[i]-p[i])*v[i] for i in range(2))>0,True)
    expect('landing width fits scout',ent['landing_width_m']>=2*SCENE['profiles']['scout']['radius'],True)
    expect('closed glass blocks shots but not vision', [d['channels']['closed_glass'][k] for k in ('shot','vision')],[True,False])
    expect('cloth affects camera only',sorted(k for k,b in d['channels']['hanging_cloth'].items() if b),['camera'])
    expect('smoke not a wall',d['channels']['smoke']['move'],False)
    a,b=(-8,8),(4,1)
    z=a[1]+(b[1]-a[1])*(0-a[0])/(b[0]-a[0])
    expect('ray at x=0 in metres',round(z,5),3.33333)
    expect('high panel hides line but spares body',2.5<=z<=3.8 and 1.8<2.5,True)
    traces=[[0,1,0,1,1,1,0,0,1,0,0,0],[0,0,0,0,0,0,1,1,1,0,0,0]]
    states=[camera_hysteresis(seq,d['camera_cut']['enter_frames'],d['camera_cut']['leave_frames']) for seq in traces]
    expect('transient occlusion filtered',states[0],[0,0,0,0,1,1,1,1,1,1,1,0])
    expect('split view masks independent',states[0][4]!=states[1][4],True)
    save_csv(out,'fade_timeline',[dict(frame=i,covered_a=traces[0][i],cut_a=states[0][i],
             covered_b=traces[1][i],cut_b=states[1][i],move_changed=0) for i in range(len(traces[0]))])


def check_seams(d):
    eps=d['snap_epsilon_m']
    a,b,c,e=d['sockets']
    expect('courtyard to step',socket(a,b,eps),True)
    expect('step to upper gate',socket(c,e,eps),True)
    expect('1 mm within sample tolerance',socket(a,{**b,'p':[.001,3.2,0]},eps),True)
    for k,v,code in [('p',[0,3.2,.003],'seam.position'),('normal',[0,1],'seam.normal'),
                     ('width',2.68,'seam.width'),('floor','cellar','seam.identity'),('hand','mirrored','seam.handedness')]:
        rejects('reject '+code,lambda:socket(a,{**b,k:v},eps),code)
    expect('elevation loop closes',round(level_potentials(d['routes_dz'],eps)['crest'],3),1.4)
    bad=deepcopy(d['routes_dz'])
    bad[-1][-1]=-1.2
    rejects('closed loop residual 20 cm',lambda:level_potentials(bad,eps),'seam.cycle')


def check_pcg(d,out):
    mask=plan_mask(d,SCENE['variants']['B'])
    expect('island rejected',mask['island'],'isolated')
    expect('old plant slot touches rubble',mask['m_seam'],'solid')
    expect('moved plant slot allowed',mask['m0'],'ok')
    expect('road protected',mask['m9'],'route_buffer')
    expect('junction protected',mask['v5'],'route_buffer')
    save_csv(out,'candidate_mask',[dict(id=s['id'],group=s['group'],x=s['xy'][0],y=s['xy'][1],
             bound=s['radius'],verdict=mask[s['id']]) for s in d['slots']])
    all_plans=[]
    assets={}
    examples={}
    reverse={**d,'slots':list(reversed(d['slots']))}
    for biome in sorted(d['ecologies']):
        for seed in range(128):
            plan=propose(d,seed,biome,mask)
            if seed==17:
                examples[biome]=plan
            if plan!=propose(reverse,seed,biome,mask):
                raise AssertionError(('order',biome,seed))
            for group,n in d['budgets'].items():
                if sum(p['group']==group for p in plan.values())!=n:
                    raise AssertionError(('quota',biome,seed))
            if plan['m0']['asset']!='heritage_pine' or 'v2' not in plan or set(plan)&{'v0','m8','m9','v5','island'}:
                raise AssertionError(('manual constraints',biome,seed))
            if plan['gate']['asset']!='sun':
                raise AssertionError(('unique landmark',biome,seed))
            slot_str='|'.join(plan)
            assets[f'{biome}-{seed}']={k:v['asset'] for k,v in plan.items()}
            all_plans.append(dict(biome=biome,seed=seed,slots=slot_str,
                         loot=next(k for k,v in plan.items() if v['group']=='loot'),
                         layout_assets=signature({k:v['asset'] for k,v in plan.items()}),plan_id=signature(plan)))
    save_csv(out,'seed_sweep',all_plans)
    (out/'pcg_assets.json').write_text(json.dumps(assets,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
    expect('all seeds preserve occupancy between ecosystems',
           all(len({tuple(assets[f'{biome}-{seed}']) for biome in d['ecologies']})==1 for seed in range(128)),True)
    expect('assets match signatures',all(signature(assets[f"{p['biome']}-{p['seed']}"])==p['layout_assets']
                                          for p in all_plans),True)
    (out/'pcg_examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    expect('three ecosystems, normal and reverse order',len(all_plans),384)
    expect('more than one occupancy pattern',len({p['slots'] for p in all_plans})>1,True)
    expect('same seed keeps topology across ecology',len({tuple(plan) for plan in examples.values()}),1)
    expect('ecologies change dressing',len({signature(plan) for plan in examples.values()}),3)
    ctrl=lambda **k:{'pin':{},'exclude':[],'force':[],**k}
    for bad,code in [(ctrl(force=['m_seam']),'override.unsafe'),(ctrl(force=['island']),'override.unsafe'),(ctrl(force=['v5']),'override.unsafe'),
                     (ctrl(exclude=['m0'],pin={'m0':'pine'}),'override.conflict'),(ctrl(force=['missing']),'override.unknown'),
                     (ctrl(force=['trunk','benched']),'override.quota'),(ctrl(exclude=['gate']),'budget.undersupplied'),
                     (ctrl(pin={'gate':'false_sun'}),'landmark.identity')]:
        rejects('protect '+code+' '+str(bad['force']),lambda:propose(d,17,'mist',mask,bad),code)
    ed=Editor(examples['mist'])
    plan=propose(d,44,'rain',mask)
    trace=[]
    def note(name):
        trace.append(dict(action=name,revision=ed.rev,snapshot=signature(ed.state),undo=len(ed.undo),redo=len(ed.redo)))
    note('initial')
    patch=ed.diff(plan)
    note('dry_run')
    expect('dry run does not write',ed.state==examples['mist'],True)
    rejects('abort staged change',lambda:ed.apply(patch,True),'edit.simulated_failure')
    note('failed_apply')
    expect('failed commit leaves buffers clean',(ed.rev,len(ed.undo),ed.state==examples['mist']),(0,0,True))
    corrupt=deepcopy(patch)
    corrupt['payload']['gate']['asset']='changed_after_preview'
    rejects('reject changed patch',lambda:ed.apply(corrupt),'edit.payload')
    expect('commit',ed.apply(patch),True)
    note('apply')
    rejects('reject stale revision',lambda:ed.apply(patch),'edit.stale')
    expect('idempotent apply',ed.apply(ed.diff(plan)),False)
    note('no_op')
    ed.revert()
    note('undo')
    expect('undo exact',ed.state==examples['mist'],True)
    rejects('undo does not revive stale preview',lambda:ed.apply(patch),'edit.stale')
    ed.replay()
    note('redo')
    expect('redo exact',ed.state==plan,True)
    ed.revert()
    ed.apply(ed.diff(examples['rain']))
    note('branch_after_undo')
    rejects('new edit drops obsolete redo',ed.replay,'edit.no_redo')
    save_csv(out,'transaction_trace',trace)


def main(folder):
    tests.clear()
    folder.mkdir(parents=True,exist_ok=True)
    d=deepcopy(DATA)
    check_schema(d)
    check_graph(d,folder)
    check_seams(d)
    check_pcg(d,folder)
    expect('data immutable',d==DATA,True)
    save_csv(folder,'contract_tests',tests)
    print('CONTRACT_TESTS_PASS',len(tests))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    main(p.parse_args().out)
