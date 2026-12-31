"""Compare Cycles AOVs, image outputs and a separate shortest-arc normal oracle."""
import json,csv,argparse,shutil
from pathlib import Path
import numpy as np
from PIL import Image

def norm(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def srgb(v):return np.where(v<=.0031308,v*12.92,1.055*np.maximum(0,v)**(1/2.4)-.055)
def linear(v):return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def angle(a,b):
    a,b=norm(a.astype(float)),norm(b.astype(float))
    return np.rad2deg(np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),np.sum(a*b,axis=-1)))
def mix(a,b,r):return a+(b-a)*r
def direct(v):
    x=np.maximum(0,v)
    return np.rint(255*np.clip(srgb(x/(1+x)),0,1)).astype('uint8')
def stats(v):
    return dict(mean=float(np.mean(v,dtype=np.float64)),p50=float(np.percentile(v,50)),p95=float(np.percentile(v,95)),max=float(np.max(v)))
def changed(a,b,tol=1e-6):
    d=np.abs(a-b)
    return (d.max(-1) if d.ndim==3 else d)>tol

def run(out):
    out=Path(out)
    proof=out/'proof';src=out/'input';raw=out/'raw'
    get=lambda c,k:np.load(raw/c/(k+'.npy'),allow_pickle=False,mmap_mode='r')
    tex=lambda k:np.asarray(Image.open(src/(k+'.png')))
    here=lambda k:get('local',k)
    dry=lambda k:get('dry',k)
    job=json.loads((proof/'render.json').read_text())
    facts={};checks=[]
    def check(key,v):
        checks.append((key,bool(v)))
    def close(key,a,b,tol=2e-6):
        err=float(np.max(np.abs(np.asarray(a)-np.asarray(b))))
        facts[key+'_max_error']=err
        check(key,np.isfinite(err) and err<=tol)
    def exact(key,a,b):
        facts[key+'_unequal_values']=int(np.sum(a!=b))
        check(key,np.array_equal(a,b))
    def count(key,mask,minimum=1):
        n=int(np.count_nonzero(mask));facts[key]=n
        check(key,n>=minimum);return n
    check('cycles_cpu',job['render']=='CYCLES' and job['device']=='CPU')
    check('closest_contract',job['samples']==1 and job['max_bounces']==0 and job['filter']=='BOX')
    check('native_node_groups',len(job['groups'])==4 and all(v>5 for v in job['groups'].values()))
    src8=tex('effects');mask=src8.astype(float)/255;limit=tex('limits').astype(float)/255
    surf=tex('surface').astype(float)/255
    h,w=mask.shape[:2]
    facts['width']=w;facts['height']=h;facts['texels']=w*h
    r,g,b,a=np.moveaxis(mask,-1,0)
    edge,contact,stain_region,wet_region=np.moveaxis(limit,-1,0)
    h0,h1,r0,r1=np.moveaxis(surf,-1,0)
    raw_read=np.dstack((here('InputRGB'),here('Controls')[...,0]))
    bytes_read=np.rint(raw_read*255).astype('uint8')
    for i,k in enumerate('RGBA'):
        exact('raw_'+k,src8[...,i],bytes_read[...,i])
        count('distinct_levels_'+k,np.bincount(src8[...,i].ravel(),minlength=256)>0,150)
    count('overlap_sum_gt_1',mask.sum(-1)>1.0,5000)
    for alpha in (0,1,2,127,128,254,255):
        where=src8[...,3]==alpha
        count('alpha_'+str(alpha)+'_texels',where)
        exact('alpha_'+str(alpha)+'_rgb',bytes_read[where,:3],src8[where,:3])
    close('raw_normalized',raw_read,mask)
    close('enamel_srgb',here('EnamelLinear'),linear(tex('enamel')/255.))
    close('gamma_negative_mechanism',get('bad_gamma','InputRGB'),linear(mask[...,:3]))
    close('color_negative_mechanism',get('bad_color','EnamelLinear'),tex('enamel')/255.)
    exact('gamma_alpha_preserved',get('bad_gamma','Controls')[...,0],here('Controls')[...,0])
    facts['middle_gray_128']={'correct_data':float(here('InputRGB')[2,125,0]),'bad_srgb':float(get('bad_gamma','InputRGB')[2,125,0])}
    count('gamma_wrong_mask_pixels',changed(here('InputRGB'),get('bad_gamma','InputRGB')),5000)
    count('gamma_wrong_color_pixels',changed(here('BC'),get('bad_color','BC')),5000)
    exact('color_negative_keeps_rmh',get('bad_color','RMH'),here('RMH'))

    # Independent reference for an endpoint-safe threshold, full image.
    shift=np.clip((h1-h0)/.30,-1,1);q=np.clip((r-(.5-.26*shift))/.40+.5,0,1)
    coverage=q*q*(3-2*q);chip=g*edge*contact;weight=coverage*(1-chip);stain=b*stain_region;wet=a*wet_region
    scope=wet>0
    close('weight_triplet',here('Weights'),np.dstack([coverage,weight,chip]))
    close('scope_triplet',here('Controls'),np.dstack([a,wet,stain]))
    close('endpoint_R0',here('Weights')[r==0,0],0,0)
    close('endpoint_R1',here('Weights')[r==1,0],1,0)
    close('conditional_chip',here('Weights')[(edge==0)|(contact==0),2],0,0)
    close('stain_lock',here('Controls')[stain_region==0,2],0,0)
    close('wet_lock',here('Controls')[wet_region==0,1],0,0)
    count('height_changes_vs_linear',changed(here('Weights')[...,0],get('linear','Weights')[...,0]),1000)
    eqmid=(r>.42)&(r<.58)
    for key,region in [('higher_coat',eqmid & (h1-h0>.10)),('lower_coat',eqmid & (h1-h0<-.10))]:
        count(key+'_samples',region,50)
        delta=here('Weights')[...,0]-get('linear','Weights')[...,0]
        facts[key+'_mean_delta']=float(delta[region].mean())
        check(key+'_direction',np.all(delta[region]>0) if key=='higher_coat' else np.all(delta[region]<0))
    for n,region in [('zero',r==0),('one',r==1)]:
        count('leaky_height_at_'+n,region&changed(here('Weights')[...,0],get('bad_height','Weights')[...,0]),10)
    count('bad_wear_ineligible',((edge==0)|(contact==0))&changed(get('bad_wear','RMH'),here('RMH')),100)
    count('bad_stain_protected',(stain_region==0)&changed(get('bad_stain','BC'),here('BC')),100)
    count('bad_wet_protected',(wet_region==0)&changed(get('bad_scope','RMH'),here('RMH')),100)
    for case,valid in [('no_wear',chip>0),('no_oxide',stain>0)]:
        count(case+'_changed',changed(here('BC'),get(case,'BC')),100)
        for k in ['BC','NTS','RMH']:
            exact(case+'_outside_'+k,here(k)[~valid],get(case,k)[~valid])
    exact('only_stain_keeps_normal',here('NTS'),get('no_oxide','NTS'))

    steel=linear(tex('steel')/255.);paint=linear(tex('enamel')/255.)
    target=mix(mix(steel,paint,weight[...,None]),np.array([.075,.031,.012]),stain[...,None])
    close('shared_alpha_color',here('BC'),target)
    rough0=mix(mix(r0,r1,weight),.84,stain)
    metal=(1-weight)*(1-stain)
    height=mix(.2*h0,.2*h1+.06,weight)
    close('dry_rmh',dry('RMH'),np.dstack([rough0,metal,height]))
    close('local_rmh',here('RMH'),np.dstack([mix(rough0,.125,wet),metal,height]))
    close('global_roughness',get('global','RMH')[...,0],.125)
    close('opaque_paint_metal',here('RMH')[weight==1,1],0,0)
    close('exposed_steel_metal',here('RMH')[(weight==0)&(stain==0),1],1,0)

    # Independent shortest-arc rotation from +Z to base. Quaternion vector part
    # uses cross(up,base). This avoids testing RNM against its own expression.
    n0=norm(2*(tex('steel_n')/255)-1);n1=norm(2*(tex('enamel_n')/255)-1)
    detail=norm(2*(tex('detail_n')/255)-1)
    base=norm(mix(n0,n1,weight[...,None]));up=np.array([0.,0.,1.])
    quaternion=norm(np.dstack((np.cross(up,base),1+base[...,2])))
    v=quaternion[...,:3];real=quaternion[...,3:4]
    twice=2*np.cross(v,detail)
    rotated=norm(detail+real*twice+np.cross(v,twice))
    def rain_normal(n):return norm(mix(n,up,.84*wet[...,None]))
    code=lambda x:2*x-1
    close('base_switch',code(here('BaseN')),base)
    close('detail_decode',code(here('DetailN')),detail)
    close('rnm_vs_quaternion',code(dry('NTS')),rotated)
    close('rain_normal',code(here('NTS')),rain_normal(rotated))
    for case,target in [('flat_detail',base),('flat_base',detail)]:
        close(case+'_identity',code(get(case,'NTS')),rain_normal(target))
    close('normal_map_world',here('WorldN'),here('NTS'))
    close('normal_unit',np.linalg.norm(code(here('NTS')),axis=-1),1)
    check('normal_hemisphere',np.min(code(here('NTS'))[...,2])>0)
    facts['rnm_vs_quaternion_degrees']=stats(angle(code(dry('NTS')),rotated))
    facts['rnm_vs_average_degrees']=stats(angle(code(here('NTS')),code(get('bad_average','NTS'))))
    facts['y_inversion_degrees']=stats(angle(code(here('NTS')),code(get('bad_y','NTS'))))
    facts['wet_normal_change_degrees']=stats(angle(code(dry('NTS'))[scope],code(here('NTS'))[scope]))
    tilt=lambda a:np.rad2deg(np.arccos(np.clip(norm(code(a))[...,2],-1,1)))
    facts['dry_mean_tilt_degrees']=float(tilt(dry('NTS'))[scope].mean())
    facts['wet_mean_tilt_degrees']=float(tilt(here('NTS'))[scope].mean())
    facts['average_mean_tilt_degrees']=float(tilt(get('bad_average','NTS'))[~scope].mean())
    facts['rnm_mean_tilt_degrees']=float(tilt(here('NTS'))[~scope].mean())
    check('rnm_accuracy',facts['rnm_vs_quaternion_degrees']['max']<.001)
    check('rain_smooths',facts['wet_mean_tilt_degrees']<facts['dry_mean_tilt_degrees'])
    check('average_flattens',facts['average_mean_tilt_degrees']<facts['rnm_mean_tilt_degrees']-.5)
    check('wrong_y_detected',facts['y_inversion_degrees']['p95']>3)

    # A write must preserve all out-of-selection bytes, including prior nonzero A.
    edit=tex('edited');sel=tex('selection')>0
    count('edit_selection',sel);count('edited_mask_bytes',edit[...,3]!=src8[...,3])
    exact('edit_offscope_bytes',edit[~sel],src8[~sel])
    exact('edit_unselected_channels',edit[...,:3],src8[...,:3])
    edit_read=np.dstack((get('edited','InputRGB'),get('edited','Controls')[...,0]))
    exact('edited_file_received',np.rint(edit_read*255).astype('uint8'),edit)
    for k in ['BC','RMH','NTS','WorldN','Image']:
        exact('edited_offscope_'+k,here(k)[~sel],get('edited',k)[~sel])
        exact('rain_offscope_'+k,dry(k)[~scope],here(k)[~scope])
        exact('repeat_'+k,here(k),get('repeat',k))
        exact('zero_file_equals_dry_'+k,dry(k),get('dry_file',k))
    for case in ['local','edited','global','rough_only','normal_only','bad_scope']:
        exact(case+'_unchanged_BC',dry('BC'),get(case,'BC'))
        exact(case+'_unchanged_MH',dry('RMH')[...,1:],get(case,'RMH')[...,1:])
    exact('rough_only_NTS',get('rough_only','NTS'),dry('NTS'))
    exact('normal_only_RMH',get('normal_only','RMH'),dry('RMH'))
    exact('rough_matches_combo',get('rough_only','RMH'),here('RMH'))
    exact('normal_matches_combo',get('normal_only','NTS'),here('NTS'))
    n=count('n_wet',scope,1000);facts['n_clean']=int(w*h-n)
    facts['wet_fraction']=n/(w*h)
    facts['dry_mean_roughness']=float(dry('RMH')[scope,0].mean(dtype=float))
    facts['wet_mean_roughness']=float(here('RMH')[scope,0].mean(dtype=float))
    check('rain_lowers_roughness',np.all(here('RMH')[scope,0]<dry('RMH')[scope,0]))
    count('global_outside_local',~scope&changed(get('global','RMH'),here('RMH')),1000)
    for case in ['rough_only','normal_only','local']:
        ref=direct(dry('Image')).astype('int16');refl=direct(get(case,'Image')).astype('int16')
        diff=np.max(np.abs(ref-refl),axis=-1)
        count(case+'_visible_3codes',scope&(diff>=3),1000)
        facts[case+'_linear_abs_delta']=stats(np.mean(np.abs(get(case,'Image')-dry('Image')),axis=-1)[scope])
        facts[case+'_display_max_channel_delta']=stats(diff[scope])
    metadata=json.loads((proof/'instances.json').read_text())
    check('true_shared_mesh',all(v['shared_mesh'] for v in metadata.values()))
    check('shared_material_only_in_negative',[k for k,v in metadata.items() if v['shared_material']]==['shared_error'])
    for k in ['RMH','NTS','Controls','Image']:
        both=get('both_dry',k);left=get('only_left',k);wrong=get('shared_error',k)
        exact('untouched_right_'+k,both[:,w:],left[:,w:])
        exact('same_left_'+k,left[:,:w],wrong[:,:w])
        count('shared_error_right_'+k,changed(left[:,w:],wrong[:,w:]),1000)
        if k!='Image':exact('affected_right_matches_left_'+k,left[:,:w],wrong[:,w:])
    check('shared_leak_matches_brush',facts['shared_error_right_RMH']==n)
    rows=[]
    for case in job['cases']:
        for k in ['BC','RMH','NTS','Image']:
            d=np.abs(get(case,k)-here(k))
            rows.append([case,k,int(changed(here(k),get(case,k)).sum()),float(d.mean(dtype=float)),float(d.max())])
    with (proof/'vs_local.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['case','pass','pixels_max_component_gt_1e-6','linear_component_mae','max_abs']);writer.writerows(rows)
    with (proof/'checks.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['assertion','passed']);wr.writerows(checks)
    summary=dict(total_checks=len(checks),failed=[k for k,ok in checks if not ok],metrics=facts)
    (proof/'audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    keep=proof/'data';keep.mkdir(exist_ok=True)
    for k in ['effects','edited','selection','limits','surface']:
        shutil.copy2(src/(k+'.png'),keep/(k+'.png'))
    shutil.copy2(raw/'local'/'RMH0001.exr',keep/'local_RMH.exr')
    # Unrounded native AOVs. Deterministic sample indices including low-alpha
    # sentinels, edit interior, outside and the complete R ramp on row 2.
    rng=np.random.default_rng(900731)
    idx=np.unique(np.concatenate([rng.choice(w*h,size=6000,replace=False),
        rng.choice(np.flatnonzero(sel),size=2000,replace=False),np.arange(2*w+120,2*w+176)]))
    receipt={'index':idx,'dims':np.array([h,w]),'raw':raw_read.reshape(-1,4)[idx]}
    for c in ['local','dry','edited','global','bad_average','bad_y','bad_gamma','bad_scope']:
        for k in ('BC','RMH','NTS','Image','Weights','Controls'):
            receipt[c+'_'+k]=get(c,k).reshape(-1,3)[idx]
    np.savez_compressed(keep/'aov_samples.npz',**receipt)
    print('AOV QA',len(checks),'checks, failures',summary['failed'])
    if summary['failed']:raise AssertionError(summary['failed'])
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path)
    run(p.parse_args().out)

