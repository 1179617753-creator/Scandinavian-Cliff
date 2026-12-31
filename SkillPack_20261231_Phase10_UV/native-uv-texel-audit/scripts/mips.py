"""Probe mip filtering with diagnostic colours derived from the reread Blender UVs."""
from pathlib import Path
import csv
import json
import sys

import numpy as np
from scipy.ndimage import binary_erosion,distance_transform_edt

from audit import inspect
from egl_probe import Probe


def raster(channel):
    # Texel centres, bottom row first; ownership must agree with the approved representatives.
    res=channel['stats']['res']
    owners=np.zeros((res,res),dtype=np.uint16)
    canonical={q['id']:q['owner'] for q in channel['islands']}
    for tri in channel['triangles']:
        if tri['signed_px2']<=0:
            raise ValueError('Probe requires an accepted positive UV layout')
        k=canonical[tri['island']]+1
        poly=tri['points']
        xs,ys=zip(*poly)
        x0,x1=int(min(xs)),min(int(max(xs))+1,res)
        y0,y1=int(min(ys)),min(int(max(ys))+1,res)
        x=np.arange(x0,x1,dtype='float64')[None,:]+.5
        y=np.arange(y0,y1,dtype='float64')[:,None]+.5
        inside=np.ones((y1-y0,x1-x0),dtype=bool)
        for a,b in zip(poly,poly[1:]+poly[:1]):
            inside&=(b[0]-a[0])*(y-a[1])>=(b[1]-a[1])*(x-a[0])-1e-10
        view=owners[y0:y1,x0:x1]
        if ((view!=0)&(view!=k)&inside).any():
            raise ValueError('Discrete ownership conflict')
        view[inside]=k
    return owners,canonical


def probe_layout(gpu,name,obj):
    result=inspect(obj)
    if not result['pass']:
        raise ValueError(name+' failed the geometry audit')
    chan=result['texture']
    stats=chan['stats']
    owners,canonical=raster(chan)
    # Distance is Euclidean between discrete centres; 0 means the island itself.
    dist,idx=distance_transform_edt(owners==0,return_indices=True)
    nearest=owners[tuple(idx)]
    del idx
    row=stats['closest']
    a,b=canonical[row['a']],canonical[row['b']]
    records=[]
    for target in (a,b):
        mask=owners==target+1
        ys,xs=np.where(mask & ~binary_erosion(mask))
        coords=np.column_stack((xs+.5,ys+.5))/stats['res']
        for pad in (0,8,12,'full'):
            labels=nearest if pad=='full' else np.where(dist<=pad,nearest,0)
            # Pure red = desired chart. Green = a different chart. Blue = unfilled space.
            palette=np.tile(np.array([0,255,0,255],dtype=np.uint8),(len(chan['islands'])+1,1))
            palette[0]=[0,0,255,255]
            palette[target+1]=[255,0,0,255]
            samples=gpu.samples(palette[labels],coords)
            if not (samples[0,:,0]==255).all():
                raise RuntimeError('LOD 0 failed ownership calibration')
            for i,c in enumerate(samples):
                loss=255-c[:,0]
                peak=int(np.argmax(loss))
                records.append(dict(asset=name,target=target,fill_px=pad,lod=i/2,
                        samples=len(c),affected_gt_1=int((loss>1).sum()),
                        mean_loss=float(loss.mean()/255),max_loss=int(loss.max())/255,
                        max_other=int(c[:,1].max())/255,max_empty=int(c[:,2].max())/255,
                        worst_x=int(xs[peak]),worst_y=int(ys[peak])))
    stats=dict(distinct_centres=int(np.count_nonzero(owners)),area_estimate_px2=stats['distinct_pct']*.01*stats['res']**2,
               closest_chart_ids=[a,b],nonempty_chart_owners=len(np.unique(owners))-1,
               sample_count_per_lod=sum(t['samples'] for t in records if t['fill_px']==0 and t['lod']==0))
    return records,stats


def test(out):
    scene=json.loads((out/'reopened.json').read_text(encoding='utf8'))
    gpu=Probe()
    try:
        print(gpu.device,flush=True)
        control=np.zeros((2048,2048,4),dtype=np.uint8)
        control[:,:1024,0]=255
        control[:,1024:,1]=255
        control[:,:,3]=255
        measured=gpu.samples(control,[(1023.5/2048,.5),(1024.5/2048,.5)])
        if measured[0].tolist()!=[[255,0,0,255],[0,255,0,255]] or measured[2,0,1] not in (63,64):
            raise RuntimeError('Sampler calibration failed')
        meta=dict(renderer=gpu.device,calibration_lod0_05_1=measured[:3].tolist(),
                  options=['RGBA8','glGenerateMipmap','GL_LINEAR_MIPMAP_LINEAR','CLAMP_TO_EDGE',
                           'textureLod(0..7 step 0.5)','no dither','read pixels RGBA8'],
                  method='orthogonal four-neighbour inside boundary, both closest canonical islands',
                  limit='software renderer; no physical GPU, UE, BC compression, anisotropic filter or streamed mip claim',
                  assets={})
        records=[]
        for name,obj in scene['objects'].items():
            rows,meta['assets'][name]=probe_layout(gpu,name,obj)
            records.extend(rows)
            print(name,meta['assets'][name],flush=True)
    finally:
        gpu.close()
    if not any(r['fill_px']==0 and r['lod']==3 and r['max_empty']>.05 for r in records):
        raise RuntimeError('Negative control did not bleed')
    with (out/'gles.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)
    (out/'gles.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    test(Path(sys.argv[1]))
