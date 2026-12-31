"""Offline inspection page made from the actual bind vertices and measured Blender poses."""
from pathlib import Path
import base64,json,sys
import numpy as np
from glb import Asset

def pack(data,dtype='<f4'):
    return base64.b64encode(np.array(data,dtype=dtype).tobytes()).decode('ascii')
def read(p): return json.loads(p.read_text(encoding='utf8'))
def build(results,dest):
    root=results/'telemetry'
    report=read(results/'report'/'audit.json')
    summary={r['asset']:r for r in report['native']}
    payload={}
    for tag in 'AB':
        meta=read(root/(tag+'.json'))
        m=Asset(results/'GLB'/(tag+'_Walk_RM.glb')).geometry()
        with np.load(root/(tag+'_rest.npz')) as r:
            V,W=r['V'],r['W']
        if (W>0).sum(axis=1).max()>2: raise ValueError('Two-weight fixture required')
        pair=np.argsort(-W,axis=1)[:,:2]
        weights=np.take_along_axis(W,pair,axis=1)
        mat=np.concatenate([np.full(len(m.raw(p['indices']))//3,p['material']) for p in m.prims])
        B=np.array([meta['bones'][r]['bind'] for r in meta['roles']])
        lengths=np.array([meta['bones'][r]['length'] for r in meta['roles']])
        rig=dict(positions=pack(V),joints=pack(pair,'u1'),weights=pack(weights),tri=pack(m.gid[m.tris],'<u2'),
                 materials=pack(mat,'u1'),stride=meta['params']['stride'],clips={})
        for clip in list(meta['actions'])+['Rest']+(['NEG_PelvisTravel'] if tag=='B' else []):
            name='Walk_RM' if clip=='NEG_PelvisTravel' else clip
            if clip=='Rest':
                J=B[None]; stats=None
            else:
                with np.load(root/(tag+'_'+name+'.npz')) as r: J=r['joints']
                stats=summary[tag+'_'+name].copy()
                if clip=='NEG_PelvisTravel':
                    lab=read(root/'negative_lab.json')
                    J[:,0]=B[0]
                    stats['root_travel_m']=lab['altered']['local_distance_m']
            D=J@np.linalg.inv(B)
            start=J[:,:,:3,3]; end=start+J[:,:,:3,1]*lengths[None,:,None]
            markers=np.stack((start,end),axis=2)
            rig['clips'][clip]=dict(D=pack(D[:,:,:3,:]),lines=pack(markers),stats=stats)
        payload[tag]=rig
    template=Path(__file__).with_name('inspector_template.txt').read_text(encoding='utf8')
    if template.count('/*MOSS_DATA*/')!=1: raise ValueError('Missing payload marker')
    with dest.open('x',encoding='utf8') as f:
        f.write(template.replace('/*MOSS_DATA*/',json.dumps(payload,separators=(',',':'),allow_nan=False)))
    print('Wrote offline viewer',dest.name,dest.stat().st_size,'bytes')

if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]))
