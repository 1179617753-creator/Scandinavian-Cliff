"""Dependency-free double-precision metric primitives, with distances in atlas pixels."""
import math


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def norm(a):
    return math.sqrt(dot(a,a))


def unit(a):
    n=norm(a)
    return tuple(x/n for x in a) if n>1e-14 else (0.,)*len(a)


def angle(a,b):
    x=dot(unit(a),unit(b))
    return math.degrees(math.acos(max(-1,min(1,x))))


def world(obj):
    M=obj['matrix']
    return [tuple(obj['unit_m']*dot(row,[*v,1]) for row in M[:3]) for v in obj['verts']]


def orient(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def ring(poly):
    return zip(poly,poly[1:]+poly[:1])


def intersection(t,s):
    """Return actual positive area, irrespective of winding. Shared edges have zero area."""
    if abs(orient(*s))<1e-12 or abs(orient(*t))<1e-12:
        return 0.
    polygon=list(t)
    if orient(*s)<0:
        s=s[::-1]
    for a,b in ring(s):
        clipped=[]
        for p,q in ring(polygon):
            u,v=orient(a,b,p),orient(a,b,q)
            if (u>=0)!=(v>=0):
                k=u/(u-v)
                clipped.append((p[0]+k*(q[0]-p[0]),p[1]+k*(q[1]-p[1])))
            if v>=0:
                clipped.append(q)
        polygon=clipped
        if len(polygon)<3:
            return 0.
    return .5*abs(sum(orient(polygon[0],polygon[i],polygon[i+1]) for i in range(1,len(polygon)-1)))


def bounds(points):
    xs,ys=zip(*points)
    return min(xs),min(ys),max(xs),max(ys)


def box_dist(a,b):
    return math.hypot(max(0,b[0]-a[2],a[0]-b[2]),max(0,b[1]-a[3],a[1]-b[3]))


def projection(p,a,b):
    d=sub(b,a)
    k=max(0,min(1,dot(sub(p,a),d)/max(1e-30,dot(d,d))))
    x=(a[0]+k*d[0],a[1]+k*d[1])
    return math.dist(p,x),x


def closest(ab,cd):
    """Gap and directed witness points between two closed 2D segments."""
    a,b=ab
    c,d=cd
    u,v=orient(c,d,a),orient(c,d,b)
    if u*v<0 and orient(a,b,c)*orient(a,b,d)<0:
        t=u/(u-v)
        p=(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]))
        return 0.,p,p
    options=[]
    for p in (a,b):
        dist,q=projection(p,c,d)
        options.append((dist,p,q))
    for p in (c,d):
        dist,q=projection(p,a,b)
        options.append((dist,q,p))
    return min(options)


def singular_metrics(p,uv):
    """Derivative in a physical orthonormal triangle basis; anisotropy separates shear from TD."""
    x,y=sub(p[1],p[0]),sub(p[2],p[0])
    a=norm(x)
    area=norm(cross(x,y))*.5
    pix=orient(*uv)*.5
    if min(a,area,abs(pix))<1e-12:
        return area,pix,0.,None,None,None,None
    b=dot(x,y)/a
    c=2*area/a
    u,v=sub(uv[1],uv[0]),sub(uv[2],uv[0])
    # [u v] @ inv([[a,b],[0,c]])
    aa,ca=u[0]/a,u[1]/a
    bb,dd=(v[0]-aa*b)/c,(v[1]-ca*b)/c
    tr=aa*aa+bb*bb+ca*ca+dd*dd
    det=abs(aa*dd-bb*ca)
    smax=math.sqrt((tr+math.sqrt(max(0.,tr*tr-4*det*det)))/2)
    smin=det/smax
    def corners(x):
        return [angle(sub(x[(i+1)%3],x[i]),sub(x[(i+2)%3],x[i])) for i in range(3)]
    deg=max(abs(i-j) for i,j in zip(corners(p),corners(uv)))
    return area,pix,math.sqrt(abs(pix)/area),smax/smin,deg,smin,smax


def weighted_quantile(values,quantile):
    ordered=sorted(values)
    total=quantile*sum(w for v,w in ordered)
    running=0.
    for v,w in ordered:
        running+=w
        if running>=total:
            return v
    return None


def self_check():
    # Analytic cases include touching AABBs, an edge crossing and subpixel slivers.
    a=((0,0),(4,0),(0,4))
    cases=[
        (a,a,8.),
        (a,a[::-1],8.),
        (a,((4,4),(0,4),(4,0)),0.),
        (a,((1,1),(2,1),(1,2)),.5),
        (a,((3.875,0),(5,0),(3.875,3)),.0078125),
        (a,((3,3),(3,4),(4,3)),0.),
        (a,((0,0),(1,1),(2,2)),0.)]
    for p,q,answer in cases:
        for left,right in ((p,q),(q,p)):
            if abs(intersection(left,right)-answer)>1e-9:
                raise AssertionError(('clip',left,right,answer))
    distances=[(((0,0),(1,0)),((1,1),(2,1)),1),
               (((0,0),(1,1)),((1,0),(0,1)),0),
               (((0,0),(4,0)),((1,0),(2,0)),0),
               (((0,0),(4,0)),((1,2),(2,3)),2),
               (((1,1),(1,1)),((2,2),(2,2)),math.sqrt(2))]
    for p,q,d in distances:
        if abs(closest(p,q)[0]-d)>1e-9:
            raise AssertionError(('distance',p,q,d))
    shape=((0,0,0),(1,0,0),(0,1,0))
    traits=singular_metrics(shape,((0,0),(1024,0),(0,256)))
    if abs(traits[2]-512)>1e-9 or abs(traits[3]-4)>1e-9 or traits[4]<30:
        raise AssertionError('constant-area anisotropic stretch')
    return dict(clip_ordered_cases=2*len(cases),segment_cases=len(distances),
                equal_area_stretch={'px_m':traits[2],'ratio':traits[3],'max_angle_deg':traits[4]})
