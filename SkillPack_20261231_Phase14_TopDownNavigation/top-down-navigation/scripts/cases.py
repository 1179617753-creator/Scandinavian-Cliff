"""Generate the native workload without using any game project."""
from scene import AGENTS,GATES,MAIN,archive,coupon

class Plan:
    def __init__(self,tmp):
        self.tmp=tmp
        self.commands=[]
        self.builds={}
        self.queries={}
        self.fx={}
        self.snap_order=[]
        self.case_counter=0
        self.cur=None
        self.scene_map={"base":archive(),"no_stairs":archive(stairs=False),
                        "no_access":archive(stairs=False,ramp=False),
                        "closed_A":archive(doors="A"),"closed_B":archive(doors="B"),
                        "closed_AB":archive(doors="AB")}
        for key,scene in self.scene_map.items():
            scene.save(tmp/(key+".obj"))

    def push(self,*args):self.commands.append(" ".join(map(str,args)))

    def build(self,ident,agent="standard",scene="base",dims=(6,4),grid=(100,50),up=0,
              link=1,area=1,simplify=.45,record=0,pad_mm=0):
        if ident in self.builds:raise ValueError(ident)
        self.cur=ident
        self.builds[ident]=dict(agent=agent,pad_mm=pad_mm,mesh=scene,cs_mm=grid[0],ch_mm=grid[1],up=up,
                              link=link,area=area,simplify=simplify,record=record)
        params=list(AGENTS[agent]);params[0]+=pad_mm
        self.push("build",ident,scene,*dims,*grid,*params,up,link,area,simplify,record)
        if record:self.snap_order.append(ident)

    def update(self,ident,op,mesh=None,box=None,tile=None):
        base=self.builds[self.cur]
        self.cur=ident
        self.builds[ident]={**base,"mesh":mesh or base["mesh"],"update":op}
        if op=="patch":self.push("patch",ident,mesh,*box)
        else:self.push(op,ident,*tile)
        self.snap_order.append(ident)

    def q(self,tag,pair=None,*,route=None,group="scene",intent=None,h=.25,v=.35,cost=1,exclude=0,
          cap=512,straight=512,nodes=4096,trace=1,sliced=0,extra=None):
        route=route or tag
        a,b=pair or MAIN[route]
        key=self.cur+"/"+tag
        if key in self.queries:raise ValueError(key)
        policy={"from":a,"to":b,"xy_m":.15,"z_m":.25,**(intent or {})}
        if route in ("lift_up","lift_down"):
            policy.update(allow_actions=[701],require_actions=[701])
        self.queries[key]=dict(route=route,group=group,requested=[a,b],intent=policy,
                               extents=[h,h,v],wet_cost=cost,exclude=exclude,
                               cap=cap,straight_cap=straight,nodes=nodes,sliced=sliced,**(extra or {}))
        self.push("query",tag,*a,*b,h,v,cost,exclude,cap,straight,nodes,trace,sliced)

    def archive_queries(self):
        for agent in AGENTS:
            self.build(agent,agent,record=1)
            for route in MAIN:self.q(route)
            self.pairs()
            if agent!="standard":continue
            self.q("soft_wet",route="market",cost=12,group="cost")
            self.q("exclude_wet",route="market",exclude=2,group="cost")
            self.q("forbid_lift",route="lift_down",exclude=4,group="link")
            self.q("sliced_xy",route="same_xy",sliced=1,group="status")
            self.q("bad_corridor_cap",route="same_xy",cap=2,group="status",trace=0)
            self.q("bad_corner_cap",route="same_xy",straight=2,group="status",trace=0)
            self.q("exhausted_nodes",route="same_xy",nodes=4,group="status",trace=0)
            a,b=MAIN["same_xy"]
            self.q("flat_click",(a,a),v=5,group="projection",intent={"to":b})
            self.q("flat_start",(b,b),v=5,group="projection",intent={"from":a})
            self.q("wide_snap",((6,4,0),(19,9,0)),h=6,group="projection",intent={"to":(19,9,0)})
            self.q("no_anchor",(a,(31.5,12,0)),group="projection")
            self.q("empty_origin",((31.5,12,0),b),group="projection")
            self.q("wrong_capsule_nav",route="door",group="profile",intent={"profile_match":False,"requested_agent":"wide"})
            self.q("wrong_height_nav",route="arch",group="profile",intent={"profile_match":False,"requested_agent":"tall"})
            self.q("wrong_slope_nav",route="ramp",group="profile",intent={"profile_match":False,"requested_agent":"gentle"})
            self.q("wrong_step_nav",route="stairs",group="profile",intent={"profile_match":False,"requested_agent":"shortstep"})
            self.q("requested_link_absent",route="under",group="link",intent={"require_actions":[701]})
            self.q("stale_result",route="market",group="status",intent={"fresh":False})
            for i in range(-4,41):
                for ext in (.20,5.):
                    self.q(f"probe_{i+4}_{int(ext*100)}",(a,(16,14.4,i/10)),route="same_xy",
                           v=ext,group="zscan",intent={"to":b},trace=0)
            for m in (1,1.5,2,2.5,3,4,6,8,12,24):
                self.q("weight_"+str(int(m*10)),route="market",group="weight",cost=m,trace=0)
        for key,mesh,link in [("stairs_removed","no_stairs",1),("isolated","no_access",0),
                             ("injected","no_access",4),("without_link","base",0),
                             ("two_way","base",2),("bad_landing","base",3)]:
            self.build(key,scene=mesh,link=link,record=1)
            self.pairs()
            for r in ("same_xy","reverse_xy","west","east","over","under","lift_up","lift_down"):
                self.q(r,group="link")
        for key,mesh,agent in [("only_stair_lost","no_stairs","gentle"),("short_fine","base","borderline"),("small_fine","base","small")]:
            self.build(key,agent,scene=mesh,grid=(50,25) if key!="only_stair_lost" else (100,50),record=1)
            self.pairs()
            for r in ("same_xy","west","east","stairs","ramp","door","slit","arch"):
                self.q(r,group="interaction")
        for cs,ch in ((50,50),(100,25),(200,100),(50,100),(200,50),(100,100),(200,25)):
            self.build(f"stepgrid_{cs}_{ch}","borderline",grid=(cs,ch))
            for r in ("same_xy","stairs","ramp"):
                self.q(r,group="interaction")
        self.build("null_zone",area=2,record=1)
        self.q("market",group="cost")
        self.build("only_direct",scene="closed_B",record=1)
        self.q("expensive",route="market",cost=12,group="cost")
        self.q("excluded",route="market",exclude=2,group="cost")

    def pairs(self):
        # Every ordered pair of 8 anchors. The independent contract is authored
        # from the access design, before querying Detour or reading graph edges.
        points={"W":(6,4,0),"U":(16,14.4,0),"E":(26,4,0),"M":(28,21,0),
                "S":(6,14.4,3.2),"D":(16,14.4,3.2),"R":(26,14.4,3.2),"L":(21.6,9.15,5)}
        cfg=self.builds[self.cur]; _,_,slope,climb=AGENTS[cfg["agent"]]
        west=cfg["mesh"] not in ("no_access","no_stairs") and climb>=200
        east=cfg["mesh"]!="no_access" and slope>26.56505118
        def zone(k):return "bottom" if k in "WUEM" else "upper" if k in "SDR" else "loft"
        def allowed(src,dst):
            if zone(src)==zone(dst):return True
            if src=="L":return cfg["link"] in (1,2,3) and (zone(dst)=="upper" or west or east)
            if dst=="L":return cfg["link"]==2 and (zone(src)=="upper" or west or east)
            return west or east
        for i,a in points.items():
            for j,b in points.items():
                if i==j:continue
                policy={"allow_actions":[701] if "L" in (i,j) else []}
                if "L" in (i,j):policy["require_actions"]=[701]
                self.q("pair_"+i+j,(a,b),group="pairs",intent=policy,trace=0,
                       extra={"src":i,"dst":j,"expected":allowed(i,j)})

    def timeline(self):
        def window(lo,hi):
            for route in ("market","remote","same_xy","gate_A"):
                self.q(route,group="dynamic")
            for n in range(lo,hi):
                for r in ("market","remote"):
                    self.q(f"f_{n:03}_{r}",route=r,group="frames",trace=0,extra={"frame":n})
        self.build("open",record=1)
        window(0,30)
        self.update("A","patch","closed_A",GATES["A"])
        window(30,60)
        self.update("AB","patch","closed_AB",GATES["B"])
        window(60,90)
        self.update("A_again","patch","closed_A",GATES["B"])
        window(90,120)
        self.update("restored","patch","base",GATES["A"])
        window(120,150)
        for key,scene in (("full_A","closed_A"),("full_AB","closed_AB")):
            self.build(key,scene=scene,record=1)
            for r in ("market","remote","same_xy"):
                self.q(r,group="full_rebuild")
        self.build("resident",record=1)
        self.q("market",group="stream")
        for key,op,y in (("missing_A","drop",2),("missing_AB","drop",3),
                         ("return_B","restore",3),("return_A","restore",2)):
            self.update(key,op,tile=(2,y))
            self.q("market",group="stream",intent={"resident":key=="return_A"})
            self.q("remote",group="stream")
        # Same geometry and settings, new native queries for each independent optical condition.
        for nav in (0,1):
            self.build(f"obstacle_{nav}",scene="closed_A" if nav else "base")
            for vis in (0,1):
                self.q(f"visible_{vis}",route="market",group="optical",extra={"visible":vis,"nav":nav})

    def coupons(self):
        fixtures={
          "width":[i/1000 for i in range(450,1301,25)],
          "height":[i/1000 for i in range(1600,2151,25)],
          "step":[i/1000 for i in range(100,401,10)],
          "slope":[15,20,25,26.565,28,30,32,33,34,34.9,35,35.1,36,37,38,40,45],
          "gap":[0,.005,.01,.02,.03,.04,.049,.05,.06,.075,.09,.10,.125,.15,.175,.20,.25,.3,.35,.4,.5,.6,.8],
        }
        for cs,ch in [(200,100),(100,50),(50,25)]:
            for phase in (0.,.37):
                for kind,values in fixtures.items():
                    for val in values:
                        name=f"test_{self.case_counter:04}"
                        self.case_counter+=1
                        geom,pair=coupon(kind,val,cs,ch,phase);geom.save(self.tmp/(name+".obj"))
                        for up in ([0,1] if kind=="step" and 250%ch else [0]):
                            key=name+("_ceil" if up else "")
                            self.build(key,scene=name,dims=(1,1),grid=(cs,ch),up=up,link=0,area=0)
                            self.q("cross",pair,group="coupon",trace=0)
                            self.fx[key]=(kind,val,phase)
                        if (kind=="gap" and val>0) or (kind=="width" and val in (.75,.9,1.,1.2)):
                            candidate=name+"_guard"
                            self.build(candidate,scene=name,dims=(1,1),grid=(cs,ch),link=0,area=3 if kind=="gap" else 0,
                                       pad_mm=cs if kind=="width" else 0)
                            self.q("cross",pair,group="guard",extra={"reference":name+"/cross"})
                            self.fx[candidate]=(kind,val,phase)
                for agent in ("small","standard","wide"):
                    for err in (.45,1.3,3.0):
                        name=f"elbow_{self.case_counter:04}"
                        self.case_counter+=1
                        geom,pair=coupon("corner",0,cs,ch,phase);geom.save(self.tmp/(name+".obj"))
                        self.build(name,agent,scene=name,dims=(1,1),grid=(cs,ch),link=0,area=0,
                                   simplify=err,record=int(phase==0 and cs==100 and err==.45))
                        self.q("elbow",pair,group="corner",trace=1)
                        self.fx[name]=("corner",0,phase)
                        if err==.45:
                            candidate=name+"_pad"
                            self.build(candidate,agent,scene=name,dims=(1,1),grid=(cs,ch),link=0,area=0,
                                       simplify=.45,pad_mm=cs)
                            self.q("elbow",pair,group="guard",extra={"reference":name+"/elbow"})
                            self.fx[candidate]=("corner",0,phase)

    def assemble(self):
        self.archive_queries();self.timeline();self.coupons()
        return "\n".join(self.commands)+"\n"

