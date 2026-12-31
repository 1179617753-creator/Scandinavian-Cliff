"""Executable editor contracts. All thresholds refer to the original Mistford fixture."""
import argparse
from collections import defaultdict, deque
from copy import deepcopy
import csv
import hashlib
import json
from math import sin, cos, radians, hypot, isfinite
from pathlib import Path
import sys

sys.dont_write_bytecode=True
from navigation import grid_flood, SCENE, RECTS, gap_sq, obstacles, save_csv

HERE=Path(__file__).resolve().parent
DATA=json.loads((HERE.parent/'assets'/'contract.json').read_text(encoding='utf-8'))


class Reject(ValueError):
    """An explicit design diagnostic. Not an Unreal Engine exception."""


def require(test,msg):
    if not test:
        raise Reject(msg)


def unique(rows,domain):
    ids=[r['id'] for r in rows]
    require(len(ids)==len(set(ids)) and all(ids),domain+'.duplicate')
    return {row['id']:row for row in rows}


def finite(d):
    if isinstance(d,dict):
        for v in d.values():
            finite(v)
    elif isinstance(d,list):
        for v in d:
            finite(v)
    elif isinstance(d,float):
        require(isfinite(d),'number.nonfinite')


def validate(d):
    require(d['contract_version']==1,'version.unsupported')
    require(d['axis']==['east','north','up'] and d['units']=='m','basis.invalid')
    finite(d)
    floors=d['floors']
    require(len(set(floors))==len(floors),'floor.duplicate')
    nodes=unique(d['anchors'],'anchor')
    unique(d['links'],'link')
    unique(d['markers'],'marker')
    unique(d['sockets'],'socket')
    unique(d['slots'],'slot')
    for a in nodes.values():
        require(a['floor'] in floors,'anchor.floor')
        require(len(a['xyz'])==3,'anchor.position')
    states={s for group in d['cases'].values() for s in group}
    for edge in d['links']:
        require(edge['a'] in nodes and edge['b'] in nodes,'link.endpoint')
        require(not edge['state'] or edge['state'] in states,'link.unreachable_state')
        a,b=nodes[edge['a']],nodes[edge['b']]
        if a['floor']!=b['floor']:
            require(edge['kind'] in ('steps','fall','portal'),'link.vertical_kind')
        if edge['kind']=='fall':
            require(not edge['bidir'] and a['xyz'][2]>b['xyz'][2],'link.reversed_drop')
    for m in d['markers']:
        require(m['anchor'] in nodes,'marker.unknown')
    for s in d['slots']:
        require(s['group'] in d['budgets'] and s['radius']>0,'slot.group_or_radius')
    for s in d['sockets']:
        require(s['floor'] in floors and s['width']>0,'socket.floor_or_width')
        require(tuple(s['normal']) in [(0,1),(0,-1),(-1,0),(1,0)],'socket.axis')
    for ch in d['channels'].values():
        require(set(ch)=={'vision','camera','click','move','shot'} and
                all(type(v)==bool for v in ch.values()),'channel.shape')
    require(d['map']['ppm']>0 and d['snap_epsilon_m']>=0,'positive.scale')
    return True


def flood(d,start,active):
    adj=defaultdict(list)
    require(start in {a['id'] for a in d['anchors']},'start.missing')
    for edge in d['links']:
        if edge['state'] and edge['state'] not in active:
            continue
        adj[edge['a']].append(edge['b'])
        if edge['bidir']:
            adj[edge['b']].append(edge['a'])
    todo=deque([start])
    seen={start}
    while todo:
        a=todo.popleft()
        for b in sorted(adj[a]):
            if b not in seen:
                seen.add(b)
                todo.append(b)
    return seen


def markers(d,floor,bits):
    nodes=unique(d['anchors'],'anchor')
    return [m['id'] for m in d['markers'] if nodes[m['anchor']]['floor']==floor
            and (not m['required'] or m['required'] in bits)
            and (not m['retire'] or m['retire'] not in bits)]


def map_xy(d,xy,yaw,inverse=False):
    """World metres to top-left pixel map. Invert only with a separate explicit floor."""
    m=d['map']
    l,t,w,h=m['rect']
    ox,oy=m['origin']
    scale=m['ppm']
    a=radians(yaw)
    c,s=cos(a),sin(a)
    x,y=xy
    if inverse:
        u,v=(x-l-w/2)/scale,-(y-t-h/2)/scale
        return ox+c*u-s*v,oy+s*u+c*v
    u,v=x-ox,y-oy
    return l+w/2+scale*(c*u+s*v),t+h/2-scale*(-s*u+c*v)


def map_edge(d,xy,yaw):
    """Return the edge-clamped marker without mutating true world coordinates."""
    m=d['map']
    l,t,w,h=m['rect']
    x,y=map_xy(d,xy,yaw)
    offset=(x-l-w*.5,y-t-h*.5)
    scales=[1.0]
    for v,b in zip(offset,(w,h)):
        if abs(v)>1e-8:
            scales.append((b*.5-m['padding_px'])/abs(v))
    k=min(scales)
    return (l+w*.5+k*offset[0],t+h*.5+k*offset[1]),k<1


def socket(a,b,eps):
    require(a['kind']==b['kind'] and a['floor']==b['floor'],'seam.identity')
    require(a['hand']==b['hand'],'seam.handedness')
    require(all(x==-y for x,y in zip(a['normal'],b['normal'])),'seam.normal')
    require(abs(a['width']-b['width'])<=eps,'seam.width')
    require(hypot(*(x-y for x,y in zip(a['p'],b['p'])))<=eps,'seam.position')
    return True


def level_potentials(edges,eps):
    """Signed elevation constraints must agree along every closed path."""
    adj=defaultdict(list)
    for a,b,dz in edges:
        adj[a].append((b,dz))
        adj[b].append((a,-dz))
    z={}
    for start in sorted(adj):
        if start in z:
            continue
        z[start]=0
        todo=deque([start])
        while todo:
            u=todo.popleft()
            for v,dz in adj[u]:
                if v in z:
                    require(abs(z[u]+dz-z[v])<=eps,'seam.cycle')
                else:
                    z[v]=z[u]+dz
                    todo.append(v)
    return z


def camera_hysteresis(sequence,enter,leave):
    """One state machine per (view, occluder), independent of movement and clicking."""
    visible=False
    n=0
    out=[]
    for covered in sequence:
        if bool(covered)!=visible:
            n+=1
            if n>=(leave if visible else enter):
                visible=not visible
                n=0
        else:
            n=0
        out.append(int(visible))
    return out


def key(seed,domain,identity):
    msg=f'{seed}|{domain}|{identity}'.encode('utf-8')
    return int.from_bytes(hashlib.blake2s(msg,digest_size=8).digest(),'big')


def plan_mask(d,flags,agent='scout'):
    """Freeze layout reads before iterating seeds. Keep failure reasons for every candidate."""
    field,hops,_=grid_flood(SCENE['profiles'][agent],flags,SCENE['grid'])
    solids=obstacles(flags)
    mask={}
    for s in d['slots']:
        x,y=s['xy']
        if s['group']=='landmark':
            reason='authored_anchor'
        elif s['group']=='loot':
            q=tuple(round(v/SCENE['grid']) for v in (x,y))
            reason='outside' if q not in field else 'isolated' if q not in hops else 'ok'
        elif any(gap_sq(x,y,r)<(s['radius']+d['minimum_edge_gap_m'])**2 for r in RECTS.values()):
            reason='route_buffer'
        elif any(gap_sq(x,y,b['rect'])<s['radius']**2 for b in solids):
            reason='solid'
        else:
            reason='ok'
        mask[s['id']]=reason
    return mask


def propose(d,seed,biome,mask,overrides=None):
    """Choose a reversible slot plan, not a live project write."""
    require(biome in d['ecologies'],'biome.unknown')
    pool=d['ecologies'][biome]
    slots=unique(d['slots'],'slot')
    ctrl=d['overrides'] if overrides is None else overrides
    pins=ctrl['pin']
    positive=set(pins)|set(ctrl['force'])
    exclude=set(ctrl['exclude'])
    require((positive|exclude)<=set(slots),'override.unknown')
    require(not positive&exclude,'override.conflict')
    accepted={'ok','authored_anchor'}
    require(all(mask[s] in accepted for s in positive),'override.unsafe')
    chosen={}
    for group,limit in sorted(d['budgets'].items()):
        eligible=[s for s in slots if slots[s]['group']==group and s not in exclude and mask[s] in accepted]
        fixed=sorted(positive.intersection(eligible))
        require(len(fixed)<=limit,'override.quota')
        preferred=sorted(set(eligible)-positive,key=lambda s:(key(seed,'priority/'+group,s),s))
        selected=fixed+preferred[:limit-len(fixed)]
        require(len(selected)==limit,'budget.undersupplied')
        for sid in selected:
            row=slots[sid]
            opts={'plant':pool['plants'],'prop':pool['dressing'],'loot':['sealed_box'],'landmark':['sun']}[group]
            asset=pins.get(sid,row['asset'] or opts[key(seed,'asset',sid)%len(opts)])
            if group=='landmark':
                require(asset=='sun','landmark.identity')
            chosen[sid]={'asset':asset,'xy':list(row['xy']),'group':group,'pinned':sid in pins,
                         'forced':sid in ctrl['force'],'slot_seed':key(seed,'pcg',sid)&0x7fffffff}
    for a in chosen:
        for b in chosen:
            if a<b:
                x,y=slots[a]['xy']
                u,v=slots[b]['xy']
                require(hypot(x-u,y-v)>=slots[a]['radius']+slots[b]['radius'],'placement.overlap')
    return dict(sorted(chosen.items()))


def signature(obj):
    raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(raw).hexdigest()[:16]


class Editor:
    """In-memory, fail-closed transaction model. Engine transaction calls are not simulated."""
    def __init__(self,initial):
        self.state=deepcopy(initial)
        self.rev=0
        self.undo=[]
        self.redo=[]

    def diff(self,next_state):
        before=set(self.state)
        after=set(next_state)
        return dict(rev=self.rev,old=signature(self.state),new=signature(next_state),
                    add=sorted(after-before),remove=sorted(before-after),
                    replace=sorted(k for k in before&after if self.state[k]!=next_state[k]),
                    payload=deepcopy(next_state))

    def apply(self,patch,inject_failure=False):
        require(patch['rev']==self.rev and patch['old']==signature(self.state),'edit.stale')
        require(patch['new']==signature(patch['payload']),'edit.payload')
        require(self.diff(patch['payload'])==patch,'edit.mismatch')
        nxt=deepcopy(self.state)
        for k in patch['remove']:
            del nxt[k]
        for k in patch['add']+patch['replace']:
            nxt[k]=deepcopy(patch['payload'][k])
        require(not inject_failure,'edit.simulated_failure')
        require(nxt==patch['payload'],'edit.postcondition')
        if nxt==self.state:
            return False
        self.undo.append(self.state)
        self.state=nxt
        self.redo.clear()
        self.rev+=1
        return True

    def revert(self):
        require(self.undo,'edit.no_undo')
        self.redo.append(self.state)
        self.state=self.undo.pop()
        self.rev+=1

    def replay(self):
        require(self.redo,'edit.no_redo')
        self.undo.append(self.state)
        self.state=self.redo.pop()
        self.rev+=1
