#!/usr/bin/env python3
"""Verify mesh-group bounds as a second experiment on an already captured run."""
import argparse,os,sys
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from run import SRC,digest,save,stamp,unpack
from analyze import load,require,analyze
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path,help='A completed primary capture')
    ap.add_argument('--browser',type=Path,default=os.getenv('CHROMIUM_BIN'))
    ap.add_argument('--native',action='store_true',help='Use native rendering only if the primary run used it')
    args=ap.parse_args()
    out=args.out.resolve();dest=out/'raw'/'detail.json'
    require(not dest.exists(),'detail.json already exists; use a fresh run to avoid mixing sessions')
    c=load(out/'config.json');env=load(out/'environment.json')
    from run import FLAGS
    flags=FLAGS[-1:] if args.native else FLAGS
    require(flags==env['flags'],'renderer flags must match')
    scripts=[SRC/f'{f}.js' for f in ('scene','renderer','probe','detail')]
    for s in scripts[:3]:require(digest(s.read_bytes())==env['scriptSha256'][s.name],'changed fixture source: '+s.name)
    summary={'startUtc':stamp(),'scriptSha256':{p.name:digest(p.read_bytes()) for p in [*scripts,Path(__file__)]},
             'sessions':[],'rounds':4 if env['smoke'] else 12,'warmups':2}
    code='\n'.join(f.read_text(encoding='utf8') for f in scripts)
    with sync_playwright() as pw:
        for sid in range(1 if env['smoke'] else 2):
            b=pw.chromium.launch(executable_path=str(args.browser.resolve()) if args.browser else None,
                headless=True,args=flags,timeout=60000)
            try:
                page=b.new_page(offline=True,viewport={'width':c['width'],'height':c['height']})
                page.evaluate('c=>{\n'+code+'\n window.d=detail(c);}',c)
                info=page.evaluate('()=>({renderer:d.environment.unmaskedRenderer,calibration:d.calibration,tiles:d.tileCount,groups:d.groupCount})')
                require(b.version==env['sessions'][0]['version'] and info['renderer']==env['sessions'][0]['webgl']['unmaskedRenderer'],'browser / renderer mismatch')
                require(info['calibration']['center']==[7]*3,'calibration')
                print('group bounds',sid,b.version,info,flush=True)
                a={'session':sid,'version':b.version,'startUtc':stamp(),**info}
                a.update(page.evaluate('([n,r,w])=>d.timing(n,r,w)',[sid,summary['rounds'],summary['warmups']]))
                print('timed',len(a['samples']),flush=True)
                a['timingEndUtc']=stamp()
                a['views']={}
                for i,cam in enumerate(c['cameras']):
                    name=cam['name'];rec=page.evaluate('i=>d.capture(i)',i)
                    ref=load(out/'raw'/f'{name}.json')[0]
                    for k in ('color','ids'):
                        raw=unpack(rec.pop(k))
                        data=np.frombuffer(raw,np.uint8).reshape(c['height'],c['width'],4)[::-1,:,:3].copy()
                        sha=digest(data.tobytes())
                        require(sha==ref[k]['rgb8_sha256'],f'non-identical {name} {k}: {sha}')
                        rec[k]={'rgb8_sha256':sha,'path':ref[k]['path']}
                    a['views'][name]=rec
                    print(name,rec['stats']['calls'],rec['stats']['triangles'],'RGB & ID match',flush=True)
                if sid==0 and not env['smoke']:
                    summary['travel']=page.evaluate('route=>d.travel(route)',load(out/'raw'/'travel.json'))
                    require(all(t['deltaRGB']==t['deltaID']==0 for t in summary['travel']),'movement mismatch')
                a['endUtc']=stamp();summary['sessions'].append(a)
            finally:b.close()
    summary['endUtc']=stamp()
    save(dest,summary)
    analyze(out)
if __name__=='__main__':main()
