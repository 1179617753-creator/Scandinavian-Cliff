"""Exercise the generated offline report in a fresh Playwright Chromium profile.
The page and all interactions stay local. The caller supplies an installed browser if desired.
"""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
from playwright.sync_api import sync_playwright


STATES=r"""
() => {
 const get=id=>document.getElementById(id);
 const choose=(id,val)=>{get(id).value=val;get(id).dispatchEvent(new Event("change"))};
 let views=0,svgViews=0,problems=[];
 const names=Array.from(get('pick').options,o=>o.value);
 const list=(msg)=>problems.push([get('pick').value,get('channel').value,get('mode').value,msg]);
 for(const name of names){
   choose('pick',name);
   for(const ch of ['texture','lightmap']){
     choose('channel',ch);
     for(const mode of ['status','density','shape']){
       choose('mode',mode);
       for(const pressed of ['true','false']){
         get('zoom').click();
         views++;
         if(get('zoom').getAttribute('aria-pressed')!==pressed)list('zoom');
         if(document.documentElement.scrollWidth>document.documentElement.clientWidth+1)list('horizontal overflow');
         let n=get('atlas').querySelectorAll('polygon').length;
         let missing=name==='F_lightmap_missing'&&ch==='lightmap';
         if(n!==(missing?0:(name==='A_Arc'?212:72)))list('triangle count');
         if(!missing){
           svgViews++;
           if(get('atlas').getBoundingClientRect().width<200)list('SVG size');
           if(!get('read').textContent.includes('三角形'))list('selection');
         } else if(!get('atlas').textContent.includes('缺失'))list('missing layer');
       }
     }
   }
 }
 choose('pick','A_Arc');choose('mode','status');
 return {cases:names.length,views,svgViews,problems}
}
"""
CENTROID=r"""
el => {
 let a=Array.from(el.points), m=el.getScreenCTM();
 let p=new DOMPoint(a.reduce((s,t)=>s+t.x,0)/3,a.reduce((s,t)=>s+t.y,0)/3).matrixTransform(m);
 return [p.x,p.y]
}
"""


def require(ok,what):
    if not ok:
        raise ValueError(what)


def exercise(browser,html,width,height,dest):
    ctx=browser.new_context(viewport=dict(width=width,height=height),offline=True,
                            device_scale_factor=1,locale='zh-CN',service_workers='block')
    page=ctx.new_page()
    page.set_default_timeout(12000)
    problems=[]
    page.on('pageerror',lambda e:problems.append(str(e)))
    page.on('request',lambda r:problems.append('outgoing network') if not r.url.startswith('file:') else None)
    page.goto(html.as_uri(),wait_until='load')
    text=lambda name:page.locator('#'+name).inner_text()
    require(text('td')=='512.00' and '0.39%' in text('measurement'),'initial state')
    if dest and width==1440:
        page.screenshot(path=str(dest/'review-desktop.png'),full_page=True)
    # A real pointer event on the centroid of a visible arch triangle.
    tri=page.locator('#atlas polygon').nth(17)
    tri.scroll_into_view_if_needed()
    x,y=tri.evaluate(CENTROID)
    page.mouse.click(x,y)
    require('三角形 17' in text('read'),'pointer did not select triangle 17')
    page.select_option('#pick','B_Trim')
    require('许可复用 36' in text('near') and text('hits')=='0','trim exemption')
    if dest and width==390:
        page.screenshot(path=str(dest/'review-mobile.png'),full_page=True)
    page.locator('#lod').focus()
    page.keyboard.press('ArrowRight')
    page.keyboard.press('ArrowRight')
    require('25.88%' in text('measurement'),'LOD 4 trilinear reading')
    page.select_option('#fill','full')
    require('目标色损失 0.00%' in text('measurement'),'full dilation reading')
    page.select_option('#pick','F_thin_sliver')
    require(int(text('hits'))>0,'overlap')
    page.select_option('#pick','F_gap_only')
    require(text('hits')=='0' and text('gap')=='1.500','padding')
    page.select_option('#pick','F_lightmap_missing')
    require(page.locator('#channel').input_value()=='lightmap' and text('td')=='—','missing lightmap')
    states=page.evaluate(STATES)
    require(not states['problems'] and not problems,str([width,states['problems'][:6],problems]))
    require((states['cases'],states['views'],states['svgViews'])==(19,228,222),'state coverage')
    dims=page.evaluate('() => [document.documentElement.scrollWidth,document.documentElement.scrollHeight]')
    ctx.close()
    return dict(viewport=[width,height],document=dims,pointer_triangle=17,keyboard_lod=4,
                horizontal_overflows=0,unexpected_network_requests=0,**states)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html',type=Path)
    parser.add_argument('--executable',type=Path)
    parser.add_argument('--screens',type=Path,help='Optional new directory to store two viewport captures')
    opt=parser.parse_args()
    file=opt.html.resolve()
    require(file.name=='review.html' and file.is_file(),'Use only the generated offline report')
    if opt.screens:
        opt.screens.mkdir(parents=True,exist_ok=False)
    with sync_playwright() as pw:
        exe=str(opt.executable.resolve()) if opt.executable else None
        browser=pw.chromium.launch(headless=True,executable_path=exe)
        try:
            rows=[exercise(browser,file,w,h,opt.screens)
                  for w,h in ((1440,1000),(900,820),(390,844),(320,680))]
            print(json.dumps(dict(status='PASS',playwright=version('playwright'),engine=browser.version,
                    scope='local headless Chromium. CSS viewport widths, not physical devices.',
                    rendered_states=sum(row['views'] for row in rows),runs=rows),indent=2))
        finally:
            browser.close()


if __name__=='__main__':
    main()
