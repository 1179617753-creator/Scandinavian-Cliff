"""Check two independent builds, comparing observed content, not binary-container timestamps."""
import hashlib
import json
from pathlib import Path
import sys
from report import require


def check(left,right):
    require(left.resolve()!=right.resolve(),'Use two different build directories')
    keys=['reopened.json','fault_reopened.json','before.json','fault_before.json','operators.json',
          'seam_trials.json','seam_plans.csv','charts.csv','pairs.csv','triangles.csv',
          'overlaps.csv','seams.csv','faults.json','controls.csv','mip_budget.csv',
          'arc_2k.png','screen_2k.png','trim_2k.png']
    for k in ('fbx_import.json','transfer.json','gles.csv','gles.json','summary.json','review.html'):
        if (left/k).exists() and (right/k).exists():
            keys.append(k)
    read=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    matched={}
    for name in keys:
        a,b=read(left/name),read(right/name)
        require(a==b,'fresh output differs: '+name)
        matched[name]=a
    return dict(status='PASS',scope='Two separate builds, equal SHA-256 per named file. Native container bytes excluded.',
                files=len(keys),common_sha256=matched)


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
