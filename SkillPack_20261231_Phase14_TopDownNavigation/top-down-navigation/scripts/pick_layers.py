"""Ray tests against the archived OBJ, independent of Detour projection.
Only the original named triangular fixture is supported. Python 3.10+, stdlib.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from geometry_checks import dot, sub, cross

# Game intent must declare interactive surfaces. Upward normals do not make a
# roof a legitimate destination. Multiple surfaces with no layer choice defer.
SURFACES = {"deck":"bridge", "underpass":"ground", "door_floor":"ground",
            "east_ramp":"ramp", "market":"ground", "loft":"loft"}
TOP = ((16,14.4,8),(16,14.4,-1))
ANGLE = ((11.8,14.4,8),(17.2,14.4,-1))
def vertical(x,y):return ((x,y,8),(x,y,-1))
PROBES = [
    ("bridge_unset", TOP, None,35,"AMBIGUOUS_LAYER",None),
    ("bridge_upper", TOP,"bridge",35,"PICKED",(16,14.4,3.2)),
    ("bridge_lower", TOP,"ground",35,"PICKED",(16,14.4,0)),
    ("wrong_layer", TOP,"loft",35,"LAYER_MISSING",None),
    ("oblique_upper", ANGLE,"bridge",35,"PICKED",(14.68,14.4,3.2)),
    ("oblique_lower", ANGLE,"ground",35,"PICKED",(16.6,14.4,0)),
    ("underpass_alone", vertical(16,10),None,35,"PICKED",(16,10,0)),
    ("no_ground_under_deck", vertical(9,14.4),"ground",35,"LAYER_MISSING",None),
    ("door_roof_excluded",vertical(39.5,2.5),None,35,"PICKED",(39.5,2.5,0)),
    ("ramp_allowed",vertical(26,9.2),None,35,"PICKED",(26,9.2,1.6)),
    ("ramp_too_steep",vertical(26,9.2),None,20,"SLOPE_LIMIT",None),
    ("gap_empty",vertical(39.6,17.5),None,35,"NO_HIT",None),
]

def read_mesh(path):
    vertices=[];triangles=[];group=""
    for line in path.read_text(encoding="ascii").splitlines():
        w=line.split()
        if not w or w[0].startswith("#"):continue
        if w[0]=="g":group=w[1]
        elif w[0]=="v":vertices.append(tuple(map(float,w[1:])))
        elif w[0]=="f" and len(w)==4 and group:
            idx=[int(j)-1 for j in w[1:]]
            if min(idx)<0 or max(idx)>=len(vertices):raise ValueError("bad index")
            triangles.append((group,*(vertices[i] for i in idx)))
        else:raise ValueError("unsupported OBJ")
    if len(triangles)!=864:raise ValueError("expected original scene")
    return triangles

def intersections(mesh,a,b):
    d=sub(b,a);hits={}
    for name,p,r,s in mesh:
        e1,e2=sub(r,p),sub(s,p);v=cross(d,e2);det=dot(e1,v)
        if abs(det)<1e-10:continue
        dif=sub(a,p);q=cross(dif,e1)
        u,w,t=dot(dif,v)/det,dot(d,q)/det,dot(e2,q)/det
        if min(u,w,1-u-w,t,1-t)<-1e-8:continue
        n=cross(e1,e2);nz=n[2]/math.sqrt(dot(n,n))
        point=[round(c+t*k,7)for c,k in zip(a,d)]
        key=round(t,8),name,round(nz,7)  # merge duplicate triangle-edge hits
        hits[key]={"group":name,"xyz":point,"nz":round(nz,7)}
    return [hits[k]for k in sorted(hits)]

def pick(hits,layer,max_slope):
    if not hits:return "NO_HIT",None
    tagged=[x for x in hits if x["group"] in SURFACES and x["nz"]>0 and
            (not layer or SURFACES[x["group"]]==layer)]
    if not tagged:return "LAYER_MISSING",None
    valid=[x for x in tagged if x["nz"]>math.cos(math.radians(max_slope))]
    if not valid:return "SLOPE_LIMIT",None
    if len(valid)>1:return "AMBIGUOUS_LAYER",None
    return "PICKED",valid[0]["xyz"]

def evaluate(root):
    mesh=read_mesh(root/"TidalArchive.obj")
    rows=[];chosen={}
    def fmt(x):return json.dumps(x,separators=(",",":"))
    for case,(start,end),layer,slope,expected,target in PROBES:
        hits=intersections(mesh,start,end)
        state,pt=pick(hits,layer,slope)
        if state!=expected or (pt is None)!=(target is None) or (pt and math.dist(pt,target)>1e-6):
            raise ValueError((case,hits,state,pt))
        chosen[case]=pt
        rows.append(dict(case=case,origin=fmt(start),end=fmt(end),layer=layer or "unset",slope_deg=slope,
                         hits=fmt(hits),picked=fmt(pt),state=state,verified=1))
    if not math.isclose(math.dist(chosen["oblique_upper"][:2],chosen["oblique_lower"][:2]),1.92):
        raise ValueError("oblique offset")
    expected={"standard/same_xy":("bridge_lower","bridge_upper","ARRIVED_ON_MESH"),
              "standard/reverse_xy":("bridge_upper","bridge_lower","ARRIVED_ON_MESH"),
              "standard/flat_click":("bridge_lower","bridge_upper","WRONG_FLOOR_END"),
              "standard/flat_start":("bridge_lower","bridge_upper","WRONG_FLOOR_START")}
    with (root/"diagnostics.jsonl").open(encoding="utf8") as f:
        for q in map(json.loads,f):
            cfg=expected.pop(q["case"],None)
            if not cfg:continue
            a,b,code=cfg
            if (q["intent"]["from"]!=chosen[a] or q["intent"]["to"]!=chosen[b] or
                    q["decision"]["code"]!=code):raise ValueError(q["case"])
    if expected:raise ValueError("missing linked cases")
    return rows

def serialize(rows,stream):
    wr=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
    wr.writeheader();wr.writerows(rows)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results",required=True,type=Path,help="Directory containing the OBJ and diagnostics")
    ap.add_argument("--out",type=Path,help="New CSV, optional")
    args=ap.parse_args();rows=evaluate(args.results)
    if args.out:
        with args.out.open("x",encoding="utf8",newline="")as f:serialize(rows,f)
    print(f"{len(rows)} ray policies, 4 native anchors, oblique XY displacement 1.92 m")

