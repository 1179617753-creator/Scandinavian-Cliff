"""潮汐档案馆 | 第14批可单独复用的只读导航判定器。Python 3.10+，无依赖。

输入是原生 Detour v1.6.0 查询记录（米，XYZ，Z 向上）及独立场景意图。
分类逻辑也适合改写为 UE 插件，但 UE 结果枚举不可按这里的状态位解析。
用法为 python Phase14_NavigationAudit.py [results/diagnostics.jsonl]
不传参跑内置负对照，传文件重新分类并核对已存诊断。只读，不写工程。
FULL 只涵盖网格及明确传入的规则，不保证胶囊移动或动作成功。
外部证据由调用方采集。缺少可选项表示未测试。示例误差取自原创场景。
输入每行含 case、raw、intent、decision。selftest 展示最小原始记录和策略。
"""
import json
import math
import sys
from collections import Counter

FAIL, OK, PENDING = 1 << 31, 1 << 30, 1 << 29
SHORT, NODES, PARTIAL = 16, 32, 64

def endpoint_error(p, target):
    if not p or not target or len(p) != 3 or len(target) != 3:
        return None
    if not all(math.isfinite(v) for v in (*p, *target)):
        return None
    return [round(math.dist(p[:2],target[:2]),6),round(abs(p[2]-target[2]),6)]

def classify(q, intent):
    """q 含原始状态、投影、路径，intent 必须来自独立锚点或命中层。"""
    err = [endpoint_error(q.get(k),intent.get(g)) for k,g in (("ps","from"),("pe","to"))]
    st, straight = q.get("status"), q.get("straight")
    result = {"state":"UNKNOWN", "code":"UNCLASSIFIED", "endpoint_error_xy_z_m":err}
    def done(state, code):
        return {**result,"state":state,"code":code}
    if intent.get("resident",True) is False:
        return done("DEFER","NAV_DATA_PENDING")
    if intent.get("fresh",True) is False:
        return done("DEFER","STALE_GENERATION")
    if intent.get("profile_match",True) is False:
        return done("REJECT","WRONG_AGENT_DATA")
    project=q.get("project",[])
    if len(project)!=2 or any(v & FAIL for v in project):
        return done("ERROR","PROJECTION_API_FAILURE")
    if any(v & PENDING for v in project):
        return done("DEFER","PROJECTION_PENDING")
    if any(not v & OK for v in project):
        return done("ERROR","PROJECTION_STATUS")
    for i,side in enumerate(("start","end")):
        if not q.get(side) or q[side]=="-":
            return done("NO_PROJECTION","NO_"+side.upper()+"_POLY")
        if err[i] is None:
            return done("ERROR","BAD_ANCHOR")
        if err[i][1]>intent.get("z_m",.25):
            return done("REJECT","WRONG_FLOOR_"+side.upper())
        if err[i][0]>intent.get("xy_m",.15):
            return done("REJECT","SNAP_XY_"+side.upper())
    if st is None or st & FAIL:
        return done("ERROR","PATH_API_FAILURE")
    if st & PENDING:
        return done("DEFER","QUERY_PENDING")
    if not st & OK:
        return done("ERROR","UNKNOWN_STATUS")
    if st & NODES:
        return done("INCONCLUSIVE","OUT_OF_NODES")
    if st & SHORT:
        return done("INCONCLUSIVE","CORRIDOR_TRUNCATED")
    if st & PARTIAL:
        return done("PARTIAL","BEST_REACHABLE_ONLY")
    corridor=q.get("corridor",[])
    if not corridor or corridor[0]!=q["start"] or corridor[-1]!=q["end"]:
        return done("REJECT","CORRIDOR_ENDPOINT")
    if straight is None or straight & FAIL:
        return done("ERROR","STRAIGHT_API_FAILURE")
    if straight & PENDING:
        return done("DEFER","STRAIGHT_PENDING")
    if not straight & OK:
        return done("ERROR","STRAIGHT_STATUS")
    if straight & SHORT:
        return done("INCONCLUSIVE","CORNERS_TRUNCATED")
    if straight & PARTIAL:
        return done("PARTIAL","STRAIGHT_PARTIAL")
    corners=q.get("corners",[])
    if not corners or any(not endpoint_error(p,p) for p in corners):
        return done("ERROR","BAD_CORNERS")
    if max(math.dist(corners[0],q["ps"]),math.dist(corners[-1],q["pe"]))>.01:
        return done("REJECT","FUNNEL_ENDPOINT")
    if not set(q.get("actions",[])).issubset(intent.get("allow_actions",[])):
        return done("REJECT","UNDECLARED_LINK")
    if not set(intent.get("require_actions",[])).issubset(q.get("actions",[])):
        return done("REJECT","REQUIRED_LINK_SKIPPED")
    for key,code in (("continuous_support","UNSUPPORTED_GAP"),("step_ok","STEP_EXCEEDED"),("slope_ok","SLOPE_LIMIT")):
        if intent.get(key,True) is False:
            return done("REJECT",code)
    if intent.get("transition_ok",True) is False:
        return done("REJECT","UNDECLARED_TRANSITION")
    if intent.get("clearance_m",0)<-1e-5:
        return done("REJECT","NEGATIVE_CLEARANCE")
    return done("FULL","ARRIVED_ON_MESH")

def selftest():
    a,b=[0,0,0],[0,0,3.2]
    q=dict(ps=a,pe=b,start="s",end="e",project=[OK,OK],status=OK,straight=OK,
           corners=[a,[4,0,0],[4,0,3.2],b],corridor=["s","m","e"],actions=[701])
    intent={"from":a,"to":b,"allow_actions":[701]}
    tests=[({},{},"ARRIVED_ON_MESH"),({"pe":a},{},"WRONG_FLOOR_END"),
           ({"end":"-","pe":None},{},"NO_END_POLY"),
           ({"status":OK|PARTIAL},{},"BEST_REACHABLE_ONLY"),
           ({"status":OK|PARTIAL|NODES},{},"OUT_OF_NODES"),
           ({"status":OK|SHORT},{},"CORRIDOR_TRUNCATED"),
           ({"straight":OK|SHORT},{},"CORNERS_TRUNCATED"),
           ({"status":FAIL|8},{},"PATH_API_FAILURE"),
           ({"actions":[999]},{},"UNDECLARED_LINK"),
           ({},{"resident":False},"NAV_DATA_PENDING"),
           ({},{"clearance_m":-.02},"NEGATIVE_CLEARANCE"),
           ({},{"continuous_support":False},"UNSUPPORTED_GAP"),
           ({},{"step_ok":False},"STEP_EXCEEDED"),
           ({},{"slope_ok":False},"SLOPE_LIMIT"),
           ({"corridor":["s"]},{},"CORRIDOR_ENDPOINT"),
           ({"corners":[a,[4,0,0]]},{},"FUNNEL_ENDPOINT"),
           ({"status":PENDING},{},"QUERY_PENDING"),
           ({"pe":[1,0,3.2]},{},"SNAP_XY_END"),
           ({},{"transition_ok":False},"UNDECLARED_TRANSITION"),
           ({},{"profile_match":False},"WRONG_AGENT_DATA")]
    for changes,policy,expected in tests:
        actual=classify({**q,**changes},{**intent,**policy})
        if actual["code"]!=expected:raise ValueError((expected,actual))
    return len(tests)

if __name__=="__main__":
    print("self-tests",selftest())
    for path in sys.argv[1:]:
        counts=Counter()
        with open(path,encoding="utf-8") as f:
            for line in f:
                record=json.loads(line)
                actual=classify(record["raw"],record["intent"])
                if actual!=record["decision"]:raise ValueError(record["case"])
                counts[actual["state"]]+=1
        print(path,dict(sorted(counts.items())))

