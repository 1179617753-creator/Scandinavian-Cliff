"""Optional independent check using GEOS's C API, graph traversal and NumPy SVD.
Inputs are raw Blender snapshots. audit.inspect is called only to obtain comparison targets.
No builder, output CSV or precomputed triangle coordinates are used as input to GEOS.
"""
import ctypes as ct
import ctypes.util
import itertools
import json
import math
from pathlib import Path
import sys

import numpy as np

from audit import CFG,inspect


def check(value,reason):
    if not value:
        raise AssertionError(reason)


class Geos:
    def __init__(self):
        name=ct.util.find_library('geos_c')
        if name is None:
            raise RuntimeError('Install a compatible GEOS C library before this optional check')
        self.lib=ct.CDLL(name)
        ptr=ct.c_void_p
        number=ct.POINTER(ct.c_double)

        def bind(symbol,result,*args):
            fn=getattr(self.lib,symbol)
            fn.argtypes=list(args)
            fn.restype=result
            return fn

        self.version=bind('GEOSversion',ct.c_char_p)().decode('ascii')
        self.ctx=bind('GEOS_init_r',ptr)()
        check(self.ctx,'GEOS initialization')
        self.close=bind('GEOS_finish_r',None,ptr)
        self.parse=bind('GEOSGeomFromWKT_r',ptr,ptr,ct.c_char_p)
        self.release=bind('GEOSGeom_destroy_r',None,ptr,ptr)
        self.intersection=bind('GEOSIntersection_r',ptr,ptr,ptr,ptr)
        self.area=bind('GEOSArea_r',ct.c_int,ptr,ptr,number)
        self.distance=bind('GEOSDistance_r',ct.c_int,ptr,ptr,ptr,number)

    def shape(self,points):
        coords=[f'{x:.17g} {y:.17g}' for x,y in points]
        if len(set(coords))==1:
            wkt='POINT ('+coords[0]+')'
        elif np.linalg.matrix_rank(points[1:]-points[0])<2:
            wkt='LINESTRING ('+', '.join(coords)+')'
        else:
            wkt='POLYGON (('+', '.join(coords+[coords[0]])+'))'
        g=self.parse(self.ctx,wkt.encode('ascii'))
        check(g,'parse error '+wkt)
        return g

    def measure(self,a,b):
        cut=self.intersection(self.ctx,a,b)
        check(cut,'GEOS intersection failed')
        area=ct.c_double()
        gap=ct.c_double()
        try:
            check(self.area(self.ctx,cut,ct.byref(area))==1,'GEOS area failed')
            check(self.distance(self.ctx,a,b,ct.byref(gap))==1,'GEOS distance failed')
        finally:
            self.release(self.ctx,cut)
        return area.value,gap.value


def discover(obj,uv,tolerance):
    # Construct edge keys from the polygons instead of using the serialized edge list.
    sides={}
    neighbors=[set() for f in obj['faces']]
    for face,ids in enumerate(obj['faces']):
        for a,b in zip(ids,ids[1:]+ids[:1]):
            p,q=obj['loops'][a],obj['loops'][b]
            if p>q:
                p,q,a,b=q,p,b,a
            edge=(p,q)
            pair=uv[[a,b]]
            if edge not in sides:
                sides[edge]=(face,pair)
                continue
            other,previous=sides.pop(edge)
            if np.linalg.norm(pair-previous,axis=1).max()<=tolerance:
                neighbors[face].add(other)
                neighbors[other].add(face)
    check(not sides,'open fixture')
    labels=[None]*len(neighbors)
    index=0
    for start in range(len(neighbors)):
        if labels[start] is not None:
            continue
        todo=[start]
        while todo:
            node=todo.pop()
            if labels[node] is not None:
                continue
            labels[node]=index
            todo.extend(neighbors[node])
        index+=1
    return labels


def verify(geos,obj,channel,ref):
    spec=CFG[channel]
    tolerance=CFG['controls']
    uv=np.asarray(obj['uv'][spec['name']],dtype=float)*spec['res']
    graph=discover(obj,uv,tolerance['position_tol_px'])
    label=obj['name']+' '+channel
    check(graph==ref['face_chart'],label+' chart assignment')
    raw=np.asarray(obj['tris'],dtype=int)
    charts=[graph[f] for f in raw[:,0]]
    uvtris=uv[raw[:,1:]]
    matrix=np.asarray(obj['matrix'],dtype=float)
    xyz=np.asarray(obj['verts'])@matrix[:3,:3].T + matrix[:3,3]
    xyztris=xyz[np.asarray(obj['loops'])[raw[:,1:]]]*obj['unit_m']
    # Least-squares map from R3 to R2, avoiding the checker's explicit 2D triangle basis.
    dp=xyztris[:,1:]-xyztris[:,:1]
    du=uvtris[:,1:]-uvtris[:,:1]
    s=np.linalg.svd(np.linalg.pinv(dp)@du,compute_uv=False)
    td=np.sqrt(np.prod(s,axis=1))
    density_error=0.
    ratio_rel_error=0.
    for i,t in enumerate(ref['triangles']):
        density_error=max(density_error,float(abs(t['px_m']-td[i])))
        if t['ratio'] is None:
            check(s[i,1]<1e-9,label+' unexpected rank')
        else:
            ratio_rel_error=max(ratio_rel_error,float(abs(t['ratio']*s[i,1]/s[i,0]-1)))
    check(density_error<1.e-6 and ratio_rel_error<1.e-6,label+' SVD mismatch')
    known={(h['i'],h['j']):h['px2'] for h in ref['hits']}
    gaps={}
    measured={}
    geometries=[]
    try:
        for tri in uvtris:
            geometries.append(geos.shape(tri))
        for i,j in itertools.combinations(range(len(geometries)),2):
            area,gap=geos.measure(geometries[i],geometries[j])
            if area>tolerance['overlap_tol_px2']:
                measured[i,j]=area
            if charts[i]!=charts[j]:
                pair=tuple(sorted((charts[i],charts[j])))
                gaps[pair]=min(gap,gaps.get(pair,math.inf))
    finally:
        for shape in geometries:
            geos.release(geos.ctx,shape)
    check(set(known)==set(measured),label+' different intersecting pairs '+str(set(known)^set(measured)))
    area_error=max((abs(known[k]-measured[k]) for k in known),default=0.)
    chart_error=max((abs(row['gap_px']-gaps[row['a'],row['b']]) for row in ref['gaps']),default=0.)
    check(len(gaps)==len(ref['gaps'])+ref['stats']['approved_island_pairs'],label+' chart pairs')
    check(area_error<1e-6 and chart_error<1e-6,label+' area or gap')
    return dict(object=obj['name'],channel=channel,triangles=len(raw),triangle_pairs=math.comb(len(raw),2),
                positive_area_pairs=len(known),nonexempt_chart_pairs=len(ref['gaps']),
                max_area_diff_px2=area_error,max_gap_diff_px=chart_error,max_td_diff_px_m=density_error,
                max_ratio_relative_diff=ratio_rel_error)


def run(data):
    load=lambda name:json.loads((data/(name+'.json')).read_text(encoding='utf8'))
    objects=load('reopened')['objects'] | load('fault_reopened')['objects']
    source=load('fault_recipe')
    geos=Geos()
    rows=[]
    try:
        for name,obj in objects.items():
            expected=inspect(obj,source[name]['source'] if name in source else name)
            for channel in ('texture','lightmap'):
                if CFG[channel]['name'] not in obj['uv']:
                    check(name=='F_lightmap_missing' and channel=='lightmap','unexpected missing UVs')
                    continue
                rows.append(verify(geos,obj,channel,expected[channel]))
    finally:
        geos.close(geos.ctx)
    check(len(rows)==37 and len(objects)==19,'expected three outputs, sixteen controls and one missing UV layer')
    totals={k:sum(row[k] for row in rows) for k in ('triangles','triangle_pairs','positive_area_pairs','nonexempt_chart_pairs')}
    maxima={k:max(row[k] for row in rows) for k in rows[0] if k.startswith('max_')}
    return dict(status='PASS',scope='reopened Blender snapshots, GEOS pair area and distance, graph connectivity, NumPy SVD',
                GEOS=geos.version,NumPy=np.__version__,objects=len(objects),channels=len(rows),
                missing_channel='F_lightmap_missing UV1 intentionally absent',totals=totals,maxima=maxima,details=rows)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,allow_nan=False))
