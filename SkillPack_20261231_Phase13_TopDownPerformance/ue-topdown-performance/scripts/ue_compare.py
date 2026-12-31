#!/usr/bin/env python3
"""Compare two user-normalized Unreal captures. No project/trace access and no automatic fixes."""
import argparse,csv,hashlib,io,json,math,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
TEMPLATE=read(ROOT/'assets'/'ue_capture_template.json')
HEADER=(ROOT/'assets'/'frames_template.csv').read_text(encoding='utf-8-sig').strip().split(',')
KEYS=HEADER[3:]
def need(ok,msg):
    if not ok: raise ValueError(msg)
def local_token(v):
    return isinstance(v,str) and bool(v.strip()) and len(v)<=280 and not v.startswith(('=','+','@')) and '\n' not in v
def number(v,positive=False):
    return type(v) in (int,float) and math.isfinite(v) and (v>0 if positive else v>=0)
def quant(data,p):
    a=sorted(data);q=(len(a)-1)*p
    return round(a[math.floor(q)]+(q%1)*(a[math.ceil(q)]-a[math.floor(q)]),6)
def parse(meta,payload):
    need(set(meta)==set(TEMPLATE) and meta['source']==TEMPLATE['source'] and meta['schemaVersion']=='1.0','wrong provenance/schema')
    need(local_token(meta['runId']) and local_token(meta['variant']),'name the run and variant')
    need(number(meta['targetHz'],True),'targetHz is a positive number')
    cond=meta['conditions']
    for group in ('conditions','artifacts','experiment'):
        need(isinstance(meta[group],dict) and set(meta[group])==set(TEMPLATE[group]),'missing or extra '+group)
    need(all(local_token(v) for v in meta['experiment'].values()),'experiment factor or setting')
    for k,v in cond.items():
        if k in ('outputWidth','outputHeight'):
            need(type(v) is int and v>0,'positive integer expected for '+k)
        elif k=='dedicatedMiB':need(type(v) is int and v>=0,'dedicatedMiB should be zero for shared-only memory')
        elif k=='seed':need(type(v) is int,'seed must be an integer')
        elif k=='screenPercentage':need(number(v,True),'screenPercentage must be positive')
        else:need(local_token(v),'unrecorded control '+k)
    for k,v in meta['artifacts'].items():
        need((k!='traceLabel' and v is None) or local_token(v),'missing evidence reference '+k)
    reader=csv.DictReader(io.StringIO(payload.lstrip('\ufeff')))
    need(reader.fieldnames==HEADER,'wrong column names, units or order')
    groups={};seen=set()
    for n,line in enumerate(reader,2):
        need(None not in line and all(s is not None for s in line.values()),f'bad column count at row {n}')
        segment=line['segment'].strip()
        need(local_token(segment),'missing segment')
        repeat=int(line['repeat']);frame=int(line['frame'])
        key=(segment,repeat,frame)
        need(repeat>=0 and frame>=0 and key not in seen,f'duplicate or invalid index at {n}')
        seen.add(key)
        row={}
        for k in KEYS:
            value=line[k].strip()
            if not value:
                need(k!='frame_ms','missing whole-frame time')
                row[k]=None;continue
            x=float(value)
            need(number(x,k=='frame_ms'),f'non-finite or out of range {n} {k}')
            if k.startswith('rhi_'):need(x.is_integer(),'RHI counts must be integral')
            if k=='wanted_mips_pct':need(x<=100,'percentage outside [0,100]')
            row[k]=x
        groups.setdefault((segment,repeat),[]).append(row)
    need(groups,'no samples')
    return groups
def summary(rows,hz):
    stats={}
    for k in KEYS:
        valid=[r[k] for r in rows if r[k] is not None]
        stats[k]={'valid':len(valid),'missing':len(rows)-len(valid),
                  'p50':quant(valid,.5) if valid else None,'p95':quant(valid,.95) if valid else None,
                  'p99':quant(valid,.99) if valid else None,'max':max(valid) if valid else None}
    return {'frames':len(rows),'missedFrameFraction':sum(r['frame_ms']>1000/hz for r in rows)/len(rows),'metrics':stats}
def compare(ma,fa,mb,fb):
    a=parse(ma,fa);b=parse(mb,fb)
    need(ma['runId']!=mb['runId'] and ma['variant']!=mb['variant'],'two different run and variant labels required')
    need(ma['artifacts']['traceLabel']!=mb['artifacts']['traceLabel'],'same trace reference; include non-overlapping interval identifiers')
    need(a.keys()==b.keys(),'segments or repeat numbers differ')
    need(ma['targetHz']==mb['targetHz'],'mixed target frame periods')
    mismatch=[k for k in ma['conditions'] if ma['conditions'][k]!=mb['conditions'][k]]
    need(not mismatch,'mixed control values: '+', '.join(mismatch))
    need(ma['experiment']['factor']==mb['experiment']['factor'] and ma['experiment']['setting']!=mb['experiment']['setting'],'one named change required')
    hz=ma['targetHz'];groups=[];warnings=[]
    for seg,rep in sorted(a):
        left=summary(a[seg,rep],hz);right=summary(b[seg,rep],hz)
        if min(left['frames'],right['frames'])<100:warnings.append(f'{seg}/{rep}: fewer than 100 frames; p99 descriptive only')
        delta={}
        for k in KEYS:
            u=left['metrics'][k];v=right['metrics'][k]
            # Never equate a missing GPU track with 0 ms. Avoid false deltas across partial samples.
            if u['missing'] or v['missing']:
                delta[k]=None
                if k=='gpu_ms':warnings.append(f'{seg}/{rep}: incomplete GPU timing')
            else:delta[k]=round(v['p95']-u['p95'],6)
        groups.append({'segment':seg,'repeat':rep,'baseline':left,'candidate':right,'p95_B_minus_A':delta})
    for j,meta in enumerate([ma,mb]):
        absent=[k for k,v in meta['artifacts'].items() if v is None]
        if absent:warnings.append(('A' if j==0 else 'B')+' missing evidence labels: '+', '.join(absent))
    return {'schemaVersion':'1.0','kind':'manual_ue_comparison','acceptance':'requires_human_evidence_review',
        'sourceVerified':False,'targetFrameMs':round(1000/hz,6),'metadata':[ma,mb],'segments':groups,
        'warnings':warnings,'limits':'Manual normalized input. Labels are not proof. Do not sum threads, queues or overlapping passes.'}
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('meta_a','frames_a','meta_b','frames_b'):cli.add_argument(name,type=Path)
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    report=compare(read(args.meta_a),args.frames_a.read_text(encoding='utf-8-sig'),
                   read(args.meta_b),args.frames_b.read_text(encoding='utf-8-sig'))
    report['inputSha256']={k:hashlib.sha256(getattr(args,k).read_bytes()).hexdigest()
                           for k in ('meta_a','frames_a','meta_b','frames_b')}
    with args.out.open('x',encoding='utf8') as dest: json.dump(report,dest,indent=2,ensure_ascii=False,allow_nan=False)
    print(report['acceptance'],len(report['segments']),'pairs')
if __name__=='__main__':main()
