#!/usr/bin/env python3
"""Check the local interactive inspector against the supplied captures with the reference software renderer."""
import argparse,json,os
from pathlib import Path
from playwright.sync_api import sync_playwright
from analyze import load,require
from run import FLAGS
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path)
    ap.add_argument('--browser',type=Path,default=os.getenv('CHROMIUM_BIN'))
    ap.add_argument('--preview-dir',type=Path,help='Optional scratch directory for local inspection')
    args=ap.parse_args();root=args.root.resolve();run=root/'evidence'
    budget=load(run/'budget.json')
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=str(args.browser.resolve()) if args.browser else None,headless=True,args=FLAGS,timeout=60000)
        try:
            page=b.new_page(offline=True,viewport={'width':1280,'height':930},accept_downloads=True)
            page.set_default_timeout(180000)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((root/'Inspector.html').as_uri())
            require(not errors,errors)
            require(page.evaluate('cfg')==load(run/'config.json'),'stale inspector config')
            if args.preview_dir:args.preview_dir.mkdir(parents=True,exist_ok=True)
            def draw(method):
                page.select_option('#method',method)
                page.click('#run')
                page.wait_for_function('()=>!busy')
                require(not errors,errors)
                v=page.evaluate('last')
                require(v is not None,page.locator('#msg').text_content())
                require(v['method']==method and v['gpuMs'] is None,'stale frame')
                print(method,v['stats']['candidate']['calls'],v['compare']['changedRgbPx'],flush=True)
                return v
            v=draw('group12');A=budget['cameraChecks']['main']['byMeshGroup']
            require(v['stats']['candidate']['calls']==A['calls'] and v['stats']['candidate']['triangles']==A['triangles'] and
                    not v['compare']['changedRgbPx'] and v['compare']['newVisible']==A['visibleIds'],'group12')
            require(page.evaluate('document.documentElement.scrollWidth<=1280'),'desktop overflow')
            page.locator('#stage').click(position={'x':420,'y':190})
            require('像素 (' in page.inner_text('#inspect'),'ID picking')
            if args.preview_dir:page.screenshot(path=str(args.preview_dir/'inspector.png'),full_page=True)
            with page.expect_download(timeout=15000) as d:page.click('#download')
            require(load(d.value.path())==v,'download')
            v=draw('wrong')
            require(v['compare']['changedRgbPx']==24326 and len(v['compare']['missing'])==45,'negative control')
            page.select_option('#display','change')
            v=draw('swap')
            require(v['compare']['outsideTarget']==0 and v['compare']['changedRgbPx']==5127 and not any(v['rollback'].values()),'rollback')
            for k in ('tight','stress','mask'):
                v=draw(k)
                q=next(d for d in budget['overlay'] if d['mode']==k)
                require(v['coverage']['candidate']['total']==q['channels']['depthTested']['sampleSum'] and
                        v['compare']['changedRgbPx']==q['changedRgbPx'],'coverage '+k)
                page.select_option('#display','coverage')
                if k=='mask':require(v['maskWrites']==29442,'mask depth')
            page.select_option('#camera','far')
            require(page.is_disabled('#download'),'stale export')
            v=draw('lod16')
            require(v['compare']['changedRgbPx']==3289 and v['compare']['changedIdPx']==1362,'far LOD')
            page.locator('#width').fill('57');page.locator('#yaw').fill('-17')
            v=draw('compact')
            require(v['camera']['width']==57 and v['camera']['yaw']==-17 and v['compare']['changedRgbPx']==0 and
                    v['stats']['candidate']['streamedBytes']==32*v['candidatesLod0'],'custom pose')
            page.click('#reset')
            require(page.input_value('#width')=='62' and page.input_value('#yaw')=='24','reset')
            page.set_viewport_size({'width':390,'height':860})
            require(page.evaluate('document.documentElement.scrollWidth<=390'),'mobile overflow')
            if args.preview_dir:page.screenshot(path=str(args.preview_dir/'inspector_mobile.png'),full_page=True)
            require(not errors,errors)
            print('PASS 8 live comparisons, stable ID picking, edited camera, JSON export, rollback and 390px layout')
        finally:b.close()
if __name__=='__main__':main()
