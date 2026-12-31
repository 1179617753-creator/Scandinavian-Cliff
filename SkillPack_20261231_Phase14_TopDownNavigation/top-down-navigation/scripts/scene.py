"""Original metric collision fixtures for Tidal Archive. X,Y horizontal, Z up."""
import math
from pathlib import Path

# Millimetres keep the voxel conversions independent of binary float rounding.
# Radius, full height, limiting angle in degrees, maximum climb.
AGENTS = {
    "standard": (300,1800,35,250), "wide": (550,1800,35,250),
    "tall": (300,2300,35,250), "gentle": (300,1800,20,250),
    "shortstep": (300,1800,35,150), "borderline": (300,1800,35,120), "limited": (300,1800,20,120),
    "small": (150,1300,40,250), "service": (500,2100,20,120),
}
GATES = {"A":(20.,19.,20.50,23.),"B":(20.,27.,20.50,30.)}
MAIN = {
    "under": ((16,7.5,0),(16,18,0)),
    "over": ((6,14.4,3.2),(26,14.4,3.2)),
    "same_xy": ((16,14.4,0),(16,14.4,3.2)),
    "reverse_xy": ((16,14.4,3.2),(16,14.4,0)),
    "west": ((6,4,0),(6,14.4,3.2)),
    "east": ((26,4,0),(26,14.4,3.2)),
    "remote": ((6,4,0),(26,4,0)),
    "market": ((4,21,0),(28,21,0)),
    "gate_A": ((18.5,21,0),(22.5,21,0)),
    "lift_down": ((21.6,9.15,5),(21.6,14.4,3.2)),
    "lift_up": ((21.6,14.4,3.2),(21.6,9.15,5)),
    "door": ((35,2.5,0),(45,2.5,0)),
    "slit": ((35,7.5,0),(45,7.5,0)),
    "arch": ((35,12.5,0),(45,12.5,0)),
    "void": ((35,17.5,0),(45,17.5,0)),
    "stairs": ((35,22.5,0),(45,22.5,1.6)),
    "ramp": ((35,27.5,0),(45,27.5,1.6)),
}

class Geometry:
    def __init__(self):
        self.blocks=[]
    def block(self, name,x0,x1,y0,y1,z0,z1):
        """Closed hexahedron. Heights are constants or SW, SE, NE, NW tuples."""
        assert x1>x0 and y1>y0
        v=[]
        for z in (z0,z1):
            zz=z if isinstance(z,tuple) else (z,z,z,z)
            v.extend((x,y,float(h)) for (x,y),h in zip([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],zz))
        assert all(v[j][2]<v[j+4][2] for j in range(4))
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.blocks.append((name,v,faces))
    def triangles(self):
        for name,v,faces in self.blocks:
            for a,b,c,d in faces:
                yield name,v[a],v[b],v[c]
                yield name,v[a],v[c],v[d]
    def save(self,path):
        with Path(path).open("w",encoding="ascii",newline="\n") as f:
            f.write("# Phase14 Tidal Archive | metres, Z up | original collision fixture\n")
            for j,(name,v,faces) in enumerate(self.blocks):
                f.write(f"g {name}\n")
                for p in v:f.write("v %.8f %.8f %.8f\n"%p)
                for a,b,c,d in faces:
                    for tri in ((a,b,c),(a,c,d)):
                        f.write("f %d %d %d\n"%tuple(8*j+1+i for i in tri))

def archive(stairs=True,ramp=True,doors=""):
    g=Geometry()
    for name,x0,x1,y0,y1 in [
        ("south",2,30,2,6),("underpass",14,18,6,19),
        ("market",2,30,19,23),("west_turn",2,6,23,27),
        ("east_turn",26,30,23,27),("promenade",2,30,27,30)]:
        g.block(name,x0,x1,y0,y1,-.45,0)
    g.block("deck",4,28,12.4,16.4,2.8,3.2)
    for i,x in enumerate([4.4,12.2,19.,26.4]):
        g.block(f"pier_{i}",x,x+1.2,13.2,15.6,-.5,2.8)
    if stairs:
        for i in range(16):
            g.block(f"west_riser_{i:02}",4,8,6+i*.4,6+(i+1)*.4,-.4,(i+1)*.2)
    if ramp:
        g.block("east_ramp",24,28,6,12.4,-.4,(0,0,3.2,3.2))
    g.block("loft",19.6,23.5,8.2,10.8,4.6,5)
    g.block("loft_support",20.3,22.8,8.8,10.2,-.5,4.6)
    for label in doors:
        x0,y0,x1,y1=GATES[label]
        g.block("gate_"+label,x0,x1,y0,y1,0,2.8)
    # Isolated channels separate eligibility from detour selection.
    for j,(name,width) in enumerate((("door",.90),("slit",.45),("arch",1.60))):
        y=2.5+j*5
        g.block(name+"_floor",33,47,y-1.5,y+1.5,-.4,0)
        g.block(name+"_left",39,40,y-1.5,y-width/2,0,3)
        g.block(name+"_right",39,40,y+width/2,y+1.5,0,3)
        if name=="arch":
            def lintel(a):return 1.5+.64*math.sqrt(max(0,1-(a/.8)**2))
            for i in range(16):
                a,b=-.8+.1*i,-.8+.1*(i+1)
                ha,hb=lintel(a),lintel(b)
                g.block(f"arch_segment_{i:02}",39,40,y+a,y+b,(ha,ha,hb,hb),3)
        else:g.block(name+"_head",39,40,y-width/2,y+width/2,2.65,3)
    g.block("gap_left",33,39.2,16,19,-.4,0)
    g.block("gap_right",40,47,16,19,-.4,0)
    for y,name in ((22.5,"test_stair"),(27.5,"test_ramp")):
        g.block(name+"_low",33,38.4,y-1.5,y+1.5,-.4,0)
        g.block(name+"_high",41.6,47,y-1.5,y+1.5,-.4,1.6)
        if y<25:
            for j in range(8):
                g.block(f"test_riser_{j:02}",38.4+j*.4,38.4+(j+1)*.4,y-1.5,y+1.5,-.4,(j+1)*.2)
        else:g.block(name,38.4,41.6,y-1.5,y+1.5,-.4,(0,1.6,1.6,0))
    return g

def coupon(kind,value,cs,ch,phase):
    """One transition per mesh. phase shifts only the dimension being measured."""
    g=Geometry()
    xy=phase*cs/1000
    z=phase*ch/1000 if kind in ("height","step") else 0.
    y=4+xy if kind=="width" else 4.
    rise=0.
    if kind=="corner":
        g.block("floor",.4,7.6,.4,7.6,-.35,0)
        g.block("elbow",.4,5.30+xy,2.7+xy,7.6,0,3.0)
        return g,((1.5,1.5,0),(6.5,6.5,0))
    if kind in ("width","height"):
        g.block("floor",.1,7.9,2,6,-.35,z)
        if kind=="width":
            g.block("left",3.5,4.5,2,y-value/2,z,3)
            g.block("right",3.5,4.5,y+value/2,6,z,3)
        else:g.block("ceiling",3.5,4.5,2,6,z+value,3)
    else:
        length=value if kind=="gap" else 2 if kind=="slope" else 0.
        if kind=="step":rise=value
        if kind=="slope":rise=math.tan(math.radians(value))*length
        x0=4-length/2+(xy if kind in ("gap","slope") else 0.)
        x1=x0+length
        g.block("landing_a",.1,x0,2,6,-.35,z)
        g.block("landing_b",x1,7.9,2,6,-.35,z+rise)
        if kind=="slope":g.block("incline",x0,x1,2,6,-.35,(0,rise,rise,0))
    return g,((1.5,y,z),(6.5,y,z+rise))

