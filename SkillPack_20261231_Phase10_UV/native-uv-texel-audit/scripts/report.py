"""Independent regression assertions and human-readable machine tables."""
import copy
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

from audit import CFG,compact,inspect,analyze_channel
from geometry import self_check
from topology import observations

CHANNELS=('texture','lightmap')
EXPECTED={'centimetre','whole_stack','thin_sliver','gap_only','quarter_area','equal_area','flip','fold',
          'collapsed','tile_exit','lost_seam','welded_hard','lost_crease','trim_drift','lightmap_stack','lightmap_missing'}


def require(value,what):
    if not value:
        raise ValueError(what)


def read(path):
    return Path(path).read_text(encoding='utf8')


def load(path):
    return json.loads(read(path))


def csv_str(rows):
    from io import StringIO
    f=StringIO(newline='')
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for row in rows:
        w.writerow({k:json.dumps(v,separators=(',',':')) if isinstance(v,(tuple,list,dict))
                    else (round(v,9) if isinstance(v,float) else v) for k,v in row.items()})
    return f.getvalue()


def area_target():
    R,r,H,N,d=.9,.72,1.44,24,.28
    side=2*(R-r)*H+.5*N*math.sin(math.pi/N)*(R*R-r*r)
    edge=4*H+2*N*(R+r)*math.sin(.5*math.pi/N)+2*(R-r)
    def block(x,y,z):
        return 2*(x*y+y*z+z*x)
    screen=4*block(1.6,.28,.08)+2*block(.10,.32,1.12)
    return {'A_Arc':2*side+d*edge,'B_Screen':screen,'B_Trim':screen}


def trials(data,clean):
    trials=load(data/'seam_trials.json')
    require(set(trials)=={'whole','crown','spring','both'},'four seam plans expected')
    rows=[]
    for label in ('whole','crown','spring','both'):
        trial=trials[label]
        mesh=trial['mesh']
        require(mesh['verts']==clean['verts'] and mesh['loops']==clean['loops'],'seam trial changed geometry')
        if label=='spring':
            require(mesh['uv'][CFG['texture']['name']]==clean['uv'][CFG['texture']['name']],'trial differs from final')
        points,edges=observations(mesh,CFG['controls'])
        failures=[]
        c=analyze_channel(mesh,points,edges,CFG['assets']['A_Arc'],'texture',CFG,
                         lambda code,*args:failures.append(code))
        s=c['stats']
        n=trial['native']
        require(n['pack']==['FINISHED'] and n['loops_moved_by_pack']>0,'trial without native packing')
        rows.append(dict(plan=label,seams=sum(e['seam'] for e in edges),islands=s['island_count'],
            native_density=n['packed_px_m'],center_scale=n['center_scale_after_pack'],final_density=s['rms_px_m'],
            min_gap=s['closest']['gap_px'],border=s['border_px'],failures=failures,selected=label=='spring'))
    return rows


def regressions(data):
    bad=load(data/'fault_reopened.json')
    cases=load(data/'fault_recipe.json')
    require(load(data/'fault_before.json')==bad,'fault file readback mismatch')
    require(set(bad['objects'])==set(cases)=={'F_'+k for k in EXPECTED},'missing or unexpected negative controls')
    rows=[]
    details={}
    for name,trial in cases.items():
        evidence=inspect(bad['objects'][name],trial['source'])
        details[name]=compact(evidence)
        codes={e['scope']+'.'+e['code'] for e in evidence['errors']}
        required=set(trial['expected'])
        require(required and codes>=required and not evidence['pass'],f'{name}: expected {required} got {codes}')
        if name=='F_equal_area':
            require('texture.density' not in codes and abs(evidence['texture']['stats']['ratio_max']-4)<.001,
                    'equal-area stretch must not be confused with density')
        if name=='F_gap_only':
            require(codes=={'texture.gap'} and abs(evidence['texture']['stats']['closest']['gap_px']-1.5)<.001,
                    'separation without overlap')
        if name=='F_lightmap_stack':
            require(not any(code.startswith('texture.') for code in codes),'channel isolation failure')
        if name=='F_thin_sliver':
            require(abs(evidence['texture']['stats']['illegal_pair_sum_px2']-5.12)<.002,'subpixel intersection')
        tex=evidence['texture']['stats']
        light=evidence.get('lightmap',{}).get('stats',{})
        rows.append(dict(case=name,source=trial['source'],detected=True,required=sorted(required),observed=sorted(codes),
                         uv0_gap_px=tex['closest']['gap_px'],uv0_pair_sum_px2=tex['illegal_pair_sum_px2'],
                         uv1_pair_sum_px2=light.get('illegal_pair_sum_px2'),min_px_m=tex['min_px_m'],
                         max_px_m=tex['max_px_m'],max_stretch=tex['ratio_max'],max_angle_deg=tex['angle_max_deg']))
    return rows,details


def gles_check(data,by_name):
    if not (data/'gles.json').is_file():
        require(not (data/'gles.csv').exists(),'partial GLES evidence')
        return None
    device=load(data/'gles.json')
    rows=list(csv.DictReader(read(data/'gles.csv').splitlines()))
    keys={(r['asset'],int(r['target']),r['fill_px'],float(r['lod'])) for r in rows}
    expect={(name,idx,pad,i/2) for name,meta in device['assets'].items() for idx in meta['closest_chart_ids']
            for pad in ('0','8','12','full') for i in range(15)}
    require(keys==expect and len(keys)==len(rows) and set(device['assets'])==set(by_name),'incomplete mip sweep')
    for name,info in device['assets'].items():
        stats=by_name[name]['texture']['stats']
        require(info['nonempty_chart_owners']==stats['owner_count'],'ownership count')
        require(abs(info['distinct_centres']/info['area_estimate_px2']-1)<.01,'raster/analytic area disagreement')
    require(all(float(r['max_loss'])==0 for r in rows if float(r['lod'])==0),'level zero calibration')
    require(any(float(r['max_empty'])>.05 for r in rows if float(r['lod'])==3 and r['fill_px']=='0'),'missing bleed')
    return dict(records=len(rows),texture_samples=sum(int(r['samples']) for r in rows),
                renderer=device['renderer']['renderer'],mode='software ES 3.x, explicit level of detail')


def collect(data):
    data=Path(data)
    scene=load(data/'reopened.json')
    require(load(data/'before.json')==scene,'workbench readback mismatch')
    require(set(scene['objects'])==set(CFG['assets']),'object names')
    images=scene['images']
    require(len(images)==3,'three embedded calibration textures')
    for name,im in images.items():
        require(name in {'arc_2k.png','screen_2k.png','trim_2k.png'} and im['packed'] and im['size']==[2048,2048]
                and im['sha256']==hashlib.sha256((data/name).read_bytes()).hexdigest(),'image mismatch '+name)
    ops=load(data/'operators.json')
    require(ops['blender']==scene['blender'],'Blender version mismatch')
    require(len(ops['steps'])==4 and all(s['loops_moved_by_pack']>0 and
            s['unwrap']==s['average']==s['pack']==['FINISHED'] for s in ops['steps']),'missing native operation')
    require(ops['native_select_overlap']=={'A_Arc':[[],[]],'B_Screen':[[],[]],'B_Trim':[list(range(24)),[]]},
            'Blender selected different overlap faces')
    exam={key:inspect(obj) for key,obj in scene['objects'].items()}
    areas=area_target()
    for k,v in exam.items():
        require(v['pass'],f"{k}: {v['errors']}")
        for key in CHANNELS:
            st=v[key]['stats']
            require(abs(st['world_m2']-areas[k])<1e-5,'world-area formula mismatch '+k)
            require(st['approved_island_pairs']==(36 if k=='B_Trim' and key=='texture' else 0),'whitelist failure')
    b,t=[scene['objects'][key] for key in ('B_Screen','B_Trim')]
    for group in CFG['allow_full_stack']:
        loops=[[t['uv'][CFG['texture']['name']][j] for j in t['faces'][f]] for f in group['faces']]
        require(all(uv==loops[0] for uv in loops),'inexact repeated trim corners '+group['label'])
    require(all(b[key]==t[key] for key in ('verts','loops','faces','edges','tris','normals'))
            and b['uv'][CFG['lightmap']['name']]==t['uv'][CFG['lightmap']['name']],'screen/trim mesh or UV1 changed')
    tests=self_check()
    # Keep the underlying layout fixed and halve the lightmap resolution as an additional sensitivity test.
    low=copy.deepcopy(CFG)
    low['lightmap']['res']=128
    low_gaps={}
    for name,mesh in scene['objects'].items():
        alt=inspect(mesh,cfg=low)
        require(any(e['scope']=='lightmap' and e['code']=='gap' for e in alt['errors']),name+' 128 px gap')
        low_gaps[name]=alt['lightmap']['stats']['closest']['gap_px']
    fault_rows,fault_details=regressions(data)
    plans=trials(data,scene['objects']['A_Arc'])
    arrays={'controls':fault_rows,'seam_plans':plans,'triangles':[],'charts':[],'pairs':[],
            'seams':[],'overlaps':[],'mip_budget':[]}
    for name,obj in exam.items():
        for edge in obj['edges']:
            i=edge['id']
            arrays['seams'].append(dict(asset=name,**edge,uv0_cut=obj['texture']['cuts'][i],uv1_cut=obj['lightmap']['cuts'][i]))
        for key in CHANNELS:
            c=obj[key]
            for key_in,key_out in [('triangles','triangles'),('islands','charts'),('gaps','pairs'),('hits','overlaps')]:
                arrays[key_out].extend(dict(asset=name,channel=key,**v) for v in c[key_in])
            s=c['stats']
            for lod in range(int(math.log2(s['res']))+1):
                scale=2**lod
                gap=s['closest']['gap_px']/scale
                arrays['mip_budget'].append(dict(asset=name,channel=key,lod=lod,axis=s['res']//scale,
                    gap_px=gap,half_gap_px=gap/2,border_px=s['border_px']/scale,
                    effective_px_m=s['rms_px_m']/scale,base_gap_for_two_px=2*scale,
                    meets_example_two_px=gap>=2))
    summary=dict(status='PASS',blender=scene['blender'],readback_equal={'Workbench':True,'Faults':True},
                 images_sha256={name:m['sha256'] for name,m in images.items()},analytic_m2=areas,
                 tests=tests,objects={k:compact(v) for k,v in exam.items()},control_hits=len(fault_rows),
                 lightmap_128_gap_failures_px=low_gaps,gles=gles_check(data,exam),
                 scope='Separate square tiles, closed fixtures. UE 5.9, physical GPU and lighting builds not tested.')
    return summary,fault_details,arrays


def report(data,emit=False):
    summary,details,arrays=collect(data)
    def dump(obj):
        return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    files={'summary.json':dump(summary),'faults.json':dump(details)}
    files.update({k+'.csv':csv_str(v) for k,v in arrays.items()})
    for name,content in files.items():
        target=Path(data)/name
        if emit:
            with target.open('x',encoding='utf8',newline='') as f:
                f.write(content)
        else:
            require(content==read(target),name+' diverged from fresh analysis')
    print('PASS',summary['blender'],'3 accepted variants,',summary['control_hits'],
          'rejected controls, all regression assertions matched')
    for name,v in summary['objects'].items():
        a,b=v['texture'],v['lightmap']
        print('%-10s %.4f px/m | UV0 %.4f px | UV1 %.4f px | approved chart pairs %d' %
              (name,a['rms_px_m'],a['closest']['gap_px'],b['closest']['gap_px'],a['approved_island_pairs']))
    if summary['gles']:
        print(summary['gles'])


if __name__=='__main__':
    report(Path(sys.argv[1]),'--emit' in sys.argv)
