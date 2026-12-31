"""Build, reload, independently audit and (optionally) exercise third-party tools.
Example: python3 -B scripts/run.py ./new_results --external
"""
from pathlib import Path
import argparse,subprocess as sp,os,sys,json,shutil
import numpy as np
sys.dont_write_bytecode=True
from audit import audit,dump,read
from glb import need
HERE=Path(__file__).resolve().parent

def run_logged(argv,log,base):
    print('RUN',log.name,flush=True)
    proc=sp.run(list(map(str,argv)),stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors='replace',
                env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
    content=proc.stdout.replace(str(base),'<RESULTS>').replace(str(HERE),'<SCRIPTS>')
    log.write_text(content,encoding='utf8')
    if proc.returncode:
        raise RuntimeError(log.name+' failed: '+content[-1400:])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('new_results',type=Path)
    ap.add_argument('--blender',default='blender')
    ap.add_argument('--external',action='store_true',help='Require npm gltf-validator and three via NODE_PATH')
    ap.add_argument('--art',choices=['none','quick','hero','loop','both'],default='none')
    args=ap.parse_args()
    d=args.new_results.resolve()
    if d.exists(): ap.error('The output directory must be new. Existing files are never replaced.')
    if not shutil.which(args.blender): ap.error('Blender 4.3.x not found. Supply --blender.')
    if args.external and not shutil.which('node'): ap.error('Node is required with --external')
    d.mkdir(parents=True)
    logs=d/'logs'; logs.mkdir()
    prefix=[args.blender,'--background','--factory-startup','--disable-autoexec','--threads','4','--python-exit-code','1']
    def bworker(label,script,params,blend=None):
        cmd=prefix+([blend] if blend else [])+['--python',HERE/script,'--']+params
        run_logged(cmd,logs/(label+'.log'),d)
    bworker('01_build','studio.py',['build',d])
    bworker('02_roundtrip','studio.py',['roundtrip',d])
    stats=audit(d,d/'report',create_negative=True)
    for tag in 'AB':
        bworker('03_preflight_'+tag,'preflight.py',['--travel-m','0','--out',d/'report'/('preflight_'+tag+'.json')],
                d/'Blender'/('Moss_'+tag+'.blend'))
    bworker('04_negative_lab','negative_lab.py',[d])
    lab=read(d/'telemetry'/'negative_lab.json')
    need(lab['detected']==['ROOT_TRAVEL'] and lab['max_mesh_difference_m']<2e-5,'PELVIS_LAB')
    brief=dict(native='PASS',preflight='PASS',pelvis_control='EXPECTED_FAIL:ROOT_TRAVEL',
               in_memory_blender_weight_controls=len(lab['temporary_weights']),
               numeric_glb_comparisons=stats['total_points_compared'],official_validator='NOT_RUN',
               three_cpu='NOT_RUN',UE_5_9='NOT_RUN',art=args.art)
    if args.external:
        run_logged(['node',HERE/'validate.cjs',d,d/'report'/'Khronos.json'],logs/'05_validator.log',d)
        run_logged([sys.executable,'-B',HERE/'runtime.py',d,d/'report'],logs/'06_three.log',d)
        th=read(d/'report'/'Three.json')
        need(th['positive_tests']==stats['total_points_compared'],'POINT_COUNT')
        brief.update(official_validator='PASS',three_cpu='PASS',three_cpu_comparisons=th['positive_tests'])
    dump(d/'report'/'pipeline.json',brief)
    for mode in (['hero','loop'] if args.art=='both' else [] if args.art=='none' else [args.art]):
        bworker('07_'+mode,'render.py',[d,mode])
        if mode=='loop':
            run_logged([sys.executable,'-B',HERE/'encode.py',d],logs/'08_video.log',d)
    print(json.dumps(brief,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__': main()
