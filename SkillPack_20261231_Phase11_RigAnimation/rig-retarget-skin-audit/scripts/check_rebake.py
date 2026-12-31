"""Compare the separately edited B_Probe GLB with B_Walk_RM on the original timeline."""
from pathlib import Path
import numpy as np
import json,sys
from glb import Asset,C,need

def measure(path):
    a=Asset(path).geometry().tracks(40,30)
    roles=[a.nodes[i]['extras']['p11_role'] for i in a.joints]
    pose=C.T@a.fk(np.arange(41)/30.)
    return {r:pose[:,i] for i,r in enumerate(roles)}
def check(regular,variant):
    a=measure(regular)
    b=measure(variant)
    delta=(b['footR'][12,:3,3]-a['footR'][12,:3,3])*1000.
    rel=b['head'][12,:3,:3]@a['head'][12,:3,:3].T
    angle=float(np.degrees(np.arctan2(rel[1,0],rel[0,0])))
    outside=np.r_[0:9,16:41]
    err=float(max(abs(b[r][outside]-a[r][outside]).max() for r in a))
    need(np.linalg.norm(delta-[0,-.96/.78*20,0])<.002,'ANKLE_PROBE',delta)
    need(abs(angle-12)<.003 and err<2e-5,'HEAD_PROBE',(angle,err))
    return dict(footR_delta_mm=delta.tolist(),head_yaw_delta_deg=angle,outside_matrix_abs_max=err,verdict='PASS')

if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
