"""Assemble a single fully offline HTML artifact with typed binary textures."""
from pathlib import Path
import json,zlib,base64,argparse
from PIL import Image

def build(root):
    root=Path(root);assets=Path(__file__).resolve().parent.parent/'assets'
    mapping={'uEffects':'effects','uLimits':'limits','uSurface':'surface','uSteel':'steel',
             'uEnamel':'enamel','uSteelN':'steel_n','uEnamelN':'enamel_n','uDetailN':'detail_n'}
    payload={}
    for key,f in mapping.items():
        with Image.open(root/'input'/(f+'.png')) as im:
            assert im.size==(768,512)
            data=im.convert('RGBA').tobytes()
        payload[key]=base64.b64encode(zlib.compress(data,7)).decode('ascii')
    def read(f):return (assets/f).read_text(encoding='utf8')
    html=read('workbench.html').replace('__SCRIPT__',read('workbench.js')).replace('__FRAGMENT__',read('surface.frag'))
    html=html.replace('__PAYLOAD__',json.dumps(payload,separators=(',',':')))
    dest=root/'proof'/'NorthQuay_07.html'
    dest.parent.mkdir(exist_ok=True);dest.write_text(html,encoding='utf8')
    print(dest.name,dest.stat().st_size,'bytes')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path);build(parser.parse_args().out)

