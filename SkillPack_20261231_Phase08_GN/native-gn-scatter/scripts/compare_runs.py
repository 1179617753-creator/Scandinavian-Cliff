"""Compare two independent runs by deterministic data, retaining raw timings separately."""
from pathlib import Path
import argparse
import hashlib
import json

NAMES=('base.csv','cut.csv','route.csv','layout.csv','style.csv','wider.csv',
       'scene.json','P8_Points.csv','pcg_dry_run.json','checks.json','reopen.json')

def compare(folder_a,folder_b):
    if folder_a.resolve()==folder_b.resolve():
        raise ValueError('Expected two different result directories')
    sums={}
    for name in NAMES:
        left=(folder_a/name).read_bytes()
        right=(folder_b/name).read_bytes()
        if left!=right:
            raise AssertionError('Different result: '+name)
        sums[name]=hashlib.sha256(right).hexdigest()
    metrics=[json.loads((d/'blender.json').read_text(encoding='utf8')) for d in (folder_a,folder_b)]
    times=[m.pop('timing') for m in metrics]
    if metrics[0]!=metrics[1]:
        raise AssertionError('Blender evaluation metrics differ beyond timings')
    return dict(verdict='PASS',blender=metrics[0]['blender'],identical_files_sha256=sums,
                blender_metrics_equal_except_time=True,timings_in_run_order=times,
                excluded=['compressed blend bytes','render bytes','test roster','wall time'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path)
    p.add_argument('second',type=Path)
    args=p.parse_args()
    print(json.dumps(compare(args.first,args.second),indent=2,sort_keys=True))

if __name__=='__main__':
    main()
