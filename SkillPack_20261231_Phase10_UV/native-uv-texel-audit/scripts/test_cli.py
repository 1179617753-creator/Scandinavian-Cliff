"""Exercise the public one-asset entry point on actual Blender files. All diagnostic writes are temporary."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent


def run(data,blender):
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    inputs=[data/'Workbench.blend',data/'Faults.blend']
    before=list(map(digest,inputs))
    trim=['--trim',str(HERE/'recipe.json')]
    tests=[
        ('A_Arc',[],None),
        ('B_Screen',[],None),
        ('B_Trim',trim,None),
        ('B_Trim',[],'texture.overlap'),
        ('B_Screen',['--light-res','128'],'lightmap.gap'),
        ('B_Screen',['--target','1024'],'texture.density'),
        ('B_Screen',['--uv1','Missing_Light'],'lightmap.missing_channel'),
        ('F_centimetre',[],'mesh.size'),
        ('F_welded_hard',[],'texture.hard_weld'),
        ('F_lightmap_stack',trim,'lightmap.overlap')]
    observations=[]
    with tempfile.TemporaryDirectory(prefix='p10-cli-') as tmp:
        for i,(name,extra,expected) in enumerate(tests):
            output=Path(tmp)/(str(i)+'.json')
            source=inputs[int(name.startswith('F_'))]
            sizes=['1.8','.28','2.34'] if name=='A_Arc' else ['1.8','.32','1.12']
            command=[sys.executable,'-B',str(HERE/'check_asset.py'),str(source),name,
                     '--size-m',*sizes,'--threads','2','--blender',blender,'--json-out',str(output),*extra]
            result=subprocess.run(command,capture_output=True,text=True)
            if result.returncode!=int(expected is not None) or not output.is_file():
                raise ValueError((name,result.returncode,result.stderr[-450:]))
            diag=json.loads(output.read_text(encoding='utf8'))['diagnostics']
            errors=sorted(e['scope']+'.'+e['code'] for e in diag['errors'])
            if (expected and expected not in errors) or (not expected and errors):
                raise ValueError((name,expected,errors))
            if name=='B_Trim' and not extra and diag['texture']['stats']['illegal_island_pairs']!=36:
                raise ValueError('Unique policy must not silently exempt reused geometry')
            observations.append(dict(object=name,options=['--trim','recipe.json'] if extra==trim else extra,
                                     expected=expected,return_code=result.returncode,observed=errors))
    if list(map(digest,inputs))!=before:
        raise ValueError('Input .blend bytes changed')
    return dict(status='PASS',native_reads=len(tests),source_bytes_unchanged=True,observations=observations)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results',type=Path)
    parser.add_argument('--blender',default='blender')
    opt=parser.parse_args()
    print(json.dumps(run(opt.results.resolve(),opt.blender),indent=2))
