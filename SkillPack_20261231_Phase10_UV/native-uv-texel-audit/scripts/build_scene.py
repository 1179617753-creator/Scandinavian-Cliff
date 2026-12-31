"""Only create a fresh background Blender scene. The checker imports none of this code."""
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
from blender_io import prepare_save,save_json, snapshot, read_object

RECIPE=json.loads((HERE/'recipe.json').read_text(encoding='utf8'))
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Start a fresh background job with --factory-startup')
OUT=Path(sys.argv[sys.argv.index('--')+1])
if (OUT/'Workbench.blend').exists():
    raise FileExistsError('Use a new output directory')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=1.0
scene.tool_settings.use_uv_select_sync=True
bpy.context.preferences.filepaths.save_version=0
steps=[]


def check(result):
    if 'FINISHED' not in result:
        raise RuntimeError(str(result))
    return sorted(result)


def focus(obj):
    for old in bpy.context.selected_objects:
        old.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.context.view_layer.update()


def mesh_object(name,vertices,faces,location,extra_seams=()):
    m=bpy.data.meshes.new(name+'_Metric')
    m.from_pydata(vertices,[],faces)
    if m.validate():
        raise ValueError(name+' required an automatic mesh fix')
    m.update()
    adjacent={e.key:[] for e in m.edges}
    for p in m.polygons:
        p.use_smooth=True
        for k in p.edge_keys:
            adjacent[k].append(p.normal.copy())
    for e in m.edges:
        a,b=adjacent[e.key]
        sharp=a.dot(b)<math.cos(math.radians(55))
        e.use_edge_sharp=sharp
        e.use_seam=sharp or e.key in extra_seams
    m.update()
    o=bpy.data.objects.new(name,m)
    scene.collection.objects.link(o)
    o.location=location
    focus(o)
    return o


def arc():
    # Stations from the right foot over a semicircle to the left foot.
    N=24
    stations=[(0,0)]+[(math.pi*i/N,1.44) for i in range(N+1)]+[(math.pi,0)]
    v=[]
    f=[]
    for a,z in stations:
        for y in (-.14,.14):
            for r in (.72,.9):
                v.append((r*math.cos(a),y,z+r*math.sin(a)))
    for i in range(len(stations)-1):
        a=4*i
        b=a+4
        f.extend([(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a+1,a+3,b+3,b+1),(a,b,b+2,a+2)])
    f.append((0,2,3,1))
    q=len(v)-4
    f.append((q,q+1,q+3,q+2))
    apex=4*(1+N//2)
    return mesh_object('A_Arc',v,f,(-1.04,0,0),[(apex,apex+2),(apex+1,apex+3)])


def screen():
    v=[]
    f=[]
    def block(x,z,w,d,h,angle):
        base=len(v)
        c=math.cos(math.radians(angle))
        s=math.sin(math.radians(angle))
        for iz in [-1,1]:
            for ix,iy in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                py=iy*d/2
                pz=iz*h/2
                v.append((x+ix*w/2,c*py-s*pz,z+s*py+c*pz))
        for face in ((0,1,5,4),(4,5,6,7),(2,3,7,6),(3,2,1,0),(3,0,4,7),(1,2,6,5)):
            f.append(tuple(base+i for i in face))
    for i in range(4):
        block(0,.14+i*.28,1.60,.28,.08,20)
    for x in (-.85,.85):
        block(x,.56,.10,.32,1.12,0)
    return mesh_object('B_Screen',v,f,(1.04,0,0))


def raw_density(m,layer,res):
    # For fitting only. The verifier recomputes in world metres per triangle.
    m.calc_loop_triangles()
    pixel_area=0.0
    for t in m.loop_triangles:
        a,b,c=(layer.data[l].uv for l in t.loops)
        pixel_area+=abs((b-a).cross(c-a))*.5*res*res
    return math.sqrt(pixel_area/sum(p.area for p in m.polygons))


def select_edit(obj,index):
    focus(obj)
    obj.data.uv_layers.active_index=index
    check(bpy.ops.object.mode_set(mode='EDIT'))
    check(bpy.ops.mesh.select_all(action='SELECT'))


def unwrap(obj,index,pad):
    spec=RECIPE[('texture','lightmap')[index]]
    m=obj.data
    res=spec['res']
    m.uv_layers.new(name=spec['name'],do_init=False)
    select_edit(obj,index)
    op={'asset':obj.name,'channel':spec['name'],'tile_px':res,'fraction':pad/res}
    op['unwrap']=check(bpy.ops.uv.unwrap(method='CONFORMAL',fill_holes=False,
                      correct_aspect=False,margin_method='SCALED',margin=.001))
    op['average']=check(bpy.ops.uv.average_islands_scale(scale_uv=False,shear=False))
    check(bpy.ops.object.mode_set(mode='OBJECT'))
    before=[list(t.uv) for t in m.uv_layers[index].data]
    select_edit(obj,index)
    op['pack']=check(bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,
                     rotate_method='ANY',scale=True,merge_overlap=False,margin_method='FRACTION',
                     margin=pad/res,pin=False,shape_method='CONCAVE'))
    check(bpy.ops.object.mode_set(mode='OBJECT'))
    lay=m.uv_layers[index]
    op['loops_moved_by_pack']=sum(math.dist(a,b.uv)>1.e-6 for a,b in zip(before,lay.data))
    raw=raw_density(m,lay,res)
    op['packed_px_m']=raw
    scale=spec.get('target',raw)/raw
    op['center_scale_after_pack']=scale
    if index==0:
        for loop in lay.data:
            loop.uv=(loop.uv-Vector((.5,.5)))*scale+Vector((.5,.5))
    op['final_px_m']=raw_density(m,lay,res)
    op['border_px']=res*min(min(q.uv[0],q.uv[1],1-q.uv[0],1-q.uv[1]) for q in lay.data)
    print('NATIVE',json.dumps(op),flush=True)
    steps.append(op)


def select_overlap(obj,idx):
    select_edit(obj,idx)
    check(bpy.ops.uv.select_overlap(extend=False))
    check(bpy.ops.object.mode_set(mode='OBJECT'))
    return [p.index for p in obj.data.polygons if p.select]


def trim_version(other):
    ob=other.copy()
    ob.name='B_Trim'
    ob.data=other.data.copy()
    ob.data.name=ob.name+'_Metric'
    scene.collection.objects.link(ob)
    ob.location.z=1.22
    m=ob.data
    # Restrict stacking to declared panels. Keep the UV1 byte values unchanged.
    positions={f:g for g in RECIPE['allow_full_stack'] for f in g['faces']}
    for p in m.polygons:
        i=p.index
        if i in positions:
            u,v=positions[i]['origin_px']
        else:
            u=(80,200,320,440,560,810)[i%6]+(i//6-4)*990
            v=960
        a,b,c,d=[m.vertices[k].co.copy() for k in p.vertices]
        w=(b-a).length*512
        h=(d-a).length*512
        if i in positions:
            # Validate measured size first, then use one immutable slot for all four copies.
            # This avoids spurious tiny intersections along nominally shared diagonals.
            size=positions[i]['size_px']
            if math.dist((w,h),size)>.001:
                raise ValueError('Trim face no longer fits its declared slot')
            w,h=size
        for li,co in zip(p.loop_indices,((u,v),(u+w,v),(u+w,v+h),(u,v+h))):
            m.uv_layers[0].data[li].uv=Vector(co)/2048
    return ob


def material(obj,key):
    path=OUT/(key+'_2k.png')
    im=bpy.data.images.load(str(path))
    im.pack()
    im.filepath='//'+path.name
    mat=bpy.data.materials.new('Probe_'+key)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    uv=nodes.new('ShaderNodeUVMap')
    uv.uv_map='UV0_Surface'
    uv.location=(-640,245)
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=im
    tex.location=(-420,250)
    tex.extension='EXTEND'
    links.new(uv.outputs['UV'],tex.inputs['Vector'])
    bsdf=nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value=.55
    links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    obj.data.materials.clear()
    obj.data.materials.append(mat)


a=arc()
# Two seams cross the smooth soffit and outer return at the crown throughout.
# Explore splitting only the broad front/back charts at two possible joints.
def arc_seams(extra):
    for e in a.data.edges:
        e.use_seam=e.use_edge_sharp or e.key in [(52,54),(53,55)]+extra
    a.data.update()


crown=[(52,53),(54,55)]
springs=[(4,5),(6,7),(100,101),(102,103)]
trials={}
for label,extra in (('whole',[]),('crown',crown),('both',crown+springs),('spring',springs)):
    arc_seams(extra)
    unwrap(a,0,18)
    trials[label]=dict(native=steps[-1],mesh=read_object(a))
    if label!='spring':
        steps.pop()
        a.data.uv_layers.remove(a.data.uv_layers[0])
save_json(OUT/'seam_trials.json',trials)
arc_seams([])  # keep front and back continuous on UV1
unwrap(a,1,2.6)
arc_seams(springs)
b=screen()
unwrap(b,0,16)
unwrap(b,1,2.6)
t=trim_version(b)
native_check={}
for obj,key in zip((a,b,t),('arc','screen','trim')):
    native_check[obj.name]=[select_overlap(obj,i) for i in (0,1)]
    material(obj,key)
    obj.data.uv_layers.active_index=0
    obj.data.uv_layers[0].active_render=True
    obj['Intent']='Six stacked bands on the four blades only' if obj==t else 'Unique atlas'
    obj['Surface']='2048 x 2048 | 512 px/m'
    obj['Lightmap']='Channel 1 | 256 x 256 | unique'
focus(a)
for screen_data in bpy.data.screens:
    for area in screen_data.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.color_type='TEXTURE'
            space.shading.light='STUDIO'
            space.region_3d.view_location=(0,0,1.17)
            space.region_3d.view_distance=6.3
            space.region_3d.view_rotation=Vector((.22,1,-.20)).to_track_quat('-Z','Y')
            space.region_3d.view_perspective='ORTHO'
save_json(OUT/'operators.json',dict(blender=bpy.app.version_string,steps=steps,
          native_select_overlap=native_check,trim='hand-placed 6 UV0 bands + 12 unique jamb faces'))
prepare_save()
save_json(OUT/'before.json',snapshot())
check(bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Workbench.blend'),compress=True,relative_remap=False))
