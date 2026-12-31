"""Recheck the delivery with Python, NumPy and Pillow. No Blender, browser or network required."""
import argparse,base64,csv,hashlib,io,json,re,sys,zipfile,zlib
from pathlib import Path
import numpy as np
from PIL import Image

def digest(f):
    hasher=hashlib.sha256()
    with f.open('rb') as handle:
        for chunk in iter(lambda:handle.read(1024*1024),b''):hasher.update(chunk)
    return hasher.hexdigest()
def sample_exr(path):
    """Read ONLY this pack's 768x512, RGB32F, increasing-scanline, ZIP16 receipt."""
    import struct
    blob=path.read_bytes()
    assert struct.unpack_from('<II',blob)==(20000630,2)
    i=8;header={}
    while blob[i]:
        j=blob.index(0,i);q=blob.index(0,j+1)
        size=struct.unpack_from('<I',blob,q+1)[0]
        header[blob[i:j].decode('ascii')]=blob[q+5:q+5+size]
        i=q+5+size
    assert struct.unpack('<iiii',header['dataWindow'])==(0,0,767,511)
    assert header['compression']==bytes([3]) and header['lineOrder']==bytes([0])
    channels=header['channels']
    assert [channels[j:j+2] for j in [0,18,36]]==[b'B\0',b'G\0',b'R\0']
    assert all(struct.unpack_from('<I',channels,t+2)[0]==2 for t in [0,18,36])
    offsets=struct.unpack_from('<32Q',blob,i+1)
    img=np.empty((512,768,3),dtype='float32')
    expected=16*3*768*4
    for index,p in enumerate(offsets):
        y,n=struct.unpack_from('<iI',blob,p)
        assert y==index*16 and 0<n<=expected
        buf=blob[p+8:p+8+n]
        if n<expected:
            dec=zlib.decompressobj()
            decoded=dec.decompress(buf,expected+1)
            assert dec.eof and len(decoded)==expected
            # Undo the byte predictor, then alternate the two deinterleaved halves.
            d=np.frombuffer(decoded,dtype=np.uint8).astype(np.int32)
            d[1:]-=128
            restored=np.cumsum(d,dtype=np.int32).astype('uint8')
            buf=restored.reshape(2,-1).T.copy()
        bands=np.frombuffer(buf,dtype='<f4').reshape(16,3,768)
        img[y:y+16]=bands[:,::-1,:].transpose(0,2,1)
    assert np.isfinite(img).all()
    return img

def confirm(root):
    root=Path(root).resolve()
    results=root/'Results'
    lines=(root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
    paths=set()
    for line in lines:
        expected,rel=line.split('  ',1)
        f=(root/rel).resolve()
        assert f.is_relative_to(root) and not f.is_symlink() and f.is_file() and rel not in paths,rel
        assert digest(f)==expected,rel
        assert f.stat().st_size<5_000_000_000,rel
        paths.add(rel)
    assert len(paths)>20
    js=lambda k:json.loads((results/(k+'.json')).read_text(encoding='utf8'))
    a=js('audit');b=js('web_qa');env=js('render')
    assert not a['failed'] and not b['failed']
    assert env['render']=='CYCLES' and env['device']=='CPU'
    checks=list(csv.DictReader((results/'checks.csv').read_text().splitlines()))
    assert len(checks)==a['total_checks'] and all(r['passed']=='True' for r in checks)
    assert b['total']==len(b['checks']) and all(r[1] for r in b['checks'])
    src=list(csv.DictReader((root/'Sources.csv').read_text(encoding='utf8').splitlines()))
    assert len({r['id'] for r in src})==len(src) and all(r['url'].startswith('https://') for r in src)
    assert js('reopen')['all_bytes_match'] and js('reopen')['all_paths_relative']
    assert js('rebind')['byte_equal']
    data=results/'data'
    read=lambda k:np.asarray(Image.open(data/(k+'.png')))
    raw=read('effects');edit=read('edited');sel=read('selection')>0;limit=read('limits')
    assert raw.shape==(512,768,4)
    assert np.array_equal(raw[~sel],edit[~sel]) and np.array_equal(raw[...,:3],edit[...,:3])
    assert np.count_nonzero(raw!=edit)==a['metrics']['edited_mask_bytes']
    x0,y0,x1,y1=b['metrics']['selection_bounds']
    web=np.asarray(Image.open(results/'web_stroke.png'))
    active=np.zeros(raw.shape[:2],dtype=bool);active[y0:y1,x0:x1]=True
    assert np.array_equal(raw[~active],web[~active]) and np.array_equal(raw[...,:3],web[...,:3])
    assert np.count_nonzero(raw!=web)==b['metrics']['stroke_changed_bytes']
    assert sum(m['guard']+m['badInside'] for m in b['metrics']['mips'])==0
    assert max(m['spill'] for m in b['metrics']['mips'])>0
    html=(results/'NorthQuay_07.html').read_text(encoding='utf8')
    payload=json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',html).group(1))
    for k,arr in [('uEffects',raw),('uLimits',limit),('uSurface',read('surface'))]:
        assert zlib.decompress(base64.b64decode(payload[k]))==arr.tobytes()
    with zipfile.ZipFile(results/'NorthQuay_PBR.zip') as z:
        assert z.testzip() is None
        png=lambda f:np.asarray(Image.open(io.BytesIO(z.read(f+'.png'))))
        gl=png('Normal_GL');dx=png('Normal_DX');orm=png('ORM_linear');height=png('Relief_U16')
        assert np.array_equal(gl[...,1],255-dx[...,1]) and np.array_equal(gl[...,[0,2]],dx[...,[0,2]])
        assert np.all(orm[...,0]==255) and height.max()>32768 and np.array_equal(raw,png('Effects_RGBA8'))
    smp=np.load(data/'aov_samples.npz',allow_pickle=False);idx=smp['index']
    assert tuple(smp['dims'])==raw.shape[:2] and len(np.unique(idx))==len(idx)
    take=lambda x:x.reshape((-1,x.shape[-1]))[idx]
    assert np.array_equal(np.rint(255*smp['raw']).astype('uint8'),take(raw))
    native=sample_exr(data/'local_RMH.exr')
    assert np.array_equal(take(native),smp['local_RMH'])
    assert np.max(np.abs(np.rint(native[...,:2]*255)-orm[...,1:]))<=1
    assert np.max(np.abs(np.rint(np.clip(native[...,2]/.26,0,1)*65535)-height))<=1
    # All texels, independent calculation from original 8-bit inputs.
    r,g,blue,a8=np.moveaxis(raw/255.,-1,0)
    e,c,s,v=np.moveaxis(limit/255.,-1,0)
    h0,h1,r0,r1=np.moveaxis(read('surface')/255.,-1,0)
    shifted=np.clip((h1-h0)/.30,-1,1)
    t=np.clip(.5+(r-.5+.26*shifted)/.4,0,1)
    coat=t*t*(3-2*t)*(1-g*e*c); stain=blue*s
    dry=(r0*(1-coat)+r1*coat)*(1-stain)+.84*stain
    predicted=np.dstack([dry*(1-a8*v)+.125*a8*v,(1-coat)*(1-stain),.20*h0*(1-coat)+(.20*h1+.06)*coat])
    assert np.max(np.abs(native-predicted))<2e-6
    wet=(take(raw)[:,3]/255)*(take(limit)[:,3]/255)
    assert np.count_nonzero((raw[...,3]>0)&(limit[...,3]>0))==a['metrics']['n_wet']
    for k in ['BC','RMH','NTS','Image']:
        assert np.array_equal(smp['local_'+k][wet==0],smp['dry_'+k][wet==0]),k
    assert np.array_equal(smp['local_BC'],smp['dry_BC'])
    assert np.array_equal(smp['local_RMH'][:,1:],smp['dry_RMH'][:,1:])
    target=smp['dry_RMH'][:,0]*(1-wet)+.125*wet
    assert np.max(np.abs(target-smp['local_RMH'][:,0]))<2e-6
    assert np.max(np.abs(np.rint(255*smp['local_RMH'][:,:2])-take(orm)[:,1:]))<=1
    assert np.max(np.abs(np.rint(255*smp['local_NTS'])-take(gl)))<=1
    assert np.max(np.abs(np.rint(65535*smp['local_RMH'][:,2]/.26)-height.ravel()[idx]))<=1
    assert np.max(np.abs(np.linalg.norm(2*smp['local_NTS']-1,axis=1)-1))<2e-6
    for f in results.rglob('*.png'):
        with Image.open(f) as im:im.verify()
    for f in results.rglob('*.jpg'):
        with Image.open(f) as im:im.load()
    print('Verified',len(paths),'file hashes,',len(idx),'native samples,',len(src),'source records,',
        a['total_checks'],'Cycles checks and',b['total'],'browser/replay checks.')
    print('Checked all',native.shape[0]*native.shape[1],'linear RMH pixels from EXR. No renderer was launched.')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without python -O')
    p=argparse.ArgumentParser()
    p.add_argument('package',nargs='?',type=Path,default=Path(__file__).resolve().parents[2])
    confirm(p.parse_args().package)

