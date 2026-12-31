"""Replicate native measurements in a fresh output directory. No writes to a game project."""
import argparse, collections, csv, hashlib, json, math, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path
from cases import Plan
from build_native import sha
from scene import AGENTS,MAIN
from geometry_checks import sight_hits,elbow_check,capsule_gate,transition,support
from Phase14_NavigationAudit import classify,selftest,OK,PARTIAL,FAIL

def packed(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)
def digest(o):
    return hashlib.sha256(packed(o).encode()).hexdigest()
def save(path,o):
    path.write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf8")
def table(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k:packed(v) if isinstance(v,(dict,tuple,list)) else v for k,v in row.items()})
def lines(path,rows):
    with path.open("w",encoding="utf8",newline="\n") as f:
        for row in rows:f.write(packed(row)+"\n")
def distance(path,n=3):
    return round(sum(math.dist(a[:n],b[:n])for a,b in zip(path,path[1:])),6) if path else None
def require(ok,msg):
    if not ok:raise ValueError(msg)
def reachable(mesh,a,b):
    if a not in mesh or b not in mesh:return False
    seen={a};todo=[a]
    while todo:
        p=todo.pop()
        if p==b:return True
        for nxt in mesh[p]["adj"]:
            if nxt not in seen:todo.append(nxt);seen.add(nxt)
    return False
def status_text(st):
    return "NOT_CALLED" if st is None else f"0x{st:08X}"

def evaluate(plan,raw,out):
    out.mkdir(exist_ok=False,parents=True)
    live=collections.defaultdict(dict);stage=collections.defaultdict(list)
    configs={};queries={};events=[]
    for line in raw.open():
        rec=json.loads(line);kind=rec.pop("type");ident=rec.pop("id")
        if kind=="poly":live[ident][rec.pop("key")]=rec
        elif kind=="query":
            case=ident+"/"+rec.pop("tag")
            require(case not in queries,"duplicate "+case)
            queries[case]=rec
        elif kind=="config":configs[ident]=rec
        elif kind=="mutation":events.append({"id":ident,**rec})
        elif kind=="stage":stage[ident,rec["step"]].extend(rec["cols"])
        else:raise RuntimeError(kind)
    require(queries.keys()==plan.queries.keys(),"query set incomplete")
    require(len(configs)+len(events)==len(plan.builds),"state count")
    for k,graph in live.items():
        require(all(t in graph for p in graph.values() for t in p["adj"]),"broken graph "+k)
    cfgrows=[]
    for k,c in plan.builds.items():
        r,h,angle,step=AGENTS[c["agent"]]
        native=configs.get(k,{})
        cfgrows.append(dict(id=k,agent=c["agent"],r_mm=r,baked_radius_mm=r+c["pad_mm"],h_mm=h,slope_deg=angle,step_mm=step,
                            cs_mm=c["cs_mm"],ch_mm=c["ch_mm"],climb_round="ceil" if c["up"] else "floor",
                            voxels_r_h_climb=native.get("voxels"),border_m=native.get("pad_m"),
                            mesh=c["mesh"],triangles=native.get("triangles"),link=c["link"],area=c["area"],
                            max_simplification_error=c["simplify"],event=c.get("update","build")))
    table(out/"builds.csv",cfgrows)
    table(out/"agents.csv",[dict(agent=a,radius_mm=x[0],full_height_mm=x[1],slope_deg=x[2],climb_mm=x[3]) for a,x in AGENTS.items()])
    save(out/"polygons.json",live)
    shutil.copyfile(plan.tmp/"base.obj",out/"TidalArchive.obj")
    # The independently declared portal geometry and the raw ref aliases are both retained.
    diag=[];samples=[];summaries={};coupons=[];corners=[];guards=[];pairs=[];frames=[];optical=[];zscan=[]
    caps=[]
    for agent,params in AGENTS.items():
        for route in ("door","slit","arch"):
            margin,contact=capsule_gate(plan.scene_map["base"],route,params)
            offset,_=capsule_gate(plan.scene_map["base"],route,params,.05)
            caps.append(dict(agent=agent,route=route,margin_m=margin,on_nav_z_margin_m=offset,
                             nearest=contact,nav_full=int(queries[agent+"/"+route]["status"]==OK)))
    for case,q in queries.items():
        ident,tag=case.split("/");cfg=plan.builds[ident];meta=plan.queries[case]
        group=meta["group"];intent=dict(meta["intent"]);route=meta["route"]
        path=q.get("corners",[]);trace=q.pop("samples",[])
        crossing=None
        shape=dict(offmesh_samples=None,unsupported_xy=None,max_surface_delta_z_m=None,mean_surface_delta_z_m=None)
        if trace:
            samples.append(dict(case=case,samples=trace))
            if cfg["mesh"] in plan.scene_map:
                shape=support(plan.scene_map[cfg["mesh"]],trace)
            if route in ("same_xy","reverse_xy","west","east"):
                crossing=transition(trace)
                intent["transition_ok"]=crossing in ("west","east")
        if group=="corner" or (group=="guard" and route=="elbow"):
            _,_,phase=plan.fx[ident]
            require(q["status"]==OK and len(path)>=2,case)
            detail=elbow_check(path,cfg["cs_mm"],phase,AGENTS[cfg["agent"]][0]/1000)
            intent["clearance_m"]=detail["margin_m"]
            if group=="corner":corners.append(dict(case=case,cs_mm=cfg["cs_mm"],ch_mm=cfg["ch_mm"],phase=phase,
                                agent=cfg["agent"],simplify=cfg["simplify"],**detail,
                                n_turns=len(path)-2,polyline_m=distance(path),path=path))
        if group=="coupon":
            kind,val,phase=plan.fx[ident]
            if kind=="gap" and val>0:intent["continuous_support"]=False
            if kind=="step" and val>.25:intent["step_ok"]=False
            if kind=="slope" and val>=35:intent["slope_ok"]=False
        decision=classify(q,intent)
        meta_copy={k:v for k,v in meta.items() if k!="intent"}
        diag.append({"case":case,"input":meta_copy,"intent":intent,"raw":q,"decision":decision})
        normalized={k:q.get(k) for k in ("project","start","end","ps","pe","status","corridor","straight","corners","corner_flags","actions")}
        row=dict(case=case,group=group,agent=cfg["agent"],route=route,state=decision["state"],code=decision["code"],
                 path_status=status_text(q["status"]),straight_status=status_text(q.get("straight")),
                 projected_start=q["ps"],projected_end=q["pe"],last_point=path[-1] if path else None,
                 end_error_to_intent_m=round(math.dist(path[-1],intent["to"]),6) if path else None,
                 polygons=len(q.get("corridor",[])),points=len(path),turns=max(0,len(path)-2),
                 polyline_xy_m=distance(path,2),polyline_xyz_m=distance(path),detail_trace_m=distance(trace),
                 transition=crossing,actions=q.get("actions",[]),wet_polys=q.get("wet"),
                 samples=len(trace),**shape,ray_obstructed=q.get("ray_obstructed"),ray_last=q.get("ray_last"),
                 start_ref=q["start"],end_ref=q["end"],route_sha256=digest(normalized))
        summaries[case]=row
        full=int(decision["state"]=="FULL")
        if group=="coupon":
            kind,val,phase=plan.fx[ident]
            # Continuous acceptance contract, independent of raster results.
            nominal={"width":val>=.60,"height":val>=1.8,"step":val<=.25,"slope":val<35,"gap":val==0}[kind]
            nav_full=int(q["status"]==OK and q["straight"]==OK and q["corridor"][-1]==q["end"])
            error=("agree" if nav_full==nominal else "leak" if nav_full else "loss")
            coupons.append(dict(case=case,factor=kind,value=val,unit="deg" if kind=="slope" else "m",
                                cs_mm=cfg["cs_mm"],ch_mm=cfg["ch_mm"],phase=phase,
                                climb_round="ceil" if cfg["up"] else "floor",climb_vx=configs[ident]["voxels"][2],
                                reference=int(nominal),full=nav_full,accepted=full,delta=error,code=row["code"]))
        if group=="guard":
            kind,val,phase=plan.fx[ident]
            ref=meta["reference"];original=queries[ref]
            before=None
            if kind=="corner":before=next(x["margin_m"] for x in corners if x["case"]==ref)
            guards.append(dict(case=case,original=ref,factor=kind,value=val,phase=phase,cs_mm=cfg["cs_mm"],ch_mm=cfg["ch_mm"],
                               agent=cfg["agent"],policy="exclude_strip" if kind=="gap" else "one_extra_cell",
                               before=int(original["status"]==OK),after=int(q["status"]==OK),
                               margin_before_m=before,margin_after_m=intent.get("clearance_m"),decision=row["state"]))
        if group=="frames":
            frames.append(dict(frame=meta["frame"],state_id=ident,route=route,decision=row["state"],
                               route_sha256=row["route_sha256"],polyline_xyz_m=row["polyline_xyz_m"]))
        if group=="optical":
            hits=sight_hits(plan.scene_map["closed_A" if meta["visible"] else "base"])
            optical.append(dict(case=case,visible=meta["visible"],nav_solid=meta["nav"],hit=int(bool(hits)),
                                first_hit_m=hits[0][0] if hits else None,dt_ray_blocked=q["ray_obstructed"],
                                corridor_full=full,polyline_m=row["polyline_xyz_m"],route_sha256=row["route_sha256"]))
        if group=="pairs":
            bfs=reachable(live[ident],q["start"],q["end"])
            raw_full=q["status"]==OK and q["corridor"][-1]==q["end"]
            expect=int(meta["expected"])
            pairs.append(dict(case=case,build=ident,src=meta["src"],dst=meta["dst"],contract=expect,
                              graph_bfs=int(bfs),raw_full=int(raw_full),accepted=full,
                              discrepancy="agree" if expect==raw_full else "unapproved" if raw_full else "missing",
                              actions=q.get("actions",[]),code=row["code"]))
        if group=="zscan":
            zscan.append(dict(case=case,raw_z_m=meta["requested"][1][2],extent_z_m=meta["extents"][2],
                              projected_z_m=q["pe"][2] if q["pe"] else None,raw_path=status_text(q["status"]),
                              state=decision["state"],code=decision["code"]))
    for k,entries in [("routes",[s for s in summaries.values() if s["group"] not in ("pairs","coupon","frames","zscan","corner","guard")]),
                      ("remedies",guards),("coupons",coupons),("elbows",corners),("directed_pairs",pairs),("frames",frames),
                      ("visibility",optical),("projection",zscan),("capsules",caps)]:
        table(out/(k+".csv"),entries)
    lines(out/"diagnostics.jsonl",diag);lines(out/"traces.jsonl",samples)
    stages=[dict(build=k,stage=t,x_columns=len(v),occupied=sum(v),empty_x=v.count(0),counts=v)
            for (k,t),v in stage.items()]
    table(out/"pipeline.csv",stages)
    # Compare normalized topology after attach and pre-attach serialized tile bytes separately.
    prior={};tile_rows=[];snapshots={};last=None
    for state in plan.snap_order:
        changed=collections.defaultdict(list);data=live[state]
        for k,v in data.items():changed[k.rsplit("_",1)[0]].append((k,v))
        event=next((v for v in events if v["id"]==state),None)
        raw_tiles=dict(prior) if event else {}
        if event and event["op"]=="drop":raw_tiles.pop(event["tile"])
        for tile in changed:
            f=plan.tmp/f"{state}_{tile}.tile"
            if f.is_file():raw_tiles[tile]=sha(f)
        require(set(raw_tiles)==set(changed),"raw tile inventory "+state)
        top={k:digest(sorted(v))for k,v in changed.items()}
        entry=dict(state=state,tiles=len(raw_tiles),polys=len(data),tile_set_sha256=digest(raw_tiles),
                   topology_sha256=digest(data),changed_blobs=[],changed_topology=[])
        if event:
            entry["changed_blobs"]=sorted(t for t in raw_tiles.keys()|prior.keys() if raw_tiles.get(t)!=prior.get(t))
            entry["changed_topology"]=sorted(t for t in top.keys()|last.keys() if top.get(t)!=last.get(t))
        snapshots[state]=entry
        for tile in sorted(raw_tiles):
            tile_rows.append(dict(state=state,tile=tile,pre_attach_sha256=raw_tiles[tile],live_graph_sha256=top[tile]))
        prior=raw_tiles;last=top
    table(out/"tiles.csv",tile_rows);table(out/"snapshots.csv",list(snapshots.values()))
    table(out/"mutations.csv",events)
    return dict(routes=summaries,configs=configs,events=events,live=live,stages=stage,frames=frames,
                optical=optical,pairs=pairs,coupons=coupons,corners=corners,guards=guards,snapshots=snapshots,caps=caps,
                zscan=zscan,queries=queries)


def checks(d,plan,out,repeats,manifest):
    tests=[];r=d["routes"];q=d["queries"];snap=d["snapshots"];events=d["events"]
    def test(name,value,details=""):
        tests.append(dict(check=name,passed=int(bool(value)),evidence=str(details)))
    def states(expect,keys):
        for i in keys.split():
            test(i,r[i]["state"]==expect,f"{r[i]['state']} / {r[i]['code']}")
    def same_route(a,b):return r[a]["route_sha256"]==r[b]["route_sha256"]
    test("standalone_classifier",selftest()>=20,selftest())
    test("queries_accounted_for",len(r)==len(plan.queries),len(r))
    test("configuration_rows",len(d["configs"])+len(events)==len(plan.builds),len(d["configs"]))
    test("process_replay",len(set(repeats))==1,len(repeats))
    states("FULL","standard/under standard/over standard/same_xy standard/reverse_xy standard/west standard/east standard/door standard/arch standard/stairs standard/ramp standard/lift_down two_way/lift_up two_way/lift_down standard/sliced_xy standard/soft_wet standard/exclude_wet only_direct/expensive null_zone/market gentle/stairs gentle/same_xy shortstep/ramp shortstep/same_xy short_fine/ramp small_fine/slit")
    states("PARTIAL","standard/slit standard/void wide/door tall/arch gentle/ramp shortstep/stairs limited/same_xy borderline/ramp standard/lift_up without_link/lift_down standard/forbid_lift isolated/same_xy isolated/reverse_xy only_stair_lost/same_xy bad_landing/lift_down only_direct/excluded AB/market")
    states("DEFER","missing_A/market missing_AB/market standard/stale_result")
    states("NO_PROJECTION","standard/no_anchor standard/empty_origin")
    for case,code in {
        "standard/flat_click":"WRONG_FLOOR_END","standard/flat_start":"WRONG_FLOOR_START",
        "standard/wide_snap":"SNAP_XY_END","standard/bad_corridor_cap":"CORRIDOR_TRUNCATED",
        "standard/bad_corner_cap":"CORNERS_TRUNCATED","standard/exhausted_nodes":"OUT_OF_NODES",
        "injected/same_xy":"UNDECLARED_LINK","standard/requested_link_absent":"REQUIRED_LINK_SKIPPED"
    }.items():test(case,r[case]["code"]==code,r[case]["code"])
    for tag in ("wrong_capsule_nav","wrong_height_nav","wrong_slope_nav","wrong_step_nav"):
        case="standard/"+tag;test(case,q[case]["status"]==OK and r[case]["code"]=="WRONG_AGENT_DATA")
    for case,entrance in [("standard/same_xy","east"),("gentle/same_xy","west"),("shortstep/same_xy","east"),
                          ("stairs_removed/west","east"),("shortstep/west","east"),("gentle/east","west")]:
        test("portal "+case,r[case]["transition"]==entrance,r[case]["transition"])
    a=q["standard/same_xy"]
    test("2D ray is not proof of arrival",a["ray_obstructed"]==0 and a["ray_last"]!=a["end"])
    test("sliced path",q["standard/sliced_xy"]["init_status"]==1<<29 and same_route("standard/same_xy","standard/sliced_xy"),
         q["standard/sliced_xy"]["slices"])
    test("no anchor is success plus null",q["standard/no_anchor"]["project"]==[OK,OK] and q["standard/no_anchor"]["end"]=="-")
    test("injected link observed",q["injected/same_xy"]["actions"]==[999])
    test("direction and ID",q["standard/lift_down"]["actions"]==[701] and q["two_way/lift_up"]["actions"]==[701])
    test("bad landing partial despite action",q["bad_landing/lift_down"]["actions"]==[701] and q["bad_landing/lift_down"]["status"]==OK|PARTIAL)
    test("continuous upper and lower independent",r["standard/under"]["detail_trace_m"]==10.5 and r["standard/over"]["state"]=="FULL")
    test("all trace corrections within 1 mm",max(o.get('max_snap_m',0) for o in q.values())<.001)
    test("all full archive samples supported in XY",not any(v["unsupported_xy"] for v in r.values() if v["state"]=="FULL"))
    test("soft cost obeyed with alternative",r["standard/soft_wet"]["wet_polys"]==0 and r["standard/market"]["wet_polys"]>0)
    test("soft cost not prohibition",r["only_direct/expensive"]["wet_polys"]>0)
    test("BFS equals native reachability",all(v["graph_bfs"]==v["raw_full"] for v in d["pairs"]),len(d["pairs"]))
    diff=collections.Counter((e["build"],e["discrepancy"]) for e in d["pairs"] if e["discrepancy"]!="agree")
    test("directed design exceptions localized",set(diff)=={("borderline","missing"),("bad_landing","missing"),("injected","unapproved")},dict(diff))
    test("all undeclared directed shortcuts rejected",not any(e["accepted"]and not e["contract"] for e in d["pairs"]))
    test("optical independence",len(d["optical"])==4 and all(e["hit"]==e["visible"] and e["dt_ray_blocked"]==e["nav_solid"] and e["corridor_full"]for e in d["optical"]))
    for n in (0,1):test("unaffected by optical state "+str(n),same_route(f"obstacle_{n}/visible_0",f"obstacle_{n}/visible_1"))
    for src,dst in (("open","restored"),("A","A_again"),("A","full_A"),("AB","full_AB"),("resident","return_A")):
        for key in ("tile_set_sha256","topology_sha256"):
            test(key+" "+src+" "+dst,snap[src][key]==snap[dst][key],snap[src][key])
        test("route restored "+src+" "+dst,same_route(src+"/market",dst+"/market"))
    for alert in events:
        ident=alert["id"]
        test("tile delta "+ident,snap[ident]["changed_blobs"]==[alert["tile"]],snap[ident]["changed_blobs"])
        if alert["old"]:
            test("stale ref "+ident,not alert["old_valid"] and alert["stale_status"]==FAIL|8,status_text(alert["stale_status"]))
    test("all 150 paired frames",len(d["frames"])==300 and {o["frame"]for o in d["frames"]}==set(range(150)))
    for route in ("market","remote"):
        fs=[o for o in d["frames"] if o["route"]==route]
        n=len({o["route_sha256"] for o in fs})
        test("unique state routes "+route,n==(3 if route=="market" else 1),n)
        test("frame by frame "+route,all(o["route_sha256"]==r[o["state_id"]+"/"+route]["route_sha256"]for o in fs))
    t=d["stages"]
    test("slope occupied after raster",min(t["borderline","raster"])>0)
    test("ledge loss",sum(t["borderline","ledge"])<sum(t["borderline","low"]))
    test("erosion disconnect",0 in t["borderline","erode"]and 0 not in t["short_fine","erode"])
    test("smaller cs alone recovers ramp",r["stepgrid_50_50/ramp"]["state"]=="FULL" and r["stepgrid_100_25/ramp"]["state"]=="PARTIAL")
    test("positive gap leaks observed",any(o["factor"]=="gap"and o["delta"]=="leak"for o in d["coupons"]))
    test("all policy violations intercepted",not any(o["accepted"] and not o["reference"]for o in d["coupons"]))
    test("null strip removes gap routes",all(not o["after"]for o in d["guards"]if o["factor"]=="gap"))
    test("radius padding has a cost",any(o["before"]and not o["after"]for o in d["guards"]if o["factor"]=="width"))
    test("elbow hazard detected",any(o["margin_m"]<0 for o in d["corners"]))
    test("straight shortcut crosses wall",all(o["straight_chord_margin_m"]<0 for o in d["corners"]))
    test("padded low simplification comparison",all(o["margin_after_m"]>=0 for o in d["guards"] if o["factor"]=="corner"))
    test("sweep case keys unique",len(d["coupons"])==len({o["case"]for o in d["coupons"]}))
    table(out/"checks.csv",tests)
    summary={
        "scope":"Native upstream Recast/Detour, original metre/Z-up fixtures; no UE runtime",
        "build":manifest,"python":platform.python_version(),"platform":platform.system()+" "+platform.machine(),
        "counts":{"native_builds":len(d["configs"]),"tile_events":len(events),"path_requests":len(r),
                  "path_calls":sum(v["status"] is not None for v in q.values()),
                  "invalid_ref_probes":sum(bool(e["old"])for e in events),
                  "states":dict(collections.Counter(v["state"] for v in r.values())),
                  "codes":dict(collections.Counter(v["code"] for v in r.values())),
                  "groups":dict(collections.Counter(v["group"]for v in r.values())),
                  "main_triangles":d["configs"]["standard"]["triangles"],"main_polys":len(d["live"]["standard"]),
                  "main_ground_polys":sum(v["area"]!=2 for v in d["live"]["standard"].values()),
                  "main_tiles":snap["open"]["tiles"],"paired_frames":len(d["frames"])//2},
        "contracts":{k+"."+v:n for (k,v),n in diff.items()},
        "coupons":{k:dict(collections.Counter(e["delta"]for e in d["coupons"]if e["factor"]==k))
                  for k in ("width","height","step","slope","gap")},
        "unsafe_elbows":sum(c["margin_m"]<0 for c in d["corners"]),
        "guard_results":{key:dict(count=len(g),full_before=sum(o["before"]for o in g),full_after=sum(o["after"]for o in g),
                        min_margin_after_m=min((o["margin_after_m"]for o in g if o["margin_after_m"] is not None),default=None))
                        for key in ("gap","corner","width") for g in [[o for o in d["guards"]if o["factor"]==key]]},
        "native_ndjson_sha256":repeats,"checks":len(tests),"passed":sum(e["passed"]for e in tests),
        "failed":[e["check"]for e in tests if not e["passed"]]}
    save(out/"summary.json",summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    require(not summary["failed"],"Failed checks: "+str(summary["failed"]))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--native",required=True,type=Path,help="Path to nav14 produced by build_native.py")
    ap.add_argument("--out",required=True,type=Path,help="New directory, must not already exist")
    ap.add_argument("--repeat",type=int,default=2,choices=range(1,6))
    args=ap.parse_args()
    require(not args.out.exists(),"output must be fresh")
    binary=args.native.resolve()
    manifest=json.loads(binary.with_name("build.json").read_text())
    require(manifest["driver_sha256"]==sha(Path(__file__).with_name("native.cpp")),"driver mismatch; rebuild")
    with tempfile.TemporaryDirectory(prefix="phase14_") as tmp:
        work=Path(tmp);plan=Plan(work);cmds=plan.assemble().encode("ascii")
        raw=work/"raw.ndjson";repeats=[]
        for i in range(args.repeat):
            with raw.open("wb") as f:
                subprocess.run([str(binary)],cwd=work,input=cmds,stdout=f,check=True)
            repeats.append(sha(raw))
        data=evaluate(plan,raw,args.out)
        checks(data,plan,args.out,repeats,manifest)

if __name__=="__main__":main()

