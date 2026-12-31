"""Build a script-free, standalone HTML navigator for selected real queries."""
from pathlib import Path
import argparse,html,json,math
import figures as F
from figures import INK,TEAL,RED,BLUE,GRAY,WHITE,DARK,SILVER,MID,GRID,ORANGE
from scene import AGENTS

CASES=[
 ("桥上桥下","standard/same_xy","标准角色经东坡","输入起终点的平面位置重合。跟随高度剖面，确认路线先落在地面，再经东坡进入桥面。"),
 ("桥上桥下","gentle/same_xy","低坡度上限改走西梯","角色只允许 20° 坡面。西梯的水平踏面与逐级跨高仍能满足本次导航构建。"),
 ("桥上桥下","shortstep/west","西梯口绕到东坡","抬脚高度 15 厘米，不能跨越 20 厘米西梯。到西桥头须先从东侧上桥。"),
 ("桥上桥下","isolated/same_xy","撤除楼梯与坡道","二维导航射线没有命中边界，地面和桥面却互不连通。静止在起点是一条部分路径。"),
 ("桥上桥下","injected/same_xy","放入未声明捷径","链接 999 把断开的两层直接连通，几何意图拒绝这条路径。动作段仅作连接示意。"),
 ("桥上桥下","standard/flat_click","点击高度被抹去","原始点击被错误扁平化到 0 米。返回相同多边形后，以独立的 3.20 米目标锚点识别错层。"),
 ("通行能力","borderline/ramp","临界角色在坡道中断","最大跨高 12 厘米。把坡角上限调到 35° 仍无完整路径。回查 pipeline.csv 的边缘过滤与侵蚀。"),
 ("通行能力","short_fine/ramp","同一角色细化栅格","格宽与格高减半后通行。单独比较两条轴的影响请看图册第 4 页。"),
 ("通行能力","standard/arch","标准角色过拱门","拱顶由 16 个切面形成。高度 180 厘米的标准角色穿过开口。"),
 ("通行能力","tall/arch","高个角色被拱门挡下","只把全高改成 230 厘米。检查上方顶面形成的孤岛，不能把它当作通道。"),
 ("通行能力","wide/door","宽体角色被窄门挡下","门宽 90 厘米，半径 55 厘米。不能为走通而复用小角色的 NavData。"),
 ("通行能力","standard/void","断桥隔离","两平台间空隙为 80 厘米。图中路径停在离断面尚有距离的可走边界上。"),
 ("跨层动作","standard/lift_down","单向接驳下行","动作 701 实际进入走廊。空中虚线是端点连接，不表示运行时已经执行接驳动作。"),
 ("跨层动作","standard/lift_up","反向上行受限","交换起终点后不可上行。双向版应单独核验。"),
 ("跨层动作","two_way/lift_up","双向接驳上行","只改变链接方向，向上路线恢复。实际移动需要项目的动作控制。"),
 ("跨层动作","bad_landing/lift_down","落点在空隙","走廊包含 701 仍只返回部分路径。检查起止引用、最后多边形、实际落点和动作完成。"),
 ("封路与流送","open/market","直路开放","目标在集市东端。黄色是潮湿区，允许按默认代价通行。"),
 ("封路与流送","standard/soft_wet","代价提升到 12","可选北侧通道时发生绕行。过滤器没有把潮湿区变成实体墙。"),
 ("封路与流送","only_direct/expensive","保留昂贵的唯一通路","关闭 B 门后只剩潮湿区。高代价仍允许经过。"),
 ("封路与流送","only_direct/excluded","显式排除唯一通路","保持 B 门关闭，排除潮湿区。部分路径的落点甚至可能在错误楼层。"),
 ("封路与流送","A/market","A 门关闭","重建 2,2 瓦片。路径改道北侧，邻块 3,2 的连接引用也发生改变。"),
 ("封路与流送","AB/market","两道门都关闭","部分路径走到了桥面，地面目标没有抵达。虚线终止在实际末端。"),
 ("封路与流送","restored/market","恢复开放","恢复几何后，瓦片集及邻接图的摘要均回到原值。历史引用不能重复使用。"),
 ("封路与流送","missing_A/market","直路瓦片未加载","导航数据还未齐全。即使当前查得完整绕行，也暂缓判定目标场景的基线。"),
 ("封路与流送","return_A/market","重新挂接瓦片","这是原生 Detour 的瓦片移除和恢复，用来演练待定状态。UE World Partition 仍需本机复验。"),
]
def e(value):return html.escape(str(value))
def coords(p):return " / ".join(f"{v:.2f}" for v in p) if p else "无"
def draw(key):
    b=key.split("/")[0];q=F.q[key]["raw"];row=F.r[key];trace=F.trace[key]
    main=F.q[key]["intent"]["from"][0]<32
    canvas=F.Sheet.__new__(F.Sheet);s=canvas;s.s=[]
    s.s.append('<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 960 544" width="960" height="544" font-family="Noto Sans CJK SC, Microsoft YaHei, sans-serif"><title>'+e(key)+"</title>")
    s.rect(0,0,960,544,WHITE,12)
    if main:
        xy=lambda x,y:(26+14.6*x,507-14.6*y)
        rectangle=(0,32,0,32)
    else:
        xy=lambda x,y:(26+29.2*(x-32),507-14.6*y)
        rectangle=(32,48,0,32)
    # Uniform metric scale in the annex, centred in the same diagram.
    if not main:xy=lambda x,y:(143+14.6*(x-32),507-14.6*y)
    F.plan(s,b,xy,rectangle,highlight=q.get("corridor",[]))
    state=row["state"];col={"FULL":TEAL,"REJECT":RED,"PARTIAL":RED,"DEFER":ORANGE}.get(state,MID)
    for zone in (0,1):
        part=[]
        for index,p in enumerate(trace):
            if bool(p[3])==bool(zone):
                part.append(p)
            if bool(p[3])!=bool(zone) or index==len(trace)-1:
                if part:
                    if bool(p[3])!=bool(zone):part.append(p)
                    s.path([xy(pt[0],pt[1])for pt in part],col if not zone else ORANGE,4,
                           "6 4" if zone or state=="PARTIAL" else "")
                    part=[]
    target=F.q[key]["intent"]["to"]
    s.dot(*xy(*target[:2]),12,"none",BLUE,2.5)
    s.dot(*xy(*trace[0][:2]),7,WHITE,TEAL,2.6)
    s.dot(*xy(*trace[-1][:2]),4.7,col)
    s.line(514,27,514,517,GRID)
    s.text(544,60,"沿路线的导航高度",20,INK,700)
    s.text(544,93,"横轴为累计三维采样长度，单位为米",15,MID)
    dist=[0.]
    for a,c in zip(trace,trace[1:]):dist.append(dist[-1]+math.dist(a[:3],c[:3]))
    plot=lambda d,z:(574+335*d/max(.01,dist[-1]),321-z*33)
    for h in range(6):
        x,y=plot(0,h);s.line(x,y,911,y,GRID,1,"3 4");s.text(x-10,y+4,str(h),13,MID,500,"end")
    pts=[plot(d,p[2])for d,p in zip(dist,trace)]
    for idx in range(len(pts)-1):
        a=trace[idx][3]
        if not a or idx%3!=2:s.line(*pts[idx],*pts[idx+1],ORANGE if a else col,3.5)
    s.dot(*pts[0],5,WHITE,TEAL,2);s.dot(*pts[-1],4,col)
    s.line(574,plot(0,target[2])[1],911,plot(0,target[2])[1],BLUE,1.4,"5 4")
    s.text(574,353,"0",14,MID)
    if dist[-1]>.01:s.text(911,353,f"{dist[-1]:.2f}",14,MID,400,"end")
    s.legend(548,396,BLUE,"目标高度");s.legend(730,396,ORANGE,"动作连接段")
    s.text(548,442,"左图的蓝圈标出预期终点",16,INK,600)
    s.text(548,474,"空心圆为起点，实心点为实际末端。",15,MID)
    s.text(548,501,"多层叠加时请结合高度剖面和引用。",15,MID)
    return "".join(s.s)+"</svg>"

def create(data,out):
    F.get(data)
    src=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>潮汐档案馆 · 查询对照</title><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1450px;background:#f5f4ee;color:#132f38;font:16px/1.6 "Noto Sans CJK SC","Microsoft YaHei",sans-serif;padding:2em}
header{border-bottom:1px solid #b5cac7;margin-bottom:2em}h1{margin:0;font-size:2rem}header p,footer{color:#48626b}main{display:grid;grid-template-columns:245px 1fr;gap:2em;align-items:start}input{position:absolute;clip:rect(0,0,0,0)}nav{max-height:85vh;overflow:auto;position:sticky;top:1em;scrollbar-width:thin}label{cursor:pointer;display:block;font-size:.93em;padding:.46em .8em;border-radius:7px}label:hover{background:#d9efea}article{display:none}h2{margin:0;font-size:1.6rem}h3{font-size:.85em;color:#087f75;margin:.9em 0 .4em;padding-left:.75em}svg{width:100%;height:auto;display:block}p{margin:.45em 0 1em}.badge{font:600 .85em/1.4 monospace;display:inline-block;color:white;border-radius:5px;padding:.28em .62em;margin-left:1em}section{display:grid;grid-template-columns:1fr 1fr 1fr;gap:.5em;margin:1em 0}section div{background:#fff;padding:.8em 1em;border-radius:8px;overflow-wrap:anywhere}small{display:block;font-size:.8rem;color:#48626b}b{font-size:1.12rem}details{border:1px solid #bdd1cb;padding:.9em;border-radius:7px}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;overflow-wrap:anywhere}footer{padding:1.5em 0;font-size:.9em}code,pre{font: .88em/1.5 monospace}
@media(max-width:850px){body{padding:1em}main{display:block}nav{position:static;display:flex;overflow:auto;margin-bottom:1.1em}nav h3{display:none}label{white-space:nowrap}section{grid-template-columns:1fr 1fr}h1{font-size:1.55rem}h2{font-size:1.25rem}}
''']
    for i,_ in enumerate(CASES):
        src.append(f"#c{i}:checked~main #a{i}{{display:block}}#c{i}:checked~main label[for=c{i}]{{background:#102e38;color:white}}#c{i}:focus-visible~main label[for=c{i}]{{outline:3px solid #cc7527}}\n")
    src.append('</style><header><h1>潮汐档案馆 · 查询对照</h1><p>在 25 条原生实测记录之间切换。图中保留多边形分区、查询走廊与路线高度。所有数据均已内嵌，无需联网。</p></header>')
    for i,item in enumerate(CASES):src.append(f'<input type="radio" id="c{i}" name="example" {"checked" if not i else ""}>')
    src.append('<main><nav aria-label="实验选择">');last=""
    for i,(group,_,title,_) in enumerate(CASES):
        if group!=last:src.append('<h3>'+group+'</h3>');last=group
        src.append(f'<label for="c{i}">{title}</label>')
    src.append("</nav><div>")
    for i,(group,key,title,notes)in enumerate(CASES):
        row=F.r[key];state=row["state"]
        color={"FULL":TEAL,"DEFER":ORANGE}.get(state,RED);q=F.q[key];raw=q["raw"]
        src.append(f'<article id="a{i}"><h2>{title}<span class="badge" style="background:{color}">{state}</span></h2><p>{notes}</p>'+draw(key))
        src.append('<section>')
        for label,val in [("查询标识",key),("路径折线长（米）",f'{float(row["polyline_xyz_m"]):.3f}'),("拐点数，去掉起终点",row["turns"]),
                          ("原始目标 XYZ",coords(q["input"]["requested"][1])),("独立目标 XYZ",coords(q["intent"]["to"])),("实际末端 XYZ",coords(raw["corners"][-1])),
                          ("投影起点 → 投影终点",raw["start"]+" → "+raw["end"]),("路径状态位",row["path_status"]),("诊断",row["code"])]:
            src.append(f'<div><small>{label}</small><b>{e(val)}</b></div>')
        src.append('</section><details><summary>查看此条结构化查询记录</summary><pre>'+e(json.dumps(q,indent=2,ensure_ascii=False))+'</pre></details></article>')
    src.append('</div></main><footer>Recast / Detour v1.6.0 · 蓝色与绿色表示桥面及地面分区，黄色表示高台或特殊代价区。完整路径只表明网格查询通过，实际移动仍需 UE 复验。坐标单位为米，Z 向上。</footer></html>')
    with out.open("x",encoding="utf8")as f:f.write("".join(src))
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--results",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    a=ap.parse_args();create(a.results,a.out)

