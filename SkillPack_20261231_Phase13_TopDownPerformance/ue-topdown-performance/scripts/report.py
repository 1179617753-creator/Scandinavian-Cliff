#!/usr/bin/env python3
"""Bind the supplied 5-view reference experiment to its offline dashboard and optionally print a PDF."""
from pathlib import Path
import argparse,csv,json,os
from playwright.sync_api import sync_playwright
from analyze import load,require
from policy import choose
def bind(root):
    out=root/'evidence'
    budget=load(out/'budget.json')
    if not budget.get('detailStudy') or budget['smoke']:raise ValueError('requires full primary + detail runs')
    rows=[]
    with (out/'views.csv').open(encoding='utf-8-sig',newline='') as f:
        for rec in csv.DictReader(f):
            rows.append({k:v if k in ('method','camera') else (None if not v else json.loads(v.lower())) for k,v in rec.items()})
    photos={}
    for name in budget['cameraChecks']:
        photos[name]={a['method']:a['color']['path'] for a in load(out/'raw'/f'{name}.json')}
    with (out/'geometry.csv').open(encoding='utf-8-sig',newline='') as f:geo=list(csv.DictReader(f))
    tex=[]
    with (out/'mips.csv').open(encoding='utf-8-sig',newline='') as f:
        texrows=[r for r in csv.DictReader(f) if r['format']=='RGBA8']
    for name,title in [('bank','地面'),('bloom','花朵')]:
        a=[int(v['bytes']) for v in texrows if v['resource']==name]
        tex.append(dict(name=title,first=a[0],tail=sum(a[1:]),total=sum(a)))
    other={'deck':{a['name']:a['color']['path'] for a in load(out/'raw'/'overlay.json')},'tex':tex,'geo':geo,'swapNear':load(out/'raw'/'swap.json')[1]['views']['near']['color']['path']}
    data=dict(b=budget,photos=photos,other=other,rows=rows,summary=load(out/'validation.json'))
    # The narrative and figures in Report.html describe the released reference dataset only.
    if not (budget['worldInstances']==3176 and budget['caseCount']==95 and budget['detailStudy']['views']['main']['calls']==115 and
            budget['seed']==130731 and budget['resolution']==[960,576]):raise ValueError('not the reference experiment')
    return 'window.ESTUARY='+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--browser',type=Path,default=os.getenv('CHROMIUM_BIN'))
    p.add_argument('--bind',action='store_true',help='Write generated dashboard.js to evidence directory')
    p.add_argument('--pdf',type=Path,help='Write a local PDF')
    args=p.parse_args();root=args.root.resolve();out=root/'evidence'
    js=bind(root)
    if args.bind:(out/'dashboard.js').write_text(js,encoding='utf8')
    else:require((out/'dashboard.js').read_text(encoding='utf8')==js,'stale dashboard')
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=str(args.browser.resolve()) if args.browser else None,
            headless=True,args=['--disable-background-networking'])
        try:
            page=b.new_page(offline=True,viewport={'width':1300,'height':880},accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto((root/'Report.html').as_uri());page.evaluate('document.fonts.ready')
            require(not errors,errors)
            require(page.locator('.page').count()==11,'page count')
            require(page.evaluate('Array.from(document.images).every(i=>i.complete&&i.naturalWidth===960)'),'broken images')
            def selection():
                return page.evaluate('current.selection')
            require(selection()==choose(out)['selection'],'default choice')
            page.locator('#maxupload').fill('16384')
            require(selection()==choose(out,bytes_per_frame=16384)['selection'],'upload choice')
            page.locator('#view').select_option('all')
            require(selection() is None,'all views')
            page.locator('#maxcalls').fill('-1')
            require(page.locator('#download').is_disabled(),'negative input')
            page.locator('#reset').click()
            with page.expect_download(timeout=10000) as event:page.locator('#download').click()
            dl=event.value;f=dl.path()
            require(load(f)['patch']==choose(out)['patch'],'downloaded patch')
            page.set_viewport_size({'width':390,'height':880})
            require(page.evaluate('document.documentElement.scrollWidth<=390'),'mobile overflow')
            page.set_viewport_size({'width':1300,'height':880})
            page.emulate_media(media='print')
            page.evaluate('document.fonts.ready')
            heights=page.evaluate("""Array.from(document.querySelectorAll('.page')).map(p=>{
                const body=p.querySelector('main').getBoundingClientRect(),foot=p.querySelector('footer').getBoundingClientRect();
                return [p.id,Math.round(foot.top-body.bottom),Math.round(p.getBoundingClientRect().bottom-foot.bottom),p.scrollWidth-p.clientWidth]})""")
            print('page, gutter, bottom, overflow',heights)
            require(not errors,errors)
            if args.pdf:
                page.evaluate("""document.querySelectorAll('a[href]').forEach(a=>a.removeAttribute('href'))""")
                page.pdf(path=str(args.pdf),print_background=True,prefer_css_page_size=True,tagged=True,
                    margin={'top':'0','right':'0','bottom':'0','left':'0'})
            require(all(gutter>=0 and bottom>=12 and extra<=1 for _,gutter,bottom,extra in heights),'report overflow')
            print('PASS 11 pages, local images, budget selection, reset, JSON export, 390px layout and print checks')
        finally:b.close()
if __name__=='__main__':main()
