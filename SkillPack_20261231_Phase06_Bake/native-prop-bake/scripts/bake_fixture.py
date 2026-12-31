"""Native Cycles high->low bake validation for an original synthetic relief tile.
Run BLENDER with BAKE_FIXTURE_DIR pointing at an empty directory.
Uses CPU, 256x256 output, no external assets.
"""
from pathlib import Path
import os, math, json, hashlib
import bpy
import numpy as np
D=Path(os.environ["BAKE_FIXTURE_DIR"]);D.mkdir(parents=True,exist_ok=True)
assert not list(D.iterdir())
SIZE=256
def check(label,condition):
    print(("PASS " if condition else "FAIL ")+label,flush=True)
    assert condition,label
def make_mesh(name,verts,faces):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);return o
def source_mat(name,col):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; nt.nodes.clear()
    e=nt.nodes.new("ShaderNodeEmission");e.inputs["Color"].default_value=(*col,1)
    out=nt.nodes.new("ShaderNodeOutputMaterial");nt.links.new(e.outputs[0],out.inputs["Surface"])
    return m
def height(x,y):
    return .025+.065*math.exp(-((x-.32)/.135)**2-((y-.42)/.175)**2)-.018*math.exp(-((x-.72)/.11)**2-((y-.68)/.15)**2)
def high_surface(n=128):
    verts=[(i/n,j/n,height(i/n,j/n)) for j in range(n+1) for i in range(n+1)]
    faces=[]
    for j in range(n):
        for i in range(n):
            a=j*(n+1)+i; faces.extend([(a,a+1,a+n+2),(a,a+n+2,a+n+1)])
    o=make_mesh("Tile_high",verts,faces)
    for poly in o.data.polygons: poly.use_smooth=True
    return o
def square(name,z,x0=0,x1=1,y0=0,y1=1):
    return make_mesh(name,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2),(0,2,3)])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16
scene.render.threads_mode="FIXED";scene.render.threads=2
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA";scene.render.image_settings.color_depth="8"
scene.view_settings.view_transform="Standard"
low=square("Tile_low",0)
uv=low.data.uv_layers.new(name="UVMap")
for i,l in enumerate(low.data.loops):
    v=low.data.vertices[l.vertex_index].co
    uv.data[i].uv=(.125+.75*v.x,.125+.75*v.y)
hi=high_surface();hi.data.materials.append(source_mat("Green_Expected",(0,1,0)))
dec=square("Neighbor_high",.12,.30,.50,.30,.55)
dec.data.materials.append(source_mat("Red_Unexpected",(1,0,0)))
mat=bpy.data.materials.new("BakeTarget");mat.use_nodes=True;low.data.materials.append(mat)

def bake(name,kind,extrusion,ray,source,margin=0,normal_g="POS_Y"):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in source: obj.select_set(True)
    low.select_set(True);bpy.context.view_layer.objects.active=low
    im=bpy.data.images.new(name,width=SIZE,height=SIZE,alpha=True,float_buffer=False)
    im.colorspace_settings.name="Non-Color"
    nt=mat.node_tree;tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im;nt.nodes.active=tex
    # No explicit cage; extrusion moves ray origin outward and max distance bounds inward search.
    r=bpy.ops.object.bake(type=kind,use_selected_to_active=True,use_clear=True,
        cage_extrusion=extrusion,max_ray_distance=ray,margin=margin,margin_type="EXTEND",
        normal_space="TANGENT",normal_r="POS_X",normal_g=normal_g,normal_b="POS_Z",use_cage=False)
    assert "FINISHED" in r
    im.filepath_raw=str(D/(name+".png"));im.file_format="PNG";im.save()
    a=np.array(im.pixels[:],dtype=np.float32).reshape(SIZE,SIZE,4)
    nt.nodes.remove(tex)
    return a
def stats(mat):
    # Inside island only, exclude 3 px around raster boundary.
    interior=mat[35:221,35:221,:3]
    green=(interior[:,:,1]>.9)&(interior[:,:,0]<.1)
    red=(interior[:,:,0]>.9)&(interior[:,:,1]<.1)
    return float(green.mean()),float(red.mean())
expected=bake("01_ID_Correct","EMIT",.15,.20,[hi])
g,r=stats(expected);print("CORRECT",g,r);check("isolated source intended-hit fraction > 99.9%",g>.999 and r==0)
short=bake("02_ID_TooShort","EMIT",.15,.035,[hi])
gs,rs=stats(short);print("SHORT",gs,rs);check("wrong ray distance intentionally fails target-hit coverage",gs<.95)
wrong=bake("03_ID_CrossBake","EMIT",.15,.20,[hi,dec])
gw,rw=stats(wrong);print("CROSS",gw,rw);check("selected neighbor contaminates diagnostic ID",rw>.03)
normal=bake("04_N_GL","NORMAL",.15,.20,[hi],margin=8)
normaldx=bake("05_N_DX","NORMAL",.15,.20,[hi],margin=8,normal_g="NEG_Y")
core=normal[35:221,35:221,:3]
coredx=normaldx[35:221,35:221,:3]
check("meaningful non-flat baked normals",float(np.max(abs(core[:,:,:2]-.5)))>.15)
check("native GL to DX changes G only",float(np.max(abs(core[:,:,[0,2]]-coredx[:,:,[0,2]])))<.006 and float(np.max(abs(core[:,:,1]+coredx[:,:,1]-1)))<.0081)
# Known analytic high relief gives expected tangent normal on unrotated XY low plane.
angles=[]
for iy in range(40,216,10):
    for ix in range(40,216,10):
        x=((ix+.5)/SIZE-.125)/.75;y=((iy+.5)/SIZE-.125)/.75
        delta=.0001
        dx=(height(x+delta,y)-height(x-delta,y))/(2*delta)
        dy=(height(x,y+delta)-height(x,y-delta))/(2*delta)
        n=np.array([-dx,-dy,1.]);n/=np.linalg.norm(n)
        matn=2*normal[iy,ix,:3]-1;matn/=np.linalg.norm(matn)
        angles.append(math.degrees(math.acos(np.clip(np.dot(n,matn),-1,1))))
rms=float(np.sqrt(np.mean(np.array(angles)**2)));p95=float(np.percentile(angles,95))
print("ANALYTIC_RMS_P95_DEG",rms,p95)
check("analytical tangent-normal RMS < 2 degrees",rms<2.)
check("analytical tangent-normal p95 < 3 degrees",p95<3.)
# Check margin extension separately (positive color vs transparent/zero).
pad=bake("06_ID_Pad8","EMIT",.15,.20,[hi],margin=8)
zero_green=float(expected[128,28,1]);pad_green=float(pad[128,28,1])
check("8px margin extends color outside island",zero_green<.1 and pad_green>.9)
# AO: remove neighbor from entire render and assign a diffuse material to high.
# AO is a lighting-independent geometry signal in this isolated test.
dec.hide_render=True;dec.hide_set(True)
diff=bpy.data.materials.new("HighDiffuse"); diff.use_nodes=True
hi.data.materials[0]=diff
ao=bake("07_AO","AO",.15,.20,[hi],margin=8)
ao_roi=ao[35:221,35:221,:3]
amin=float(ao_roi.min());amean=float(ao_roi.mean());amax=float(ao_roi.max())
print("AO min/mean/max",amin,amean,amax)
check("AO signal finite in [0,1]",np.isfinite(ao_roi).all() and amin>=0 and amax<=1)
check("AO grayscale in this scene",float(np.max(abs(ao_roi[:,:,0]-ao_roi[:,:,1])))<.006)
check("AO has actual variation",amax-amin>.02)
report={"version":bpy.app.version_string,"high_triangles":len(hi.data.polygons),"low_triangles":len(low.data.polygons),
"intended_hit":g,"short_hit":gs,"cross_hit":gw,"cross_red":rw,"normal_rms_deg":rms,"normal_p95_deg":p95,"ao":[amin,amean,amax],
"png_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in D.glob("*.png")}}
(D/"results.json").write_text(json.dumps(report,indent=2))
print("RESULT",json.dumps(report))
