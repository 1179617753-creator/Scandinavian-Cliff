"""Inspect embedded PNG channels and material linkage in the generated GLBs.
Usage: python check_glb.py /path/to/fixture (requires Pillow).
"""
import sys, struct, json, io, math
from pathlib import Path
from PIL import Image

D=Path(sys.argv[1])
def check(label,x):
    assert x,label
    print("PASS",label)
def load(path):
    b=path.read_bytes()
    magic,v,total=struct.unpack_from("<4sII",b)
    n,jkind=struct.unpack_from("<I4s",b,12)
    assert (magic,v,total,jkind)==(b"glTF",2,len(b),b"JSON")
    blen,bkind=struct.unpack_from("<I4s",b,20+n)
    assert bkind==b"BIN\x00" and blen==len(b)-28-n
    return json.loads(b[20:20+n]),b[28+n:]
def image_data(j,b,info):
    im=j["images"][j["textures"][info["index"]]["source"]]
    view=j["bufferViews"][im["bufferView"]]
    start=view.get("byteOffset",0)
    with Image.open(io.BytesIO(b[start:start+view["byteLength"]])) as png:
        assert png.size==(2,2)
        return list(png.convert("RGB").getdata())
def reference(name):
    with Image.open(D/(name+".png")) as im:
        return list(im.convert("RGB").getdata())
def materials_of(j,identifier):
    n=next(n for n in j["nodes"] if n.get("extras",{}).get("stableId")==identifier)
    return [j["materials"][p["material"]] for p in j["meshes"][n["mesh"]]["primitives"]]
def textured_material(j,identifier):
    mats=materials_of(j,identifier)
    return next(m for m in mats if "normalTexture" in m)
for filename in ("baseline.glb","local_edit.glb","local_uv_patch.glb"):
    j,b=load(D/filename)
    for identity in ("instance-A","instance-B"):
        m=textured_material(j,identity)
        p=m["pbrMetallicRoughness"]
        ao=image_data(j,b,m["occlusionTexture"])
        mr=image_data(j,b,p["metallicRoughnessTexture"])
        bc=image_data(j,b,p["baseColorTexture"])
        normal=image_data(j,b,m["normalTexture"])
        orm=reference("ORM")
        check(filename+" "+identity+" BC pixels exact",bc==reference("BC"))
        check(filename+" "+identity+" GL normal pixels exact",normal==reference("Normal"))
        check(filename+" "+identity+" AO red unchanged", [v[0] for v in ao]==[v[0] for v in orm])
        check(filename+" "+identity+" metallic blue unchanged", [v[2] for v in mr]==[v[2] for v in orm] and p.get("metallicFactor",1)==1)
        if filename=="local_edit.glb" and identity=="instance-A":
            check("A roughness factor and repacked green", all(v[1]==255 for v in mr) and math.isclose(p["roughnessFactor"],.77,abs_tol=1e-6))
        elif filename=="local_uv_patch.glb" and identity=="instance-A":
            check("A only selected UV texel roughness changes",[v[1] for v in mr]==[201,20,140,50] and p.get("roughnessFactor",1)==1)
        else:
            check(filename+" "+identity+" roughness green exact and neutral factor", [v[1] for v in mr]==[v[1] for v in orm] and p.get("roughnessFactor",1)==1)
