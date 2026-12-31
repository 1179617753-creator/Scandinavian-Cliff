"""Build islands from UV coincidence along shared mesh edges, never from UV proximity alone."""
from collections import defaultdict
import itertools
import math

from geometry import angle, cross, dot, norm, ring, sub, unit, world


def observations(obj, controls):
    points=world(obj)
    loops=obj['loops']
    faces=obj['faces']
    adjacency=defaultdict(list)
    numbers=[]
    for i,face in enumerate(faces):
        a,b,c=[points[loops[k]] for k in face[:3]]
        numbers.append(unit(cross(sub(b,a),sub(c,a))))
        for u,v in ring(face):
            adjacency[tuple(sorted((loops[u],loops[v])))].append((i,{loops[u]:u,loops[v]:v}))
    # Cofactor matrix maps object-space corner normals to world-space directions.
    axes=list(zip(*(row[:3] for row in obj['matrix'][:3])))
    cof=list(zip(cross(axes[1],axes[2]),cross(axes[2],axes[0]),cross(axes[0],axes[1])))
    normals=[unit([dot(r,n) for r in cof]) for n in obj['normals']]
    info=[]
    for i,(v,w,seam,sharp) in enumerate(obj['edges']):
        sides=adjacency[tuple(sorted((v,w)))]
        if len(sides)!=2:
            raise ValueError(f'edge {i} has {len(sides)} incident faces; this fixture requires a closed manifold')
        (a,u),(b,s)=sides
        pairs=[(u[j],s[j]) for j in (v,w)]
        split=max(angle(normals[r],normals[t]) for r,t in pairs)
        info.append(dict(id=i,verts=[v,w],faces=[a,b],pairs=pairs,seam=seam,sharp=sharp,
                         dihedral_deg=angle(numbers[a],numbers[b]),normal_delta_deg=split,
                         split=split>controls['normal_split_deg']))
    return points,info


def channels(obj,edges,coords,eps):
    parent=list(range(len(obj['faces'])))
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    cuts={}
    for e in edges:
        a,b=e['faces']
        mismatch=max(math.dist(coords[x],coords[y]) for x,y in e['pairs'])
        cuts[e['id']]=mismatch>eps
        if mismatch<=eps:
            pa,pb=root(a),root(b)
            parent[max(pa,pb)]=min(pa,pb)
    roots=[root(i) for i in range(len(parent))]
    index={x:i for i,x in enumerate(sorted(set(roots)))}
    chart=[index[x] for x in roots]
    members=defaultdict(list)
    for f,c in enumerate(chart):
        members[c].append(f)
    boundaries=defaultdict(list)
    for e in edges:
        if cuts[e['id']]:
            for side,f in enumerate(e['faces']):
                boundaries[chart[f]].append(tuple(coords[pair[side]] for pair in e['pairs']))
    return cuts,chart,dict(members),dict(boundaries)


def stack_groups(groups,obj,points,coords,chart,members,eps):
    """Fail closed unless every declared copy is translated congruent and matches a fixed ordered slot."""
    allow={}
    problems=[]
    canonical={}
    for g in groups:
        label=g['label']
        fs=g['faces']
        x,y=g['origin_px']
        w,h=g['size_px']
        reference=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
        first=None
        valid=True
        for f in fs:
            if f<0 or f>=len(chart) or len(members[chart[f]])!=1 or chart[f] in canonical:
                valid=False
                continue
            corners=obj['faces'][f]
            shape=[points[obj['loops'][i]] for i in corners]
            offsets=[sub(q,shape[0]) for q in shape]
            if first is None:
                first=offsets
            if (len(corners)!=4 or max(math.dist(p,q) for p,q in zip(offsets,first))>1e-5 or
                    max(math.dist(coords[i],q) for i,q in zip(corners,reference))>eps):
                valid=False
        if not valid or len(set(fs))!=len(fs):
            problems.append(label)
            continue
        ids=[chart[f] for f in fs]
        for c in ids:
            canonical[c]=ids[0]
        for a,b in itertools.combinations(ids,2):
            allow[tuple(sorted((a,b)))]=label
    return allow,canonical,problems


def basis_errors(obj):
    n=obj['normals']
    t=obj['tangents']
    if len(t)!=len(obj['loops']) or len(n)!=len(t):
        return [-1]
    return [i for i,(a,b) in enumerate(zip(n,t))
            if abs(norm(a)-1)>1e-4 or abs(norm(b[:3])-1)>1e-4 or abs(abs(b[3])-1)>1e-4
            or abs(dot(a,b[:3]))>1e-4]
