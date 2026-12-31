"""Compare the triangulated Blender FBX reimport to each original mesh, corner by corner."""
from pathlib import Path
import json
import math
from geometry import angle,dot,world
from topology import observations,channels
from audit import CFG
from report import load,require


def measure(source,received):
    # Each exported mesh is centred on its own origin. Fixture local axes have unit scale.
    a=source
    b=received
    expect=[a['loops'][i] for t in a['tris'] for i in t[1:]]
    require(b['order']==a['order'],'FBX UV order')
    require(b['loops']==expect and all(len(f)==3 for f in b['faces']),'triangle corner order changed')
    corners=[i for t in a['tris'] for i in t[1:]]
    require(len(a['verts'])==len(b['verts']),'vertex count')
    p=world(b)
    error=max(math.dist(x,y) for x,y in zip(a['verts'],p))
    dims=[max(v)-min(v) for v in zip(*p)]
    # Verify axes are orthonormal before using the same matrix for normal/tangent comparison.
    axes=[r[:3] for r in b['matrix'][:3]]
    require(all(abs(dot(u,v)-int(i==j))<1e-5 for i,u in enumerate(axes) for j,v in enumerate(axes)),
            'FBX scale or shear')
    def orient(v):
        return [dot(ax,v[:3]) for ax in axes]
    normal=max(angle(a['normals'][i],orient(b['normals'][j])) for j,i in enumerate(corners))
    tangent=max(angle(a['tangents'][i][:3],orient(b['tangents'][j])) for j,i in enumerate(corners))
    signs=sum(a['tangents'][i][3]!=b['tangents'][j][3] for j,i in enumerate(corners))
    sharp=lambda m:{tuple(sorted((x,y))) for x,y,seam,flag in m['edges'] if flag}
    require(sharp(a)==sharp(b),'FBX hard edges changed')
    require(error<1e-5 and max(normal,tangent)<.02 and signs==0,'FBX geometry or basis deviation')
    info={}
    for channel in ('texture','lightmap'):
        layer=CFG[channel]['name']
        res=CFG[channel]['res']
        drift=max(math.dist(a['uv'][layer][i],b['uv'][layer][j])*res for j,i in enumerate(corners))
        require(drift<.001,'FBX UV drift')
        def splits(m):
            _,edges=observations(m,CFG['controls'])
            coords=[(x*res,y*res) for x,y in m['uv'][layer]]
            cuts,_,members,_=channels(m,edges,coords,CFG['controls']['position_tol_px'])
            return {tuple(sorted(e['verts'])) for e in edges if cuts[e['id']]},len(members)
        sa,na=splits(a)
        sb,nb=splits(b)
        require(sa==sb and na==nb,'FBX cuts changed')
        info[layer]=dict(max_drift_px=drift,split_edges=len(sb),islands=nb)
    return dict(vertices=len(p),triangles=len(b['faces']),corners=len(corners),size_m=dims,
         max_position_error_m=error,max_normal_deg=normal,max_recomputed_tangent_deg=tangent,
         bitangent_sign_changes=signs,sharp_edges=len(sharp(b)),seam_flags_before=sum(e[2] for e in a['edges']),
         seam_flags_after=sum(e[2] for e in b['edges']),uv=info)


def verify(folder,emit=False):
    before=load(folder/'reopened.json')
    after=load(folder/'fbx_import.json')
    require(set(before['objects'])==set(after['objects']),'FBX object set')
    report=dict(scope='Blender to FBX to Blender only. UV0 tangents recomputed in Blender on readback.',
                blender=after['blender'],objects={})
    for k,a in before['objects'].items():
        blob=(folder/(k+'.fbx')).read_bytes()
        require(blob.startswith(b'Kaydara FBX Binary') and b'/workspace/' not in blob,'FBX file metadata')
        report['objects'][k]=dict(fbx_binary_version=int.from_bytes(blob[23:27],'little'),
                                  **measure(a,after['objects'][k]))
    output=folder/'transfer.json'
    if emit:
        with output.open('x',encoding='utf8') as f:
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
    else:
        require(load(output)==report,'FBX comparison changed')
    print('PASS FBX transport:',sum(q['corners'] for q in report['objects'].values()),'corners')


if __name__=='__main__':
    import sys
    verify(Path(sys.argv[1]),'--emit' in sys.argv)
