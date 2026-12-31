"""Run with Playwright and a local Chromium. Every document resource resolves locally with networking blocked."""
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright


def render_pdf(browser,folder,thumbs=None,preview=False):
    page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
    page.set_default_timeout(45000)
    # Bind only the report's own locally controlled files to one in-memory print origin.
    # This leaves the browser's file origin policy, network settings and system untouched.
    prefix='https://mistford.invalid/'
    def local_file(route):
        url=route.request.url
        if not url.startswith(prefix):
            return route.abort()
        path=(folder/url[len(prefix):]).resolve()
        if not path.is_relative_to(folder) or path.suffix not in {'.html','.png','.svg'} or not path.is_file():
            return route.abort()
        return route.fulfill(path=path)
    page.route('**/*',local_file)
    page.goto(prefix+'report/Mistford.html',wait_until='load',timeout=120000)
    page.emulate_media(media='print')
    page.evaluate('document.fonts.ready')
    print('PRINT_VIEW_READY',flush=True)
    # Encode full-size local renders for the PDF stream only. HTML and PNG remain lossless.
    page.evaluate("""async () => {
        const cache = new Map();
        for(const img of document.images){
            if(!img.naturalWidth || !img.src.endsWith('.png'))continue;
            const src=img.src;
            if(!cache.has(src)){
                const c=document.createElement('canvas');
                c.width=img.naturalWidth;c.height=img.naturalHeight;
                const ctx=c.getContext('2d',{alpha:false});
                ctx.drawImage(img,0,0);
                cache.set(src,c.toDataURL('image/jpeg',.95));
                c.width=c.height=1;
            }
            img.src=cache.get(src);
            await img.decode();
        }
    }""")
    count=page.locator('section.page').count()
    assert count>=1
    issues=page.evaluate("""() => Array.from(document.querySelectorAll('section.page')).map((s,i)=>{
        const a=s.getBoundingClientRect();
        const o=Array.from(s.querySelectorAll('header,h1,h2,h3,p,figure,figcaption,ul,ol,table,article,aside,img,blockquote,.strip,.content,.deck,div[data-check]')).filter(e=>{
            let b=e.getBoundingClientRect();
            const f=s.querySelector('footer');
            return b.right>a.right+.6 || b.left<a.left-.6 || b.top<a.top-.6 ||
              b.bottom>(f&&!e.classList.contains('coverShot')?f.getBoundingClientRect().top-10:a.bottom)+.6 ||
              (e.clientHeight && e.scrollHeight>e.clientHeight+2 && getComputedStyle(e).overflow!=='visible')
        }).map(e=>[e.tagName,e.className,e.textContent.slice(0,26),Math.round(e.getBoundingClientRect().bottom-a.top)]);
        return o.length ? [i+1,o]:null;
    }).filter(Boolean)""")
    missing=page.evaluate("Array.from(document.images).filter(x=>!x.naturalWidth).map(x=>x.getAttribute('src'))")
    if issues:
        print('OVERFLOW',issues,flush=True)
    if missing:
        print('NOT_FOUND',missing)
    if thumbs:
        thumbs.mkdir(exist_ok=True,parents=True)
        for n in range(count):
            page.locator('section.page').nth(n).screenshot(path=str(thumbs/f'p{n+1:02}.png'))
    assert preview or (not issues and not missing)
    print('PAGE_CHECK',count,'pages',len(issues),'errors',flush=True)
    page.pdf(path=folder/'report'/'Mistford.pdf',print_background=True,prefer_css_page_size=True,
             display_header_footer=False,tagged=True,outline=True)
    print('REPORT',count,'pages',len(issues),'errors',len(missing),'missing images')
    page.close()


def lab(browser,folder,thumbs=None,preview=False):
    page=browser.new_page(viewport={'width':1440,'height':970},device_scale_factor=1)
    page.set_default_timeout(40000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
    page.goto((folder/'Lab.html').as_uri(),wait_until='load')
    assert not errors,errors
    def choose(i):
        page.select_option('#pair',str(i))
        return page.evaluate("""async () => {
          let a=Array.from(document.querySelectorAll('.layer img')).filter(e=>e.offsetWidth);
          for(let e of a)await e.decode().catch(()=>{});
          let w=document.getElementById('frame').getBoundingClientRect();
          return a.map(e=>[e.getAttribute('alt'),e.naturalWidth,e.naturalHeight,
          Math.abs(w.width/w.height-e.naturalWidth/e.naturalHeight)<.001])
        }""")
    n=page.locator('#pair option').count()
    assert n==56,n
    bad=[]
    shots=set()
    for i in (range(n) if not preview else [17,18,19,20,21,22]):
        results=choose(i)
        assert len(results)==(1 if i>=23 else 2),(i,results)
        for x in results:
            if not x[-1]:
                bad.append((i,x))
            shots.add(x[0].split('，')[0])
    assert not bad,bad
    assert preview or len(shots)==33,len(shots)
    choose(19)
    assert page.locator('#leftsvg circle').count()>0
    page.check('#hud')
    assert page.locator('#leftsvg rect').count()==3
    page.select_option('#filter','hero')
    assert page.locator('#leftsvg circle').count()==9
    page.uncheck('#points')
    assert page.locator('#leftsvg circle').count()==0
    page.check('#points')
    for button,expected in [('onlyright',0),('onlyleft',100),('reset',50)]:
        page.click('#'+button)
        assert page.locator('#wipe').input_value()==str(expected)
    page.locator('#wipe').press('ArrowRight')
    assert page.locator('#percent').inner_text()=='51%'
    page.click('#reset')
    rect=page.locator('#frame').bounding_box()
    page.mouse.move(rect['x']+rect['width']*.5,rect['y']+rect['height']*.6)
    page.mouse.down()
    page.mouse.move(rect['x']+rect['width']*.26,rect['y']+rect['height']*.6,steps=5)
    page.mouse.up()
    assert int(page.locator('#wipe').input_value()) in (25,26,27)
    page.click('#prev')
    assert page.locator('#pair').input_value()=='18'
    page.click('#next')
    assert page.locator('#pair').input_value()=='19'
    for i in range(8):
        page.locator('#diagram').select_option(index=i)
        assert page.evaluate("document.getElementById('figure').decode().then(()=>true)")
    for i in range(10):
        page.locator('#yaw').select_option(index=i)
        assert page.locator('.cell').count()==80
    if not preview:
        choose(10)
        page.check('#rois')
        assert page.locator('#leftsvg .window').count()==7
        assert page.locator('#rightsvg .region').count()==3
        page.uncheck('#rois')
        assert '通' in page.locator('#routecards article').first.inner_text()
        assert '断' in page.locator('#routecards article').first.inner_text()
        for i in range(3):
            page.locator('#radius').select_option(index=i)
            assert '%' in page.locator('#routecards article').last.inner_text()
        choose(0)
        page.select_option('#agent','runner')
        assert '断' not in page.locator('#routecards article').first.inner_text()
        page.select_option('#agent','scout')
        assert '断' in page.locator('#routecards article').first.inner_text()
        page.select_option('#route','west')
        assert '断' not in page.locator('#routecards article').first.inner_text()
        page.select_option('#route','main')
    for i in (range(1) if preview else range(7)):
        page.locator('#arrival').select_option(index=i)
        assert page.evaluate("document.getElementById('arrivalimg').decode().then(()=>true)")
        assert page.locator('#arrivalsvg circle').count()==36
    for pad,valid_count in [(0,258),(12,159),(24,79)]:
        page.select_option('#padding',str(pad))
        assert page.locator('#sweep rect').count()==valid_count+1
    page.select_option('#padding','12')
    page.select_option('#validation','P0')
    assert '3186 / 3348' in page.locator('#refit').inner_text()
    if not preview:
        page.select_option('#arrival','fit_fork')
        assert '0 / 9' not in page.locator('#arrivaltally').inner_text()
        page.select_option('#arrival','blend_fork')
        assert '0 / 9' in page.locator('#arrivaltally').inner_text()
    if not preview:
        assert page.locator('#cuepic option').count()==10
        assert page.locator('#cueset option').count()==10
        for i in range(10):
            page.locator('#cuepic').select_option(index=i)
            assert page.evaluate("document.getElementById('cueimg').decode().then(()=>true)")
            page.locator('#cueset').select_option(index=i)
            assert page.locator('#cuetable tr').count()==7
        page.select_option('#cuepic','crown_N6_180')
        page.select_option('#cuefilter','walker')
        assert page.locator('#cuesvg path').count()==3
        page.select_option('#cuepic','pair_X0_180_P')
        page.select_option('#cuefilter','ring')
        assert page.locator('#cuesvg circle').count()==32
        assert page.locator('#cuesvg path').count()==1
        page.select_option('#cuepic','thin_X0_180_P')
        assert page.locator('#cuesvg path').count()==0
        page.select_option('#cuefilter','none')
        assert page.locator('#cuesvg circle').count()==0
        page.select_option('#cuefilter','signal')
        page.select_option('#cuepic','pair_X0_135')
        assert page.locator('#cuesvg circle').count()==27
        page.select_option('#cueset','tilt38_P')
        assert '37' in page.locator('#cuefailures').inner_text()
        print('COMPASS_OK 10 shots 10 profiles 7 schemes')
    assert page.locator('#turnsite option').count()==9
    assert '349 / 360' in page.locator('#turntruth').inner_text()
    assert '漏报' in page.locator('#turnbias').inner_text()
    assert '8 / 8' in page.locator('#turnsparse').inner_text()
    page.select_option('#turnstep','1')
    assert '349 / 360' in page.locator('#turnsparse').inner_text()
    page.select_option('#turnstep','45')
    page.select_option('#turnoffset','6')
    assert '漏报' not in page.locator('#turnbias').inner_text()
    page.select_option('#turnoffset','0')
    page.select_option('#turnproj','P')
    page.select_option('#turnsite','N6')
    assert '358 / 360' in page.locator('#turntruth').inner_text()
    page.select_option('#turnpitch','58')
    assert '360 / 360' in page.locator('#turntruth').inner_text()
    page.select_option('#turnsite','X0')
    page.select_option('#turnpitch','48')
    page.select_option('#turnproj','O')
    page.locator('#turnangle').press('ArrowRight')
    assert '187°' in page.locator('#turnvalue').inner_text()
    assert '贴面 7' in page.locator('#turncounts').inner_text()
    assert page.evaluate("Object.keys(d.turns).length===54")
    print('YAW_OK 54 curves, step, origin, projection, site, keyboard')
    print('GUIDANCE',1 if preview else 7,'images',3,'margins')
    assert not page.evaluate("graphCheck()")
    assert page.evaluate("d.truth.length")==288
    assert page.evaluate("Object.keys(d.assets).length")==384
    assert '不可达' in page.locator('#resultpath').inner_text()
    page.click('#swap')
    assert '不可达' not in page.locator('#resultpath').inner_text()
    page.click('#swap')
    page.check('#door')
    assert '不可达' in page.locator('#resultpath').inner_text()
    page.check('#stairs')
    assert '不可达' not in page.locator('#resultpath').inner_text()
    page.select_option('#destination','stash')
    assert '不可达' in page.locator('#resultpath').inner_text()
    page.check('#key')
    assert '不可达' not in page.locator('#resultpath').inner_text()
    page.select_option('#mapyaw','35')
    assert page.locator('#floormaps circle').count()==6
    assert page.locator('#items tr').count()==9
    assert page.locator('#commit').is_disabled()
    page.select_option('#biome','rain')
    assert '新增 无，移除 无' in page.locator('#diff').inner_text()
    for btn,plan in [('commit','rain-17'),('undo','mist-17'),('redo','rain-17'),('undo','mist-17')]:
        page.click('#'+btn)
        assert page.locator('#summaryplan').get_attribute('data-current')==plan
    page.select_option('#seed','42')
    page.click('#commit')
    assert page.locator('#redo').is_disabled()
    if thumbs:
        thumbs.mkdir(exist_ok=True,parents=True)
        for item in ['floor','ecology','approach','compass','sweepturn']:
            page.locator('#'+item).screenshot(path=thumbs/(item+'.png'))
    print('FLOORS_OK 288 ordered paths; ASSETS_OK 384 plans; HISTORY_OK')
    if not preview:
        import csv
        with (folder/'data'/'silhouette.csv').open(encoding='utf-8') as f:
            records=list(csv.DictReader(f))
        with (folder/'data'/'aperture_curve.csv').open(encoding='utf-8') as f:
            curve=list(csv.DictReader(f))
        count=page.evaluate("""tests=>tests.map(([view,cm])=>{
              const a=maskCounts(view,Number(cm));return [a.n,a.body,a.all,a.foot,a.ring];
        })""",[[r['view'],r.get('radius_cm',94)] for r in records+curve])
        assert len(count)==273
        for r,actual in zip(records+curve,count):
            expected=[int(r[k]) for k in ['nine','body_visible','body','foot_visible','foot']]
            assert actual==expected,(r,actual)
        assert page.locator('#silview option').count()==31
        page.click('#sildemo1')
        page.evaluate("document.getElementById('silimage').decode()")
        assert '1362 / 2170' in page.inner_text('#silvalues')
        assert page.locator('#silcontrast tr').count()==3
        assert page.locator('#silshape circle').count()==10
        page.click('#sil100')
        assert '310 / 310' in page.inner_text('#silvalues') and '孔径不同' in page.inner_text('#siltop')
        page.click('#sil094')
        assert '218 / 310' in page.inner_text('#silvalues')
        page.select_option('#silview','K_O45')
        page.evaluate("document.getElementById('silimage').decode()")
        assert '1409 / 2288' in page.inner_text('#silvalues')
        page.uncheck('#sildots')
        assert page.locator('#silshape circle').count()==1
        page.click('#sildemo2')
        assert '808 / 6333' in page.inner_text('#silvalues')
        assert page.locator('#sildial').is_hidden()
        page.check('#sildots')
        page.click('#sildemo1')
        page.evaluate("document.getElementById('silimage').decode()")
        if thumbs:
            thumbs.mkdir(exist_ok=True,parents=True)
            page.locator('#silhouette').screenshot(path=thumbs/'silhouette.png')
        print('SILHOUETTE_BROWSER_OK',len(records),'views',len(curve),'radii, render swaps and overlays')
    page.select_option('#filter','all')
    page.uncheck('#hud')
    choose(19 if preview else 0)
    page.evaluate('document.fonts.ready')
    for width in [1440,1100,960,740,420,360]:
        page.set_viewport_size({'width':width,'height':970})
        page.evaluate("window.scrollTo(0,0)")
        actual=page.evaluate("document.documentElement.scrollWidth")
        assert actual<=width,(actual,width)
        if thumbs and width in (1440,420):
            thumbs.mkdir(exist_ok=True,parents=True)
            page.screenshot(path=thumbs/f'lab{width}.png')
    assert not errors,errors
    print('LAB_OK',len(shots),'unique images',n,'modes',8,'diagrams',10,'follow cameras',6,'viewport widths')
    page.close()


def picking(browser,folder,thumbs=None):
    import csv
    page=browser.new_page(viewport={'width':1440,'height':1020},device_scale_factor=1)
    page.set_default_timeout(40000)
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith('file:') else r.abort())
    page.goto((folder/'Picking.html').as_uri(),wait_until='load')
    assert not errors,errors
    with (folder/'data'/'pointer_cases.csv').open(encoding='utf-8') as f:
        refs=list(csv.DictReader(f))
    actual=page.evaluate("""refs=>refs.map(([v,a,s,p])=>{
        const r=check(v,a,s,p);
        return {pick:r.pick,px:r.xy[0],py:r.xy[1],first:r.first,skip:r.skip,plain:r.plain,avoid:r.avoid,
                ix:r.goal?String(r.goal[0]):'',iy:r.goal?String(r.goal[1]):''};
    })""",[[r[k] for k in ['view','agent','site','policy']] for r in refs])
    assert len(refs)==len(actual)==1872
    for row,obs in zip(refs,actual):
        for k,val in obs.items():
            if k in ('px','py'):
                assert abs(float(row[k])-val)<.00001,(row,obs)
            else:
                assert row[k]==val,(row,obs)
    view_ids=page.eval_on_selector_all('#view option','ops=>ops.map(o=>o.value)')
    assert len(view_ids)==18
    for idx in view_ids:
        page.select_option('#view',idx)
        dims=page.evaluate("""async () => {const el=document.getElementById('still');await el.decode();
            const r=el.getBoundingClientRect();const b=document.getElementById('scene').getBoundingClientRect();
            return [el.naturalWidth,el.naturalHeight,r.width,r.height,b.width,b.height]}""")
        w,h,a,b,c,d=dims
        assert w and h and abs(a/b-w/h)<.001 and abs(a-c)<.1 and abs(d-b)<.1,(idx,dims)
    def verify(target,plain,avoid):
        actual=page.evaluate("()=>['pick','plain','avoid'].map(k=>document.getElementById('scene').dataset[k])")
        assert actual==[target,plain,avoid],actual
    def pointer(label):
        coords=page.evaluate("""s=>{
            const q=D.views[source].cam,[x,y]=anchor(q,s);
            const b=document.getElementById('scene').getBoundingClientRect();
            return [b.x+x*b.width/q.res[0],b.y+y*b.height/q.res[1]];
        }""",label)
        page.mouse.click(*coords)
    page.click('#demo1')
    verify('block.canopy','none','none')
    page.select_option('#policy','cut')
    verify('hero','0','0')
    page.check('#geometry')
    assert page.locator('#layer polygon').count()>=5
    page.uncheck('#geometry')
    page.click('#demo2')
    verify('sun','disconnected','disconnected')
    page.select_option('#view','B_O0')
    verify('sun','101','101')
    page.evaluate('window.scrollTo(0,0)')
    pointer('sun')
    verify('sun','101','101')
    assert '自由点击' in page.inner_text('#vis')
    pointer('hud')
    verify('hud.tray','none','none')
    pointer('island')
    verify('island','disconnected','disconnected')
    pointer('chest')
    assert page.locator('#scene').get_attribute('data-pick')=='chest'
    page.locator('#scene').focus()
    old=page.inner_text('#pixel')
    page.keyboard.press('Shift+ArrowLeft')
    assert page.inner_text('#pixel')!=old
    page.click('#demo3')
    verify('floor.plaza','36','disconnected')
    page.check('#avoid')
    assert '原路线可走' in page.inner_text('#route')
    page.select_option('#view','B_O0')
    page.select_option('#agent','cart')
    page.click('#sites button[value="pinch"]')
    verify('floor.north','33','35')
    assert page.locator('#layer polyline').count()==2
    for width in [1440,1100,960,740,420,360]:
        page.set_viewport_size({'width':width,'height':1020})
        page.evaluate('window.scrollTo(0,0)')
        actual=page.evaluate("document.documentElement.scrollWidth")
        assert actual<=width,(actual,width)
        if thumbs and width in (1440,420):
            thumbs.mkdir(exist_ok=True,parents=True)
            page.screenshot(path=thumbs/f'picking{width}.png',full_page=True)
    page.set_viewport_size({'width':1440,'height':1020})
    page.click('#demo1')
    page.check('#geometry')
    page.evaluate('window.scrollTo(0,0)')
    if thumbs:
        page.screenshot(path=thumbs/'pickingK.png')
    assert not errors,errors
    print('POINTER_BROWSER_OK',len(refs),'cases',len(view_ids),'shots, clicks, keyboard, avoidance, 6 viewport widths')
    page.close()


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--results',type=Path,required=True)
    p.add_argument('--browser',type=Path,help='Optional local Chromium executable')
    p.add_argument('--thumbs',type=Path,help='Optional screenshot directory, use outside the published results')
    p.add_argument('--task',choices=('lab','pdf','picking','all'),default='all')
    p.add_argument('--preview',action='store_true',help='Partial internal build only. Not release verification.')
    args=p.parse_args()
    folder=args.results.resolve()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(args.browser.resolve()) if args.browser else None,
            args=['--disable-gpu','--disable-background-networking'],headless=True)
        print('Chromium',browser.version)
        if args.task in ('pdf','all'):
            render_pdf(browser,folder,args.thumbs,args.preview)
        if args.task in ('lab','all'):
            lab(browser,folder,args.thumbs,args.preview)
        if args.task in ('picking','all'):
            picking(browser,folder,args.thumbs)
        browser.close()


if __name__=='__main__':
    main()
