"""Blender worker. Launch via scripts/run.py, never in a production file."""
import argparse
import collections
import json
import math
import statistics
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from gn_tree import build, set_inputs
from patch_scene import CONFIG, HOST, CUT, GROUND, PATH, NAMES, W, H, STEP, create
from verify import (need, xyz, accepted, transformed, path_dist, digest, write_table, read_table,
                    save_json, TOL_M, COLUMNS, INTS, CASES)

ATTRS = [s for s in COLUMNS if s not in ('x','y','z','id_roll','index_roll')]
POST = ['id_roll','index_roll']
BOOL = ['bad_road','bad_slope','bad_cut','reject']

def attr(mesh,k):
    name = 'id' if k=='id' else 'p8_'+k
    a = mesh.attributes.get(name)
    expected = 'BOOLEAN' if k in BOOL else 'INT' if k in INTS or k in ('id','src','local') else 'FLOAT'
    need(a and a.domain=='POINT' and a.data_type==expected, 'Attribute mismatch: '+name)
    return [v.value for v in a.data]

def snapshot(host,mode):
    set_inputs(host,Output=mode)
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = host.evaluated_get(dg).data
    instances = []
    for member in dg.object_instances:
        if member.is_instance and member.parent and member.parent.original.name==HOST:
            instances.append((member.object.original.name,member.matrix_world.copy()))
    if mode:
        need(not instances, 'Unexpected remaining object references')
    return mesh, instances

def records(host,mode):
    mesh,_ = snapshot(host,mode)
    need(len(mesh.vertices)>0 and not mesh.polygons,'Expected point witnesses')
    data = {k:attr(mesh,k) for k in ATTRS+['id']+(POST if mode==2 else [])}
    rows = {}
    for j,v in enumerate(mesh.vertices):
        r = {k:values[j] for k,values in data.items()}
        key = r['key']
        need(key==r.pop('id') and key not in rows, 'Missing, duplicate or drifted built-in ID')
        r.update(zip(('x','y','z'),v.co))
        rows[key] = r
    return rows

def check_references(host,kept):
    mesh,refs = snapshot(host,0)
    need(not mesh.vertices and not mesh.polygons,'Reference mode unexpectedly realized geometry')
    need(len(refs)==len(kept),'Evaluated instance count differs from witnesses')
    used = set()
    worst = 0.
    names = collections.Counter()
    for name,m in refs:
        names[name]+=1
        d,k = min((math.dist(m.translation,xyz(r)),k) for k,r in kept.items())
        need(d<TOL_M and k not in used, 'Reference has no unique position witness')
        used.add(k)
        r = kept[k]
        need(name==NAMES[r['variant']],f'Wrong linked prototype at {k}: {name}')
        co,si = math.cos(r['yaw'])*r['scale'],math.sin(r['yaw'])*r['scale']
        expected = [(co,-si,0.,r['x']),(si,co,0.,r['y']),(0.,0.,r['scale'],r['z']),(0.,0.,0.,1.)]
        worst = max(worst,max(abs(m[i][j]-expected[i][j]) for i in range(4) for j in range(4)))
    need(worst<=TOL_M,'Live instance transform matrix drift')
    return dict(references=len(refs),host_mesh_vertices=len(mesh.vertices),host_mesh_faces=len(mesh.polygons),
                variants=dict(names),max_matrix_abs_error=worst)

def read_state(host):
    rows = records(host,3)
    actual = records(host,2)
    need(accepted(rows).keys()==actual.keys(),'Deletion does not match masks')
    for k,r in actual.items():
        need(all(r[name]==v for name,v in rows[k].items()),f'Point→instance attribute loss at {k}')
        need(r['variant']==r['id_roll'],'Unstable ID after selection')
        rows[k] = r
    stats = check_references(host,actual)
    stats['kept_sha256'] = digest(actual)
    return rows,stats

def source_data():
    data=[]
    for name in NAMES:
        m=bpy.data.objects[name].data
        m.calc_loop_triangles()
        verts = [tuple(v.co) for v in m.vertices]
        data.append(dict(name=name,vertices=verts,faces=len(m.polygons),triangles=len(m.loop_triangles),
                         max_radius_m=max(math.hypot(x,y) for x,y,z in verts),
                         materials=dict(collections.Counter(m.materials[f.material_index].name for f in m.polygons))))
    return data

def check_realized(host,rows,originals,path,cfg):
    kept = accepted(rows)
    mesh, _ = snapshot(host,1)
    mesh.calc_loop_triangles()
    need(len(mesh.vertices)==sum(len(originals[r['variant']]['vertices']) for r in kept.values()),
         'Incorrect realized vertex count')
    need(len(mesh.polygons)==sum(originals[r['variant']]['faces'] for r in kept.values()),'Realized polygon count')
    need(len(mesh.loop_triangles)==sum(originals[r['variant']]['triangles'] for r in kept.values()),'Triangle count')
    data = {k:attr(mesh,k) for k in ATTRS+POST+['src','local','id']}
    keys = data['key']
    seen = set()
    biggest = collections.defaultdict(float)
    worst = 0.
    min_dist = float('inf')
    for i,vert in enumerate(mesh.vertices):
        k,src,j = keys[i],data['src'][i],data['local'][i]
        need(k in kept and src==kept[k]['variant'], 'Wrong mesh for realized instance')
        r, model = kept[k],originals[src]
        need(0<=j<len(model['vertices']) and (k,j) not in seen,'Duplicated/invalid local vertex')
        seen.add((k,j))
        need(all(data[n][i]==r[n] for n in ATTRS+POST),'Realized attribute mismatch')
        measured = tuple(vert.co)
        wanted = transformed(r,model['vertices'][j])
        worst = max(worst,math.dist(measured,wanted))
        biggest[k] = max(biggest[k],math.dist(measured[:2],xyz(r)[:2]))
        min_dist = min(min_dist,path_dist(measured,path))
    need(worst<=TOL_M, 'Real geometry does not match ID and source vertex transforms')
    max_radius_error = max(abs(biggest[k]-kept[k]['radius']) for k in kept)
    need(max_radius_error<=TOL_M, 'Realized mesh exceeds or does not fill calculated footprint')
    half = cfg['Half road m']+cfg['Verge m']
    need(min_dist>=half-TOL_M, 'Actual vertex violates road clearance')
    # Every realized triangle lies inside its object's convex disk.
    # Therefore center distance minus disk radius also covers edges and interiors.
    bound = min(path_dist(xyz(r),path)-biggest[k]-half for k,r in kept.items())
    need(bound>=-TOL_M,'An instance disk cannot guarantee full triangle clearance')
    materials = collections.defaultdict(collections.Counter)
    for poly in mesh.polygons:
        ids = {keys[j] for j in poly.vertices}
        need(len(ids)==1,'Realization merged instances into one polygon')
        materials[ids.pop()][mesh.materials[poly.material_index].name] += 1
    need(all(dict(materials[k])==originals[r['variant']]['materials'] for k,r in kept.items()),
         'Material identity/count changed on realization')
    return dict(mesh_vertices=len(mesh.vertices),mesh_faces=len(mesh.polygons),mesh_triangles=len(mesh.loop_triangles),
                remaining_references=0,source_vertex_pairs=len(seen),prototype_mismatches=0,
                attributes_checked_per_vertex=len(ATTRS+POST),material_groups=len(materials),
                material_slots=[m.name for m in mesh.materials],max_vertex_error_m=worst,
                max_footprint_error_m=max_radius_error,closest_vertex_to_centerline_m=min_dist,
                minimum_vertex_margin_m=min_dist-half,disk_margin_from_realized_m=bound,
                unique_builtin_ids=len(set(data['id'])),unique_instance_keys=len(set(keys)),
                vertices_where_builtin_id_differs=sum(k!=v for k,v in zip(keys,data['id'])))

def benchmark(host):
    # ABBA block order reduces one-way warm-up bias. No extraction or rendering inside the clock.
    times=[[],[]]
    for block in range(5):
        for mode in (0,1,1,0):
            t0=time.perf_counter_ns()
            set_inputs(host,Output=mode)
            elapsed=(time.perf_counter_ns()-t0)/1e6
            if block:
                times[mode].append(round(elapsed,5))
    set_inputs(host,Output=0)
    return {k:dict(observed_ms=arr,median_ms=statistics.median(arr),min_ms=min(arr),max_ms=max(arr))
            for k,arr in zip(('reference','realized'),times)}

def check_graph():
    trees=[g for g in bpy.data.node_groups if g.name.startswith('P8 ')]
    need(len(trees)==7,'Lost a native node group')
    for t in trees:
        need(all(l.is_valid for l in t.links) and not any(n.type=='UNDEFINED' for n in t.nodes),
             'Invalid or missing GN nodes')
    need(not bpy.data.libraries and not bpy.data.texts, 'External library or embedded script present')
    return {t.name:dict(nodes=len(t.nodes),links=len(t.links)) for t in trees}

def coordinates(route):
    return [tuple(v.co)[:2] for v in route.data.vertices]

def stress(host,models,road,base):
    # Deliberate faults in this fresh synthetic scene only. Never included in the saved .blend.
    set_inputs(host,Route=None)
    no_route=records(host,3)
    nref=len(snapshot(host,0)[1])
    need(len(no_route)==len(base) and all(r['bad_road'] and r['reject'] for r in no_route.values())
         and nref==0,'Missing route must fail closed')
    set_inputs(host,Route=road,**{'Slope deg':90.,'Half road m':1.53,'Cut radius m':4.12})
    terrain_material=bpy.data.objects[GROUND].data.materials[0].node_tree
    threshold=next(n for n in terrain_material.nodes if n.label.startswith('Road width'))
    need(abs(threshold.inputs[1].default_value-1.53)<1e-5 and
         abs(bpy.data.objects[CUT].empty_display_size-4.12)<1e-5,'Display parameters disconnected')
    set_inputs(host,**CONFIG)
    data=models[0].data
    a=data.attributes.new('p8_scale','FLOAT','POINT')
    a.data.foreach_set('value',[2.]*len(data.vertices))
    data.update()
    try:
        check_realized(host,base,source_data(),coordinates(road),CONFIG)
    except AssertionError as err:
        need(str(err)=='Realized attribute mismatch','Unexpected negative control failure: '+str(err))
    else:
        raise AssertionError('Silent source attribute shadowing')
    finally:
        data.attributes.remove(a)
        data.update()
    set_inputs(host,**{'Slope deg':90.})
    wide_slope=records(host,3)
    need(all(not r['bad_slope'] for r in wide_slope.values()) and
         accepted(wide_slope).keys()=={k for k,r in base.items() if not r['bad_road']},
         'Open slope did not restore exactly the expected candidates')
    set_inputs(host,**CONFIG)
    return dict(removed_route_references=nref,removed_route_vetoes=len(no_route),
                source_collision_caught='p8_scale on pine shadows per-instance scale',
                slope_90_kept=len(accepted(wide_slope)),display_controls_follow=True)

def build_and_collect(out,render):
    host,models,road,cut=create()
    build(host,models,road,cut)
    originals=source_data()
    ground=bpy.data.objects[GROUND].data
    scene=dict(originals=originals,ground=dict(w=W,h=H,nx=int(W/STEP),ny=int(H/STEP),step=STEP,
                heights=[v.co.z for v in ground.vertices]),cases={})
    metrics=dict(blender=bpy.app.version_string,python=sys.version.split()[0],groups=check_graph(),
                 sources={q['name']:dict(vertices=len(q['vertices']),faces=q['faces'],triangles=q['triangles'],
                          max_radius_m=q['max_radius_m']) for q in originals},cases={})
    def collect(name,factor=1.,**changes):
        cfg={**CONFIG,**changes}
        set_inputs(host,**cfg)
        case=dict(route=coordinates(road),center=tuple(cut.location),settings=cfg,shale_factor=factor)
        scene['cases'][name]=case
        rows,stats=read_state(host)
        stats['realized']=check_realized(host,rows,source_data(),case['route'],cfg)
        metrics['cases'][name]=stats
        write_table(out/(name+'.csv'),rows)
        print('GN',name,'population',len(rows),'refs',stats['references'],'real vertices',
              stats['realized']['mesh_vertices'],'sha256',stats['kept_sha256'],flush=True)
        return rows
    base=collect('base')
    collect('cut',**{'Enable cut':True})
    old=road.data.vertices[3].co.copy()
    road.data.vertices[3].co.y-=3.6
    road.data.update()
    collect('route')
    road.data.vertices[3].co=old
    road.data.update()
    collect('layout',**{'Layout seed':CONFIG['Layout seed']+1})
    collect('style',**{'Style seed':CONFIG['Style seed']+1})
    shale=models[1].data
    old_positions=[v.co.copy() for v in shale.vertices]
    for v in shale.vertices:
        v.co.x*=2.
        v.co.y*=2.
    shale.update()
    collect('wider',factor=2.)
    for v,co in zip(shale.vertices,old_positions):
        v.co=co
    shale.update()
    set_inputs(host,**CONFIG)
    metrics['negative_controls']=stress(host,models,road,base)
    repeat,metrics['restored']=read_state(host)
    need(repeat==base,'Baseline failed to restore after edit/seed round trip')
    need(source_data()==originals,'Prototype restoration failed')
    metrics['timing']=benchmark(host)
    need(set(scene['cases'])==set(CASES),'Missing case')
    (out/'scene.json').write_text(json.dumps(scene,separators=(',',':'),allow_nan=False)+'\n',encoding='utf8')
    save_json(out/'blender.json',metrics)
    set_inputs(host,**CONFIG)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.use_file_compression=True
    result=bpy.ops.wm.save_as_mainfile(filepath=str(out/'P8_Scatter.blend'),compress=True,check_existing=False)
    need('FINISHED' in result,'File save failed')
    if render:
        bpy.context.scene.render.filepath=str(out/'preview.jpg')
        need('FINISHED' in bpy.ops.render.render(write_still=True),'Preview render failed')

def reopen(out,blend):
    need(not bpy.data.filepath and bpy.app.background, 'Use a fresh Blender process')
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False,use_scripts=False)
    host=bpy.data.objects[HOST]
    groups=check_graph()
    base=read_table(out/'base.csv')
    # Check saved default output before toggling any socket.
    mod=host.modifiers[0]
    defaults={s.name:mod[s.identifier] for s in mod.node_group.interface.items_tree
              if s.item_type=='SOCKET' and s.in_out=='INPUT' and s.name in CONFIG}
    need(all(abs(defaults[k]-v)<1e-5 for k,v in CONFIG.items()),'Wrong saved modifier defaults')
    current,stats=read_state(host)
    need(all(current[k].get(name)==r[name] for k,r in base.items() for name in COLUMNS)
         and current.keys()==base.keys(),'CSV vs fresh process mismatch')
    stats['realized']=check_realized(host,current,source_data(),coordinates(bpy.data.objects[PATH]),CONFIG)
    saved=json.loads((out/'blender.json').read_text(encoding='utf8'))
    need(saved['groups']==groups and saved['cases']['base']==stats,'Fresh process GN/geometry mismatch')
    record=dict(blender=bpy.app.version_string,groups=len(groups),candidate_rows=len(current),
                kept_sha256=stats['kept_sha256'],references=stats['references'],
                checked_realized_vertices=stats['realized']['mesh_vertices'],verdict='PASS')
    print('GN fresh process PASS',json.dumps(record))
    return record

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--render',action='store_true')
    p.add_argument('--reopen',type=Path)
    p.add_argument('--proof',type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.out.resolve()
    if args.reopen:
        stats=reopen(out,args.reopen.resolve())
        if args.proof:
            need(not args.proof.exists(),'Refusing to replace existing evidence')
            save_json(args.proof,stats)
    else:
        need(out.is_dir() and not any(out.iterdir()),'Use an empty output folder')
        build_and_collect(out,args.render)

if __name__=='__main__':
    main()
