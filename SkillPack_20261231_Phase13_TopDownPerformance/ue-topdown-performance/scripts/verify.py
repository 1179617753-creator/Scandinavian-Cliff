#!/usr/bin/env python3
"""Read-only verification of the input run. Derived outputs are recomputed in a private temporary copy."""
import argparse,csv,hashlib,io,json,shutil,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from analyze import analyze,load,require,sha
from policy import choose
import test_contracts
from pcg_export import write as export_pcg
SRC=Path(__file__).resolve().parent

def manifest(root):
    f=root/'SHA256SUMS'
    expected={}
    for row in f.read_text(encoding='utf8').splitlines():
        h,path=row.split('  ',1)
        if path in expected:raise ValueError('duplicate manifest entry')
        expected[path]=h
    for path,h in expected.items():
        p=(root/path).resolve()
        require(root in p.parents and p.is_file() and not (root/path).is_symlink(),'invalid path '+path)
        require(sha(p.read_bytes())==h,'SHA mismatch '+path)
    return len(expected)
def replay(out):
    d=load(out/'environment.json')
    maps=[d['scriptSha256']]
    if (out/'raw'/'detail.json').is_file():maps.append(load(out/'raw'/'detail.json')['scriptSha256'])
    for m in maps:
        for name,digest in m.items():
            require(Path(name).name==name and sha((SRC/name).read_bytes())==digest,'capturing source changed '+name)
    with tempfile.TemporaryDirectory(prefix='estuary-check-') as t:
        temp=Path(t)
        for p in ['raw','frames']:shutil.copytree(out/p,temp/p)
        for p in ['config.json','environment.json']:shutil.copyfile(out/p,temp/p)
        analyze(temp)
        if (out/'pcg').exists():export_pcg(temp,temp/'pcg')
        checked=0
        for p in temp.rglob('*'):
            if not p.is_file() or 'raw' in p.parts or 'frames' in p.parts:continue
            original=out/p.relative_to(temp)
            if p.suffix=='.json':
                require(load(original)==load(p),'derived data mismatch '+p.name)
            elif p.suffix=='.png':
                with Image.open(p) as left,Image.open(original) as right:
                    require(np.array_equal(np.array(left),np.array(right)),'map mismatch '+p.name)
            elif p.suffix=='.csv':
                with original.open(encoding='utf-8-sig',newline='') as a,p.open(encoding='utf-8-sig',newline='') as b:
                    require(list(csv.reader(a))==list(csv.reader(b)),'table mismatch '+p.name)
            checked+=1
    return checked
def policy_checks(out):
    proposal=choose(out)
    if (out/'proposal.json').exists():require(proposal==load(out/'proposal.json'),'proposal mismatch')
    if (out/'proposal_dynamic.json').exists():
        require(choose(out,bytes_per_frame=16384)==load(out/'proposal_dynamic.json'),'dynamic proposal mismatch')
    if (out/'proposal_all_views.json').exists():
        require(choose(out,views=list(load(out/'budget.json')['cameraChecks']))==load(out/'proposal_all_views.json'),'all-views proposal mismatch')
    need_none=choose(out,calls=0,tris=0)
    require(need_none['selection'] is None and need_none['rollback']==need_none['patch']==[],'invalid no-op')
    for p in (proposal,choose(out,bytes_per_frame=16384)):
        state=p['state'].copy()
        for op in p['patch']+p['rollback']:
            key=op['path'][1:]
            if op['op']=='test':require(state[key]==op['value'],'stale patch')
            elif op['op']=='replace':state[key]=op['value']
            else:raise ValueError('unknown patch')
        require(p['state']==state,'rollback error')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('out',type=Path)
    ap.add_argument('--manifest',action='store_true',help='Verify SHA256SUMS in the parent directory of the run')
    a=ap.parse_args();out=a.out.resolve()
    if a.manifest:print('Manifest OK',manifest(out.parent))
    suite=unittest.defaultTestLoader.loadTestsFromModule(test_contracts)
    require(unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful(),'unit test failed')
    n=replay(out);policy_checks(out)
    print('PASS',n,'reproduced files; no changes applied to the source run.')
if __name__=='__main__':main()
