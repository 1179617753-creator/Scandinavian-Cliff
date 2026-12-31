"""Read RGB samples near the projected mesh boundary. No write access to image files."""
from pathlib import Path
import argparse
import json
import sys
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
from measure import decode, luminance, save


def sample_layers(mask,radius):
    """0 background, 1 hidden body, 2 visible body, 3 hidden foot ring, 4 visible ring."""
    w,h=mask['res']
    seg=np.zeros((h,w),dtype=np.uint8)
    x,y=mask['center']
    r=mask['ppm']*radius
    a,b,s=mask['second']
    for j,l,k,part,status in mask['runs']:
        for i in range(l,k+1):
            assert not seg[j,i]
            clear=status==0 or (status==1 and ((i+.5-x)**2+(j+.5-y)**2<r*r or (i+.5-a)**2+(j+.5-b)**2<s*s))
            seg[j,i]=1+2*part+int(clear)
    return seg


def contrast(image,seg,name,offset):
    j,i=np.nonzero(seg==2)
    inner=[]
    outer=[]
    if j.size:
        assert j.min()>=offset and i.min()>=offset and j.max()+offset<seg.shape[0] and i.max()+offset<seg.shape[1]
    for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
        good=np.ones(i.shape,dtype=bool)
        for t in range(offset):
            good&=seg[j-t*dy,i-t*dx]==2
            good&=seg[j+(t+1)*dy,i+(t+1)*dx]==0
        inner.append(image[j[good]-(offset-1)*dy,i[good]-(offset-1)*dx])
        outer.append(image[j[good]+offset*dy,i[good]+offset*dx])
    a,b=[decode(np.concatenate(x,axis=0)) for x in (inner,outer)]
    dy=luminance(a)-luminance(b)
    rb=(a[:,0]-a[:,2])-(b[:,0]-b[:,2])
    def q(x,p=.5):
        return round(float(np.quantile(x,p)),7) if len(x) else None
    return dict(frame=name,offset=offset,separation_px=2*offset-1,pairs=len(dy),
                median_abs_y=q(abs(dy)),q10_abs_y=q(abs(dy),.1),q90_abs_y=q(abs(dy),.9),
                median_y_inside=q(luminance(a)),median_y_outside=q(luminance(b)),
                median_abs_red_minus_blue=q(abs(rb)),median_signed_red_minus_blue=q(rb))


def main(folder):
    d=folder/'data'
    masks=json.loads((d/'silhouette_masks.json').read_text(encoding='utf-8'))
    edges=[]
    checks=[]
    for key,mask in masks.items():
        with Image.open(folder/'views'/(key+'.png')) as f:
            assert f.mode=='RGB' and list(f.size)==mask['res']
            full=np.asarray(f)
        large=sample_layers(mask,.94)
        for k in (1,2,4):
            edges.append(contrast(full,large,key,k))
        if key not in ('K_O0','K_O45'):
            continue
        with Image.open(folder/'aperture'/(key+'_047.png')) as f:
            assert f.mode=='RGB' and list(f.size)==mask['res']
            image=np.asarray(f)
        small=sample_layers(mask,.47)
        for k in (1,2,4):
            edges.append(contrast(image,small,key+'_047',k))
        delta=np.abs(full.astype(np.int16)-image.astype(np.int16))
        x,y=mask['center']
        w,h=mask['res']
        j,i=np.ogrid[0:h,0:w]
        r=np.hypot(i+.5-x,j+.5-y)
        u,v=mask['ppm']*.47,mask['ppm']*.94
        # Regions overlap across different measurement families. Never sum these rows.
        for label,part in [('core',r<u-3),('annulus',(r>=u+3)&(r<v-3)),('outer',r>=v+3),
                           ('body_retained',(large==2)&(small==2)),
                           ('body_removed',(large==2)&(small==1)),
                           ('foot_removed',(large==4)&(small==3))]:
            samples=delta[part]
            peak=np.max(samples,axis=1)
            checks.append(dict(view=key,scope=label,n=len(samples),changed=int((peak>0).sum()),
                               mean_abs_code=round(float(samples.mean()),6),max_abs_code=int(peak.max())))
    assert len(edges)==99 and len(checks)==12
    save(d,'silhouette_contrast',edges)
    save(d,'aperture_pixels',checks)
    print('COLOR_EDGE_OK',len(edges),len(checks))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--results',required=True,type=Path)
    main(p.parse_args().results.resolve())
