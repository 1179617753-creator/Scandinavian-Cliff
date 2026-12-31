"""Synthetic terrain and three original upright mesh references. Blender 4.3.2."""
import math
import bpy
from mathutils import Vector

W, H, STEP = 40, 28, 0.5
ROUTE = [(-22, -3), (-13, -3), (-6, 0.6), (2, -1.6),
         (8, 1.7), (15, 2.6), (22, 1.6)]
LOCAL = (-8.0, -7.5, 0.0)
NAMES = ('P8_00_Pine', 'P8_01_Shale', 'P8_02_Bamboo')
HOST = 'P8_Scatter'
PATH = 'P8_Route_XY'
CUT = 'P8_LocalCut'
GROUND = 'P8_Ground'
CONFIG = {'Layout seed': 137, 'Style seed': 913, 'Poisson m': 2.15,
          'Max per m2': 3.5, 'Slope deg': 26.0, 'Half road m': 1.2,
          'Verge m': 0.18, 'Enable cut': False, 'Cut radius m': 3.0,
          'Scale spread': 0.15, 'Output': 0}

def mat(name, color):
    m = bpy.data.materials.new('P8 ' + name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = .88
    return m

def mesh_obj(name, coll, v, f, materials=(), indices=(), edges=()):
    m = bpy.data.meshes.new(name + ' Mesh')
    m.from_pydata(v, edges, f)
    m.update()
    if m.validate(verbose=False):
        raise ValueError('Mesh had to be repaired: ' + name)
    for material in materials:
        m.materials.append(material)
    for poly, i in zip(m.polygons, indices):
        poly.material_index = i
    obj = bpy.data.objects.new(name, m)
    coll.objects.link(obj)
    return obj

def height(x, y):
    def hill(cx, cy, sx, sy):
        return math.exp(-((x-cx)/sx)**2 - ((y-cy)/sy)**2)
    return (4.75*hill(-11, 7, 5.8, 3.8) + 4.05*hill(9, -8, 3.4, 4.5)
            + 2.5*hill(17, 8, 3.9, 3.2) + 0.22*math.sin(.5*x+.3*y)
            + .18*math.cos(.64*y-.22*x) + .08*math.sin(.4*x-.8*y))

def ground_shader():
    m=mat('Meadow',(.248,.357,.16))
    tree=m.node_tree
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    link=tree.links.new
    geo=node('ShaderNodeNewGeometry',-1190,280)
    xyz=node('ShaderNodeSeparateXYZ',-995,280)
    link(geo.outputs['Position'],xyz.inputs[0])
    scale=node('ShaderNodeMath',-810,290)
    scale.operation='MULTIPLY_ADD'
    scale.inputs[1].default_value=.17
    scale.inputs[2].default_value=.08
    link(xyz.outputs['Z'],scale.inputs[0])
    elev=node('ShaderNodeValToRGB',-580,310)
    elev.color_ramp.elements[0].color=(.25,.385,.161,1.)
    elev.color_ramp.elements[1].color=(.386,.338,.206,1.)
    elem=elev.color_ramp.elements.new(.34)
    elem.color=(.177,.265,.121,1.)
    link(scale.outputs[0],elev.inputs[0])
    attr=node('ShaderNodeAttribute',-975,-140)
    attr.attribute_name='p8_display_distance'
    cmp=node('ShaderNodeMath',-745,-140)
    cmp.operation='LESS_THAN'
    cmp.label='Road width from scatter input'
    cmp.inputs[1].default_value=CONFIG['Half road m']
    link(attr.outputs['Fac'],cmp.inputs[0])
    mix=node('ShaderNodeMixRGB',-270,70)
    mix.inputs[2].default_value=(.72,.497,.262,1.)
    link(cmp.outputs[0],mix.inputs[0])
    link(elev.outputs[0],mix.inputs[1])
    link(mix.outputs[0],tree.nodes.get('Principled BSDF').inputs['Base Color'])
    return m

def terrain(coll):
    nx,ny=int(W/STEP),int(H/STEP)
    verts,faces=[],[]
    for j in range(ny+1):
        for i in range(nx+1):
            x,y=-W/2+i*STEP,-H/2+j*STEP
            verts.append((x,y,height(x,y)))
            if i and j:
                a=(j-1)*(nx+1)+i-1
                faces.extend(((a,a+1,a+nx+2),(a,a+nx+2,a+nx+1)))
    ground=mesh_obj(GROUND,coll,verts,faces,[ground_shader()])
    m=ground.data
    m.attributes.new('p8_face','INT','FACE').data.foreach_set('value',list(range(len(faces))))
    scatter=bpy.data.objects.new(HOST,m)
    coll.objects.link(scatter)
    # Display apron is separate from the production sample domain and collision claims.
    ring=([j for j in range(nx)] + [nx+j*(nx+1) for j in range(ny)]
          + [ny*(nx+1)+j for j in range(nx,0,-1)]+[j*(nx+1) for j in range(ny,0,-1)])
    edge=[verts[i] for i in ring]
    sides=[edge]
    for dx,z in [(1.04,None),(1.04,-.82),(.98,-.89),(.98,-1.10)]:
        sides.append([(x*(1+2*dx/W),y*(1+2*dx/H),h if z is None else z) for x,y,h in edge])
    n=len(edge)
    skirts=[]
    for b in range(len(sides)-1):
        for j in range(n):
            p,q=b*n+j,b*n+(j+1)%n
            skirts.append((p,p+n,q+n,q))
    skirts.append(tuple(reversed(range(4*n,5*n))))
    mats=[m.materials[0],mat('Loam',(.158,.099,.05)),mat('Stratum',(.328,.218,.1)),mat('Basalt',(.082,.097,.084))]
    mesh_obj('P8_Apron',coll,[p for band in sides for p in band],skirts,mats,[j for j in range(4) for _ in range(n)]+[3])
    return scatter

class Builder:
    def __init__(self):
        self.v, self.f, self.mat = [], [], []

    def rings(self, rings, material):
        base, count = len(self.v), len(rings[0])
        for ring in rings:
            self.v.extend(ring)
        self.f.append(tuple(reversed(range(base,base+count))))
        self.mat.append(material)
        for j in range(len(rings)-1):
            for i in range(count):
                a = base+j*count+i
                b = base+j*count+(i+1)%count
                self.f.append((a,b,b+count,a+count))
                self.mat.append(material)
        end = base+count*(len(rings)-1)
        self.f.append(tuple(range(end,end+count)))
        self.mat.append(material)

    def rod(self, p, q, r, s, material, sides=7):
        p, q = Vector(p), Vector(q)
        up = (q-p).normalized()
        side = up.orthogonal().normalized()
        fwd = up.cross(side)
        self.rings([[tuple(origin + radius*(math.cos(a)*side + math.sin(a)*fwd))
                     for a in [2*math.pi*i/sides for i in range(sides)]]
                    for origin, radius in [(p,r),(q,s)]],material)

    def shape(self, layers, material, n=9, phase=0):
        rings = []
        for x,y,z,rx,ry in layers:
            ring = []
            for i in range(n):
                a = phase+2*math.pi*i/n
                w = 1+.085*math.sin(3*a+phase)+.036*math.cos(5*a+.45)
                ring.append((x+w*rx*math.cos(a), y+w*ry*math.sin(a), z))
            rings.append(ring)
        self.rings(rings, material)

    def finish(self, k, coll, materials):
        obj = mesh_obj(NAMES[k], coll, self.v, self.f, materials, self.mat)
        m = obj.data
        for name, values in [('p8_src', [k]*len(self.v)), ('p8_local', list(range(len(self.v))))]:
            m.attributes.new(name, 'INT', 'POINT').data.foreach_set('value', values)
        obj.hide_render = True
        obj.hide_set(True)
        return obj

def proxies(coll):
    tree = Builder()
    tree.rod((0,0,-.18),(.02,.04,2.7),.135,.052,0,9)
    for j, (z, size) in enumerate(((.71,.81),(1.30,.66),(1.94,.51),(2.48,.36))):
        x,y = .045*math.sin(j), .05*math.cos(j*1.7)
        tree.shape([(x,y,z,.76*size,.71*size), (x,y,z+.17,size,.92*size),
                    (x+.04,y,z+1.1,.035,.04)],j+1,11,.55*j)
    pine = tree.finish(0,coll,[mat('Bark',(.19,.088,.034)),mat('Deep pine',(.026,.102,.053)),
                    mat('Pine',(.038,.174,.097)),mat('Fir',(.061,.222,.113)),
                    mat('Tips',(.106,.313,.149))])
    rock = Builder()
    rock.shape([(-.04,0,-.17,.49,.39),(0,.01,.14,.68,.5),
                (-.04,.04,.40,.61,.4),(-.11,.03,.60,.38,.24)],0,8,.21)
    rock.shape([(.38,.19,-.09,.23,.20),(.41,.18,.10,.27,.21),
                (.42,.18,.28,.13,.11)],1,6,.9)
    shale = rock.finish(1, coll,[mat('Slate',(.198,.22,.238)),mat('Shale',(.30,.31,.30))])
    cane = Builder()
    for k, (x,y,dx,dy,h) in enumerate(((-.14,.04,-.12,.09,2.90),(.12,-.13,.14,.07,2.34),
                                          (.11,.17,.04,.145,2.64),(-.19,-.14,-.16,-.1,1.94))):
        def axis(t):
            return Vector((x+t*dx,y+t*dy,-.12+t*h))
        cane.rod(axis(0),axis(1),.045,.027,k%2,6)
        for j in range(1,6):
            t = j/6
            r = .052-.019*t
            cane.rod(axis(t),axis(t+.010),r,r,2,6)
            if j >= 3:
                a = j*2.17+k*1.15
                b = axis(t)+Vector((.18*math.cos(a),.18*math.sin(a),.18))
                cane.rod(axis(t),b,.018,.009,0,5)
                for branch in [-1,1]:
                    u = a+.56*branch
                    tip = b+Vector((.33*math.cos(u),.33*math.sin(u),.1*branch))
                    side = Vector((-.064*math.sin(u),.064*math.cos(u),.012))
                    mid = b.lerp(tip,.43)
                    base = len(cane.v)
                    cane.v.extend(map(tuple,(b,mid-side,tip,mid+side)))
                    cane.f.extend(((base,base+1,base+2),(base,base+2,base+3)))
                    cane.mat.extend((3,4))
    bamboo = cane.finish(2,coll,[mat('Stalk',(.17,.34,.066)),mat('Cane',(.27,.418,.088)),
                mat('Node',(.42,.496,.122)),mat('Leaf',(.112,.246,.062)),mat('Blade',(.223,.38,.071))])
    return [pine,shale,bamboo]

def studio(scene,coll):
    def place(name,data,p):
        obj = bpy.data.objects.new(name,data)
        coll.objects.link(obj)
        obj.location = p
        obj.rotation_euler = (Vector((0,0,.35))-Vector(p)).to_track_quat('-Z','Y').to_euler()
        obj.hide_set(True)
        return obj
    camera = bpy.data.cameras.new('P8 Camera')
    camera.type = 'ORTHO'
    camera.ortho_scale = 51.0
    scene.camera = place('P8 Aerial',camera,(10,-40,45))
    sun = bpy.data.lights.new('P8 Morning','SUN')
    sun.energy, sun.angle = 3.45, .135
    sun.color = (1.,.904,.728)
    place('P8 Morning',sun,(-25,-17,34))
    scene.world = bpy.data.worlds.new('P8 Sky')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.72,.825,1.,1.)
    bg.inputs['Strength'].default_value = .55
    tree=scene.world.node_tree
    info=tree.nodes.new('ShaderNodeLightPath')
    info.location=(-680,120)
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.location=(-360,100)
    mix.inputs[1].default_value=(.72,.825,1.,1.)
    mix.inputs[2].default_value=(.025,.044,.072,1.)
    tree.links.new(info.outputs['Is Camera Ray'],mix.inputs[0])
    tree.links.new(mix.outputs[0],bg.inputs['Color'])
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = 1320,990
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 91
    scene.render.image_settings.color_mode = 'RGB'

def create():
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError('Build only in a fresh background process with --factory-startup.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    def collection(name):
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
        return c
    patch = collection('01 • Scatter + ground')
    controls = collection('02 • Edit route and cut')
    library = collection('03 • Originals (hidden)')
    host = terrain(patch)
    route = mesh_obj(PATH,controls,[(x,y,0) for x,y in ROUTE],[],edges=[(i,i+1) for i in range(len(ROUTE)-1)])
    route.hide_render = True
    route.show_in_front = True
    route.color = (.96,.50,.1,1)
    cut = bpy.data.objects.new(CUT,None)
    controls.objects.link(cut)
    cut.empty_display_type = 'CIRCLE'
    cut.empty_display_size = CONFIG['Cut radius m']
    cut.location = LOCAL
    cut.show_in_front = True
    models = proxies(library)
    studio(scene,collection('04 • Preview'))
    host.select_set(True)
    bpy.context.view_layer.objects.active = host
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                sp = area.spaces.active
                sp.region_3d.view_distance = 36
                sp.region_3d.view_location = (0,0,0)
                sp.shading.color_type = 'MATERIAL'
                sp.overlay.show_overlays = False
            elif area.type == 'PROPERTIES':
                area.spaces.active.context = 'MODIFIER'
    bpy.context.view_layer.update()
    return host, models, route, cut
