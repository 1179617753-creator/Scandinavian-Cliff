"""Rerun verified UV checks without changing the installed skill or an existing Blender project."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode=True
from report import load,report,require

HERE=Path(__file__).resolve().parent
PROOF=HERE.parent/'results'


def args():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--out',type=Path,help='Build in a new directory')
    group.add_argument('--check',type=Path,help='Audit another generated folder without writing to it')
    group.add_argument('--reopen',type=Path,help='Also reopen both .blend files in fresh processes')
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--render',action='store_true',help='Include the Cycles CPU review image in a new build')
    p.add_argument('--fbx',action='store_true',help='Include Blender FBX export and reimport')
    p.add_argument('--gles',action='store_true',help='Use headless Mesa ES 3 with llvmpipe in a new build')
    p.add_argument('--plates',action='store_true',help='Draw review sheets from metrics, requires --gles')
    return p,p.parse_args()


def blender(a,script,path,scene=None):
    command=[a.blender,'--background','--factory-startup','--disable-autoexec','-t',str(a.threads),
             '--python-exit-code','1']
    if scene:
        command.append(str(scene))
    command.extend(['--python',str(HERE/script),'--']+([str(i) for i in path] if isinstance(path,tuple) else [str(path)]))
    print('Blender:',script,scene.name if scene else 'new file',flush=True)
    subprocess.run(command,check=True)


def reopen(a,data):
    with tempfile.TemporaryDirectory(prefix='uv-test-') as directory:
        for name,base in [('Workbench','reopened'),('Faults','fault_reopened')]:
            out=Path(directory)/(base+'.json')
            blender(a,'blender_io.py',out,data/(name+'.blend'))
            measured=load(out)
            expected=load(data/out.name)
            # Compare every serialized value except version when testing another Blender build.
            require(measured['objects']==expected['objects'] and measured['images']==expected['images'],
                    'fresh Blender read differs: '+name)
            print('Matched',name,'using',measured['blender'],flush=True)
        if (data/'transfer.json').is_file():
            import shutil
            tmp=Path(directory)
            for k in ('A_Arc','B_Screen','B_Trim'):
                shutil.copyfile(data/(k+'.fbx'),tmp/(k+'.fbx'))
            blender(a,'fbx_bridge.py',('read',tmp))
            require(load(tmp/'fbx_import.json')['objects']==load(data/'fbx_import.json')['objects'],
                    'FBX fresh reimport changed')
            print('Matched three fresh FBX reimports')


def fresh(a,out):
    from patterns import make
    out.mkdir(exist_ok=False,parents=True)
    make(out)
    blender(a,'build_scene.py',out)
    blender(a,'blender_io.py',out/'reopened.json',out/'Workbench.blend')
    blender(a,'faults.py',out,out/'Workbench.blend')
    blender(a,'blender_io.py',out/'fault_reopened.json',out/'Faults.blend')
    if a.fbx:
        from transport import verify
        blender(a,'fbx_bridge.py',('write',out),out/'Workbench.blend')
        blender(a,'fbx_bridge.py',('read',out))
        verify(out,emit=True)
    if a.gles:
        subprocess.run([sys.executable,'-B',str(HERE/'mips.py'),str(out)],check=True)
    report(out,emit=True)
    from explorer import build
    build(out)
    if a.render:
        blender(a,'render_scene.py',out/'scene.jpg',out/'Workbench.blend')
    if a.plates:
        subprocess.run([sys.executable,'-B',str(HERE/'plates.py'),str(out)],check=True)


def main():
    parser,a=args()
    if a.threads<1:
        parser.error('Set at least one thread')
    if not a.out and (a.render or a.gles or a.plates or a.fbx):
        parser.error('The output options require --out')
    if a.plates and not a.gles:
        parser.error('--plates requires --gles')
    if a.out:
        fresh(a,a.out.resolve())
    else:
        data=(a.reopen or a.check or PROOF).resolve()
        report(data)
        if any(data.glob('*.fbx')) or (data/'transfer.json').exists():
            from transport import verify
            verify(data)
        if a.reopen:
            reopen(a,data)


if __name__=='__main__':
    main()
