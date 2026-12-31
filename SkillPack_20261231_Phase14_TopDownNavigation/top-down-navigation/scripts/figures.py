"""Rebuild the annotated SVG atlas directly from the Phase 14 measurements."""
import argparse,collections,csv,html,json,math
from pathlib import Path
from scene import AGENTS,archive
from geometry_checks import segment_distance

INK="#132f38";PAPER="#f5f4ee";WHITE="#ffffff";MID="#48626b";GRID="#ccdad8"
TEAL="#087f75";TINT="#d9efea";DARK="#102e38";BLUE="#4266ac";PALE="#dce7f7"
RED="#b44536";PINK="#f9ded6";ORANGE="#cc7527";SAND="#f8ebce"
CYAN="#6cdac6";YELLOW="#ffc582";SILVER="#aac7c8";GRAY="#e5e9e7";NAVY="#335765"
TEXT='Noto Sans CJK SC';MONO='DejaVu Sans Mono'
LABELS={"standard":"标准","wide":"宽体","tall":"高个","gentle":"缓坡","shortstep":"低抬脚",
        "borderline":"临界","limited":"双限制","small":"小型","service":"作业车"}
def read_csv(p):return list(csv.DictReader(p.open(encoding="utf8")))
def get(data):
    global q,r,m,trace,polys,results
    results=data
    q={x["case"]:x for x in map(json.loads,(data/"diagnostics.jsonl").open())}
    r={x["case"]:x for x in read_csv(data/"routes.csv")}
    m=json.loads((data/"summary.json").read_text())
    trace={x["case"]:x["samples"] for x in map(json.loads,(data/"traces.jsonl").open())}
    polys=json.loads((data/"polygons.json").read_text())

class Sheet:
    def __init__(self,n,slug,tag,title,sub,source,dark=False):
        self.slug=f"{n:02}_{slug}.svg";self.s=[]
        self.s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="960" viewBox="0 0 1440 960" font-family="{TEXT}" xml:lang="zh-CN"><title>{html.escape(title)}</title>')
        ink=WHITE if dark else INK;mid=SILVER if dark else MID;line="#42626b" if dark else GRID
        self.rect(0,0,1440,960,DARK if dark else PAPER)
        self.rect(54,42,10,15,CYAN if dark else TEAL)
        self.text(77,56,"潮汐档案馆    /    俯视角导航验证",17,ink,700)
        self.text(388,56,tag,16,mid,500)
        self.text(1386,56,f"PHASE 14     /     {n:02}   —   10",16,mid,500,"end",True)
        self.line(54,78,1386,78,line)
        if not dark:
            self.text(54,142,title,40,INK,700)
            self.text(54,184,sub,20,MID)
        self.line(54,899,1386,899,line)
        self.text(54,932,source,15,mid)
        self.text(1386,932,"Recast / Detour  v1.6.0     ·     上游原生实验，UE 5.9 待复验",15,mid,500,"end")
    def text(self,x,y,a,size=18,color=INK,weight=400,anchor="start",mono=False):
        self.s.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-family="{MONO if mono else TEXT}" font-weight="{weight}" font-size="{size}" text-anchor="{anchor}">{html.escape(str(a))}</text>')
    def paras(self,x,y,lines,size=18,color=MID,gap=31):
        for i,a in enumerate(lines):self.text(x,y+i*gap,a,size,color)
    def rect(self,x,y,w,h,c,rx=0,border="none",sw=1):
        self.s.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rx}" fill="{c}" stroke="{border}" stroke-width="{sw}"/>')
    def line(self,x1,y1,x2,y2,c=GRID,w=1,dash=""):
        self.path([(x1,y1),(x2,y2)],c,w,dash)
    def path(self,v,c,w=1,dash="",fill="none",closed=False,opacity=1):
        if len(v)<2:return
        points=" ".join(f"{p[0]:.3f},{p[1]:.3f}"for p in v)
        d=f' stroke-dasharray="{dash}"' if dash else ""
        self.s.append(f'<{"polygon" if closed else "polyline"} points="{points}" stroke="{c}" stroke-linejoin="round" stroke-linecap="round" stroke-width="{w}" fill="{fill}" opacity="{opacity}"{d}/>')
    def dot(self,x,y,rad,c,edge="none",sw=1):
        self.s.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{rad}" fill="{c}" stroke="{edge}" stroke-width="{sw}"/>')
    def legend(self,x,y,c,label):
        self.rect(x,y-13,15,15,c,2);self.text(x+23,y,label,16,MID)
    def save(self,folder):
        (folder/self.slug).write_text("\n".join(self.s)+"\n</svg>\n",encoding="utf8")
    def panel(self,x,y,w,h,fill=WHITE):self.rect(x,y,w,h,fill,13)
    def head(self,x,y,letter,title):
        self.text(x,y,letter,17,TEAL,700,mono=True);self.text(x+38,y,title,22,INK,700)

def plan(s,state,xy,region=(0,32,0,32),z="both",grid=True,highlight=None):
    x0,x1,y0,y1=region
    if grid:
        for x in range(0,49,8):
            if x0<=x<=x1:s.line(*xy(x,y0),*xy(x,y1),GRID,1,"3 6")
        for y in range(0,33,8):
            if y0<=y<=y1:s.line(*xy(x0,y),*xy(x1,y),GRID,1,"3 6")
    h=set(highlight or [])
    for idx,p in sorted(polys[state].items(),key=lambda kv:sum(t[2] for t in kv[1]["vertices"])/len(kv[1]["vertices"])):
        v=p["vertices"];cx,cy,cz=[sum(row[i]for row in v)/len(v)for i in range(3)]
        if not(x0<=cx<x1 and y0<=cy<y1)or p["area"]==2:continue
        if z=="low"and cz>=1.61 or z=="high"and cz<1.61:continue
        if cz>4:fc="#f2dbb0";ec="#ae8245"
        elif cz>=1.61:fc="#d8e4f4";ec="#839dbd"
        else:fc="#d6e9e2";ec="#89b5a6"
        if p["area"]==1:fc="#ffe4b5";ec="#c19151"
        if idx in h:fc="#90d6c6"if cz<1.61 else "#a0bce8"
        s.path([xy(u,v)for u,v,_ in v],ec,.85,fill=fc,closed=True)

def route_line(s,xy,points,col,w=5,dash="",mark=False):
    pv=[xy(*pt[:2])for pt in points];s.path(pv,WHITE,w+3,dash);s.path(pv,col,w,dash)
    if mark:
        for p in pv[1:-1]:s.dot(*p,3.1,WHITE,col,1.6)
    if pv:
        s.dot(*pv[0],6,WHITE,col,3);s.dot(*pv[-1],6,col,WHITE,2)

def hero():
    s=Sheet(1,"isometric","三维碰撞场景","同一位置，两层路面","","场景与证据    TidalArchive.obj   ·   standard/same_xy   ·   traces.jsonl   ·   summary.json",True)
    s.text(54,160,"同一位置，",58,WHITE,700);s.text(54,233,"两层路面",58,CYAN,700)
    s.paras(57,289,["桥下与桥面共享平面坐标。","角色需要先找到真正的上桥通道。"],21,SILVER,35)
    s.text(54,442,f'{float(r["standard/same_xy"]["polyline_xyz_m"]):.2f}',73,WHITE,700);s.text(266,441,"米",27,CYAN,600)
    s.text(57,482,"标准角色从桥下到桥面的拐点折线长",18,SILVER)
    s.line(56,516,406,516,"#42626b")
    s.paras(57,558,["高度差 3.20 米    ·    18 个走廊多边形","经东侧坡道，保留 8 个内部路径点。","独立目标层校验拦下了零距离误报。"],18,SILVER,32)
    for j,(v,k) in enumerate([("864","输入三角形"),("24","导航瓦片"),("159 + 1","表面多边形 ＋ 动作链接")]):
        xx=[55,207,346][j];s.text(xx,779,v,33,WHITE,700);s.text(xx,814,k,16,SILVER)
    def iso(x,y,z=0):return (924+(x-y)*15.7,489-(x+y-32)*9.065-z*18.13)
    for j in range(0,33,2):
        s.line(*iso(j,0,-.7),*iso(j,32,-.7),"#20414c",1)
        s.line(*iso(0,j,-.7),*iso(32,j,-.7),"#20414c",1)
    blocks=[b for b in archive().blocks if max(v[0]for v in b[1])<=32]
    def draw(b,mode="all"):
        name,v,faces=b
        if name.startswith("west_riser"):colors=("#bcd4f0","#6691ae","#7ca0c5")
        elif name.startswith("loft"):colors=("#f2c98f","#a77953","#c6996d")
        elif name in ("deck","east_ramp"):colors=("#c8dcf2","#7294b8","#8aa9ca")
        elif name.startswith("pier"):colors=("#92bbbe","#4e7985","#67989e")
        else:colors=("#add5ca","#477a78","#6da599")
        for k,c in [(2,colors[1]),(5,colors[2]),(1,colors[0])]:
            if (mode=="sides" and k==1) or (mode=="top" and k!=1):continue
            s.path([iso(*v[i])for i in faces[k]],"#345a65",1,fill=c,closed=True)
    for mode in ("sides","top"):
        for b in blocks:
            if b[0] in ("south","underpass","market","west_turn","east_turn","promenade"):draw(b,mode)
    points=trace["standard/same_xy"]
    base=[iso(*p[:3]) for p in points if p[1]<=6.02 and p[2]<.18 or p[2]<.12]
    s.path(base,DARK,7);s.path(base,"#17ddd1",4)
    for b in sorted([b for b in blocks if b[0].startswith("pier")or b[0]=="loft_support"],key=lambda b:b[1][0][0]):draw(b)
    for b in blocks:
        if b[0] in ("deck","east_ramp"):draw(b)
    for b in reversed(blocks):
        if b[0].startswith("west_riser"):draw(b)
    for b in blocks:
        if b[0]=="loft":draw(b)
    high=[iso(*p[:3])for p in points if p[2]>=.10]
    s.path(high,DARK,7);s.path(high,YELLOW,4)
    s.path([iso(*p[:3])for p in points if p[1]>12.15 and p[2]<.12],DARK,3,"4 4")
    top=iso(16,14.4,3.25);low=iso(16,14.4,.05)
    s.line(*top,*low,DARK,5);s.line(*top,*low,WHITE,2,"3 5")
    s.dot(*low,8,CYAN,DARK,3);s.dot(*top,8,YELLOW,DARK,3)
    lift=[iso(*pt) for pt in q["standard/lift_down"]["raw"]["corners"][1:3]]
    s.path(lift,"#a35029",3,"5 4")
    for p in lift:s.dot(*p,4,YELLOW,DARK,2)
    def label(p,k,x,y,anchor="start"):
        s.path([p,(x,y+8),(x+(80 if anchor=="start" else -80),y+8)],SILVER,1.3)
        s.dot(*p,3,WHITE,DARK,1)
        s.text(x,y,k,17,WHITE,500,anchor)
    label(iso(20,28.5),"北侧绕行道",777,176,"end")
    label(iso(20,21),"集市直路",1100,219)
    label(iso(6,9,1.6),"西梯  ·  16 级",732,690,"end")
    label(iso(26,9,1.5),"东坡  ·  1∶2",1256,566)
    label(iso(21.5,9.6,5),"高台  ·  单向链接",1234,339)
    s.dot(798,852,6,CYAN);s.text(814,858,"桥下起点",17,WHITE)
    s.dot(962,852,6,YELLOW);s.text(978,858,"桥面目标",17,WHITE)
    s.text(1384,858,"等距投影，东侧试件另列",16,SILVER,400,"end")
    return s

def levels():
    s=Sheet(2,"levels","楼层与投影","投影成功后，先问它落在哪一层","平面坐标固定为 (16, 14.4) 米。保留独立的目标高度，再核对投影误差、末多边形和实际终点。","证据    standard/same_xy   ·   standard/flat_click   ·   projection.csv   ·   R04 / E11")
    for i,layer in enumerate(("low","high")):
        xx=54+i*453;s.panel(xx,222,438,413)
        s.head(xx+21,262,"AB"[i],("地面与坡道下半段","桥面与坡道上半段")[i])
        def xy(x,y):return (xx+12+x*12.95,580-y*12.95)
        case="standard/same_xy";nav=q[case]["raw"]
        plan(s,"standard",xy,(0,32,0,24),layer,True,nav["corridor"])
        points=[p for p in trace[case] if (p[2]<1.65)==(i==0)]
        route_line(s,xy,points,TEAL if i==0 else BLUE,4.6)
        x,y=xy(16,14.4);s.dot(x,y,9,TEAL if not i else BLUE,WHITE,3)
        s.text(x-12,y-17,("起点","目标")[i],16,INK,600,"end")
        s.text(xx+22,609,("Z = 0.05 m     ·     多边形  2_1_0","Z = 3.25 m     ·     多边形  2_1_4")[i],16,MID)
    s.panel(960,222,426,413,DARK)
    s.text(984,263,"三个不能单独采信的结果",22,WHITE,700)
    for j,(head,desc) in enumerate([("平面射线未撞墙","射线停在下层，末引用仍是 2_1_0。"),("寻路返回成功","抹平点击高度后，下层原地即算抵达。"),("加大搜索盒捕获了多边形","宽盒 45 次都命中，其中 21 次落错层。")]):
        y=321+j*100;s.text(984,y,head,19,CYAN,600);s.text(984,y+33,desc,17,WHITE)
    s.panel(54,656,1332,218)
    s.head(78,695,"C","目标始终是桥面，改变传入的 Z 值")
    s.legend(834,694,TEAL,"正确楼层");s.legend(981,694,RED,"错层");s.legend(1084,694,GRAY,"无投影")
    zrows=read_csv(results/"projection.csv")
    for row,extent in enumerate((.2,5)):
        arr=sorted([v for v in zrows if float(v["extent_z_m"])==extent],key=lambda v:float(v["raw_z_m"]))
        yy=718+row*43;s.text(78,yy+23,f"Z 半范围 {extent:.1f} m",16,MID)
        for i,v in enumerate(arr):
            x=238+24.5*i;col={"FULL":TEAL,"REJECT":RED,"NO_PROJECTION":GRAY}[v["state"]]
            s.rect(x,yy,22.6,31,col,2)
            if row and i in (0,4,9,14,19,24,29,34,39,44):
                s.text(x+11,817,v["raw_z_m"],14,MID,500,"middle",True)
    s.text(78,850,"每格相隔 0.1 米。窄盒减少了错层，也出现 30 次无投影。图层按多边形平均高度分色，颜色分界不是实际楼层 ID。",16,MID)
    return s


def characters():
    s=Sheet(3,"agents","角色与可达性","同一个终点，不同角色可能走了完全不同的路","每行都从碰撞三角形重新构建导航。单项试件隔离门、拱顶、台阶与坡度，主场景另有可绕行的东西两条通道。","证据    agents.csv   ·   routes.csv   ·   capsules.csv   ·   场景网格 10 × 5 cm")
    s.panel(54,220,1332,468)
    titles=["角色","半径","全高","坡度","跨高","90 cm 门","45 cm 缝门","拱门","20 cm 梯","26.6° 坡","同点上桥","路线长度"]
    cols=[78,243,335,428,518,628,755,873,978,1086,1197,1315]
    for i,t in enumerate(titles):s.text(cols[i],257,t,16,MID,600,"start"if i==0 else"middle")
    s.line(76,275,1364,275,GRID)
    for j,(k,a) in enumerate(AGENTS.items()):
        y=307+j*40.8
        s.text(78,y,LABELS[k],19,INK,600)
        for idx,v in enumerate((a[0]//10,a[1]//10,str(a[2])+"°",a[3]//10)):
            s.text(cols[idx+1],y,str(v),17,MID,400,"middle",True)
        for i,field in enumerate(["door","slit","arch","stairs","ramp","same_xy"]):
            row=r[k+"/"+field];ok=row["state"]=="FULL";cross=row["transition"]
            label={"east":"东坡","west":"西梯"}.get(cross,"通" if ok else "断")
            x=cols[5+i]
            s.rect(x-46,y-25,92,34,TINT if ok else PINK,5)
            s.text(x,y,label,17,TEAL if ok else RED,600,"middle")
        row=r[k+"/same_xy"];dist=f'{float(row["polyline_xyz_m"]):.2f}'if row["state"]=="FULL" else"—"
        s.text(cols[-1],y,dist,17,INK,500,"middle",True)
    s.text(78,668,"尺寸用厘米，长度用米。断表示仅找到部分路径。上桥栏依据走廊高度采样定位实际经过的坡道或楼梯。",16,MID)
    s.panel(54,708,650,164)
    s.head(76,748,"A","局部失败，整体仍可能到达")
    s.paras(77,785,["缓坡角色无法走东坡，去东桥头时改走西梯，折线长 44.19 米。","低抬脚角色无法走西梯，去西桥头时改走东坡，折线长 44.36 米。","回归时需记录必经通道及绕行距离，不能只收集通断。"],17,MID,29)
    s.panel(723,708,663,164,DARK)
    s.text(747,748,"B     胶囊放得下，栅格仍可能断开",22,WHITE,700)
    s.paras(747,785,["小型角色穿过 45 厘米缝门时，几何单侧余量为 7.5 厘米。","10 × 5 厘米网格断开，改为 5 × 2.5 厘米后可通行。","几何余量按开口中心轴求解，不代表整段移动已经过碰撞测试。"],17,SILVER,29)
    return s

def stages():
    s=Sheet(4,"pipeline","坡道与过滤","坡面通过了角度筛选，为什么还是断路","临界角色的坡度上限为 35°，最大跨高 12 厘米。试件升高 1.6 米、水平延伸 3.2 米，坡角约 26.565°。","证据    pipeline.csv   ·   borderline/ramp   ·   short_fine/ramp   ·   R06 / R07")
    s.panel(54,222,825,427)
    s.head(77,264,"A","每个坡向截面上还剩多少可走单元")
    s.text(852,264,"单元数",16,MID,500,"end")
    data={(x["build"],x["stage"]):x for x in read_csv(results/"pipeline.csv")}
    order=[("raster","栅格化"),("low","低悬障碍过滤"),("ledge","边缘过滤"),("head","净高过滤"),("compact","紧凑高度场"),("erode","半径侵蚀")]
    for j,(key,label) in enumerate(order):
        v=data["borderline",key];counts=json.loads(v["counts"])
        y=288+j*49;s.text(78,y+24,label,17,INK)
        for i,n in enumerate(counts):
            x=228+17.5*i;s.rect(x,y,15.8,33,GRAY if n else PINK,1)
            if n:s.rect(x,y+33-33*n/24,15.8,33*n/24,TEAL if n>=18 else ORANGE,1)
            else:s.line(x+4,y+21,x+11,y+12,RED,1.6)
        s.text(850,y+25,v["occupied"],18,INK,600,"end",True)
    s.text(226,592,"38.4 m",14,MID,400);s.text(784,592,"41.6 m",14,MID,400,"end")
    s.text(77,626,"每列最多 24 格。排除瓦片重叠边带后，侵蚀使 32 列中的 19 列归零。",17,MID)
    s.panel(896,222,490,427)
    s.head(920,264,"B","只改变水平或竖向精度")
    s.text(921,304,"水平 × 竖向（厘米）",16,MID)
    keys=[["stepgrid_200_100","stepgrid_200_50","stepgrid_200_25"],["stepgrid_100_100","borderline","stepgrid_100_25"],
          ["stepgrid_50_100","stepgrid_50_50","short_fine"]]
    for i,a in enumerate(["10","5","2.5"]):s.text(1062+116*i,345,a,17,MID,600,"middle",True)
    for j,row in enumerate(keys):
        y=361+j*61;s.text(962,y+30,["20","10","5"][j],17,MID,600,"middle",True)
        for i,k in enumerate(row):
            x=1008+i*116
            ok=k and r[k+"/ramp"]["state"]=="FULL"
            s.rect(x,y,107,46,GRAY if not k else TINT if ok else PINK,5)
            s.text(x+54,y+31,"未测" if not k else"可通"if ok else"断路",17,MID if not k else TEAL if ok else RED,600,"middle")
    s.paras(920,577,["仅把竖向精度从 5 厘米改成 2.5 厘米仍断路。","仅把水平格宽减至 5 厘米后，查询恢复完整。"],17,MID,30)
    s.panel(54,670,1332,203,DARK)
    s.text(79,708,"C     楼梯回放中，拐点连线会抹平台阶",22,WHITE,700)
    xy=lambda x,z:(84+(x-35)*73,838-z*61)
    true=[(35,0)]
    for j in range(8):true.extend([(38.4+j*.4,j*.2),(38.4+j*.4,(j+1)*.2)])
    true.append((45,1.6))
    s.path([xy(*p)for p in true],YELLOW,2.5)
    s.path([xy(p[0],p[2]) for p in trace["standard/stairs"]],CYAN,2.8)
    s.path([xy(p[0],p[2])for p in q["standard/stairs"]["raw"]["corners"]],"#e2eff2",1.7,"5 5")
    for i,(label,col) in enumerate([("输入踏面",YELLOW),("细节采样",CYAN),("拐点连线",WHITE)]):
        x=845+i*166;s.line(x,732,x+26,732,col,2.5,"5 4" if i==2 else "");s.text(x+34,738,label,16,col)
    s.paras(843,779,["同一路径的三维拐点折线长 10.127 米，细节采样长","10.445 米。采样高度相对原踏面的最大偏差为 32.4","厘米。真实脚底轨迹仍须由移动组件复验。"],17,SILVER,29)
    return s


def boundaries():
    s=Sheet(5,"boundaries","体素边界","尺寸相同，换一个栅格落点也会改判","836 个单因素试件。A 与 B 分别对齐栅格和偏移 0.37 格。门宽、断缝、坡度沿水平方向移，净高和台阶沿竖向移。","证据    coupons.csv   ·   remedies.csv   ·   R02 / R05 / R06")
    s.panel(54,217,916,662)
    s.text(78,257,"格宽 / 格高",17,MID,500)
    for i,(k,c) in enumerate([("符合且可走",TEAL),("符合且断开",GRAY),("多放行",RED),("少放行",ORANGE)]):
        s.legend(325+i*155,257,c,k)
    arr=read_csv(results/"coupons.csv")
    factors=[("width","门宽","45 至 130 cm"),("height","净高","160 至 215 cm"),("step","台阶","10 至 40 cm"),
             ("slope","坡角","15° 至 45°"),("gap","断缝","0 至 80 cm")]
    for i,(k,t,ran) in enumerate(factors):
        base=212+i*148
        s.text(base+70,301,t,19,INK,700,"middle")
        s.text(base+70,328,ran,14,MID,400,"middle")
        for j,(cs,phase) in enumerate([(c,p)for c in (200,100,50) for p in (0,.37)]):
            yy=351+j*65
            rows=sorted([o for o in arr if o["factor"]==k and int(o["cs_mm"])==cs and float(o["phase"])==phase and o["climb_round"]=="floor"],key=lambda o:float(o["value"]))
            if i==0:s.text(78,yy+29,f"{cs/10:g} / {cs/20:g}    "+("A" if not phase else "B"),16,MID,500)
            width=137/len(rows)
            for ix,o in enumerate(rows):
                co=RED if o["delta"]=="leak" else ORANGE if o["delta"]=="loss" else TEAL if int(o["full"]) else GRAY
                s.rect(base+width*ix,yy,width-.55,45,co)
    s.line(77,746,945,746,GRID)
    s.paras(78,780,["横向每格代表一个实测样本，按尺寸从小到大排列，非等距数轴。左列单位为厘米。","此图列出爬高向下取整的 774 项。另有 62 项向上取整对照，详见原始表。","连续几何规则为门宽 ≥ 60 cm、净高 ≥ 180 cm、台阶 ≤ 25 cm、坡角 < 35°、断缝宽度为零。"],16,MID,33)
    s.panel(990,217,396,662,DARK)
    s.text(1013,260,"三个值得复测的边界",22,WHITE,700)
    for i,(title,v,rows) in enumerate([
        ("最窄可通样本","80 / 75 cm",["格宽 10 厘米时，A 与 B 的首个","可通门宽相差 5 厘米。"]),
        ("台阶上限为 25 厘米","29 / 39 cm",["格高 10 厘米且对齐，向下与向上","取整各自的最高可通样本都越界。"]),
        ("设计规定断缝不可越过","78 → 0",["132 个正宽缝隙中原有 78 个误连。","在试件上添加禁行带后全部断开。"])]):
        yy=311+i*182
        s.text(1013,yy,title,17,SILVER,500)
        s.text(1013,yy+53,v,37,CYAN if i!=1 else YELLOW,700)
        s.paras(1013,yy+90,rows,17,WHITE,29)
    s.text(1013,852,"这些边界仅适用于本试件及采样范围。",15,SILVER)
    return s

def corners():
    s=Sheet(6,"clearance","转角与胶囊","找到完整路径，也可能在内角擦墙","将每段路径与真实墙体矩形做连续二维距离计算，再减去胶囊半径。54 条原生完整折线中，17 条出现负余量。","证据    elbows.csv   ·   remedies.csv   ·   geometry_checks.py / elbow_check")
    rows=read_csv(results/"elbows.csv")
    s.panel(54,223,619,500)
    s.head(78,263,"A","标准角色与同一处直角")
    xy=lambda x,y:(103+(x-4.45)*275,645-(y-1.93)*275)
    s.rect(104,297,531,352,"#f6f9f8",3)
    cx,cy=xy(5.3,2.7)
    s.rect(104,297,cx-104,cy-297,NAVY)
    s.text(130,335,"实体墙",18,WHITE,600)
    for i in range(0,9):
        t=math.pi/2*i/8
        if not i:continue
        t0=math.pi/2*(i-1)/8
        s.path([(cx+82.5*math.sin(u),cy+82.5*math.cos(u))for u in (t0,t)],MID,1.6,"4 4")
    for err,col in [(.45,TEAL),(3,RED)]:
        row=next(v for v in rows if v["agent"]=="standard" and int(v["cs_mm"])==100 and float(v["phase"])==0 and float(v["simplify"])==err)
        line=json.loads(row["path"]);points=[xy(x,y)for x,y,_ in line]
        s.s.append('<defs><clipPath id="box'+str(int(err*100))+'"><rect x="104" y="297" width="531" height="352"/></clipPath></defs>')
        s.s.append(f'<g clip-path="url(#box{int(err*100)})">')
        s.path(points,col,4.6,"10 5" if err==3 else "")
        for p in points[1:-1]:s.dot(*p,5,col,WHITE,2)
        s.s.append('</g>')
        if err==3:
            a,b=points[1:3];d=(b[0]-a[0],b[1]-a[1]);proj=((cx-a[0])*d[0]+(cy-a[1])*d[1])/(d[0]**2+d[1]**2)
            foot=(a[0]+proj*d[0],a[1]+proj*d[1])
            s.line(cx,cy,*foot,RED,2.2)
            s.dot(*foot,82.5,"none",RED,1.9);s.dot(*foot,4,RED)
    s.text(503,350,"误差 0.45",17,TEAL,600);s.text(503,379,"+3.66 cm",20,TEAL,700)
    s.text(466,535,"误差 3.0",17,RED,600);s.text(466,564,"−3.46 cm",20,RED,700)
    s.text(120,619,"虚线圆弧为墙角外 30 cm",15,MID)
    s.text(78,692,"红圈为最接近墙角时的胶囊横截面。两条路径都返回完整。",16,MID)
    s.panel(692,223,694,500)
    s.head(715,263,"B","最小余量热图")
    s.text(1356,261,"厘米",16,MID,500,"end")
    for j,title in enumerate(("小型  R15","标准  R30","宽体  R55")):
        s.text(905+178*j,309,title,16,INK,600,"middle")
    for j in range(9):s.text(848+j*59,343,[".45","1.3","3.0"][j%3],15,MID,500,"middle",True)
    for i,(cs,phase)in enumerate([(c,p)for c in (200,100,50)for p in (0,.37)]):
        y=359+44*i;s.text(715,y+25,f"{cs/10:g} cm "+("A" if not phase else "B"),16,MID)
        for j,(agent,err) in enumerate([(a,e)for a in ("small","standard","wide")for e in (.45,1.3,3)]):
            x=820+59*j
            val=100*float(next(v for v in rows if int(v["cs_mm"])==cs and float(v["phase"])==phase and v["agent"]==agent and float(v["simplify"])==err)["margin_m"])
            bg=RED if val<0 else (TINT if val<4 else "#b3dfd2")
            s.rect(x,y,56,39,bg,3)
            s.text(x+28,y+26,f"{val:.1f}",15,WHITE if val<0 else INK,500,"middle",True)
    s.paras(715,652,["列为轮廓简化误差上限，行为水平格宽及 A / B 栅格偏移。","半径 15、30、55 厘米。数值四舍五入，颜色按未显示位判定。"],16,MID,32)
    s.panel(54,743,1332,130,DARK)
    s.text(79,787,"扩大侵蚀的代价",23,WHITE,700)
    s.text(79,829,"18 / 18",30,CYAN,700)
    s.paras(309,787,["简化误差固定为 0.45，烘焙半径多加一格。18 个转角复测均保有正余量，最小 3.14 厘米。","同一策略在 24 个门宽对照里使完整路径从 17 条降至 10 条。建议先定位局部冲突，再评估修改范围。"],18,WHITE,39)
    return s


def links():
    s=Sheet(7,"links","有向连通与链接","删掉真实通道后，错误的捷径从哪里出现","8 个锚点两两换向，18 种构建共 1,008 对。独立广度优先搜索与 Detour 的原始可达性全部一致，场景规则仍能发现异常。","证据    directed_pairs.csv   ·   polygons.json   ·   injected/same_xy   ·   E10 / R12 / C02")
    rows=read_csv(results/"directed_pairs.csv")
    keys="WUEMSDRL"
    s.legend(58,234,TEAL,"按规则可达");s.legend(209,234,GRAY,"按规则隔离");s.legend(364,234,RED,"意外通路")
    s.legend(501,234,ORANGE,"预期路线缺失")
    s.text(1384,234,"行是出发点，列是目的地。白色对角线不测试。",16,MID,400,"end")
    for i,(key,caption,note) in enumerate([("standard","标准角色","高台只允许下行"),("isolated","楼梯与坡道移除","三组区域互相隔离"),("injected","注入非法链接","地面到桥面多出 12 对"),("bad_landing","高台落点悬空","从高台出发缺失 7 对")]):
        x=54+337*i;s.panel(x,260,320,375)
        s.text(x+18,300,caption,21,INK,700)
        subset={(o["src"],o["dst"]):o for o in rows if o["build"]==key}
        for a,src in enumerate(keys):
            s.text(x+28,357+29*a,src,14,MID,600,"middle",True)
            s.text(x+62+31*a,328,src,14,MID,600,"middle",True)
            for b,dst in enumerate(keys):
                if src==dst:continue
                e=subset[src,dst];color=RED if e["discrepancy"]=="unapproved"else ORANGE if e["discrepancy"]=="missing" else TEAL if int(e["raw_full"])else GRAY
                s.rect(x+48+31*b,338+29*a,27,25,color,3)
        s.text(x+18,607,note,17,RED if i==2 else ORANGE if i==3 else MID,600)
    s.text(57,673,"地面    W 西庭   U 桥下   E 东庭   M 集市",17,MID,500)
    s.text(536,673,"桥面    S 西梯口   D 桥心   R 东坡口",17,MID,500)
    s.text(1064,673,"高台    L 单向接驳台",17,MID,500)
    s.panel(54,703,1332,172,DARK)
    for j,(k,t,p1,p2) in enumerate([
        ("701","合法动作","单向下行完整，上行仅部分。","倒转方向测试并核对实际动作 ID。"),
        ("999","未声明动作","原生查询走出 4.80 米捷径。","策略拒绝全部 12 对违规点对。"),
        ("28","临界角色缺路","另 28 对断路源于坡道栅格。","细化水平栅格后缺路消失。")]):
        x=78+436*j;s.text(x,753,k,30,CYAN if j!=1 else YELLOW,700);s.text(x+91,750,t,20,WHITE,600)
        s.paras(x,798,[p1,p2],18,SILVER,33)
    return s

def doors():
    s=Sheet(8,"doors","代价、封锁与可见性","偏好绕路、禁止通行与挡住视线，分开测试","集市东西向直路经过潮湿区。A 门截断直路，B 门截断北侧绕行道。另用眼高 1.40 米的线段独立查询可见三角面。","证据    routes.csv   ·   visibility.csv   ·   AB/market   ·   E05–E09")
    s.panel(54,220,646,655)
    s.head(76,260,"A","三个状态下的实际路径")
    xy=lambda x,y:(76+18.95*x,828-16.75*y)
    plan(s,"standard",xy)
    for label,key,co,pattern in [("直路","open",TEAL,""),("绕行","A",BLUE,""),("截断","AB",RED,"7 6")]:
        pts=q[key+"/market"]["raw"]["corners"];route_line(s,xy,pts,co,4.2,pattern)
    for gate,ya,yb in [("A",19,23),("B",27,30)]:
        x,y=xy(20,yb);s.rect(x,y,9.5,(yb-ya)*16.75,RED,1)
        s.text(x+15,y-6,gate,18,RED,700)
    x,y=xy(4,21);s.dot(x,y,9,WHITE,INK,3);s.text(x-6,y+25,"西端",16,INK,600)
    x,y=xy(28,21);s.dot(x,y,9,INK,WHITE,2);s.text(x-29,y+25,"目标",16,INK,600)
    x,y=xy(27.7,16.1);s.dot(x,y,8,RED,WHITE,2)
    s.path([(x,y),(x-54,y-23),(x-232,y-23)],RED,1.4)
    s.text(x-55,y-34,"仅部分路径，末端在桥面",15,RED,600,"end")
    s.text(232,651,"末端高 3.25 米",15,RED,600)
    s.text(232,675,"距目标 5.89 米",15,MID,500)
    s.legend(78,847,TEAL,"开放 24.00 m");s.legend(248,847,BLUE,"关 A  33.59 m");s.legend(433,847,RED,"关 A+B  未抵达")
    s.panel(720,220,666,340)
    s.head(742,260,"B","有替代路线与没有替代路线")
    for j,(key,label) in enumerate([("standard/market","倍率 1"),("standard/soft_wet","倍率 12"),("standard/exclude_wet","排除潮湿区"),
                                    ("only_direct/expensive","关 B，倍率 12"),("only_direct/excluded","关 B，排除潮湿区")]):
        a=r[key];y=311+j*49;ok=a["state"]=="FULL"
        s.text(744,y,label,18,INK,500)
        s.text(960,y,("经过潮湿区" if int(a["wet_polys"])else"未经过潮湿区")if ok else"仅部分路径",17,TEAL if ok else RED,500)
        s.text(1357,y,(f'{float(a["polyline_xyz_m"]):.2f} m' if ok else "未抵达"),18,INK if ok else RED,600,"end")
        if j!=4:s.line(744,y+18,1358,y+18,GRID)
    s.panel(720,580,666,295,DARK)
    s.text(745,621,"C     视觉实体与导航碰撞正交控制",21,WHITE,700)
    for j,h in enumerate(("可见挡板","导航挡板","视线","导航直线","路径长")):
        s.text(798+j*130,667,h,16,SILVER,500,"middle")
    for i,o in enumerate(read_csv(results/"visibility.csv")):
        for j,txt in enumerate(("有" if int(o["visible"]) else"无","有" if int(o["nav_solid"]) else"无",
                                "被挡" if int(o["hit"]) else"通","被挡" if int(o["dt_ray_blocked"]) else"通",
                                f'{float(o["polyline_m"]):.2f} m')):
            s.text(798+j*130,710+i*41,txt,17,YELLOW if txt=="被挡"else CYAN if txt=="通"else WHITE,500,"middle")
    return s

def patches():
    s=Sheet(9,"patches","动态替换与回滚","只重建一块，为什么邻块也要复查","每次在同一张原生导航网格上移除并替换受影响的瓦片。比较挂接前数据与挂接后的邻接图，再用整图重建做对照。","证据    tiles.csv   ·   snapshots.csv   ·   mutations.csv   ·   frames.csv   ·   R10")
    snaps={v["state"]:v for v in read_csv(results/"snapshots.csv")}
    s.panel(54,219,1332,342)
    s.head(77,261,"A","每次替换与上一个状态比较")
    s.legend(776,259,ORANGE,"重建块");s.legend(895,259,BLUE,"邻接引用变化");s.legend(1070,259,GRAY,"未变化")
    for i,(state,label) in enumerate([("open","双门开放"),("A","关闭 A"),("AB","再关 B"),("A_again","重开 B"),("restored","重开 A")]):
        xx=78+261*i;v=snaps[state];raw=json.loads(v["changed_blobs"]);top=json.loads(v["changed_topology"])
        s.text(xx,304,label,19,INK,600)
        for ty in range(4):
            for tx in range(6):
                key=f"{tx}_{ty}";bg=ORANGE if key in raw else BLUE if key in top else GRAY
                x=xx+tx*38;y=324+(3-ty)*35
                s.rect(x,y,34,31,bg,3)
                if key in raw:s.text(x+17,y+21,key.replace("_",","),12,WHITE,700,"middle",True)
        s.text(xx,501,v["tile_set_sha256"][:12],17,TEAL if i in (0,4) else MID,600,"start",True)
        s.text(xx,532,"完整 24.00 m" if i in (0,4) else "未达目标" if i==2 else "完整 33.59 m",17,RED if i==2 else INK,600)
    s.panel(54,581,795,294)
    s.head(76,620,"B","150 个逻辑帧分别查询集市与远端路线")
    frames=read_csv(results/"frames.csv")
    for j,key in enumerate(("market","remote")):
        s.text(78,678+60*j,("集市","远端")[j],16,INK,600)
        fs=[o for o in frames if o["route"]==key]
        seen={}
        for f in fs:
            ident=f["route_sha256"]
            if ident not in seen:seen[ident]=[TEAL,BLUE,RED][len(seen)] if j==0 else NAVY
            x=149+int(f["frame"])*4.47
            s.rect(x,654+j*60,4.1,35,seen[ident])
    for f in (0,30,60,90,120,149):
        s.text(150+4.47*f,778,str(f),14,MID,500,"middle",True)
    s.paras(78,816,["颜色区分同一行的路径摘要。每个 30 帧窗口内无变化，远端全程一致。","这是同步重复查询，不含帧耗时、角色移动或 UE 流送实测。"],16,MID,30)
    s.panel(867,581,519,294,DARK)
    s.text(889,623,"C     回滚内容，丢弃旧引用",21,WHITE,700)
    s.paras(890,669,["上方显示瓦片集 SHA-256 前 12 位。","局部封路与整图重建的瓦片集和邻接图都一致。","开门后两个摘要均回到基线。"],17,SILVER,30)
    s.text(890,784,"6 / 6",28,YELLOW,700)
    s.text(983,782,"失效引用查询均返回 0x80000008",16,WHITE,600)
    s.text(890,829,"替换后重新投影起终点，不沿用先前的多边形引用。",16,SILVER)
    return s

def acceptance():
    s=Sheet(10,"handoff","判定与 UE 验收","把“到达”拆成能复验的条件","上游 Detour 位掩码仅适用于本批原生代码。接入 UE 时读取目标版本的查询结果、路径对象、移动完成原因及最终胶囊位置。","复验清单    references/UE59.md   ·   Sources.csv E03 / E11–E25   ·   results/diagnostics.jsonl")
    s.panel(54,216,710,534)
    s.head(76,259,"A","原生返回值与插件处理")
    entries=[
      ("0x40000000","完整候选","继续核对目标层、路径末端和动作"),
      ("0x40000040","部分路径","保留实际末端，不画到目标的假线"),
      ("0x40000010","缓冲区不足","区分走廊截断和拐点截断"),
      ("0x40000060","节点不足","本次还带部分位，扩容后重试"),
      ("0x80000008","参数失效","本批由旧引用触发，重新获取数据"),
      ("0x20000000","查询进行中","分步更新完成后再取最终结果"),
      ("OK + ref 0","无投影","没有可供寻路的起点或目标点")]
    for i,(status,name,action)in enumerate(entries):
        yy=315+i*63
        s.text(77,yy,status,17,TEAL if not i else MID,600,"start",True)
        s.text(230,yy,name,17,INK,600)
        s.text(383,yy,action,16,MID)
        if i<6:s.line(78,yy+24,740,yy+24,GRID)
    s.panel(783,216,603,534,DARK)
    s.text(809,259,"B     UE 5.9 待执行的最小回归",21,WHITE,700)
    for j,(name,line1,line2) in enumerate([("先冻结输入","记录实际角色、胶囊全高、移动上限和 NavData。","按分辨率读取格宽、格高及台阶上限。"),
       ("等待区域就绪","核对 World Partition 区块、数据层和导航代次。","未加载和生成超时分开报，避免判作永久断路。"),
       ("查询与动作分别验收","保留原始命中点及投影点，检查 IsPartial。","记录楼梯、坡道或指定链接是否实际经过。"),
       ("真实移动与回滚","在隔离测试地图驱动 Pawn，用扫掠检查转角。","封路后重算，恢复后复查远端路线和状态。")]):
        yy=311+108*j
        s.text(808,yy,f"{j+1:02}",17,CYAN,600,"start",True);s.text(854,yy,name,19,WHITE,600)
        s.paras(854,yy+33,[line1,line2],17,SILVER,29)
    s.panel(54,769,1332,107,TINT)
    s.text(79,816,f'{m["passed"]} / {m["checks"]}',29,TEAL,700)
    s.text(79,850,"回归断言通过",16,MID,500)
    s.text(301,814,f'共 {m["counts"]["path_requests"]:,} 个查询请求，{m["counts"]["path_calls"]:,} 个进入寻路，32 个因投影缺失提前终止。',19,INK,600)
    s.text(301,849,"断言也检查预期失败与拦截。仅输出报告和候选处理，默认不修改关卡、碰撞或项目配置。",17,MID)
    return s

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path,help="New folder for the SVG pages")
    args=ap.parse_args();get(args.results);args.out.mkdir(parents=True,exist_ok=False)
    for plot in (hero,levels,characters,stages,boundaries,corners,links,doors,patches,acceptance):
        plot().save(args.out)

