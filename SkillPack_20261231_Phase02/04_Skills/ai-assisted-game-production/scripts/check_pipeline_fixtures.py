"""Synthetic AAA pipeline QA fixtures. No UE/DCC/network, no file mutations."""
import unittest
import math
from collections import deque
from copy import deepcopy

def next_states(s):
    n,seal=s
    edges={"start":["hall"],"hall":["gallery","alcove"],"gallery":["hall"],"alcove":["hall"],"doorway":["exit"],"exit":[]}
    if n=="hall" and seal: edges[n].append("doorway")
    return [(m,seal or (n=="gallery" and m=="hall")) for m in edges[n]]
def reachable(s):
    seen={s}; q=deque([s])
    while q:
        for t in next_states(q.popleft()):
            if t not in seen: seen.add(t); q.append(t)
    return seen

REQUIRED={"compile","asset_validation","cook","package","runtime_smoke","regression","performance","localization","license_review","rollback_dry_run","approval"}
def release_gate(report):
    stages=report.get("stages",{})
    return (report.get("artifactsReady") is True and report.get("blockers")==0 and
            all(stages.get(k)=="pass" for k in REQUIRED) and
            report.get("revision")==report.get("testRevision") and
            report.get("artifactSha")==report.get("testedSha") and
            bool(report.get("revision")) and bool(report.get("artifactSha")))

class Test(unittest.TestCase):
    def test_quest_complete(self): self.assertIn(("exit",True),reachable(("start",False)))
    def test_quest_locked(self): self.assertNotIn(("exit",False),reachable(("start",False)))
    def test_optional_room(self):
        for v in (False,True):
            self.assertIn(("alcove",v),reachable(("hall",v)))
            self.assertIn(("hall",v),reachable(("alcove",v)))
    def test_save_load(self): self.assertIn(("exit",True),reachable(("hall",True)))
    def test_lock(self): self.assertNotIn(("doorway",False),next_states(("hall",False)))
    def test_no_softlock(self):
        for s in reachable(("start",False)): self.assertIn(("exit",True),reachable(s))
    def test_trim(self):
        t=2048/4; self.assertEqual(t,512); self.assertEqual(.25*t,128);self.assertEqual(.25*t+16,144)
        self.assertAlmostEqual(264.5/2048,.12915039)
    def test_module_join(self):
        pos=[0]
        for length in (400,200,200):pos.append(pos[-1]+length)
        self.assertEqual(pos,[0,400,600,800])
    def test_slope(self):
        self.assertAlmostEqual(math.degrees(math.acos(.5)),60)
        self.assertGreater(math.degrees(math.acos(.5)),30)
    def test_landscape(self):
        self.assertEqual((64-1)*2*2+1,253);self.assertEqual(2000/512,3.90625)
    def test_budget(self):self.assertAlmostEqual(1000/60,16.6666667,places=5)
    def test_iou(self):self.assertAlmostEqual(95/(100+110-95),.8260869565)
    def test_release_gate(self):
        good=dict(stages={k:"pass" for k in REQUIRED},artifactsReady=True,blockers=0,revision="r1",testRevision="r1",artifactSha="synthetic_hash",testedSha="synthetic_hash")
        self.assertTrue(release_gate(good))
        for stage in REQUIRED:
            bad=deepcopy(good); bad["stages"][stage]="not-run"
            self.assertFalse(release_gate(bad),stage)
        for k,v in (("artifactsReady",False),("blockers",1),("testRevision","r0"),("testedSha","stale")):
            bad=deepcopy(good); bad[k]=v
            self.assertFalse(release_gate(bad),k)
if __name__=="__main__":unittest.main(verbosity=2)
