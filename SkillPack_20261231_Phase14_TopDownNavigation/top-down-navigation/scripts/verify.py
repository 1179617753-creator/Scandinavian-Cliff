"""Independent read-only check of the delivered experiment. Python 3.10+.

Run with no options for a standard-library check. --schema additionally uses a
preinstalled jsonschema package. --compare points to a new run's results.
"""
import argparse
from collections import Counter
import csv
import hashlib
import html
import io
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from Phase14_NavigationAudit import classify, selftest
import pick_layers

ROOT=Path(__file__).resolve().parent.parent
RESULTS=ROOT/"results"

def require(truth,why):
    if not truth:raise ValueError(why)
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def data_sha(o):
    raw=json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()
def table(file):
    with file.open(encoding="utf-8",newline="")as f:return list(csv.DictReader(f))
def records(file):
    with file.open(encoding="utf8") as f:
        for line in f:yield json.loads(line)
def load(p):
    return json.loads(p.read_text(encoding="utf8"))
def verify_manifest():
    included=set()
    for line in (ROOT/"SHA256SUMS").read_text(encoding="ascii").splitlines():
        value,rel=line.split("  ",1)
        path=(ROOT/rel).resolve()
        require(path.is_relative_to(ROOT) and path.is_file() and rel not in included,rel)
        require(sha(path)==value,rel+" differs from the manifest")
        included.add(rel)
    required={str(p.relative_to(ROOT).as_posix()) for p in ROOT.rglob("*")
              if p.is_file()and p.name!="SHA256SUMS" and "__pycache__" not in p.parts
              and not any(k.startswith(".")for k in p.relative_to(ROOT).parts)}
    require(required==included,"unlisted or missing data "+repr(required^included))
    return len(included)
def verify_docs(queries):
    src=table(ROOT/"Sources.csv")
    require({r["id"] for r in src}=={f"{s}{i:02}" for s,n in (("R",12),("E",25),("C",7)) for i in range(1,n+1)},"source IDs")
    require(len(src)==44 and all(r["url"].startswith("https://") for r in src),"sources")
    for p in ROOT.rglob("*.md"):
        txt=p.read_text(encoding="utf8")
        for link in re.findall(r"\]\(([^)]+)\)",txt):
            if link.startswith(("https://","#")):continue
            path=(p.parent/link.split("#")[0]).resolve()
            require(path.is_relative_to(ROOT) and path.is_file(),str(p)+" "+link)
    pages=list((ROOT/"figures").glob("*.svg"))
    require(len(pages)==10,"SVG count")
    for p in pages:
        doc=ET.parse(p).getroot()
        require(doc.tag.endswith("}svg") and doc.get("viewBox")=="0 0 1440 960",str(p))
    require((ROOT/"Phase14_TopDownNavigation.pdf").read_bytes().startswith(b"%PDF-"),"missing PDF")
    txt=(ROOT/"QueryReplay.html").read_text(encoding="utf8")
    require("default-src 'none'" in txt and "<script"not in txt.lower() and " src=" not in txt.lower(),"offline page")
    panels=re.findall(r'<article id="a(\d+)">(.*?)</article>',txt,re.S)
    require(len(panels)==25 and txt.count('type="radio"')==25 and txt.count(" checked>")==1,"panels")
    shown=set()
    for i,panel in panels:
        require(f'id="c{i}"'in txt and f'<label for="c{i}">'in txt and f'#c{i}:checked~main #a{i}'in txt,"control "+i)
        data=json.loads(html.unescape(panel.split("<pre>",1)[1].split("</pre>",1)[0]))
        key=data["case"];shown.add(key)
        require(data==queries[key]and "<title>"+key+"</title>" in panel,"panel "+key)
    require(len(shown)==25,"duplicated panels")
    return len(src),len(shown)

def verify_data(schema=False):
    s=load(RESULTS/"summary.json")
    require(s["checks"]==s["passed"]==131 and not s["failed"],"failed run")
    require(s["build"]["driver_sha256"]==sha(ROOT/"scripts"/"native.cpp"),"driver")
    tests=table(RESULTS/"checks.csv")
    require(len(tests)==s["checks"] and all(x["passed"]=="1"for x in tests),"check table")
    require(len(set(s["native_ndjson_sha256"]))==1 and len(s["native_ndjson_sha256"])==2,"native replay")
    checker=None
    if schema:
        from jsonschema import Draft202012Validator as Validator
        spec=load(ROOT/"references"/"diagnostic.schema.json")
        Validator.check_schema(spec);checker=Validator(spec)
    graph=load(RESULTS/"polygons.json")
    configs={r["id"]:r for r in table(RESULTS/"builds.csv")}
    require(len(configs)==s["counts"]["native_builds"]+s["counts"]["tile_events"],"build ledger")
    tilemap={}
    for t in table(RESULTS/"tiles.csv"):
        tilemap.setdefault(t["state"],{})[t["tile"]]=t["pre_attach_sha256"]
    snaps=table(RESULTS/"snapshots.csv")
    require(set(graph)==set(tilemap)=={s["state"]for s in snaps},"snapshots")
    for snap in snaps:
        name=snap["state"];g=graph[name]
        require(snap["topology_sha256"]==data_sha(g),name+" live graph")
        require(snap["tile_set_sha256"]==data_sha(tilemap[name]),name+" tiles")
        require(all(dst in g for poly in g.values()for dst in poly["adj"]),"dangling edges "+name)
    queries={};n_graph=0;n_edges=0
    for q in records(RESULTS/"diagnostics.jsonl"):
        key=q["case"];cfg=key.split("/")[0];r=q["raw"]
        require(cfg in configs and key not in queries,key)
        if checker:checker.validate(q)
        require(classify(r,q["intent"])==q["decision"],key+" decision")
        if r.get("corners"):require(len(r["corners"])==len(r["corner_flags"]),key+" flags")
        if cfg in graph and r.get("corridor"):
            n_graph+=1;g=graph[cfg];c=r["corridor"]
            require(c[0]==r["start"] and all(v in g for v in c),key+" corridor")
            for u,v in zip(c,c[1:]):
                require(v in g[u]["adj"],key+" edge "+u+" -> "+v);n_edges+=1
            require(len(r["actions"])==sum(g[a]["area"]==2 for a in c),key+" actions")
            require(r["wet"]==sum(g[a]["area"]==1 for a in c),key+" wet")
            require(all(not (g[a]["flag"]&q["input"]["exclude"]) for a in c),key+" filter")
        queries[key]=q
    require(len(queries)==s["counts"]["path_requests"],"request count")
    for key,section,field in (("states","decision","state"),("codes","decision","code"),("groups","input","group")):
        require(Counter(q[section][field]for q in queries.values())==s["counts"][key],key)
    require(sum(q["raw"]["status"]is not None for q in queries.values())==s["counts"]["path_calls"],"path calls")
    traces={}
    for t in records(RESULTS/"traces.jsonl"):
        key=t["case"];points=t["samples"];r=queries[key]["raw"]
        require(key not in traces and points and "max_snap_m" in r,key+" trace")
        require(all(len(p)==4 and p[3] in (0,1) and all(math.isfinite(x)for x in p) for p in points),key+" trace values")
        require(math.dist(points[0][:3],r["ps"])<.001 and math.dist(points[-1][:3],r["corners"][-1])<.001,key+" trace endpoints")
        traces[key]=points
    require(set(traces)=={key for key,q in queries.items() if "max_snap_m" in q["raw"]},"trace coverage")
    for row in table(RESULTS/"routes.csv"):
        key=row["case"];q=queries[key];r=q["raw"]
        normalized={k:r.get(k) for k in ("project","start","end","ps","pe","status","corridor","straight","corners","corner_flags","actions")}
        require(data_sha(normalized)==row["route_sha256"],key+" route hash")
        require((row["state"],row["code"])==(q["decision"]["state"],q["decision"]["code"]),key+" route summary")
        pts=r.get("corners",[])
        if pts:
            require(abs(sum(math.dist(a,b)for a,b in zip(pts,pts[1:]))-float(row["polyline_xyz_m"]))<1e-6,key+" length")
    sort_keys=set()
    for fname in ("routes","coupons","directed_pairs","elbows","projection","remedies"):
        for x in table(RESULTS/(fname+".csv")):
            require(x["case"] not in sort_keys,"duplicate split");sort_keys.add(x["case"])
    for f in table(RESULTS/"frames.csv"):
        key=f'{f["state_id"]}/f_{int(f["frame"]):03}_{f["route"]}'
        require(key not in sort_keys and queries[key]["decision"]["state"]==f["decision"],key)
        sort_keys.add(key)
    require(sort_keys==set(queries),"table coverage")
    out=io.StringIO();rows=pick_layers.evaluate(RESULTS);pick_layers.serialize(rows,out)
    require(out.getvalue()==(ROOT/"references"/"pick_layers.csv").read_text(encoding="utf8"),"layer picks")
    src,panels=verify_docs(queries)
    return dict(queries=len(queries),saved_corridors=n_graph,directed_edge_visits=n_edges,
                traces=len(traces),samples=sum(map(len,traces.values())),graphs=len(snaps),
                layer_picks=len(rows),sources=src,offline_panels=panels,schema_checked=schema)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--schema",action="store_true")
    ap.add_argument("--compare",type=Path,help="Require an identical external results directory")
    opts=ap.parse_args()
    report={"manifest":verify_manifest(),"decision_selftests":selftest(),**verify_data(opts.schema)}
    if opts.compare:
        def inventory(p):return {f.name:sha(f)for f in p.iterdir()if f.is_file()}
        a,b=inventory(RESULTS),inventory(opts.compare)
        require(a==b,"nonidentical files "+repr(sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))))
        report["matched_output_files"]=len(a)
    print(json.dumps(report,ensure_ascii=False,indent=2))

