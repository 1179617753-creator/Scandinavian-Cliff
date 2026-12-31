"""Create a native, inspectable Geometry Nodes graph. No runtime Python callbacks."""
import bpy
from patch_scene import CONFIG

G, I, F, B, O = ('NodeSocket'+s for s in ('Geometry','Int','Float','Bool','Object'))
STAGES = (
    ('Layout seed', I, 0, 1000000, 'Point layout. Changes the candidate population.'),
    ('Style seed', I, 0, 1000000, 'Variant/scale/yaw. Footprint changes can affect acceptance.'),
    ('Poisson m', F, .1, 30, 'Minimum 3D Poisson distance before any rule is applied.'),
    ('Max per m2', F, .1, 25, 'Poisson candidate density ceiling.'),
    ('Slope deg', F, 0, 90, 'Reject facets steeper than this angle.'),
    ('Half road m', F, 0, 20, 'XY centerline to road edge.'),
    ('Verge m', F, 0, 20, 'Additional clearance beyond both road edges.'),
    ('Enable cut', B, None, None, 'Clear a round area at P8_LocalCut, expanded by each scaled hull radius.'),
    ('Cut radius m', F, 0, 20, 'Local exclusion radius in metres.'),
    ('Scale spread', F, 0, .5, 'Uniform scale is 1 ± spread.'),
    ('Output', I, 0, 3, '0 references | 1 realized | 2 instance witness | 3 all candidates'))
TYPE = {'INT':I,'FLOAT':F,'BOOLEAN':B}
GN = 'P8 • Scatter / outputs 0–3'

def socket(sockets, key):
    if isinstance(key,int):
        return sockets[key]
    return next(x for x in sockets if x.name==key and x.enabled)

class Tree:
    def __init__(self,name,inputs,outputs):
        self.t = bpy.data.node_groups.new(name,'GeometryNodeTree')
        for mode, specs in (('OUTPUT',outputs),('INPUT',inputs)):
            for label,typ,*options in specs:
                s = self.t.interface.new_socket(name=label,in_out=mode,socket_type=typ)
                if options:
                    lo, hi, desc = options
                    s.default_value, s.description = CONFIG[label],desc
                    if lo is not None:
                        s.min_value,s.max_value = lo,hi
        self.inputs = self.node('NodeGroupInput',0,0,'Parameters')
        self.outputs = self.node('NodeGroupOutput',1600,0,'Result')
        self.inputs.width = self.outputs.width = 190

    def node(self,kind,x,y,label='',**props):
        n = self.t.nodes.new(kind)
        for k,v in props.items():
            setattr(n,k,v)
        n.location, n.width = (x,y), 182
        n.label = label
        return n

    def plug(self,n,key,value):
        s = socket(n.inputs,key)
        if isinstance(value,bpy.types.NodeSocket):
            self.t.links.new(value,s)
        else:
            s.default_value = value

    def make(self,kind,x,y,label,values,out=0,**props):
        n = self.node(kind,x,y,label,**props)
        for k,v in values.items():
            self.plug(n,k,v)
        return socket(n.outputs,out)

    def arg(self,key):
        return socket(self.inputs.outputs,key)

    def finish(self,x,y,**values):
        self.outputs.location = (x,y)
        for k,v in values.items():
            self.plug(self.outputs,k,v)
        return self.t

    def op(self,code,x,y,a,b=None,label=''):
        vals = {0:a}
        if b is not None:
            vals[1] = b
        return self.make('ShaderNodeMath',x,y,label or code,vals,operation=code)

    def boolean(self,code,x,y,a,b=None,label=''):
        return self.make('FunctionNodeBooleanMath',x,y,label or code,
                         {0:a} if b is None else {0:a,1:b},operation=code)

    def compare(self,code,x,y,a,b,label):
        return self.make('FunctionNodeCompare',x,y,label,{'A':a,'B':b},data_type='FLOAT',operation=code)

    def vec(self,code,x,y,a,b=None,label=''):
        return self.make('ShaderNodeVectorMath',x,y,label or code,{0:a} if b is None else {0:a,1:b},
                         'Value' if code in ('LENGTH','DISTANCE','DOT_PRODUCT') else 'Vector',operation=code)

    def named(self,x,y,name,typ):
        return self.make('GeometryNodeInputNamedAttribute',x,y,name,{'Name':name},'Attribute',data_type=typ)

    def record(self,x,y,geometry,name,typ,value,domain='POINT'):
        return self.make('GeometryNodeStoreNamedAttribute',x,y,name,{'Name':name,'Geometry':geometry,'Value':value},
                         'Geometry',domain=domain,data_type=typ)

    def sample(self,x,y,typ,key,seed,a,b,label):
        return self.make('FunctionNodeRandomValue',x,y,label,{'Min':a,'Max':b,'Seed':seed,'ID':key},
                         'Value',data_type=typ)
    def sub(self,group,x,y,label,values,color):
        n = self.node('GeometryNodeGroup',x,y,label,node_tree=group)
        n.width, n.use_custom_color,n.color = 230, True, color
        for k,v in values.items():
            self.plug(n,k,v)
        return n.outputs

def distribution():
    t = Tree('P8 A • Poisson + face slope',[('Mesh',G),STAGES[0],STAGES[2],STAGES[3]],[('Points',G)])
    d = t.node('GeometryNodeDistributePointsOnFaces',260,0,'3D | never mask upstream',distribute_method='POISSON')
    d.use_legacy_normal = False
    for k,v in [('Mesh','Mesh'),('Distance Min','Poisson m'),('Density Max','Max per m2'),('Seed','Layout seed')]:
        t.plug(d,k,t.arg(v))
    t.plug(d,'Density Factor',1.)
    key = t.make('GeometryNodeInputID',510,-340,'Built-in ID',{})
    points = t.record(755,0,d.outputs['Points'],'p8_key','INT',key)
    nz = t.vec('DOT_PRODUCT',510,-535,d.outputs['Normal'],(0,0,1),'Unit normal · up')
    safe = t.op('MINIMUM',745,-535,nz,1.)
    safe = t.op('MAXIMUM',970,-535,safe,-1.)
    theta = t.op('ARCCOSINE',1195,-535,safe)
    angle = t.op('DEGREES',1420,-535,theta)
    points = t.record(1660,0,points,'p8_slope','FLOAT',angle)
    return t.finish(1910,0,Points=points)

def models():
    t = Tree('P8 B • Live crown radii',[('Pine',O),('Shale',O),('Bamboo',O)],
             [('Library',G),('R0',F),('R1',F),('R2',F)])
    pos = t.make('GeometryNodeInputPosition',250,-1030,'Local mesh vertex',{})
    flat = t.vec('MULTIPLY',490,-1030,pos,(1.,1.,0.),'Project to XY')
    radius = t.vec('LENGTH',730,-1030,flat,label='Distance from pivot')
    join = t.node('GeometryNodeJoinGeometry',1050,495,'Slot order → 0, 1, 2')
    radii = {}
    # Blender 4.3.2 prepends incoming Join Geometry links. Verify via p8_src after realization.
    for j in (2,1,0):
        k = ('Pine','Shale','Bamboo')[j]
        obj = t.arg(k)
        geo = t.make('GeometryNodeObjectInfo',480,-308*j,k+' • local',{'Object':obj,'As Instance':False},
                     'Geometry',transform_space='ORIGINAL')
        radii['R'+str(j)] = t.make('GeometryNodeAttributeStatistic',1050,-380*j,k+' • max XY',
                                  {'Geometry':geo,'Attribute':radius},'Max',data_type='FLOAT',domain='POINT')
        ref = t.make('GeometryNodeObjectInfo',235+j*225,550,'Slot '+str(j)+' • '+k,{'Object':obj,'As Instance':True},
                     'Geometry',transform_space='ORIGINAL')
        t.plug(join,0,ref)
    return t.finish(1350,480,Library=join.outputs[0],**radii)

def style():
    t = Tree('P8 C • Freeze style by ID',[('Points',G),STAGES[1],STAGES[9],('R0',F),('R1',F),('R2',F)],[('Points',G)])
    key = t.named(225,-345,'p8_key','INT')
    seed = t.arg('Style seed')
    var = t.sample(505,-300,'INT',key,seed,0,2,'Variant | ID')
    s1 = t.make('FunctionNodeIntegerMath',230,-650,'Scale stream',{0:seed,1:127},operation='ADD')
    s2 = t.make('FunctionNodeIntegerMath',230,-900,'Yaw stream',{0:seed,1:353},operation='ADD')
    lo = t.op('SUBTRACT',515,-650,1.,t.arg('Scale spread'))
    hi = t.op('ADD',515,-890,1.,t.arg('Scale spread'))
    scale = t.sample(775,-640,'FLOAT',key,s1,lo,hi,'Scale | ID + 127 seed')
    yaw = t.sample(1025,-925,'FLOAT',key,s2,-3.14159265,3.14159265,'Yaw | ID + 353 seed')
    select = t.node('GeometryNodeIndexSwitch',1030,-315,'Pick measured radius',data_type='FLOAT')
    select.index_switch_items.new()
    t.plug(select,0,var)
    for j in range(3):
        t.plug(select,j+1,t.arg('R'+str(j)))
    radius = t.op('MULTIPLY',1290,-325,select.outputs[0],scale,'Scaled footprint')
    pts = t.arg('Points')
    for i,(name,typ,v) in enumerate((('p8_variant','INT',var),('p8_scale','FLOAT',scale),
                                      ('p8_yaw','FLOAT',yaw),('p8_radius','FLOAT',radius))):
        pts = t.record(810+235*i,50,pts,name,typ,v)
    return t.finish(1780,50,Points=pts)

def reject():
    t = Tree('P8 D • XY route + clearance + local mask',[('Points',G),('Route',O),('Cut',O),*STAGES[4:9]],[('Scored',G)])
    pos = t.make('GeometryNodeInputPosition',255,-685,'Candidate position',{})
    flat = t.vec('MULTIPLY',505,-685,pos,(1.,1.,0.),'Ignore elevation')
    route = t.make('GeometryNodeObjectInfo',275,-305,'Polyline edges',{'Object':t.arg('Route')},'Geometry',
                   transform_space='RELATIVE')
    route = t.make('GeometryNodeTransform',520,-305,'Project route to XY',{'Geometry':route,'Scale':(1,1,0)},'Geometry')
    near = t.node('GeometryNodeProximity',765,-305,'Nearest segment, not knot',target_element='EDGES')
    t.plug(near,'Geometry',route)
    t.plug(near,'Sample Position',flat)
    # An empty edge set must fail closed.
    missing = t.boolean('NOT',1010,-300,near.outputs['Is Valid'],label='No target → reject')
    dpath = near.outputs['Distance']
    cut = t.make('GeometryNodeObjectInfo',270,-1075,'Local disk',{'Object':t.arg('Cut')},'Location',
                 transform_space='RELATIVE')
    xy = t.vec('MULTIPLY',540,-1075,cut,(1.,1.,0.),'Flatten center')
    dcut = t.vec('DISTANCE',820,-1075,flat,xy,'Distance to cut')
    half = t.op('ADD',825,-735,t.arg('Half road m'),t.arg('Verge m'),'Road + verge')
    radius = t.named(1075,-815,'p8_radius','FLOAT')
    limit = t.op('ADD',1320,-580,half,radius,'Expanded road')
    c_limit = t.op('ADD',1320,-1095,t.arg('Cut radius m'),radius,'Expanded cut')
    slope = t.named(1090,-1500,'p8_slope','FLOAT')
    s_bad = t.compare('GREATER_THAN',1560,-1500,slope,t.arg('Slope deg'),'Too steep')
    overlap = t.compare('LESS_THAN',1560,-525,dpath,limit,'Footprint hits road')
    r_bad = t.boolean('OR',1800,-400,overlap,missing,'Road veto')
    local = t.compare('LESS_THAN',1560,-1050,dcut,c_limit,'Footprint hits disk')
    c_bad = t.boolean('AND',1800,-1000,local,t.arg('Enable cut'),'Active veto')
    any_bad = t.boolean('OR',2075,-760,r_bad,c_bad,'XY veto')
    all_bad = t.boolean('OR',2315,-940,any_bad,s_bad,'Reject any')
    pts = t.arg('Points')
    attrs = [('p8_path','FLOAT',dpath),('p8_cut','FLOAT',dcut),('p8_bad_road','BOOLEAN',r_bad),
             ('p8_bad_cut','BOOLEAN',c_bad),('p8_bad_slope','BOOLEAN',s_bad),('p8_reject','BOOLEAN',all_bad)]
    for i,(name,typ,v) in enumerate(attrs):
        pts = t.record(1430+235*i,100,pts,name,typ,v)
    return t.finish(2870,100,Scored=pts)

def spawn():
    t = Tree('P8 E • Cull + pick references',[('Scored',G),('Library',G),STAGES[1]],[('Instances',G)])
    bad = t.named(245,-235,'p8_reject','BOOLEAN')
    pts = t.make('GeometryNodeDeleteGeometry',510,20,'Delete after sampling',{'Geometry':t.arg('Scored'),'Selection':bad},
                 'Geometry',domain='POINT')
    idx = t.make('GeometryNodeInputIndex',255,-530,'Negative control only',{})
    key = t.named(250,-740,'p8_key','INT')
    test = t.sample(530,-435,'INT',idx,t.arg('Style seed'),0,2,'Bad control | new index')
    check = t.sample(780,-685,'INT',key,t.arg('Style seed'),0,2,'Re-roll ID after delete')
    pts = t.record(800,20,pts,'p8_index_roll','INT',test)
    pts = t.record(1040,20,pts,'p8_id_roll','INT',check)
    yaw = t.named(1045,-585,'p8_yaw','FLOAT')
    euler = t.make('ShaderNodeCombineXYZ',1280,-610,'Z only',{'Z':yaw})
    rot = t.make('FunctionNodeEulerToRotation',1510,-630,'Upright',{'Euler':euler})
    var = t.named(1280,-310,'p8_variant','INT')
    scale = t.named(1520,-840,'p8_scale','FLOAT')
    ins = t.make('GeometryNodeInstanceOnPoints',1775,20,'Reuse original meshes',
                 {'Points':pts,'Instance':t.arg('Library'),'Pick Instance':True,
                  'Instance Index':var,'Rotation':rot,'Scale':scale},'Instances')
    return t.finish(2040,20,Instances=ins)

def ground_preview(host,road):
    # The preview objects and the scatterer read the same undeformed terrain and route.
    # Average drivers read a single modifier property each, without a script expression.
    t=Tree('P8 F • Live ground preview',[('Geometry',G),('Route',O)],[('Geometry',G)])
    geo=t.make('GeometryNodeObjectInfo',260,-180,'Path',{'Object':t.arg('Route')},'Geometry',
               transform_space='RELATIVE')
    flat=t.make('GeometryNodeTransform',495,-180,'Route to XY',{'Geometry':geo,'Scale':(1,1,0)})
    p=t.make('GeometryNodeInputPosition',280,-560,'Surface position',{})
    p=t.vec('MULTIPLY',500,-560,p,(1,1,0),'Surface to XY')
    d=t.make('GeometryNodeProximity',740,-200,'Distance for display',
             {'Geometry':flat,'Sample Position':p},'Distance',target_element='EDGES')
    shaded=t.record(1010,0,t.arg('Geometry'),'p8_display_distance','FLOAT',d)
    t.finish(1260,0,Geometry=shaded)
    t.t.is_modifier=True
    controls={s.name:s.identifier for s in host.modifiers[0].node_group.interface.items_tree if s.in_out=='INPUT'}
    def follow(target,prop,name):
        d=target.driver_add(prop).driver
        d.type='AVERAGE'
        var=d.variables.new()
        var.type='SINGLE_PROP'
        var.targets[0].id=host
        var.targets[0].data_path=host.modifiers[0].path_from_id()+'["'+controls[name]+'"]'
    for name in ('P8_Ground','P8_Apron'):
        obj=bpy.data.objects[name]
        mod=obj.modifiers.new('P8 • Ground only','NODES')
        mod.node_group=t.t
        route_id=next(s.identifier for s in t.t.interface.items_tree if s.name=='Route')
        mod[route_id]=road
        obj.update_tag(refresh={'DATA'})
    mat=bpy.data.objects['P8_Ground'].data.materials[0]
    n=next(node for node in mat.node_tree.nodes if node.label=='Road width from scatter input')
    follow(n.inputs[1],'default_value','Half road m')
    follow(bpy.data.objects['P8_LocalCut'],'empty_display_size','Cut radius m')
    bpy.context.view_layer.update()

def build(host,prototypes,road,cut):
    t = Tree(GN,[('Geometry',G),*STAGES,('Route',O),('Cut',O),('Pine',O),('Shale',O),('Bamboo',O)],[('Geometry',G)])
    t.t.is_modifier = True
    def args(*names):
        return {k:t.arg(k) for k in names}
    green = (.15,.35,.25)
    blue = (.14,.28,.43)
    gold = (.41,.29,.12)
    a = t.sub(distribution(),310,130,'A   POISSON   /   IDs',{'Mesh':t.arg('Geometry'),**args('Layout seed','Poisson m','Max per m2')},blue)
    b = t.sub(models(),310,-260,'B   PROTOTYPES   /   XY',args('Pine','Shale','Bamboo'),green)
    c = t.sub(style(),635,130,'C   STYLE   /   stable IDs',{'Points':a[0],**args('Style seed','Scale spread'),
            **{k:b[k] for k in ['R0','R1','R2']}},blue)
    d = t.sub(reject(),950,130,'D   ROAD   /   hill + disk',{'Points':c[0],**args('Route','Cut',*[s[0] for s in STAGES[4:9]])},gold)
    e = t.sub(spawn(),1260,130,'E   SELECT   /   reference',{'Scored':d[0],'Library':b[0],**args('Style seed')},green)
    full = t.make('GeometryNodeRealizeInstances',1570,-90,'1  |  All levels',{'Geometry':e[0],'Realize All':True},'Geometry')
    proof = t.make('GeometryNodeInstancesToPoints',1550,-385,'Project top level',{'Instances':e[0]},'Points')
    proof = t.make('GeometryNodePointsToVertices',1790,-385,'2  |  Actual instances',{'Points':proof},'Mesh')
    raw = t.make('GeometryNodePointsToVertices',1785,-660,'3  |  All candidates',{'Points':d[0]},'Mesh')
    out = t.node('GeometryNodeIndexSwitch',2070,120,'0  |  Keep references',data_type='GEOMETRY')
    out.index_switch_items.new()
    out.index_switch_items.new()
    for j,s in enumerate([t.arg('Output'),e[0],full,proof,raw]):
        t.plug(out,j,s)
    t.finish(2335,120,Geometry=out.outputs[0])
    mod = host.modifiers.new('P8 • Native scatter','NODES')
    mod.node_group = t.t
    set_inputs(host,**CONFIG,Route=road,Cut=cut,Pine=prototypes[0],Shale=prototypes[1],Bamboo=prototypes[2])
    ground_preview(host,road)
    return mod

def set_inputs(host,**values):
    mod = host.modifiers[0]
    by_name = {s.name:s for s in mod.node_group.interface.items_tree if s.item_type=='SOCKET' and s.in_out=='INPUT'}
    for name,value in values.items():
        mod[by_name[name].identifier] = value
    host.update_tag(refresh={'DATA'})
    bpy.context.view_layer.update()
