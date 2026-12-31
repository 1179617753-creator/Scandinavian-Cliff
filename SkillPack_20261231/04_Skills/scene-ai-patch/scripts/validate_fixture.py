"""Pure data, synthetic patch harness. Does not connect or write to Unreal, disk or network."""
from copy import deepcopy
from math import isfinite
import unittest

SCENE = dict(schemaVersion=1, mapId="FixtureMap", revision=7,
             actors=[dict(id="rock-a", t=[200,-40,15], locked=False),
                     dict(id="control", t=[-50,30,0], locked=True)],
             applied=[])
PATCH = dict(schemaVersion=1, mapId="FixtureMap", baseRevision=7,
             patchId="test-001", actions=[dict(op="move", actorId="rock-a",
                                              expected=[200,-40,15],requested=[300,-10,40])])

def vec(v):
    return isinstance(v,list) and len(v)==3 and all(type(n) in (int,float) and isfinite(n) and abs(n)<=1e6 for n in v)

def apply(scene, patch):
    if set(patch) != {"schemaVersion","mapId","baseRevision","patchId","actions"}:
        raise ValueError("fields")
    if (patch["schemaVersion"] != 1 or patch["mapId"] != scene["mapId"] or
        patch["baseRevision"] != scene["revision"]):
        raise ValueError("stale or wrong map")
    pid=patch["patchId"]
    if not isinstance(pid,str) or not 1<=len(pid)<=80 or pid in scene["applied"]:
        raise ValueError("duplicate or invalid patch")
    actions=patch["actions"]
    if not isinstance(actions,list) or len(actions)>100: raise ValueError("actions")
    ids=[a["id"] for a in scene["actors"]]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate actor id")
    actors={a["id"]:a for a in scene["actors"]}
    seen=set()
    for a in actions:
        if not isinstance(a,dict) or set(a)!={"op","actorId","expected","requested"} or a["op"]!="move":
            raise ValueError("operation")
        aid=a["actorId"]
        if not isinstance(aid,str) or aid in seen or aid not in actors or actors[aid]["locked"]:
            raise ValueError("actor")
        if not vec(a["expected"]) or not vec(a["requested"]) or actors[aid]["t"]!=a["expected"]:
            raise ValueError("coordinates")
        seen.add(aid)
    out=deepcopy(scene)
    if not actions or all(a["expected"]==a["requested"] for a in actions): return out
    for a in actions:
        next(x for x in out["actors"] if x["id"]==a["actorId"])["t"]=a["requested"].copy()
    out["revision"]+=1
    out["applied"].append(pid)
    return out

def roughness_edit(pixels,mask,scope,amount):
    """RGBA tuple is a synthetic (AO,roughness,metallic,other) data buffer, not a texture exporter."""
    if scope not in {"global","local_valid","local_empty"}: raise ValueError("scope")
    if scope=="local_empty": return list(pixels)
    if scope=="local_valid" and (mask is None or len(mask)!=len(pixels) or not any(mask)):
        raise ValueError("invalid local mask")
    if scope=="global": mask=[True]*len(pixels)
    return [(a, min(255,max(0,r+amount)), m,b) if flag else (a,r,m,b)
            for (a,r,m,b),flag in zip(pixels,mask)]

class Test(unittest.TestCase):
    def test_move_control_and_reverse(self):
        s=deepcopy(SCENE); result=apply(s,deepcopy(PATCH))
        self.assertEqual(result["actors"][0]["t"],[300,-10,40])
        self.assertEqual(result["actors"][1],s["actors"][1])
        reverse=deepcopy(PATCH)
        reverse.update(baseRevision=8,patchId="reverse")
        reverse["actions"][0].update(expected=[300,-10,40],requested=[200,-40,15])
        self.assertEqual(apply(result,reverse)["actors"],s["actors"])
        self.assertEqual(s,SCENE)
    def test_stale(self):
        p=deepcopy(PATCH); p["baseRevision"]=6
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_locked(self):
        p=deepcopy(PATCH); p["actions"][0]["actorId"]="control"
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_unknown(self):
        p=deepcopy(PATCH); p["actions"][0]["actorId"]="missing"
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_nan(self):
        p=deepcopy(PATCH); p["actions"][0]["requested"][0]=float("nan")
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_out_of_range(self):
        p=deepcopy(PATCH); p["actions"][0]["requested"][0]=1e8
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_unknown_action(self):
        p=deepcopy(PATCH); p["actions"][0]["op"]="shell"
        with self.assertRaises(ValueError): apply(SCENE,p)
    def test_atomic_duplicate(self):
        p=deepcopy(PATCH); p["actions"].append(deepcopy(p["actions"][0]))
        s=deepcopy(SCENE)
        with self.assertRaises(ValueError): apply(s,p)
        self.assertEqual(s,SCENE)
    def test_noop(self):
        p=deepcopy(PATCH); p["actions"]=[]
        self.assertEqual(apply(SCENE,p),SCENE)
        p=deepcopy(PATCH); p["actions"][0]["requested"]=p["actions"][0]["expected"]
        self.assertEqual(apply(SCENE,p),SCENE)
    def test_replay(self):
        s=apply(SCENE,PATCH); q=deepcopy(PATCH); q["baseRevision"]=8
        with self.assertRaises(ValueError): apply(s,q)
    def test_local(self):
        data=[(64,128,192,99)]*4
        self.assertEqual(roughness_edit(data,[True,False,False,False],"local_valid",16),
                         [(64,144,192,99)]+data[1:])
    def test_empty(self):
        data=[(64,128,192,99)]*4
        self.assertEqual(roughness_edit(data,None,"local_empty",16),data)
        with self.assertRaises(ValueError): roughness_edit(data,[False]*4,"local_valid",16)
    def test_global(self):
        data=[(64,128,192,99)]*4
        self.assertEqual(roughness_edit(data,None,"global",16),[(64,144,192,99)]*4)
if __name__=="__main__": unittest.main(verbosity=2)
