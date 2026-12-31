"""Actual Blender Decimate modifier, BVH surface deviation/silhouettes, and topology audits.
Run with LOD_FIXTURE_DIR set to empty output directory. No production data.
"""
import bpy, bmesh, math, json, os, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
D=Path(os.environ["LOD_FIXTURE_DIR"]);D.mkdir(parents=True,exist_ok=True);assert not list(D.iterdir())
def check(msg,condition):
    print(("PASS " if condition else "FAIL ")+msg,flush=True)
    assert condition,msg

def build():
    # Closed decorative pedestal/vessel with three ribs, two material regions.
    sides,rings=96,96
    vs=[];faces=[];uvs=[];mats=[]
    for j in range(rings+1):
        z=j/rings
        radius=(.21+.11*math.exp(-((z-.19)/.15)**2)+.065*math.exp(-((z-.82)/.12)**2)
                -.045*math.exp(-((z-.58)/.12)**2)+.018*sum(math.exp(-((z-t)/.013)**2) for t in (.07,.32,.91)))
        for i in range(sides):
            a=math.tau*i/sides
            # broken symmetry and relief; no external reference.
            rr=radius*(1+.022*math.sin(3*a+.9*z))+.006*math.sin(11*a)*math.exp(-((z-.44)/.20)**2)
            vs.append((rr*math.cos(a),rr*math.sin(a),z))
    for j in range(rings):
        for i in range(sides):
            i1=(i+1)%sides
            a,b,c,d=j*sides+i,j*sides+i1,(j+1)*sides+i1,(j+1)*sides+i
            u0,u1=.03+.94*i/sides,.03+.94*(i+1)/sides
            v0,v1=.03+.70*j/rings,.03+.70*(j+1)/rings
            p=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
            faces.extend([(a,b,c),(a,c,d)]);uvs.extend([(p[0],p[1],p[2]),(p[0],p[2],p[3])])
            mat=1 if .86<=j/rings<=.92 else 0
            mats.extend([mat,mat])
    for top in (False,True):
        k=len(vs);z=1. if top else 0.;vs.append((0,0,z))
        start=rings*sides if top else 0
        cx=.75 if top else .25;cy=.87
        for i in range(sides):
            a=start+i;b=start+(i+1)%sides
            order=(k,a,b) if top else (k,b,a)
            faces.append(order);uvs.append(tuple((cx+vs[q][0]*.28,cy+vs[q][1]*.28) for q in order));mats.append(0)
    m=bpy.data.meshes.new("SM_Pedestal_High");m.from_pydata(vs,[],faces);m.update()
    uv=m.uv_layers.new(name="UVMap")
    for i in range(2):
        m.materials.append(bpy.data.materials.new(["MI_Stone","MI_Band"][i]))
    for p,uvtri,mat in zip(m.polygons,uvs,mats):
        p.material_index=mat;p.use_smooth=True
        for li,t in zip(p.loop_indices,uvtri):uv.data[li].uv=t
    o=bpy.data.objects.new("SM_Pedestal_Source",m);bpy.context.collection.objects.link(o);return o
def data(mesh):
    mesh.calc_loop_triangles()
    vs=np.array([tuple(v.co) for v in mesh.vertices],dtype=np.float64)
    tr=np.array([tuple(t.vertices) for t in mesh.loop_triangles],dtype=np.int32)
    mt=np.array([mesh.polygons[t.polygon_index].material_index for t in mesh.loop_triangles])
    area=np.linalg.norm(np.cross(vs[tr[:,1]]-vs[tr[:,0]],vs[tr[:,2]]-vs[tr[:,0]]),axis=1)*.5
    uv=np.array([tuple(mesh.uv_layers.active.data[l].uv) for t in mesh.loop_triangles for l in t.loops]).reshape(-1,3,2)
    uvarea=np.abs((uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,1,1]-uv[:,0,1])*(uv[:,2,0]-uv[:,0,0]))*.5
    bm=bmesh.new();bm.from_mesh(mesh)
    boundary=sum(e.is_boundary for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges);bm.free()
    parents=list(range(len(vs)))
    def root(i):
        while parents[i]!=i: parents[i]=parents[parents[i]];i=parents[i]
        return i
    for a,b,c in tr:
        parents[root(a)]=root(b);parents[root(b)]=root(c)
    return dict(vertices=vs,tri=tr,materials=mt,areas=area,uv=uv,degenerate=int((area<1e-12).sum()),uv_degenerate=int((uvarea<1e-10).sum()),boundary=boundary,nonmanifold=nonmanifold,components=len({root(i) for i in range(len(vs))}),uv_outside=int(((uv< -1e-6)|(uv>1+1e-6)).any(axis=(1,2)).sum()),tree=BVHTree.FromPolygons(vs.tolist(),tr.tolist(),all_triangles=True))
def signature(d):
    return hashlib.sha256(d["vertices"].tobytes()+d["tri"].tobytes()+d["uv"].tobytes()+d["materials"].tobytes()).hexdigest()
def samples(d,seed,n=6000):
    rng=np.random.default_rng(seed)
    idx=rng.choice(len(d["tri"]),n,p=d["areas"]/d["areas"].sum())
    t=d["vertices"][d["tri"][idx]]
    u=np.sqrt(rng.random(n));v=rng.random(n)
    return (1-u)[:,None]*t[:,0]+(u*(1-v))[:,None]*t[:,1]+(u*v)[:,None]*t[:,2]
def distances(a,b):
    return np.array([b["tree"].find_nearest(Vector(p))[3] for p in a],dtype=float)
def raymask(d,direction,size=96):
    # Fixed orthographic 1.4 x 1.4 m test square centered on source.
    # Raycast actual triangles using Blender's BVH. These are masks, not engine render.
    f=Vector(direction).normalized();ref=Vector((0,0,1))
    if abs(f.dot(ref))>.95:ref=Vector((0,1,0))
    r=f.cross(ref).normalized();up=r.cross(f).normalized()
    center=Vector((0,0,.5));start=center-3*f
    img=np.zeros((size,size),dtype=bool);mat=np.full((size,size),-1,dtype=np.int32)
    for y in range(size):
        for x in range(size):
            origin=start+r*((x+.5)/size-.5)*1.4+up*((y+.5)/size-.5)*1.4
            _,_,index,_=d["tree"].ray_cast(origin,f,6.)
            if index is not None:img[y,x]=True;mat[y,x]=d["materials"][index]
    return img,mat
DIRS=[(1,0,0),(0,1,0),(0,0,1),(1,1,.4),(-1,1,.8),(0,-1,-.4)]
def fractions(d):return [float(d["areas"][d["materials"]==i].sum()/d["areas"].sum()) for i in range(2)]
def eval_lod(base,src_masks,d):
    ds=np.r_[distances(samples(base,27),d),distances(samples(d,28),base)]
    ious=[];visible_mismatch=[]
    for direction,(a,am) in zip(DIRS,src_masks):
        b,bm=raymask(d,direction)
        both=a & b; union=a|b
        ious.append(float(both.sum()/union.sum()))
        visible_mismatch.append(float(((am!=bm)&both).sum()/max(1,both.sum())))
    slots=fractions(d);source_slots=fractions(base)
    return dict(triangles=int(len(d["tri"])),vertices=int(len(d["vertices"])),
        boundary=d["boundary"],nonmanifold=d["nonmanifold"],components=d["components"],
        degenerate=d["degenerate"],uv_degenerate=d["uv_degenerate"],uv_outside=d["uv_outside"],
        sampled_RMS_m=float(np.sqrt(np.mean(ds**2))),sampled_p95_m=float(np.percentile(ds,95)),sampled_max_m=float(ds.max()),
        min_silhouette_IoU=min(ious),silhouette_IoU=ious,visible_material_mismatch_max=max(visible_mismatch),
        material_area_fractions=slots,material_area_drift=max(abs(a-b) for a,b in zip(slots,source_slots)))
def accept(r):
    # Strict fixture-only gates, not universal asset limits.
    return (r["boundary"]==r["nonmanifold"]==r["degenerate"]==r["uv_degenerate"]==r["uv_outside"]==0 and r["components"]==1
            and r["min_silhouette_IoU"]>=.98 and r["sampled_max_m"]<=.012
            and r["material_area_drift"]<=.01 and r["visible_material_mismatch_max"]<=.02)

bpy.ops.wm.read_factory_settings(use_empty=True)
o=build();base=data(o.data);source_hash=signature(base);masks=[raymask(base,di) for di in DIRS]
check("source closed, nondegenerate and legal UV",base["boundary"]==base["nonmanifold"]==base["degenerate"]==base["uv_degenerate"]==base["uv_outside"]==0 and base["components"]==1)
out={"version":bpy.app.version_string,"reference_triangles":len(base["tri"]),"source_data_sha256":source_hash,"source_material_area_fractions":fractions(base),"candidates":[]}
for ratio in (.25,.08,.025,.005):
    obj=o.copy();obj.data=o.data.copy();bpy.context.collection.objects.link(obj)
    mod=obj.modifiers.new("Collapse","DECIMATE");mod.decimate_type="COLLAPSE";mod.ratio=ratio;mod.use_collapse_triangulate=True
    deps=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(deps);mesh=ev.to_mesh()
    d=data(mesh);r=eval_lod(base,masks,d);r.update(ratio=ratio,passes_fixture_gate=bool(accept(r)))
    print("LOD",json.dumps(r),flush=True);out["candidates"].append(r)
    ev.to_mesh_clear()
    check("candidate actually reduced triangle count",r["triangles"]<len(base["tri"]))
# Explicitly protect the material-transition vertices by varying collapse weights.
# Test both settings instead of assuming the modifier's weight direction.
for invert in (False,True):
    obj=o.copy();obj.data=o.data.copy();bpy.context.collection.objects.link(obj)
    vmat=[set() for _ in obj.data.vertices]
    for poly in obj.data.polygons:
        for i in poly.vertices:vmat[i].add(poly.material_index)
    boundary=[i for i,m in enumerate(vmat) if len(m)>1]
    rest=[i for i,m in enumerate(vmat) if len(m)<=1]
    group=obj.vertex_groups.new(name="CollapseBias")
    group.add(rest,1.0,"REPLACE");group.add(boundary,0.0,"REPLACE")
    mod=obj.modifiers.new("MaterialBiasedCollapse","DECIMATE")
    mod.ratio=.08;mod.use_collapse_triangulate=True;mod.vertex_group=group.name;mod.vertex_group_factor=100;mod.invert_vertex_group=invert
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    d=data(m);r=eval_lod(base,masks,d)
    r.update(ratio=.08,protected_boundary_vertices=len(boundary),invert_group=invert,passes_fixture_gate=bool(accept(r)))
    out.setdefault("weighted_candidates",[]).append(r)
    print("WEIGHTED",json.dumps(r),flush=True);ev.to_mesh_clear()
bias,inverse=out["weighted_candidates"]
unweighted=out["candidates"][1]
check("material boundary weighting passes where plain 8% fails",bias["passes_fixture_gate"] and not unweighted["passes_fixture_gate"])
check("weighted 8% candidate keeps target triangle count",bias["triangles"]==unweighted["triangles"])
check("wrong group orientation is caught by actual triangle count",inverse["triangles"]>len(base["tri"])*.9)
check("original source data unchanged",signature(data(o.data))==source_hash)
# Deliberately wrong same-triangle-count case moved far from reference.
bad=o.data.copy()
for v in bad.vertices:v.co.x+=.06
bad.update();r=eval_lod(base,masks,data(bad))
check("same triangle count but bad alignment rejected",r["triangles"]==len(base["tri"]) and not accept(r))
out["negative_control"]=r
check("at least one candidate meets geometry+UV+material gate",any(r["passes_fixture_gate"] for r in out["candidates"]))
check("at least one aggressive candidate fails quality gate",any(not r["passes_fixture_gate"] for r in out["candidates"]))
(D/"results.json").write_text(json.dumps(out,indent=2))
print("RESULT",json.dumps(out),flush=True)
