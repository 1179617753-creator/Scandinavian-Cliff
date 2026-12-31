from pathlib import Path
import json,sys,os
from playwright.sync_api import sync_playwright
pagefile=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2])
out.mkdir(exist_ok=True)
if (out/'browser.json').exists(): raise FileExistsError('Use a new report directory')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('P11_CHROMIUM'),args=['--disable-gpu'],headless=True)
    tab=b.new_page(viewport={'width':1280,'height':916},device_scale_factor=1,offline=True)
    issues=[];calls=[];history=[]
    tab.on('pageerror',lambda e:issues.append(str(e)))
    tab.on('request',lambda r:calls.append(r.url.split(':')[0]))
    tab.goto(pagefile.as_uri(),wait_until='load',timeout=90000)

    if issues: raise RuntimeError(issues)
    assert not issues
    def read(name):
        t=tab.evaluate("""()=>{const c=document.querySelector('#B canvas');
            const a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
            let nf=0;for(let i=0;i<a.length;i+=4) if(a[i]>85||a[i+1]>95)nf++;
            return {pixels:nf,time:document.querySelector('#time').textContent,
             meters:document.querySelector('#B .meter').innerText,desc:document.querySelector('#desc').innerText,
             overflow:document.documentElement.scrollWidth>window.innerWidth}
             }""")
        history.append(dict(case=name,**t))
        assert t['pixels']>4000 and not t['overflow'],(name,t)
        return t
    read('initial')
    tab.locator('#mode').select_option('Walk_IP')
    assert '738.462 mm' in read('ip')['meters']
    tab.locator('#advance').check()
    assert '0.055 mm' in read('placed')['meters']
    tab.locator('#play').click()
    tab.wait_for_function("document.getElementById('frame').value !== '12'")
    tab.locator('#play').click()
    for m in ['Idle','Rest','NEG_LocalCopy','NEG_AlignedFK','NEG_Twist','NEG_PelvisTravel']:
        tab.locator('#mode').select_option(m)
        r=read(m)
        if m=='Rest': assert tab.locator('#play').is_disabled()
        if m=='NEG_LocalCopy':assert '256.255' in r['meters']
        if m=='NEG_AlignedFK':assert '20.281' in r['meters']
        if m=='NEG_PelvisTravel':assert '0.000 m' in r['meters']
        if m=='NEG_Twist':
            assert '0.00%' in r['meters']
            tab.locator('#mix').check();tab.locator('#bones').uncheck()

            tab.locator('#bones').check();tab.locator('#mix').uncheck()
    tab.locator('#follow').uncheck()
    tab.locator('#frame').focus();tab.keyboard.press('End')
    assert '40.0' in read('end')['time']
    tab.locator('#back').click();assert '39.0' in read('prev')['time']
    tab.locator('#next').click();assert '40.0' in read('next')['time']
    bounds=[]
    for mode in ['Rest','NEG_Twist','Walk_RM','Walk_IP']:
        tab.locator('#mode').select_option(mode)
        for follow in (True, False):
            tab.locator('#follow').set_checked(follow)
            for yaw in (0,90,180,-110):
                edge=tab.evaluate("""yaw=>{document.querySelector('#yaw').value=yaw;draw();
                let q=data.B.points;let left=W,top=H,right=W,bottom=H;
                for(let k=0;k<q.length;k+=3){left=Math.min(left,q[k]);top=Math.min(top,q[k+1]);right=Math.min(right,W-q[k]);bottom=Math.min(bottom,H-q[k+1]);}
                return [left,top,right,bottom]}""",yaw)
                assert min(edge)>2,(mode,follow,yaw,edge)
                bounds.append(dict(mode=mode,follow=follow,yaw=yaw,margins=edge))
    tab.locator('#mode').select_option('NEG_PelvisTravel')
    tab.set_viewport_size({'width':390,'height':860})

    read('mobile')
    print('browser',b.version,'requests',calls,'errors',issues,'tests',len(history))
    assert not issues and calls==['file']
    (out/'browser.json').write_text(json.dumps({'browser':b.version,'schemes':calls,'tests':history,'canvasBounds':bounds,'errors':issues},ensure_ascii=False,indent=2),encoding='utf8')
    b.close()
