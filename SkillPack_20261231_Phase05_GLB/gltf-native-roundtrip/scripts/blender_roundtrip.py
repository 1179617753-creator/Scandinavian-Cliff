"""Original synthetic Blender->GLB->Blender fixture; run with blender -b --python.
Set GLTF_FIXTURE_DIR to an empty writable directory. No production data touched.
"""
import bpy, json, os, struct, zlib, math
from pathlib import Path

D=Path(os.environ["GLTF_FIXTURE_DIR"])
D.mkdir(exist_ok=True,parents=True)
assert not list(D.iterdir()), "fixture output must be empty"
def check(s,x):
    if not x: raise AssertionError(s)
    print("PASS",s,flush=True)
def png(path, rows):
    # Exact, opaque RGB marker pixels; no gAMA/sRGB profile.
    def chunk(k,v): return struct.pack(">I",len(v))+k+v+struct.pack(">I",zlib.crc32(k+v)&0xffffffff)
    raw=b"".join(b"\x00"+bytes(x for px in r for x in px) for r in rows)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",len(rows[0]),len(rows),8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b""))
def texture(nodes,name,colorspace):
    img=bpy.data.images.load(str(D/(name+".png")),check_existing=False)
    img.colorspace_settings.name=colorspace
    t=nodes.new("ShaderNodeTexImage"); t.image=img; t.label=name
    return t
def glb_json(p):
    raw=p.read_bytes(); magic,v,n=struct.unpack_from("<4sII",raw)
    assert magic==b"glTF" and v==2 and n==len(raw)
    length,kind=struct.unpack_from("<I4s",raw,12)
    assert kind==b"JSON"
    return json.loads(raw[20:20+length])
def save_glb(p):
    result=bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB",export_yup=True,export_extras=True,export_texcoords=True,export_normals=True,export_tangents=True,export_animations=False,export_gpu_instances=False)
    assert "FINISHED" in result
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=rough
    return m
def matrix(o): return [[float(v) for v in row] for row in o.matrix_world]
def coords(o):
    # Surface positions and UV preserved as sorted quantised pairs, independent of split vertices.
    mesh=o.data; uv=mesh.uv_layers.active.data
    return set(tuple(round(float(q),4) for q in (*mesh.vertices[loop.vertex_index].co,*uv[i].uv)) for i,loop in enumerate(mesh.loops))
def tri_count(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)
reset()
png(D/"ORM.png",[[(64,128,192),(78,20,239)],[(90,140,33),(240,50,113)]])
png(D/"BC.png",[[(220,130,45),(10,160,210)],[(110,22,66),(190,220,55)]])
png(D/"Normal.png",[[(128,128,255),(153,140,251)],[(100,153,250),(120,120,254)]])
m=mat("MI_Test_ORM",.5);nodes=m.node_tree.nodes; links=m.node_tree.links; bs=nodes.get("Principled BSDF")
orm=texture(nodes,"ORM","Non-Color")
bc=texture(nodes,"BC","sRGB")
normal=texture(nodes,"Normal","Non-Color")
sep=nodes.new("ShaderNodeSeparateColor")
links.new(orm.outputs["Color"],sep.inputs["Color"])
links.new(sep.outputs["Green"],bs.inputs["Roughness"])
links.new(sep.outputs["Blue"],bs.inputs["Metallic"])
links.new(bc.outputs["Color"],bs.inputs["Base Color"])
nm=nodes.new("ShaderNodeNormalMap");links.new(normal.outputs["Color"],nm.inputs["Color"]);links.new(nm.outputs["Normal"],bs.inputs["Normal"])
group=bpy.data.node_groups.new("glTF Material Output","ShaderNodeTree")
group.interface.new_socket(name="Occlusion",in_out="INPUT",socket_type="NodeSocketFloat")
group.nodes.new("NodeGroupInput"); group.nodes.new("NodeGroupOutput")
g=nodes.new("ShaderNodeGroup");g.node_tree=group
links.new(sep.outputs["Red"],g.inputs["Occlusion"])
second=mat("MI_Second",.73);second.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.13,.5,.1,1)
root=bpy.data.objects.new("Group",None);bpy.context.collection.objects.link(root)
root["stableId"]="group-01";root.location=(2.1,-.8,.4);root.rotation_euler=(.1,.2,.3)
bpy.ops.mesh.primitive_cube_add(size=2)
A=bpy.context.object;A.name="SM_Prop_A";A["stableId"]="instance-A"
# Deliberately asymmetric shape and two material slots.
for v in A.data.vertices: v.co.x *= .8 if v.co.z>0 else .4
A.data.materials.append(m);A.data.materials.append(second)
for poly in A.data.polygons: poly.material_index=(1 if poly.normal.z>0.9 else 0)
A.parent=root;A.location=(.4,.1,.7);A.rotation_euler=(0,.2,.5);A.scale=(1.2,.7,.9)
B=A.copy();B.data=A.data;bpy.context.collection.objects.link(B);B.name="SM_Prop_B";B["stableId"]="instance-B";B.location=(-1.6,.33,.1);B.rotation_euler=(.2,.1,-.4)
bpy.context.view_layer.update()
expected={o["stableId"]:{"matrix":matrix(o),"uv":coords(o),"triangles":tri_count(o)} for o in (A,B)}
p=D/"baseline.glb";save_glb(p)
j=glb_json(p)
byid={n["extras"]["stableId"]:n for n in j["nodes"] if n.get("extras",{}).get("stableId")}
check("unique persistent IDs in exported nodes",set(byid)=={"group-01","instance-A","instance-B"})
check("two nodes reference one reusable mesh",byid["instance-A"]["mesh"]==byid["instance-B"]["mesh"])
prims=j["meshes"][byid["instance-A"]["mesh"]]["primitives"]
check("two discrete material slots",len(prims)==2 and len({p["material"] for p in prims})==2)
check("UV, normal and tangent accessors",all({"POSITION","NORMAL","TEXCOORD_0","TANGENT"}<=p["attributes"].keys() for p in prims))
reset()
assert "FINISHED" in bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=False)
bpy.context.view_layer.update()
read={o["stableId"]:o for o in bpy.data.objects if "stableId" in o}
check("reimported stable IDs",set(read)==set(byid))
check("reimported group parenting",all(read[i].parent==read["group-01"] for i in expected))
for i,e in expected.items():
    o=read[i]
    check(i+" world transform",max(abs(a-b) for ra,rb in zip(matrix(o),e["matrix"]) for a,b in zip(ra,rb))<2e-5)
    check(i+" UV corner positions",coords(o)==e["uv"])
    check(i+" triangulated face count",tri_count(o)==e["triangles"])
# Per-instance material ownership: isolate A's mesh and material before altering.
obj=read["instance-A"];ctrl=read["instance-B"]
obj.data=obj.data.copy()
slot=next(i for i,s in enumerate(obj.material_slots) if "MI_Test_ORM" in s.material.name)
src=obj.data.materials[slot]
obj.data.materials[slot]=src.copy()
target=obj.data.materials[slot];target.name="MI_Only_A"
pbs=target.node_tree.nodes.get("Principled BSDF")
for link in list(pbs.inputs["Roughness"].links): target.node_tree.links.remove(link)
pbs.inputs["Roughness"].default_value=.77
check("A material edited without mutating B",target!=src and any("MI_Test_ORM" in s.material.name and s.material.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].is_linked for s in ctrl.material_slots))
q=D/"local_edit.glb";save_glb(q)
jj=glb_json(q)
lookup={n["extras"]["stableId"]:n for n in jj["nodes"] if n.get("extras",{}).get("stableId")}
check("post edit IDs unchanged",set(lookup)==set(byid))
check("local edit produces separate mesh/material linkage",lookup["instance-A"]["mesh"]!=lookup["instance-B"]["mesh"])
# Independent UV texel patch: change one G of A only, preserving R/B and B.
png(D/"ORM_A_Local.png",[[(64,201,192),(78,20,239)],[(90,140,33),(240,50,113)]])
patch=src.copy();patch.name="MI_Only_A_UV"
patch_img=bpy.data.images.load(str(D/"ORM_A_Local.png"),check_existing=False)
patch_img.colorspace_settings.name="Non-Color"
changed_nodes=0
for node in patch.node_tree.nodes:
    if node.type=="TEX_IMAGE" and node.image and node.image.name.startswith("ORM"):
        node.image=patch_img;changed_nodes+=1
check("independent UV patch texture links located",changed_nodes>0)
obj.data.materials[slot]=patch
save_glb(D/"local_uv_patch.glb")
k=glb_json(D/"local_uv_patch.glb")
check("UV patch export stable IDs unchanged",{n["extras"]["stableId"] for n in k["nodes"] if "stableId" in n.get("extras",{})}==set(byid))
print("BLENDER_VERSION",bpy.app.version_string)
