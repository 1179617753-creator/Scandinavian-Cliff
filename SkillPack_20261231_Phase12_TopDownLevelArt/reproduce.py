"""Reproduce Mistford in a fresh directory. The published Results are never overwritten."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
CAM=ROOT/'topdown-camera-audit'/'scripts'
ART=ROOT/'topdown-art-direction'/'scripts'
LAY=ROOT/'topdown-layout-contracts'/'scripts'
BASE=ROOT/'Results'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True,help='New directory, not the reference Results')
    p.add_argument('--mode',choices=('geometry','data','all'),default='data',
                   help='geometry: recompute geometry and contracts. data: also recompute from published renders. all: rerender.')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--blender',default='blender')
    p.add_argument('--browser',type=Path,help='Optional local Chromium executable for PDF and interaction checks')
    p.add_argument('--pdf',action='store_true',help='Also build PDF and test the interactive page, requires Playwright')
    p.add_argument('--compare',action='store_true',help='Compare generated tables and diagrams by exact byte hash')
    a=p.parse_args()
    out=a.out.resolve()
    if out==ROOT or out==BASE or BASE in out.parents or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        p.error('Choose an empty output directory outside the reference Results.')
    if a.threads<1:
        p.error('Specify a positive thread count.')
    if a.mode=='geometry' and a.pdf:
        p.error('A geometry-only run does not produce a report.')
    out.mkdir(parents=True,exist_ok=True)
    data=out/'data'
    def run(*cmd):
        print('RUN',*(str(c) for c in cmd),flush=True)
        subprocess.run([str(c) for c in cmd],check=True,cwd=out)
    def python(file,*args):
        run(sys.executable,'-B',file,*args)
    def blender(file,*args):
        run(a.blender,'-b','--factory-startup','-t',a.threads,'--python-exit-code','1','--python',CAM/file,'--',*args)
    render=[] if a.mode=='all' else ['--render','off']
    blender('run_blender.py','--out',out,*render)
    blender('silhouette.py','--out',data)
    if a.mode=='all':
        blender('small_aperture.py','--out',out/'aperture')
    blender('stress.py','--out',data)
    blender('ring.py','--out',data)
    blender('decisions.py','--out',out,*render)
    python(CAM/'framing_search.py','--results',out)
    blender('framing_confirm.py','--out',out,*render)
    blender('compass.py','--out',out,*render)
    blender('angular.py','--out',data)
    python(LAY/'navigation.py','--out',data)
    python(LAY/'proof.py','--out',data)
    python(LAY/'pointer.py','--results',out,*(['--html'] if a.mode!='geometry' else []))
    python(ART/'diagrams.py','--results',out)
    if a.mode=='data':
        for name in ['views','guidance','compass','aperture']:
            shutil.copytree(BASE/name,out/name,dirs_exist_ok=True)
    if a.mode!='geometry':
        blender('export_scene.py','--file',out/'Mistford.blend')
        python(CAM/'measure.py','--results',out)
        python(CAM/'silhouette_contrast.py','--results',out)
        python(LAY/'review.py','--out',data)
        python(ART/'build_lab.py','--results',out)
        python(ART/'build_report.py','--results',out)
        # The offline lab links to the adjacent source index even when replayed elsewhere.
        sources=out.parent/'topdown-art-direction'/'references'/'Sources.csv'
        if sources.resolve()!=(ART.parent/'references'/'Sources.csv').resolve():
            text=(out/'Lab.html').read_text(encoding='utf-8')
            (out/'Lab.html').write_text(text.replace('../topdown-art-direction/references/Sources.csv','Sources.csv'),encoding='utf-8')
            shutil.copyfile(ART.parent/'references'/'Sources.csv',out/'Sources.csv')
        if a.pdf:
            python(ART/'browser_check.py','--results',out,*(['--browser',a.browser.resolve()] if a.browser else []))
        else:
            text=(out/'Lab.html').read_text(encoding='utf-8')
            (out/'Lab.html').write_text(text.replace('report/Mistford.pdf','report/Mistford.html'),encoding='utf-8')
    if a.compare:
        same=[]
        different=[]
        for group in ['data','figures']:
            for path in sorted((out/group).iterdir()):
                if not path.is_file():
                    continue
                rel=path.relative_to(out)
                expected=BASE/rel
                digest=lambda f:hashlib.sha256(f.read_bytes()).digest()
                if expected.is_file() and digest(expected)==digest(path):
                    same.append(str(rel))
                else:
                    different.append(str(rel))
        print('SAME',len(same),'DIFFERENT',len(different),different)
        n=49 if a.mode=='geometry' else 58
        if len(same)+len(different)!=n:
            raise SystemExit(f'Expected {n} output files, got {len(same)+len(different)}')
        if different:
            raise SystemExit('Review floating-point precision, versions and projection results before accepting differences.')
    print('REPLAY_OK',a.mode)


if __name__=='__main__':
    main()
