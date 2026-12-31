"""Run only in a new directory. Optional browser QA uses a disposable offline context."""
import argparse,sys,subprocess,json,platform,shutil
from importlib.metadata import version
from pathlib import Path
import generate,audit,build_web,plates
from time import monotonic

HERE=Path(__file__).resolve().parent
def execute(a):
    begin=monotonic()
    dest=a.out.resolve()
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise FileExistsError('Choose a new or empty output directory')
    blender=shutil.which(a.blender)
    if not blender:raise FileNotFoundError('Pass --blender with a Blender 4.3.2 executable path')
    if a.browser and not Path(a.browser).is_file():raise FileNotFoundError('Pass a valid Chromium executable')
    if a.threads<1:raise ValueError('--threads must be positive')
    if not a.skip_plates:
        plates.FONT=a.font;plates.font(22)
    dest.mkdir(parents=True,exist_ok=True)
    proof=dest/'proof';proof.mkdir()
    web=a.web or bool(a.browser)
    info={'python':platform.python_version(),'platform':platform.system(),'quick_studio':a.quick,
          'web_requested':web,'threads':a.threads,'python_packages':{k:version(k) for k in ['Pillow','numpy','scipy']}}
    if web:info['python_packages']['playwright']=version('playwright')
    generate.create(dest/'input')
    def background(script,job,extra):
        logfile=dest/(job+'.log')
        print('Running',job,flush=True)
        with logfile.open('w',encoding='utf8') as log:
            cmd=[blender,'-b','--factory-startup','-t',str(a.threads),'--python-exit-code','1',
                '--python',str(HERE/script),'--',*map(str,extra)]
            ret=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,cwd=dest)
        lines=logfile.read_text(errors='replace').splitlines()
        if ret.returncode:raise RuntimeError(job+' failed, see '+str(logfile)+'\n'+'\n'.join(lines[-15:]))
        return lines
    for stage in ['signals','pair','hero','reopen']:
        extra=[dest,'--stage',stage]
        if stage=='hero' and a.quick:extra+=['--width','840','--samples','6']
        background('render.py',stage,extra)
    audit.run(dest)
    build_web.build(dest)
    if web:
        import web_qa
        web_qa.run(dest,str(Path(a.browser).resolve()) if a.browser else None,blender,a.threads)
        lines=background('bind_mask.py','rebind',[proof/'NorthQuay_07.blend',proof/'web_stroke.png',dest/'updated.blend'])
        receipt=json.loads(next(s[len('REBIND_OK '):] for s in lines if s.startswith('REBIND_OK ')))
        (proof/'rebind.json').write_text(json.dumps(receipt,indent=2)+'\n')
    if not a.skip_plates:plates.make(dest,a.font)
    info['seconds']=round(monotonic()-begin,1)
    (proof/'environment.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Results in',proof,'after',info['seconds'],'seconds')
if __name__=='__main__':
    if not __debug__:sys.exit('Run without python -O so assertions stay active')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--blender',default='blender')
    p.add_argument('--threads',type=int,default=6)
    p.add_argument('--web',action='store_true',help='Run Chromium QA using an existing Playwright installation')
    p.add_argument('--browser',help='Use a specific Chromium executable, enables browser QA')
    p.add_argument('--quick',action='store_true',help='Use only 840 px and 6 spp for three studio frames')
    p.add_argument('--font',help='CJK font path for QA plates')
    p.add_argument('--skip-plates',action='store_true',help='Omit labels when a CJK font is unavailable')
    execute(p.parse_args())

