#!/usr/bin/env python3
"""Recompute reports from raw browser returns, decode ID/coverage buffers and enforce invariants."""
from __future__ import annotations
import argparse, csv, hashlib, json, math, struct, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from PIL import Image
from jsonschema import Draft202012Validator
SRC=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def require(cond,msg):
    if not cond:raise ValueError(msg)
def pixels(out,d):
    p=(out/d['path']).resolve()
    require(out.resolve() in p.parents,'unexpected capture path')
    with Image.open(p) as im:a=np.array(im.convert('RGB'))
    require(sha(a.tobytes())==d['rgb8_sha256'],'RGB integrity failure '+str(p))
    return a
def ids(a):
    return a[:,:,0].astype(np.uint32)+a[:,:,1].astype(np.uint32)*256+a[:,:,2].astype(np.uint32)*65536
def iou(a,b):
    union=np.count_nonzero(a|b)
    return round(float(np.count_nonzero(a&b)/union),8) if union else None
def cnt(a):return int(np.count_nonzero(a))
def change(a,b):return np.any(a!=b,axis=2)
def pct(x,p):return round(float(np.percentile(x,p,method='linear')),6)
def mask_summary(a,b,hero):
    fg0=a>0;fg1=b>0
    region=(a==hero)|(b==hero)
    return dict(idDeltaPx=cnt(a!=b),idDeltaFraction=round(cnt(a!=b)/a.size,9),
        occupiedXorPx=cnt(fg0^fg1),foregroundIoU=iou(fg0,fg1),
        heroIoU=iou(a==hero,b==hero),heroBasePx=cnt(a==hero),heroCandidatePx=cnt(b==hero),
        heroSilhouetteXorPx=cnt((a==hero)^(b==hero)),heroUnionPx=cnt(region))
def compare(a,b):
    d=np.abs(a.astype(np.int16)-b)
    return dict(changedRgbPx=cnt(np.any(d!=0,axis=2)),maeRgb8=round(float(np.mean(d)),7),
        maxChannelDelta=int(np.max(d)))
def difference(out,name,a,b,ida,idb):
    # False-color diagnostic generated from the numeric arrays. Orange=RGB, pale mint=ID mismatch.
    color=np.zeros_like(a);color[:]=[12,28,37]
    color[change(a,b)]=[238,135,67];color[ida!=idb]=[139,245,210]
    Image.fromarray(color).save(out/'diagnostics'/f'{name}.png')
def hist(a):
    h=np.bincount(a.ravel(),minlength=1)
    require(len(h)<256,'RGBA8 additive counter saturated')
    c=cnt(a)
    return dict(pixelTotal=a.size,coveredPx=c,sampleSum=int(a.sum()),overOnePx=cnt(a>1),
      atLeast4Px=cnt(a>=4),atLeast8Px=cnt(a>=8),peak=int(a.max()),p95Covered=pct(a[a>0],95) if c else None,
      meanCovered=round(float(a.sum()/c),6) if c else None,meanFrame=round(float(a.mean()),6),
      histogram={str(i):int(v) for i,v in enumerate(h) if v})
def levels(w,h,fmt):
    # Logical payload. Minimum one compression block per mip, no alignment, padding or GPU heap.
    block,B={'RGBA8':(1,4),'BC1':(4,8),'BC3':(4,16),'BC7':(4,16)}[fmt]
    if min(w,h)<1:raise ValueError('invalid dimensions')
    level=0
    while True:
        yield {'level':level,'width':w,'height':h,'bytes':((w+block-1)//block)*((h+block-1)//block)*B}
        if w==1 and h==1:return
        w=max(1,w//2);h=max(1,h//2);level+=1
def memory(out,c,meta,scene):
    ledger=[];meshBy={};abundance=Counter(o['species']+'0' for o in scene)
    for a in meta['meshes']:
        name=a['name'];v=a['vertexBytes'];i=a['indexBytes']
        require(a['vertices']*a['vertexStride']==v and a['indices']*a['indexStride']==i and a['indices']==a['triangles']*3,'mesh bytes')
        meshBy[name]=a
        ledger.append(dict(name=name,vertexBytes=v,indexBytes=i,totalBytes=v+i,triangles=a['triangles'],
            vertexStride=a['vertexStride'],indexStride=a['indexStride'],baseInstanceCount=abundance[name]))
    table(out/'geometry.csv',ledger)
    actual=0;sim=0;rows=[]
    for a in meta['textures']:
        for fmt in ['RGBA8','BC1','BC7']:
            mips=list(levels(a['width'],a['height'],fmt));total=sum(r['bytes'] for r in mips)
            if fmt=='RGBA8':
                require(mips[0]['bytes']==a['baseUploadBytes'] and len(mips)==a['levels'],'mip ledger')
                actual+=total
            elif fmt=='BC7':sim+=total
            for r in mips: rows.append({'resource':a['name'],'format':fmt,'class':'logical' if fmt=='RGBA8' else 'hypothetical',**r})
    table(out/'mips.csv',rows)
    baseBytes=sum(a['baseUploadBytes'] for a in meta['textures'])
    return dict(allGeometryBufferBytes=sum(r['totalBytes'] for r in ledger),
        sharedLod0MeshBytes=sum(r['totalBytes'] for r in ledger if r['baseInstanceCount']),
        hypotheticalUnsharedLod0Bytes=sum(r['totalBytes']*r['baseInstanceCount'] for r in ledger),
        cpuPackedPosePayloadBytes=len(scene)*32,batchPoseBufferBytes=len(scene)*32,individualInstanceBufferBytes=0,
        textureBaseBytes=baseBytes,textureMipTailBytes=actual-baseBytes,textureLogicalRgba8Bytes=actual,
        hypotheticalBC7Bytes=sim,frameColorDepthLogicalBytes=c['width']*c['height']*8,
        scope='one variant per comparison; logical or queried payloads only; driver and JS allocations, storage, pools and residency excluded'),meshBy
def validate_submission(a,meshBy,total):
    s=a.get('stats',a.get('s'))
    require(s['regularCalls']+s['instancedCalls']==s['calls'],'issue counts')
    require(s['byMesh'].get('ground')==1,'ground missing')
    require(sum(meshBy[k]['triangles']*v for k,v in s['byMesh'].items())==s['triangles'],'triangle recount')
    require(sum(v for k,v in s['byMesh'].items() if k not in ['ground','card'])==s['submitted']<=total,'submitted recount')
    require(sum(v for k,v in s['byMesh'].items() if k.endswith('1'))==s['drawnLod1'],'LOD recount')
    require(0<=s['cellsPassed']<=s['cellsTested'],'cell count')
    return s
def timing(out,c,main):
    runs=[load(out/'raw'/f'timing_{i}.json') for i in range(c['timing']['sessions'])]
    q=c['timing'];methods=q['methods'];N=len(methods);rows=[]
    for i,run in enumerate(runs):
        require(len(run['warmups'])==q['warmups']*N,'warmups')
        data=run['samples'];rows.extend(data)
        for t in range(q['rounds']):
            block=[a for a in data if a['round']==t]
            require(Counter(a['method'] for a in block)==Counter(methods),'timing block')
        for method in methods:
            R=[a for a in data if a['method']==method]
            require(Counter(a['position'] for a in R)==Counter({j:q['rounds']//N for j in range(N)}),'rotation')
            for a in R:
                require(a['session']==i and a['wallMs']>0 and min(a['syncMs'],a['issueMs'])>=0 and abs(a['issueMs']+a['syncMs']-a['wallMs'])<1e-6,'clock')
                for k in ('calls','triangles','submitted','streamedBytes'):require(a[k]==main[method][k],'timed draw differs')
    table(out/'timings.csv',rows)
    base={(r['session'],r['round']):r['wallMs'] for r in rows if r['method']=='individual'}
    result=[]
    for method in methods:
        sub=[r for r in rows if r['method']==method]
        wall=[r['wallMs'] for r in sub]
        diff=np.array([r['wallMs']-base[(r['session'],r['round'])] for r in sub])
        rng=np.random.default_rng(13078)
        samp=rng.integers(0,len(sub),size=(4000,len(sub)))
        meds=np.median(diff[samp],axis=1)
        result.append(dict(method=method,n=len(sub),p50WallMs=pct(wall,50),p95WallMs=pct(wall,95),
            minWallMs=pct(wall,0),maxWallMs=pct(wall,100),p50IssueMs=pct([r['issueMs'] for r in sub],50),
            p50SyncMs=pct([r['syncMs'] for r in sub],50),
            throughputSyncHz=round(float(1000/np.mean(wall)),4),pairedMedianDeltaMs=pct(diff,50),
            pairedResampleLowMs=pct(meds,2.5),pairedResampleHighMs=pct(meds,97.5),
            sessionP50Ms=[pct([r['wallMs'] for r in sub if r['session']==i],50) for i in range(len(runs))]))
    table(out/'timing_summary.csv',result)
    return result

def visibility(out,c,meta,scene,meshBy):
    W,H=c['width'],c['height'];hero=meta['hero']
    baseMethod='tile'+str(c['mainTileMetres'])
    allrows=[];visibleTable=[];tested={};selected={};idSet={o['id'] for o in scene}
    require(len(idSet)==len(scene)==len({o['key'] for o in scene}),'duplicate IDs')
    for o in scene:
        x,z=map(int,o['key'].split('/')[-2:])
        require(o['id']==256*z+x+1==o['pose'][5],'invalid stable identity')
    bounds=np.array([o['bounds'] for o in scene])
    for cam in meta['cameras']:
        name=cam['name'];m=np.array(cam['matrix']).reshape((4,4),order='F')
        require(np.allclose(m[3],[0,0,0,1]),'not an orthographic projection')
        middle=bounds[:,:3]@m[:3,:3].T+m[:3,3]
        extent=bounds[:,3:]@np.abs(m[:3,:3]).T
        keep=(np.abs(middle)<=1+extent+[2/W,2/H,1e-5]).all(axis=1)
        expected={o['id'] for o,yes in zip(scene,keep,strict=True) if yes}
        require(expected==set(cam['conservativeCandidates']),'independent AABB recount '+name)
        require(np.allclose(np.max(extent[:,:2]*[W,H],axis=1),cam['projectedPx']),'projected span')
        records=load(out/'raw'/f'{name}.json')
        by={a['method']:a for a in records}
        require(set(by)=={'individual','global','compact','wrong','micro','forceLow',
                    *['tile'+str(n) for n in c['tileMetres']],*['lod'+str(n) for n in c['lodThresholdsPx']]} and len(by)==len(records),'case matrix')
        ref=by['individual'];color=pixels(out,ref['color']);base=ids(pixels(out,ref['ids']))
        require(color.shape==(H,W,3) and base.shape==(H,W),'shape')
        values,counts=np.unique(base,return_counts=True)
        vis={int(i):int(n) for i,n in zip(values,counts) if i}
        require(set(vis)<=expected,'conservative test dropped visible pixel '+name)
        for i,num in vis.items():visibleTable.append(dict(camera=name,id=i,frontPixels=num))
        for a in records:
            k=a['method'];b=pixels(out,a['color']);bid=ids(pixels(out,a['ids']))
            current={int(x) for x in np.unique(bid) if x}
            require(current<=idSet,'unknown ID')
            s=validate_submission(a,meshBy,len(scene))
            require(a['instanceBytes']==(0 if k=='individual' else 32*len(scene)),'buffer bytes')
            if k in ('global','individual','micro'):
                require(s['submitted']==len(scene),'reference culled')
                require(s['calls']==(len({o['species'] for o in scene})+1 if k=='global' else len(scene)+1),'calls')
            if k=='compact':
                require(s['submitted']==len(expected) and s['streamedBytes']==32*len(expected) and s['objectTests']==len(scene),'compact count')
            if k.startswith('lod'):
                t=float(k[3:]);require(a['chosenLow']==sum(v<t for v in cam['projectedPx']),'LOD assignment')
            if k=='forceLow':require(a['chosenLow']==len(scene),'forced low')
            rec={'camera':name,'method':k,'worldInstances':len(scene),
                'baseAabbCandidates':len(expected),'visibleIds':len(current),'coveredObjectPx':cnt(bid),
                'missingIds':len(set(vis)-current),'newIds':len(current-set(vis)),
                **{l:v for l,v in s.items() if l!='byMesh'},'instanceBufferBytes':a['instanceBytes'],
                'plannedLod1':a.get('chosenLow',0),**compare(color,b),**mask_summary(base,bid,hero)}
            rec['identical']=rec['idDeltaPx']==rec['changedRgbPx']==0
            rec['exampleImagePass']=rec['maeRgb8']<=c['budget']['maxMeanAbsRgb8'] and rec['idDeltaFraction']<=c['budget']['maxIdDeltaFraction'] and (name!='near' or (rec['heroIoU'] or 0)>=c['budget']['minNearHeroIoU'])
            if k!='wrong' and k!='forceLow' and not k.startswith('lod'):
                require(rec['identical'],f'not lossless {name}/{k}: RGB {rec["changedRgbPx"]}, ID {rec["idDeltaPx"]}')
            if k in ('wrong','forceLow','lod'+str(c['lodMainPx']),baseMethod):
                difference(out,name+'_'+k,color,b,base,bid)
            allrows.append(rec);tested[(name,k)]=rec
        wrong=tested[(name,'wrong')]
        if name=='main':
            require(wrong['missingIds']>0 and wrong['changedRgbPx']>0,'negative culling control insensitive')
            for sid in range(1,c['timing']['sessions']):
                repeat=load(out/'raw'/f'repeat_{sid}.json')
                require(repeat==records,'repeat runs mismatch')
        selected[name]={'conservative':len(expected),'visible':len(vis),
            'reference':tested[name,'individual'],'candidate':tested[name,baseMethod],
            'compact':tested[name,'compact'],'wrongMissingIds':wrong['missingIds']}
    table(out/'views.csv',allrows);table(out/'visible_ids.csv',visibleTable)
    main={k:v for (name,k),v in tested.items() if name=='main'}
    return allrows,tested,main,selected
def extra_checks(out,c,env,scene,meshBy):
    mono=load(out/'raw'/'single.json')
    firs={o['id'] for o in scene if o['species']=='fir'}
    sub=[]
    for a in mono:
        require(a['total']==len(firs),'single total')
        s=validate_submission(a,meshBy,len(firs))
        bid=ids(pixels(out,a['ids']));seen={int(i) for i in np.unique(bid) if i}
        require(a['color']==mono[0]['color'] and a['ids']==mono[0]['ids'] and seen<=firs,'single mesh equality')
        sub.append(dict(method=a['method'],total=a['total'],visible=len(seen),calls=s['calls'],triangles=s['triangles'],
                        submitted=s['submitted'],instanceBytes=a['instanceBytes'],imageMatch=True))
    require(sub[0]['calls']==len(firs)+1 and sub[1]['calls']==2 and sub[0]['triangles']==sub[1]['triangles'],'single-group draw count')
    table(out/'single_mesh.csv',sub)
    route=[] if env['smoke'] else load(out/'raw'/'travel.json')
    if route:
        require(len(route)==13 and all(a['deltaID']==a['deltaRGB']==0 for a in route),'route mismatch')
        table(out/'travel.csv',route)
    elif not env['smoke']:raise ValueError('missing camera movement')
    return sub,dict(positions=len(route),rgbDeltaPx=sum(q['deltaRGB'] for q in route),idDeltaPx=sum(q['deltaID'] for q in route))
def isolation(out,c,meta,scene,meshBy):
    entries=load(out/'raw'/'swap.json')
    before,after,restored=entries
    target=meta['hero'];op=after['operation'];key=op['key']
    require(len(after['diffRecords'])==1 and after['diffRecords'][0]['id']==target,'unexpected scene diff')
    orig=next(o for o in scene if o['id']==target);new=after['diffRecords'][0]
    require(new['species']=='fir' and orig['species']=='alder' and new['pose']==orig['pose'] and new['key']==orig['key'],'replacement changed transform or key')
    require(restored['diffRecords']==before['diffRecords']==[] and restored['buffers']==before['buffers'],'rollback failed')
    require(after['buffers'].keys()==before['buffers'].keys(),'cell set changed')
    changed=[k for k,b in after['buffers'].items() if b!=before['buffers'][k]]
    require(changed==[key] and after['buffers'][key]['sha256']!=before['buffers'][key]['sha256'],'nonlocal cell changes')
    # Independent reconstruction of every raw WebGL cell readback, including ordering and type boundaries.
    for item in entries:
        cells=defaultdict(lambda:defaultdict(list))
        for o in scene:
            row=new if item['name']=='after' and o['id']==target else o
            x,z=row['pose'][:2];n=c['mainTileMetres']
            cells[f'{math.floor(x/n)},{math.floor(z/n)}'][row['species']+'0'].append(row['pose'])
        require(len(cells)==len(item['buffers']),'cell table incomplete')
        for cell,groups in cells.items():
            blob=bytearray();ordered=[]
            for name,poses in sorted(groups.items()):
                ordered.append([name,len(blob)//32,len(poses)])
                for pose in poses:blob.extend(struct.pack('<8f',*pose))
            require(item['buffers'][cell]==dict(groups=ordered,readbackBytes=len(blob),sha256=sha(blob)),'readback mismatch: '+cell)
    report=[]
    for name,view in before['views'].items():
        base=next(a for a in load(out/'raw'/(name+'.json')) if a['method']=='tile'+str(c['mainTileMetres']))
        require(view['color']==base['color'] and view['ids']==base['ids'],'swap baseline mismatch')
        require(restored['views'][name]==view,'image rollback mismatch')
        for a in entries:validate_submission(a['views'][name],meshBy,len(scene))
        v=after['views'][name];a=pixels(out,view['color']);b=pixels(out,v['color'])
        ia=ids(pixels(out,view['ids']));ib=ids(pixels(out,v['ids']))
        footprint=(ia==target)|(ib==target)
        outside=(change(a,b)|(ia!=ib))&~footprint
        require(not np.any(outside),'unexpected external pixel change in '+name)
        report.append(dict(camera=name,**compare(a,b),**mask_summary(ia,ib,target),
            outsideOldOrNewIdPx=cnt(outside),rollbackRgbDeltaPx=0,rollbackIdDeltaPx=0))
        if name=='main':difference(out,'swap',a,b,ia,ib)
    require(report[0]['changedRgbPx']>0 and op['uploadBytes']==op['cellInstanceCount']*32,'swap no-op')
    table(out/'isolation.csv',report)
    return {**op,'cellsTotal':len(before['buffers']),'changedCells':changed,'rollbackChangedCells':[],
        'independentlyVerifiedCellSnapshots':3*len(before['buffers']),'views':report}
def overlay(out,c,meta,scene,meshBy):
    require(meta['calibration']==dict(expected=7,center=[7,7,7],corner=[0,0,0]),'counter calibration')
    decks=load(out/'raw'/'overlay.json');data=[];raw={};summaries=[];images={}
    for a in decks:
        name=a['name']
        color=pixels(out,a['color']);images[name]=color
        b=pixels(out,a['cover']);raw[name]=b
        s=validate_submission(a,meshBy,len(scene))
        require(a['cardBytes']==16*s['byMesh']['card']==16*c['overlayCards']*a['rep'],'card count')
        require(np.all(b[:,:,0]>=b[:,:,1]) and np.all(b[:,:,1]>=b[:,:,2]),'coverage nesting')
        layers={'depthTested':b[:,:,0],'nonzeroAlpha':b[:,:,1],'thresholdSupport':b[:,:,2]}
        if a['masked']:
            layers['frontMaskWrites']=pixels(out,a['depthWrite'])[:,:,0]
            require(np.array_equal(layers['frontMaskWrites']>0,b[:,:,2]>0) and layers['frontMaskWrites'].max()==1,'mask depth probe')
        stats={k:hist(arr) for k,arr in layers.items()}
        for k,v in stats.items():data.append(dict(mode=name,channel=k,**{kk:vv for kk,vv in v.items() if kk!='histogram'},histogram=json.dumps(v['histogram'])))
        summaries.append(dict(mode=name,trim=a['trim'],copies=a['rep'],cards=s['byMesh']['card'],calls=s['calls'],
            triangles=s['triangles'],instanceBytes=a['cardBytes'],channels=stats,**compare(images['loose'],color)))
        # Numeric heat map. Explicit common bins, identical scaling across panels.
        palette=np.array([[11,28,38],[30,101,116],[36,168,158],[153,211,134],[255,185,85],[242,100,69],[213,52,78]],np.uint8)
        Image.fromarray(palette[np.digitize(layers['depthTested'],[1,2,3,4,8,16])]).save(out/'diagnostics'/(name+'_coverage.png'))
    require(np.array_equal(raw['loose'][:,:,1:],raw['tight'][:,:,1:]) and np.array_equal(images['loose'],images['tight']),'trim changed support or image')
    require(raw['tight'][:,:,0].sum()<raw['loose'][:,:,0].sum(),'trim ineffective')
    require(np.array_equal(raw['loose'].astype(int)*c['stressLayers'],raw['stress']),'overlap calibration failure')
    require(not np.array_equal(images['tight'],images['mask']),'mask control insensitive')
    table(out/'overdraw.csv',data);return summaries

def zoom(out,c,meta):
    # Replay only the discrete LOD selector. This is arithmetic, not another rendering test.
    t=c['lodMainPx'];px=np.array(meta['cameras'][0]['projectedPx'])
    ref=c['cameras'][0]['width']
    widths=list(range(62,145,4))+[141,145,142,146,141,145,142,146]*3+list(range(142,59,-4))
    prev=None;stable=None;logs=[];band=2
    for j,w in enumerate(widths):
        size=px*ref/w;low=size<t
        hold=low if stable is None else np.where(stable,size<t+band,size<t-band)
        logs.append(dict(step=j,viewWidthM=w,thresholdPx=t,bandPx=band,lowNoBand=cnt(low),lowWithBand=cnt(hold),
            switchesNoBand=cnt(low!=prev) if prev is not None else 0,
            switchesWithBand=cnt(hold!=stable) if stable is not None else 0))
        prev=low;stable=hold
    table(out/'zoom_selector.csv',logs)
    return dict(classification='computed_selector_only',threshold=t,band=band,steps=len(logs),
        switchesNoBand=sum(a['switchesNoBand'] for a in logs),switchesWithBand=sum(a['switchesWithBand'] for a in logs))
def detail_study(out,c,meta,scene,meshBy,cases,tested,main,selected):
    path=out/'raw'/'detail.json'
    if not path.exists():return None
    d=load(path)
    n=c['mainTileMetres'];group='group'+str(n);tile='tile'+str(n)
    methods=['global',tile,group,'compact']
    groups=defaultdict(list)
    for o in scene:
        x,z=o['pose'][:2]
        groups[math.floor(x/n),math.floor(z/n),o['species']].append(o['bounds'])
    bounds=[]
    for k,rows in groups.items():
        b=np.array(rows)
        lo=np.min(b[:,:3]-b[:,3:],axis=0);hi=np.max(b[:,:3]+b[:,3:],axis=0)
        bounds.append(np.r_[(lo+hi)/2,(hi-lo)/2])
    a=np.array(bounds);result={};detail=d['sessions'][0]
    for cam in meta['cameras']:
        name=cam['name'];v=detail['views'][name];s=validate_submission(v,meshBy,len(scene))
        base=load(out/'raw'/f'{name}.json')[0]
        require(v['color']==base['color'] and v['ids']==base['ids'],'group image digest '+name)
        require(all(r['views'][name]==v for r in d['sessions']),'detail recapture mismatch')
        m=np.array(cam['matrix']).reshape((4,4),order='F')
        yes=(np.abs(a[:,:3]@m[:3,:3].T+m[:3,3])<=1+a[:,3:]@np.abs(m[:3,:3]).T+[2/c['width'],2/c['height'],1e-5]).all(axis=1)
        by=Counter({'ground':1})
        for ((_,_,species),arr),ok in zip(groups.items(),yes,strict=True):
            if ok:by[species+'0']+=len(arr)
        require(dict(by)==s['byMesh'] and int(yes.sum())+1==s['calls'] and len(groups)==s['cellsTested'],'independent per-mesh group count')
        require(s['cellsPassed']==s['instancedCalls']==s['calls']-1 and not s['streamedBytes'],'group submission')
        require(v['instanceBytes']==len(scene)*32,'group bytes')
        # Exact equality established by independent digest for each session. Reuse corresponding zero-diff metrics.
        record={**tested[name,tile],'method':group,**{k:v for k,v in s.items() if k!='byMesh'}}
        tested[name,group]=record;cases.append(record)
        selected[name]['byMeshGroup']=record
        if name=='main':main[group]=record
        result[name]=dict(calls=s['calls'],submitted=s['submitted'],triangles=s['triangles'],
            groupTests=s['cellsTested'],groupHits=s['cellsPassed'],imageMatch=True)
    table(out/'views.csv',cases)
    samples=[];summ=[];names=[q for q in ('main','near','far') if q in selected]
    for sid,session in enumerate(d['sessions']):
        require(session['session']==sid and session['groups']==len(groups),'detail metadata')
        require(len(session['samples'])==len(names)*len(methods)*d['rounds'],'detail sample count')
        require(len(session['warmups'])==len(names)*len(methods)*d['warmups'],'detail warmup count')
        samples.extend(session['samples'])
        for name in names:
            for k in methods:
                rows=[r for r in session['samples'] if r['camera']==name and r['method']==k]
                require(sorted(r['round'] for r in rows)==list(range(d['rounds'])),'detail block imbalance')
                require(Counter(r['position'] for r in rows)==Counter({i:d['rounds']//4 for i in range(4)}),'detail position imbalance')
                for r in rows:
                    require(r['session']==sid and r['wallMs']>0 and min(r['issueMs'],r['syncMs'])>=0 and abs(r['wallMs']-r['issueMs']-r['syncMs'])<1e-6,'detail clock')
                    for col in ('calls','triangles','submitted','streamedBytes'):
                        require(r[col]==tested[name,k][col],f'draw mismatch {name} {k} {col}')
    for name in names:
        base={(r['session'],r['round']):r['wallMs'] for r in samples if r['camera']==name and r['method']==tile}
        for k in methods:
            rows=[r for r in samples if r['camera']==name and r['method']==k]
            wall=[r['wallMs'] for r in rows]
            delta=[r['wallMs']-base[r['session'],r['round']] for r in rows]
            summ.append(dict(camera=name,method=k,n=len(rows),p50WallMs=pct(wall,50),p95WallMs=pct(wall,95),
                p50IssueMs=pct([r['issueMs'] for r in rows],50),pairedMedianVsTileMs=pct(delta,50),
                pairedFaster=sum(bool(v<0) for v in delta),
                sessionP50Ms=[pct([r['wallMs'] for r in rows if r['session']==i],50) for i in range(len(d['sessions']))]))
    table(out/'detail_timings.csv',samples);table(out/'detail_summary.csv',summ)
    route=d.get('travel',[])
    if route:
        original=load(out/'raw'/'travel.json')
        for x,y in zip(route,original,strict=True):
            require(all(x[k]==y[k] for k in ('x','z','width','yaw','elevation','step')),'changed movement')
            require(x['deltaRGB']==x['deltaID']==0 and x['calls']==1+x['groupHits'],'detail route')
        table(out/'detail_travel.csv',route)
    return dict(method=group,sessions=len(d['sessions']),views=result,timedFrames=len(samples),timing=summ,
        routePositions=len(route),raw='raw/detail.json',scope='new sessions; compare paired methods only within this follow-up')

def analyze(out):
    out=Path(out).resolve()
    c=load(out/'config.json');env=load(out/'environment.json');meta=load(out/'raw'/'metadata.json')
    scene=load(out/'raw'/'scene.json')
    (out/'diagnostics').mkdir(exist_ok=True)
    require(len(env['sessions'])==c['timing']['sessions'] and 'endedUtc' in env,'incomplete run')
    mem,meshBy=memory(out,c,meta,scene)
    cases,tested,main,selected=visibility(out,c,meta,scene,meshBy)
    detail=detail_study(out,c,meta,scene,meshBy,cases,tested,main,selected)
    mono,route=extra_checks(out,c,env,scene,meshBy)
    swap=isolation(out,c,meta,scene,meshBy)
    decks=overlay(out,c,meta,scene,meshBy)
    times=timing(out,c,main);budget=c['budget']
    m='tile'+str(c['mainTileMetres'])
    panels=[]
    for k,a in main.items():
        if k in ['individual','micro','wrong','forceLow'] or k.startswith('lod'):continue
        flags=[]
        if not a['identical']:flags.append('PIXEL_DRIFT')
        if a['calls']>budget['mainMaxCalls']:flags.append('CALL_CAP')
        if a['triangles']>budget['mainMaxTriangles']:flags.append('TRIANGLE_CAP')
        panels.append(dict(method=k,examplePass=not flags,flags=flags,calls=a['calls'],triangles=a['triangles'],
            streamedBytes=a['streamedBytes'],imageEqual=a['identical']))
    table(out/'main_budget.csv',panels)
    strict=[a for a in cases if a['method'] in ('global','compact','micro') or a['method'].startswith(('tile','group'))]
    require(all(a['identical'] for a in strict),'strict image tests')
    if not env['smoke']:
        require(tested['near','forceLow']['heroIoU']<budget['minNearHeroIoU'],'near silhouette control insensitive')
        require(tested['far','lod'+str(c['lodMainPx'])]['drawnLod1']>0,'LOD sweep never applied')
    zoomReport=zoom(out,c,meta)
    q=env['sessions'][0]
    def alert(condition,code,fields):
        return {'code':code,'triggered':bool(condition),'evidence':fields}
    controls=[
      {'key':'submission','current':m,'choices':['individual','global',*['tile'+str(v) for v in c['tileMetres']],*([detail['method']] if detail else []),'compact'],
       'action':'从逐个绘制切换到组批。比较提交量、CPU 处理时间及每帧更新字节。','rollback':'individual'},
      {'key':'lodProjectedPx','current':0,'choices':[0,*c['lodThresholdsPx']],
       'action':'仅在专门的距离测试中降级，独立核对近景轮廓和远景对象丢失。','rollback':0},
      {'key':'overlay','current':'tight','choices':['off','loose','tight','mask'],
       'action':'先裁掉空白边，再考虑改变透明模型。切换 Mask 需要重新签核画面。','rollback':'loose'},
      {'key':'replace','current':'alder','choices':['alder','fir'],
       'action':'通过稳定键定位，记录旧值，只刷新归属分块。','rollback':'alder'}]
    flags=[
      alert(main[m]['calls']>budget['mainMaxCalls'],'CALL_CAP',{'observed':main[m]['calls'],'exampleLimit':budget['mainMaxCalls']}),
      alert(main[m]['triangles']>budget['mainMaxTriangles'],'TRIANGLE_CAP',{'observed':main[m]['triangles'],'exampleLimit':budget['mainMaxTriangles']}),
      alert(decks[1]['channels']['depthTested']['meanCovered']>budget['maxAlphaMeanOverCovered'] or decks[1]['channels']['depthTested']['peak']>budget['maxAlphaPeak'],'ALPHA_PRESSURE',{'mode':'tight','path':'overdraw.csv'}),
      alert(any(a['idDeltaPx'] for a in strict),'PIXEL_DRIFT',{'pairs':len(strict)}),
      alert(True,'UE_CAPTURE_REQUIRED',{'required':'Packaged target, GPU/CPU traces, RHI counters and content snapshots'})]
    result={
        'schemaVersion':'1.0.0','kind':'webgl_fixture','scene':c['scene'],'runUtc':env['startedUtc'],'smoke':env['smoke'],
        'renderer':q['webgl']['unmaskedRenderer'] or q['webgl']['renderer'],'chromium':q['version'],
        'resolution':[c['width'],c['height']],'seed':c['seed'],'worldInstances':len(scene),'hero':meta['hero'],
        'caseCount':len(cases),'strictImageComparisons':len(strict),'cameraChecks':selected,'singleMesh':mono,'detailStudy':detail,
        'route':route,'timing':times,'memory':mem,'overlay':decks,'isolation':swap,'selector':zoomReport,
        'limitsExampleOnly':budget,'mainBudget':panels,'alerts':flags,'controls':controls,
        'hardwareStatus':{'UE':'pending','RTX4060':'pending','Nanite':'pending','GPUms':None,'residentVRAMBytes':None},
        'evidence':{'views':'views.csv','rgbAndIds':'raw/main.json','perId':'visible_ids.csv','timing':'timings.csv',
            'mips':'mips.csv','overlay':'overdraw.csv','buffers':'raw/swap.json','runtime':'environment.json'}}
    schema=load(SRC.parent/'assets'/'budget.schema.json')
    Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(result)
    save(out/'budget.json',result)
    summary={'result':'pass','meaning':'Data integrity and image controls. Budget flags and hardware acceptance are independent.',
        'fixedCases':len(cases),'strictImagePairs':len(strict),'travelPairs':route['positions'],
        'confirmedNegativeControls':['bad-cell-center','one-instance-per-batch','alpha-stack']+([] if env['smoke'] else ['near-forced-lod']),
        'primaryTimedFrames':sum(t['n'] for t in times),'detailTimedFrames':detail['timedFrames'] if detail else 0,'detailTravelPairs':detail['routePositions'] if detail else 0,'uniqueStableIds':len(scene),'changedCells':swap['changedCells'],
        'repeatedMainCases':(c['timing']['sessions']-1)*(len(main)-int(detail is not None)),'maskCalibration':meta['calibration'],
        'queryStatus':'No GPU timer counters, UE build or RTX data used.'}
    save(out/'validation.json',summary)
    print(json.dumps(summary,ensure_ascii=False))
    return result
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path,help='An existing run directory. Rewrites derived metrics and diagnostic maps.')
    analyze(ap.parse_args().out)
