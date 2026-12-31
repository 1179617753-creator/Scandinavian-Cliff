"""Make deliberately broken Blender mesh copies in a second file, never overwrite the source."""
import bpy
from mathutils import Vector
from pathlib import Path
import sys

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_io import prepare_save,snapshot,save_json

OUT=Path(sys.argv[sys.argv.index('--')+1])
if (not bpy.app.background or Path(bpy.data.filepath).resolve()!=(OUT/'Workbench.blend').resolve()
        or (OUT/'Faults.blend').exists()):
    raise RuntimeError('Start on the newly built Workbench.blend and use a fresh destination.')
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
prototypes={o.name:o for o in scene.objects if o.type=='MESH'}
cases={}


def clone(key,expected,source='B_Screen'):
    o=prototypes[source].copy()
    o.data=prototypes[source].data.copy()
    o.name='F_'+key
    o.data.name=o.name+'_Metric'
    scene.collection.objects.link(o)
    i=len(cases)
    o.location=((i%4)*2.3,0,(i//4)*1.55)
    o['Intended_failure']=expected
    cases[o.name]={'source':source,'expected':expected.split()}
    return o


def chart(ob,face,ch=0):
    m=ob.data
    return [m.uv_layers[ch].data[i] for i in m.polygons[face].loop_indices]


def copy_face(ob,src,dst,ch=0):
    for target,original in zip(chart(ob,dst,ch),chart(ob,src,ch)):
        target.uv=original.uv.copy()


def rectangle(ob,face,x,y,w,h):
    for t,p in zip(chart(ob,face),((x,y),(x+w,y),(x+w,y+h),(x,y+h))):
        t.uv=Vector(p)/2048


def vertex_edge(ob):
    face0,face1=ob.data.polygons[:2]
    a,b=sorted(set(face0.vertices)&set(face1.vertices))
    return next(e for e in ob.data.edges if e.key==(a,b))


o=clone('centimetre','mesh.size texture.density')
o.scale=(.01,.01,.01)
o=clone('whole_stack','texture.overlap texture.gap')
copy_face(o,0,6)
for case,gap,errors in [('thin_sliver',-.125,'texture.overlap texture.gap'),('gap_only',1.5,'texture.gap')]:
    o=clone(case,errors)
    rectangle(o,4,32,32,143.36,40.96)
    rectangle(o,10,32+143.36+gap,32,143.36,40.96)
o=clone('quarter_area','texture.density')
points=chart(o,4)
center=sum((p.uv for p in points),Vector((0.,0.)))/4
for p in points:
    p.uv=(p.uv-center)*.5+center
o=clone('equal_area','texture.stretch texture.angle')
rectangle(o,4,32,32,2*143.36,.5*40.96)
o=clone('flip','texture.flipped')
points=chart(o,4)
mid=sum(p.uv.x for p in points)/4
for p in points:
    p.uv.x=2*mid-p.uv.x
o=clone('fold','texture.flipped texture.self_overlap texture.overlap')
a,b=chart(o,4)[:2]
a.uv,b.uv=b.uv.copy(),a.uv.copy()
o=clone('collapsed','texture.degenerate')
points=chart(o,4)
for p in points[1:]:
    p.uv=points[0].uv.copy()
o=clone('tile_exit','texture.out_of_tile texture.border')
rectangle(o,4,-2,32,143.36,40.96)
o=clone('lost_seam','mesh.hard_without_seam texture.seam_uv_mismatch')
vertex_edge(o).use_seam=False
o=clone('welded_hard','texture.hard_weld texture.seam_uv_mismatch')
edge=vertex_edge(o)
for vid in edge.vertices:
    loops=[[i for i in o.data.polygons[f].loop_indices if o.data.loops[i].vertex_index==vid][0] for f in (0,1)]
    layer=o.data.uv_layers[0].data
    layer[loops[1]].uv=layer[loops[0]].uv.copy()
o=clone('lost_crease','mesh.unmarked_crease')
vertex_edge(o).use_edge_sharp=False
o=clone('trim_drift','texture.stack_contract texture.overlap','B_Trim')
for p in chart(o,6):
    p.uv.x+=2./2048
o=clone('lightmap_stack','lightmap.overlap lightmap.gap','B_Trim')
copy_face(o,0,6,1)
o=clone('lightmap_missing','mesh.uv_order lightmap.missing_channel')
o.data.uv_layers.remove(o.data.uv_layers[1])
for proto in prototypes.values():
    scene.collection.objects.unlink(proto)
bpy.context.view_layer.update()
save_json(OUT/'fault_recipe.json',cases)
prepare_save()
save_json(OUT/'fault_before.json',snapshot())
ret=bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Faults.blend'),compress=True,relative_remap=False)
if 'FINISHED' not in ret:
    raise RuntimeError(str(ret))
