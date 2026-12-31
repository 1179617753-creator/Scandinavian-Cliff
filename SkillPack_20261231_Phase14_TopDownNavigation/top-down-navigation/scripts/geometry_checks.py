"""Independent geometry checks. None of these functions perform pathfinding."""
import math

def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def sight_hits(mesh,start=(4,21,1.4),end=(28,21,1.4)):
    """Two-sided finite ray against the nominated visibility triangles."""
    d=sub(end,start); hits=[]
    for name,a,b,c in mesh.triangles():
        ab,ac=sub(b,a),sub(c,a)
        p=cross(d,ac); det=dot(ab,p)
        if abs(det)<1e-10:continue
        delta=sub(start,a);q=cross(delta,ab)
        u=dot(delta,p)/det;v=dot(d,q)/det;t=dot(ac,q)/det
        if min(u,v,1-u-v)>=-1e-8 and 0<t<1:hits.append((round(t*math.dist(start,end),6),name))
    return sorted(set(hits))

def point_segment(p,a,b):
    ab=sub(b,a)
    t=0 if not dot(ab,ab) else max(0,min(1,dot(sub(p,a),ab)/dot(ab,ab)))
    return math.dist(p,tuple(x+t*y for x,y in zip(a,ab)))

def segment_distance(a,b,c,d):
    """Analytic minimum between two 2D segments, including crossing and collinear."""
    def det(u,v):return u[0]*v[1]-u[1]*v[0]
    ab,cd=sub(b,a),sub(d,c)
    den=det(ab,cd)
    if abs(den)>1e-12:
        t,s=det(sub(c,a),cd)/den,det(sub(c,a),ab)/den
        if 0<=t<=1 and 0<=s<=1:return 0.
    return min(point_segment(a,c,d),point_segment(b,c,d),point_segment(c,a,b),point_segment(d,a,b))

def wall_distance(path,box):
    x0,y0,x1,y1=box
    if any(x0<=p[0]<=x1 and y0<=p[1]<=y1 for p in path):return 0.
    v=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
    return min(segment_distance(a[:2],b[:2],c,d) for a,b in zip(path,path[1:]) for c,d in zip(v,v[1:]))

def elbow_check(path,cs,phase,radius):
    off=cs/1000*phase;box=(.4,2.7+off,5.3+off,7.6)
    inner=wall_distance(path,box)
    outer=min(min(x-.4,y-.4,7.6-x,7.6-y)for x,y,*_ in path)
    return dict(wall_m=round(inner,6),outer_m=round(outer,6),radius_m=radius,
                margin_m=round(min(inner,outer)-radius,6),
                straight_chord_margin_m=round(wall_distance([path[0],path[-1]],box)-radius,6))

def capsule_gate(mesh,kind,agent,foot_z=0):
    """Exact centre-line capsule test against the YZ opening of an X-extruded solid.
    Excludes the supporting floor. No dynamic movement, gravity or controller."""
    radius,height=agent[0]/1000,agent[1]/1000
    cy={"door":2.5,"slit":7.5,"arch":12.5}[kind]
    low=(cy,foot_z+radius);high=(cy,foot_z+height-radius)
    candidates=[]
    for name,v,_ in mesh.blocks:
        if not name.startswith(kind+"_") or name.endswith("_floor"):continue
        # Cross-section at the X minimum. All test solids are constant along X.
        shape=[v[i][1:] for i in [0,3,7,4,0]]
        for c,d in zip(shape,shape[1:]):
            candidates.append((segment_distance(low,high,c,d)-radius,name))
    margin,nearest=min(candidates)
    return round(margin,6),nearest

def transition(samples):
    """Identify the only declared continuous strips between ground and deck."""
    sections=set()
    for x,y,z,action in samples:
        if not .65<z<2.65:continue
        if action:sections.add("action")
        elif 3.95<x<8.05 and 5.8<y<12.6:sections.add("west")
        elif 23.95<x<28.05 and 5.8<y<12.6:sections.add("east")
        else:sections.add("outside")
    return "+".join(sorted(sections)) or "none"

def support(mesh,samples):
    """XY intersection of each sample with top triangles; report the closest Z.
    This measures correspondence, not collision-free capsule motion."""
    tops=[]
    for name,a,b,c in mesh.triangles():
        norm=cross(sub(b,a),sub(c,a))
        if norm[2]<=1e-8:continue
        tops.append((a,b,c,norm[2],min(a[0],b[0],c[0]),max(a[0],b[0],c[0]),min(a[1],b[1],c[1]),max(a[1],b[1],c[1])))
    gaps=0;errors=[];off=0
    for x,y,z,is_action in samples:
        if is_action:off+=1;continue
        candidates=[]
        for a,b,c,det,xmin,xmax,ymin,ymax in tops:
            if x<xmin-1e-5 or x>xmax+1e-5 or y<ymin-1e-5 or y>ymax+1e-5:continue
            u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/det
            v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/det
            if min(u,v,1-u-v)>=-1e-5:
                candidates.append(abs(z-(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))))
        if not candidates:gaps+=1
        else:errors.append(min(candidates))
    return dict(offmesh_samples=off,unsupported_xy=gaps,
                max_surface_delta_z_m=round(max(errors),6) if errors else None,
                mean_surface_delta_z_m=round(sum(errors)/len(errors),6) if errors else None)

