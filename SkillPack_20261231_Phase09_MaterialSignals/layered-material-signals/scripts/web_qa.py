"""Exercise genuine Chromium WebGL2 shader outputs and use actual pointer/PNG operations."""
from pathlib import Path
import argparse,io,json,zipfile,subprocess,os
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from audit import angle,srgb,changed
import sys

def run(out,exe=None,blender='blender',threads=6):
    out=Path(out).resolve();proof=out/'proof';raw=out/'raw';tmp=out/'webtmp';tmp.mkdir(exist_ok=True)
    get=lambda c,k:np.load(raw/c/(k+'.npy'),allow_pickle=False,mmap_mode='r')
    tex=lambda k:np.asarray(Image.open(out/'input'/(k+'.png')))
    original=tex('effects')
    limits=tex('limits');h,w=original.shape[:2]
    rows=[];metrics={}
    def record(s,c):
        rows.append([s,bool(c)])
        if not c:print('FAIL',s,flush=True)
    def compare(s,a,b,tol=3e-6):
        err=np.abs(a.astype(np.float64)-np.asarray(b,dtype=np.float64))
        metrics[s]={'max_abs':float(np.max(err)),'mae':float(np.mean(err)),'threshold':tol,
                    'over_threshold':int(np.count_nonzero(err>tol))}
        record(s,np.isfinite(a).all() and np.all(err<=tol))
    def same(s,a,b):
        metrics[s+'_mismatch_values']=int(np.count_nonzero(a!=b))
        record(s,np.array_equal(a,b))
    def save():
        (proof/'web_qa.json').write_text(json.dumps(dict(total=len(rows),failed=[s for s,c in rows if not c],
            metrics=metrics,checks=rows),indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    with sync_playwright() as playwright:
        browser=playwright.chromium.launch(headless=True,executable_path=exe,
            args=['--use-gl=angle','--use-angle=swiftshader'])
        ctx=browser.new_context(viewport={'width':1390,'height':1040},offline=True,accept_downloads=True)
        page=ctx.new_page()
        errors=[];traffic=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:traffic.append(r.url.split(':')[0]))
        page.goto((proof/'NorthQuay_07.html').as_uri())
        page.locator('#loading').wait_for(state='hidden',timeout=30000)
        cap=page.evaluate('()=>P09.capabilities()')
        metrics.update(browser=browser.version,device=cap)
        print('RENDERER',cap,flush=True)
        record('float_readback',cap['float'] and cap['error']==0)
        record('unpack_is_straight',not cap['unpack'])
        def click(group,v):page.locator('#'+group+' button[data-v="'+str(v)+'"]').click()
        def choice(k,v):page.locator('#'+k).select_option(str(v))
        def save_download(path,fn):
            with page.expect_download(timeout=30000) as event:fn()
            dl=event.value;dl.save_as(path);assert dl.failure() is None
        def read(k):
            dest=tmp/'native_buffer.bin'
            save_download(dest,lambda:page.evaluate("""pass=>{
              const data=pass===-1?P09.bytes():P09.read(pass);
              const a=document.createElement('a'),url=URL.createObjectURL(new Blob([data]));
              a.href=url;a.download='qa-buffer.bin';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
            }""",k))
            if k==-1:return np.fromfile(dest,'uint8').reshape(h,w,4)
            return np.fromfile(dest,'<f4').reshape(h,w,4)[::-1].copy()
        for x in (1390,1024,800,390,360):
            page.set_viewport_size({'width':x,'height':1040})
            record('fits_'+str(x),page.evaluate('()=>document.documentElement.scrollWidth<=window.innerWidth'))
        page.set_viewport_size({'width':1390,'height':1040})
        page.evaluate("()=>{window.p09Before=P09.bytes();}")
        mask=read(20)
        same('float_mask_bytes',np.rint(mask*255).astype('uint8'),original)
        for v in [0,1]:
            region=original[...,3]==v
            same('low_A_'+str(v),np.rint(mask[region,:3]*255).astype('uint8'),original[region,:3])
        # Real browser counterexample. No canvas readback is used to store user data.
        bad=page.evaluate("""()=>{
          const a=P09.bytes(),c=document.createElement('canvas');c.width=768;c.height=512;
          const t=c.getContext('2d',{willReadFrequently:true});
          t.putImageData(new ImageData(new Uint8ClampedArray(a),768,512),0,0);
          const b=t.getImageData(0,0,768,512).data;let all=0,zero=0,one=0,alpha=0;
          for(let i=0;i<a.length;i+=4){
            if(a[i]!=b[i]||a[i+1]!=b[i+1]||a[i+2]!=b[i+2]){
              all++;if(a[i+3]===0)zero++;if(a[i+3]===1)one++;
            }if(a[i+3]!=b[i+3])alpha++;
          }return {rgb_changed:all,alpha_0_rgb_changed:zero,alpha_1_rgb_changed:one,alpha_changed:alpha};
        }""")
        metrics['canvas_negative']=bad;record('canvas_negative_detected',bad['alpha_0_rgb_changed']>0)
        aov=read(21);rmh=read(22);nts=read(23);bc=read(24)
        compare('local_weights',aov[...,:3],get('local','Weights'))
        compare('local_stain',aov[...,3],get('local','Controls')[...,2])
        compare('local_rmh',rmh[...,:3],get('local','RMH'))
        compare('local_rain',rmh[...,3],get('local','Controls')[...,1])
        compare('local_nts',nts[...,:3],get('local','NTS'))
        compare('local_bc',bc[...,:3],get('local','BC'))
        color=read(0)
        Image.fromarray(np.rint(np.clip(color[...,:3],0,1)*255).astype('uint8')).save(proof/'web_light.png')
        record('ggx_finite_and_varied',np.isfinite(color).all() and np.std(color[...,:3])>.05)
        save_download(proof/'NorthQuay_PBR.zip',lambda:page.locator('#pbr').click())
        with zipfile.ZipFile(proof/'NorthQuay_PBR.zip') as z:
            record('zip_integrity',z.testzip() is None and len(z.namelist())==7)
            record('no_fake_ao','placeholder' in json.loads(z.read('material.json'))['ORM'][0])
            def png(k):
                with Image.open(io.BytesIO(z.read(k+'.png'))) as im:return np.asarray(im)
            same('zip_mask_exact',png('Effects_RGBA8'),original)
            compare('zip_basecolor_codes',png('BaseColor_sRGB'),np.rint(255*srgb(get('local','BC'))),1)
            orm=png('ORM_linear')
            record('zip_ao_placeholder',np.all(orm[...,0]==255))
            compare('zip_roughness_metallic_codes',orm[...,1:],np.rint(get('local','RMH')[...,:2]*255),1)
            glmap=png('Normal_GL');dx=png('Normal_DX')
            compare('zip_normal_codes',glmap,np.rint(255*get('local','NTS')),1)
            same('zip_dx_unaffected',glmap[...,[0,2]],dx[...,[0,2]])
            same('zip_dx_inversion',255-glmap[...,1],dx[...,1])
            rel=png('Relief_U16')
            record('zip_height_precision',rel.max()>32768 and rel.ndim==2)
            compare('zip_relief_u16_codes',rel,np.rint(np.clip(get('local','RMH')[...,2]/.26,0,1)*65535),1)
        for v,c in [(0,'dry'),(2,'global')]:
            click('scope',v)
            compare('web_scope_'+c,read(22)[...,:3],get(c,'RMH'))
            record(c+'_export_guard',page.locator('#pbr').is_disabled())
        same('preview_no_data_write',read(-1),original)
        click('scope',1)
        for var,c,mode,key in [(1,'bad_gamma',22,'RMH'),(2,'linear',21,'Weights'),(3,'bad_wear',22,'RMH'),
             (4,'bad_stain',24,'BC'),(5,'bad_average',23,'NTS'),(6,'bad_y',23,'NTS'),(7,'bad_scope',22,'RMH')]:
            choice('variant',var); compare(c+'_shader',read(mode)[...,:3],get(c,key),4e-6)
            record(c+'_no_pbr',page.locator('#pbr').is_disabled())
        choice('variant',0)
        same('variant_no_write',read(-1),original)
        choice('pass',6)
        page.locator('#split').focus();page.keyboard.press('End')
        record('comparison_no_pbr',page.locator('#pbr').is_disabled())
        page.keyboard.press('Home')
        record('local_export_ready',page.locator('#pbr').is_enabled())
        def stroke(x0,y0,x1,y1):
            q=page.locator('canvas').bounding_box()
            def pos(x,y):return q['x']+(x+.5)*q['width']/w,q['y']+(y+.5)*q['height']/h
            page.mouse.move(*pos(x0,y0));page.mouse.down()
            page.mouse.move(*pos(x1,y1),steps=8);page.mouse.up()
        for c,erase,coords in [(0,1,(350,204,466,240)),(1,1,(12,10,15,136)),
                              (2,0,(55,226,114,367)),(3,0,(368,112,600,166))]:
            click('channel',c); click('tool',erase)
            stroke(*coords)
            edited=read(-1);changed_px=edited[...,c]!=original[...,c]
            key='brush_'+'RGBA'[c]
            metrics[key+'_changed']=int(changed_px.sum());record(key+'_nonempty',changed_px.sum()>25)
            keep=[k for k in range(4) if k!=c]
            same(key+'_other_channels',edited[...,keep],original[...,keep])
            allowed=[np.ones((h,w),bool),(limits[...,0]>0)&(limits[...,1]>0),limits[...,2]>0,limits[...,3]>0][c]
            record(key+'_gate',not np.any(changed_px&~allowed))
            page.locator('#undo').click();same(key+'_undo',read(-1),original)
            page.locator('#redo').click();same(key+'_redo',read(-1),edited)
            page.locator('#undo').click()
        click('channel',3);click('tool',1)
        stroke(111,216,179,257)
        same('locked_lighthouse_unchanged',read(-1),original)
        click('tool',2);stroke(438,261,524,328)
        bound=page.evaluate('()=>P09.selection()')
        metrics['selection_bounds']=bound
        selected=np.zeros((h,w),bool);selected[bound[1]:bound[3],bound[0]:bound[2]]=True
        click('tool',1);stroke(387,270,601,318)
        after=read(-1);n=int(np.count_nonzero(after!=original));metrics['stroke_changed_bytes']=n
        mip=page.evaluate(Path(__file__).with_name('mip_probe.js').read_text(encoding='utf8'))
        metrics['mips']=mip
        for m in mip:
            tag='mip_'+str(m['lod'])+'_'+m['mode']
            record(tag+'_guard',m['guard']==0 and m['badInside']==0 and m['inside']>0)
            record(tag+'_sensitivity',m['spill']>0 if m['lod'] else m['spill']==0 and m['inside']==n)
        record('selected_stroke',n>1000 and n<=int(selected.sum()))
        same('selection_preserves_outside',after[~selected],original[~selected])
        same('selection_preserves_rgb',after[...,:3],original[...,:3])
        after_rmh=read(22)[...,:3];after_nts=read(23)[...,:3]
        same('shader_offscope_rmh',after_rmh[~selected],rmh[~selected,:3])
        same('shader_offscope_normal',after_nts[~selected],nts[~selected,:3])
        same('shader_bc_protected',read(24)[...,:3],bc[...,:3])
        same('shader_mh_protected',after_rmh[...,1:],rmh[...,1:3])
        click('target',1);same('other_instance_clean',read(-1),tex('dry'))
        record('separate_undo',page.locator('#undo').is_disabled())
        record('separate_selection',page.evaluate('()=>P09.selection()') is None)
        click('target',0);same('return_preserves_stroke',read(-1),after)
        page.locator('#clear').click()
        same('clear_selection_preserves_bytes',read(-1),after)
        save_download(proof/'web_stroke.png',lambda:page.locator('#save').click())
        same('download_rgba_exact',np.asarray(Image.open(proof/'web_stroke.png')),after)
        page.locator('#reset').click();same('reset_original',read(-1),original)
        page.locator('#load').set_input_files(str(proof/'web_stroke.png'))
        page.get_by_text('已导入整张遮罩',exact=False).wait_for()
        same('reimport_exported_png',read(-1),after)
        page.locator('#load').set_input_files(str(out/'input'/'effects.png'))
        # Read state after image decode, including compressed, filtered scanlines.
        page.get_by_text('已导入整张遮罩',exact=False).wait_for()
        for _ in range(20):
            if np.array_equal(read(-1),original):break
        same('reimport_filtered_png',read(-1),original)
        corrupt=bytearray((proof/'web_stroke.png').read_bytes());corrupt[-20]^=1
        page.locator('#load').set_input_files(dict(name='bad.png',mimeType='image/png',buffer=bytes(corrupt)))
        page.get_by_text('CRC 错误',exact=False).wait_for()
        same('reject_corrupt_png_no_change',read(-1),original)
        record('runtime_errors',not errors and page.evaluate('()=>P09.capabilities().error')==0)
        record('offline_only',not any(k in ('http','https','ws','wss') for k in traffic))
        metrics['requests_by_scheme']=traffic;metrics['errors']=errors
        browser.close();save()
    print('WebGL and brush tests done. Replaying edited pixels in Cycles.',flush=True)
    with (out/'replay.log').open('w') as log:
        subprocess.run([blender,'-b','--factory-startup','-t',str(threads),'--python-exit-code','1',
           '--python',str(Path(__file__).resolve().parent/'render.py'),'--',str(out),'--stage','replay'],
           stdout=log,stderr=subprocess.STDOUT,check=True)
    compare('native_replay_rmh',after_rmh,get('web_stroke','RMH'))
    compare('native_replay_nts',after_nts,get('web_stroke','NTS'))
    native_mask=np.dstack([get('web_stroke','InputRGB'),get('web_stroke','Controls')[...,0]])
    same('native_replay_rgba',np.rint(255*native_mask).astype('uint8'),after)
    same('native_replay_bc',get('web_stroke','BC'),get('local','BC'))
    for k in ['RMH','NTS','WorldN','Image']:
        same('native_replay_offscope_'+k,get('web_stroke',k)[~selected],get('local',k)[~selected])
    nimg=int(np.sum(changed(get('web_stroke','Image'),get('local','Image'))))
    metrics['native_replay_image_changed']=nimg
    record('native_replay_visible',nimg>1000 and nimg<=n)
    metrics['native_replay_angle_max_deg']=float(np.max(angle(after_nts*2-1,get('web_stroke','NTS')*2-1)))
    save();fail=[s for s,c in rows if not c]
    print('WEB QA',len(rows),'checks, failed',fail)
    if fail:raise AssertionError(fail)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path);p.add_argument('--browser');p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=6)
    a=p.parse_args();run(a.out,a.browser,a.blender,a.threads)

