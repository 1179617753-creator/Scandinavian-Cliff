"""Phase 08 runner. Never writes to an existing deliverable or passes an active project to Blender."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode=True
import pcg_bridge
import verify
import test_regressions
import map_report

HERE=Path(__file__).resolve().parent
DEFAULT=HERE.parent/'results'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_mutually_exclusive_group()
    sub.add_argument('--out',type=Path,help='Build into a NEW directory and re-open in a second Blender process')
    sub.add_argument('--reopen',type=Path,metavar='RESULTS',help='Recheck saved output with Blender and offline tests, no writes')
    sub.add_argument('--offline',type=Path,metavar='RESULTS',help='Check prior CSV/JSON evidence without Blender')
    p.add_argument('--render',action='store_true',help='Also render the reference output with CPU Cycles')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--blender',default='blender',help='Blender executable path')
    args=p.parse_args()
    if args.render and not args.out:
        p.error('--render requires --out')
    if args.threads<1:
        p.error('Use a positive thread count')
    out=(args.out or args.reopen or args.offline or DEFAULT).expanduser().resolve()
    if args.out or args.reopen:
        exe=shutil.which(args.blender)
        if not exe:
            p.error('No Blender executable. Set --blender or use offline mode.')
        cmd=[exe,'--background','--factory-startup','--disable-autoexec','--threads',str(args.threads),
             '--python-exit-code','7','--python',str(HERE/'blender_worker.py'),'--','--out',str(out)]
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
        if args.out:
            out.mkdir(parents=True,exist_ok=False)
            subprocess.run(cmd+(['--render'] if args.render else []),check=True,env=env)
            verify.save_json(out/'checks.json',verify.inspect(out))
            pcg_bridge.write_points(out)
            verify.save_json(out/'pcg_dry_run.json',pcg_bridge.dry_run(out))
            map_report.create(out)
        proof=['--proof',str(out/'reopen.json')] if args.out else []
        subprocess.run(cmd+['--reopen',str(out/'P8_Scatter.blend')]+proof,check=True,env=env)
    result=test_regressions.run(out)
    if args.out:
        verify.save_json(out/'regression.json',result)
    print('PASS | '+str(out))

if __name__=='__main__':
    main()
