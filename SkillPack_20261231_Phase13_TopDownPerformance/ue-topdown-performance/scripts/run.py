#!/usr/bin/env python3
"""Run only original local WebGL sources in an offline page. Keep output outside the skill."""
from __future__ import annotations
import argparse, base64, gzip, hashlib, importlib.metadata, json, os, platform, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

SRC=Path(__file__).resolve().parent
SKILL=SRC.parent
FLAGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking']
def digest(payload):
    return hashlib.sha256(payload).hexdigest()
def save(path,obj):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n',encoding='utf8')
def unpack(data):
    return gzip.decompress(base64.b64decode(data,validate=True))
def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--browser',type=Path,default=os.getenv('CHROMIUM_BIN'),help='Path to an existing Chromium executable. Default uses Playwright bundled Chromium.')
    cli.add_argument('--out',type=Path,required=True,help='New or empty output directory')
    cli.add_argument('--config',type=Path,default=SKILL/'assets/config.json')
    cli.add_argument('--native',action='store_true',help='Do not request SwiftShader. Verify the actual renderer before interpreting results.')
    cli.add_argument('--smoke',action='store_true',help='One camera, five timing rounds, one fresh browser. Only a pipeline check.')
    cli.add_argument('--raw-only',action='store_true',help='Postprocessing may be run later via analyze.py')
    args=cli.parse_args()
    out=args.out.resolve()
    if out.exists() and any(out.iterdir()):cli.error('--out must be empty to protect previous captures')
    out.mkdir(parents=True,exist_ok=True)
    c=json.loads(args.config.read_text(encoding='utf8'))
    assert c['cameras'][0]['name']=='main' and all(q['name'].isascii() and q['name'].isalnum() for q in c['cameras'])
    assert len(set(q['name'] for q in c['cameras']))==len(c['cameras'])
    assert c['timing']['rounds']%len(c['timing']['methods'])==0
    assert c['mainTileMetres'] in c['tileMetres'] and c['lodMainPx'] in c['lodThresholdsPx']
    if args.smoke:
        c['cameras']=c['cameras'][:1];c['timing'].update(rounds=len(c['timing']['methods']),sessions=1,warmups=1)
    scripts=[SRC/f'{f}.js' for f in ('scene','renderer','probe')]
    script='\n'.join(f.read_text(encoding='utf8') for f in scripts)
    flags=FLAGS[-1:] if args.native else FLAGS
    env={'startedUtc':stamp(),'driver':{'os':platform.system(),'kernel':platform.release(),'arch':platform.machine(),
        'python':platform.python_version(),'logicalCpus':os.cpu_count(),
        'dependencies':{n:importlib.metadata.version(n) for n in ['playwright','Pillow','numpy','jsonschema']}},
        'scriptSha256':{p.name:digest(p.read_bytes()) for p in scripts+[Path(__file__)]},
        'configSha256':digest(args.config.read_bytes()),'smoke':args.smoke,'flags':flags,'headless':True,
        'offline':True,'sessions':[]}
    save(out/'config.json',c)
    seen={}
    def img(frame,key,path):
        raw=unpack(frame.pop(key))
        assert len(raw)==c['width']*c['height']*4
        rgb=np.frombuffer(raw,np.uint8).reshape(c['height'],c['width'],4)[::-1,:,:3].copy()
        # Alpha is 255 for beauty/ID and a spare zero channel for coverage counters.
        h=digest(rgb.tobytes())
        if h not in seen:
            dest=out/(path+'.png');dest.parent.mkdir(parents=True,exist_ok=True)
            Image.fromarray(rgb).save(dest,compress_level=6)
            seen[h]=dest.relative_to(out).as_posix()
        frame[key]={'rgb8_sha256':h,'path':seen[h]}
    def pair(frame,prefix):
        img(frame,'color',prefix)
        img(frame,'ids',prefix+'_id')
    t0=time.monotonic()
    def log(*s):
        print(f'{time.monotonic()-t0:7.2f}s',*s,flush=True)
    with sync_playwright() as pw:
        exe=str(args.browser.resolve()) if args.browser else None
        if exe: env['executableSha256']=digest(Path(exe).read_bytes())
        for sid in range(c['timing']['sessions']):
            b=pw.chromium.launch(executable_path=exe,headless=True,args=flags,timeout=60000)
            try:
                page=b.new_page(offline=True,viewport={'width':c['width'],'height':c['height']})
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.evaluate('cfg => {\n'+script+'\n window.probe = newProbe(cfg); }',c)
                meta=page.evaluate('()=>probe.meta()')
                gl=meta.pop('environment')
                log('browser',b.version,gl['unmaskedRenderer'])
                if not args.native and 'swiftshader' not in (gl['unmaskedRenderer'] or '').lower():
                    raise RuntimeError('Requested SwiftShader but could not confirm the renderer')
                if meta['calibration']!={'expected':7,'center':[7,7,7],'corner':[0,0,0]}:
                    raise RuntimeError(f"Calibration failed: {meta['calibration']}")
                session={'session':sid,'version':b.version,'startedUtc':stamp(),'webgl':gl}
                env['sessions'].append(session)
                if sid==0:
                    baseline=meta
                    scene=meta.pop('scene')
                    save(out/'raw'/'scene.json',scene)
                    save(out/'raw'/'metadata.json',meta)
                    meta['scene']=scene
                elif meta!=baseline:raise ValueError('input, camera or calibration diverged across sessions')
                log('timing started',sid)
                timing=page.evaluate('i=>probe.measure(i)',sid)
                save(out/'raw'/f'timing_{sid}.json',timing)
                session['timingEndUtc']=stamp()
                log('timing ended',len(timing['samples']))
                if sid==0:
                    for i,q in enumerate(c['cameras']):
                        captures=page.evaluate('i=>probe.captureCam(i)',i)
                        for a in captures:pair(a,'frames/'+q['name']+'/'+a['method'])
                        save(out/'raw'/(q['name']+'.json'),captures)
                        log(q['name'],[(a['method'],a['stats']['calls'],a['stats']['triangles'],
                            a['color']['rgb8_sha256'][:6],a['ids']['rgb8_sha256'][:6]) for a in captures])
                    mono=page.evaluate('()=>probe.singleSpecies()')
                    for a in mono:pair(a,'frames/fir/'+a['method'])
                    save(out/'raw'/'single.json',mono)
                    log('single-species check')
                    if not args.smoke:
                        route=page.evaluate('()=>probe.travel()')
                        save(out/'raw'/'travel.json',route)
                        log('camera movement',len(route),'positions')
                    decks=page.evaluate('()=>probe.transparency()')
                    for a in decks:
                        prefix='frames/overlay/'+a['name']
                        img(a,'color',prefix);img(a,'cover',prefix+'_count')
                        if a['depthWrite']:img(a,'depthWrite',prefix+'_written')
                    save(out/'raw'/'overlay.json',decks)
                    log('transparent, mask and additive passes')
                    swaps=page.evaluate('()=>probe.replacement()')
                    for a in swaps:
                        for key,cell in a['buffers'].items():
                            data=unpack(cell.pop('bytes'))
                            cell['readbackBytes']=len(data);cell['sha256']=digest(data)
                        for name,v in a['views'].items():
                            pair(v,'frames/change/'+a['name']+'_'+name)
                        changes=[o for o,base in zip(a.pop('scene'),scene,strict=True) if o!=base]
                        a['diffRecords']=changes
                    save(out/'raw'/'swap.json',swaps)
                    log('swap and rollback')
                else:
                    repeat=page.evaluate('()=>probe.captureCam(0)')
                    for row in repeat:pair(row,f'frames/session{sid}/'+row['method'])
                    save(out/'raw'/f'repeat_{sid}.json',repeat)
                    log('independent color/ID recapture')
                if errors:raise RuntimeError(errors)
                session['endedUtc']=stamp()
                save(out/'environment.json',env)
            finally:b.close()
    env['endedUtc']=stamp();save(out/'environment.json',env)
    log('captured',len(seen),'unique RGB payloads')
    if not args.raw_only:
        from analyze import analyze
        analyze(out)
if __name__=='__main__':
    main()
