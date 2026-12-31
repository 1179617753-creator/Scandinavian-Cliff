"""Build a fully native Cycles material and two real Blender scenes. Run in background."""
import bpy,sys,os,json,math,argparse,time
import numpy as np
from pathlib import Path
from mathutils import Vector,Matrix

if not bpy.app.background: raise RuntimeError('Run as an isolated Blender background process')
p=argparse.ArgumentParser()
p.add_argument('out',type=Path)
p.add_argument('--stage',choices=['all','signals','hero','pair','reopen','replay','pack'],default='all')
p.add_argument('--samples',type=int,default=96)
p.add_argument('--width',type=int,default=1440)
p.add_argument('--cases',nargs='+')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
out=args.out.resolve()
source=out/'input'
cfg=json.loads((source/'fixture.json').read_text())
W,H=cfg['width'],cfg['height']
SW,SH=.45,.30
proof=out/'proof';proof.mkdir(parents=True,exist_ok=True)
images={};groups={}
scene=None

def reset():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='North Quay | 07'
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=1
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.use_denoising=False
    scene.cycles.use_animated_seed=False
    scene.cycles.seed=901
    scene.cycles.pixel_filter_type='BOX'
    scene.cycles.max_bounces=0
    scene.render.resolution_percentage=100
    scene.render.resolution_x=W;scene.render.resolution_y=H
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_depth='8'
    scene.render.dither_intensity=0
    scene.view_settings.view_transform='AgX'
    scene.render.film_transparent=False
    scene.world=bpy.data.worlds.new('Studio'); scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
    images.clear();groups.clear()

def texfile(name,color=False):
    key=(name,color)
    if key not in images:
        im=bpy.data.images.load(str(source/(name+'.png')),check_existing=False)
        im.colorspace_settings.name='sRGB' if color else 'Non-Color'
        im.alpha_mode='CHANNEL_PACKED'
        im.name=name+(' / RGB' if color else ' / DATA')
        images[key]=im
    return images[key]

def put(tree,inp,val):
    if isinstance(val,bpy.types.NodeSocket):
        tree.links.new(val,inp)
    elif hasattr(inp,'default_value'):
        if inp.type=='RGBA' and len(val)==3: val=(*val,1)
        inp.default_value=val

def layout(t,step=222):
    # Assign graph columns from longest distance to each output, then stack.
    nodes=list(t.nodes)
    by_node={a:[] for a in nodes}; depth={}
    for l in t.links:by_node[l.from_node].append(l.to_node)
    def col(n):
        if n not in depth:depth[n]=max([col(o)+1 for o in by_node[n]]+[0])
        return depth[n]
    rows={}
    for n in nodes:
        c=col(n);rows.setdefault(c,[]).append(n)
    for c,ns in rows.items():
        sizes=[max(220,145+28*max(len(n.inputs),len(n.outputs))) if n.bl_idname!='ShaderNodeTexImage' else 360 for n in ns]
        y=sum(sizes)*.5
        for n,h in zip(ns,sizes):
            n.location=(-c*step,y);y-=h
            n.width=step-42
            if n.bl_idname=='ShaderNodeBsdfPrincipled':n.width=254

class Tree:
    def __init__(self,t): self.t=t
    def n(self,typ,label=''):
        n=self.t.nodes.new('ShaderNode'+typ)
        if label:n.name=label;n.label=label
        return n
    def op(self,op,*xs,label='',clamp=False):
        n=self.n('Math',label);n.operation=op;n.use_clamp=clamp
        for i,a in enumerate(xs):put(self.t,n.inputs[i],a)
        return n.outputs[0]
    def vec(self,op,a,b=None,label=''):
        n=self.n('VectorMath',label);n.operation=op
        put(self.t,n.inputs[0],a)
        if b is not None:put(self.t,n.inputs[3 if op=='SCALE' else 1],b)
        return n.outputs[1 if op=='DOT_PRODUCT' else 0]
    def add(self,a,b,**kw):return self.op('ADD',a,b,**kw)
    def sub(self,a,b,**kw):return self.op('SUBTRACT',a,b,**kw)
    def mul(self,a,b,**kw):return self.op('MULTIPLY',a,b,**kw)
    def interp(self,a,b,f,label=''):
        return self.add(a,self.mul(self.sub(b,a),f),label=label)
    def blend(self,a,b,f,label=''):
        v=self.n('MixRGB',label);v.blend_type='MIX'
        for i,x in enumerate((f,a,b)):put(self.t,v.inputs[i],x)
        return v.outputs[0]
    def vblend(self,a,b,f,label=''):
        # Avoid clamping signed vector components by using Vector Math.
        return self.vec('ADD',a,self.vec('SCALE',self.vec('SUBTRACT',b,a),f),label)
    def split(self,c):
        n=self.n('SeparateXYZ');put(self.t,n.inputs[0],c);return tuple(n.outputs)
    def join(self,x,y,z):
        n=self.n('CombineXYZ')
        for i,v in enumerate((x,y,z)):put(self.t,n.inputs[i],v)
        return n.outputs[0]
    def norm(self,n,label=''):return self.vec('NORMALIZE',n,label=label)
    def scale(self,n,s):return self.vec('SCALE',n,s)
    def decode(self,c):return self.norm(self.vec('SUBTRACT',self.scale(c,2),(1,1,1)))
    def encode(self,n):return self.vec('ADD',self.scale(n,.5),(.5,.5,.5))
    def group(self,name,**inputs):
        n=self.n('Group',name);n.node_tree=groups[name]
        for k,v in inputs.items():put(self.t,n.inputs[k],v)
        return n
    def texture(self,name,uv,color=False,nearest=True):
        n=self.n('TexImage',name);n.image=texfile(name,color)
        n.extension='EXTEND';n.interpolation='Closest' if nearest else 'Linear'
        put(self.t,n.inputs[0],uv)
        return n

def new_group(name,ins,outs):
    t=bpy.data.node_groups.new(name,'ShaderNodeTree');groups[name]=t
    for mode,items in (('INPUT',ins),('OUTPUT',outs)):
        for item in items.split():
            key,_,kind=item.partition('/')
            k=dict(V='Vector',C='Color').get(kind,'Float')
            s=t.interface.new_socket(name=key,in_out=mode,socket_type='NodeSocket'+k)
            if k=='Float':s.min_value=0;s.max_value=1
            if k=='Vector' and mode=='INPUT':s.hide_value=True
    i=t.nodes.new('NodeGroupInput');o=t.nodes.new('NodeGroupOutput')
    def finish(*vals):
        for j,v in enumerate(vals):put(t,o.inputs[j],v)
        layout(t)
    return Tree(t),i.outputs,finish

def define_groups():
    g,i,finish=new_group('01 | Coat and wear',
        'Paint Wear Edge Contact SteelH CoatH Linear Ungated SkipWear Leak','Weight Coverage Chip')
    # The project convention maps both heights into the same 0.2 mm range.
    bias=g.op('DIVIDE',g.sub(i['CoatH'],i['SteelH']),.30,label='Relative level')
    bias=g.op('MINIMUM',1,g.op('MAXIMUM',-1,bias))
    center=g.sub(.5,g.mul(.26,bias),label='Shifted threshold')
    q=g.add(.5,g.op('DIVIDE',g.sub(i['Paint'],center),.40),clamp=True,label='Transition band')
    cubic=g.mul(g.mul(q,q),g.sub(3,g.mul(2,q)),label='Smoothstep')
    leaky=g.add(i['Paint'],g.mul(.28,bias),clamp=True,label='Negative control')
    cov=g.interp(g.interp(cubic,i['Paint'],i['Linear']),leaky,i['Leak'])
    gate=g.mul(i['Edge'],i['Contact'],label='Eligible edge')
    chip=g.mul(g.mul(i['Wear'],g.interp(gate,1,i['Ungated'])),g.sub(1,i['SkipWear']))
    finish(g.mul(cov,g.sub(1,chip),label='Shared coverage'),cov,chip)

    g,i,finish=new_group('02 | Steel enamel oxide',
        'Steel/C Enamel/C SteelR CoatR SteelH CoatH Weight Oxide Scope Ungated SkipOxide',
        'Albedo/C Rough Metal HeightMM Deposit')
    a=i['Weight']
    dirt=g.mul(g.mul(i['Oxide'],g.interp(i['Scope'],1,i['Ungated'])),g.sub(1,i['SkipOxide']))
    base=g.blend(i['Steel'],i['Enamel'],a,'Scene-linear adhesion')
    bc=g.blend(base,(.075,.031,.012),dirt,'Oxide tint')
    rough=g.interp(g.interp(i['SteelR'],i['CoatR'],a),.84,dirt,'Dry roughness')
    metal=g.mul(g.sub(1,a),g.sub(1,dirt),label='Exposed conductor')
    mm=g.interp(g.mul(i['SteelH'],.20),g.add(g.mul(i['CoatH'],.20),.06),a,'Relief mm')
    finish(bc,rough,metal,mm,dirt)

    g,i,finish=new_group('03 | Tangent reorientation',
        'SteelN/C CoatN/C DetailN/C Weight Average InvertY FlatDetail FlatBase',
        'DryN/V SubstrateN/V GrainN/V')
    up=(0.,0.,1.)
    base=g.norm(g.vblend(g.decode(i['SteelN']),g.decode(i['CoatN']),i['Weight']),'Switch surfaces')
    base=g.vblend(base,up,i['FlatBase'])
    grain=g.vblend(g.decode(i['DetailN']),up,i['FlatDetail'])
    # RNM, proportional form before final normalization. All inputs in one frame.
    t=g.vec('ADD',base,up,'Base plus pole')
    u=g.vec('MULTIPLY',grain,(-1,-1,1),'Detail reflection')
    r=g.norm(g.vec('SUBTRACT',g.scale(t,g.vec('DOT_PRODUCT',t,u)),g.scale(u,g.split(t)[2])),'Reorient')
    avg=g.norm(g.vec('ADD',base,grain),'Naive average')
    n=g.vblend(r,avg,i['Average'])
    n=g.vec('MULTIPLY',n,g.join(1,g.sub(1,g.mul(2,i['InvertY'])),1),'Handedness control')
    finish(n,base,grain)

    g,i,finish=new_group('04 | Rain finish',
        'DryR DryN/V Rain Scope Strength Whole IgnoreScope RoughOnly NormalOnly',
        'Rough Normal/V Wet')
    wet=g.mul(i['Strength'],g.interp(g.mul(i['Rain'],g.interp(i['Scope'],1,i['IgnoreScope'])),1,i['Whole']),label='Explicit scope')
    rough=g.interp(i['DryR'],.125,g.mul(wet,g.sub(1,i['NormalOnly'])),'Wet lobe')
    n=g.norm(g.vblend(i['DryN'],(0,0,1),g.mul(g.mul(.84,wet),g.sub(1,i['RoughOnly']))),'Smooth rain film')
    finish(rough,n,wet)

def material(nearest=True,with_aov=True):
    m=bpy.data.materials.new('M_NorthQuay_07');m.use_nodes=True
    t=m.node_tree;t.nodes.clear();g=Tree(t)
    uv=g.n('UVMap','Unique UV');uv.uv_map='UVMap'
    def im(name,color=False):return g.texture(name,uv.outputs[0],color,nearest)
    def split4(n):return (*g.split(n.outputs['Color']),n.outputs['Alpha'])
    p,w,s,r=split4(im('effects')); e,c,u,v=split4(im('limits')); h0,h1,r0,r1=split4(im('surface'))
    coat=g.group('01 | Coat and wear',Paint=p,Wear=w,Edge=e,Contact=c,SteelH=h0,CoatH=h1)
    color=im('enamel',True);steel=im('steel',True)
    a=coat.outputs['Weight']
    stack=g.group('02 | Steel enamel oxide',Steel=steel.outputs[0],Enamel=color.outputs[0],
        SteelR=r0,CoatR=r1,SteelH=h0,CoatH=h1,Weight=a,Oxide=s,Scope=u)
    n=g.group('03 | Tangent reorientation',SteelN=im('steel_n').outputs[0],CoatN=im('enamel_n').outputs[0],
        DetailN=im('detail_n').outputs[0],Weight=a)
    wet=g.group('04 | Rain finish',DryR=stack.outputs['Rough'],DryN=n.outputs['DryN'],Rain=r,Scope=v,Strength=1.)
    encoded=g.encode(wet.outputs['Normal'])
    mapped=g.n('NormalMap','GL tangent to world');mapped.space='TANGENT';mapped.uv_map='UVMap'
    put(t,mapped.inputs['Color'],encoded)
    shader=g.n('BsdfPrincipled','Opaque surface')
    bsdf={'Base Color':stack.outputs['Albedo'],'Roughness':wet.outputs['Rough'],
          'Metallic':stack.outputs['Metal'],'Normal':mapped.outputs[0]}
    for k,val in bsdf.items():put(t,shader.inputs[k],val)
    end=g.n('OutputMaterial');put(t,end.inputs['Surface'],shader.outputs[0])
    if with_aov:
        values=dict(BC=bsdf['Base Color'],RMH=g.join(bsdf['Roughness'],bsdf['Metallic'],stack.outputs['HeightMM']),
          NTS=encoded,WorldN=g.encode(mapped.outputs[0]),InputRGB=g.join(p,w,s),Controls=g.join(r,wet.outputs['Wet'],stack.outputs['Deposit']),
          Weights=g.join(coat.outputs['Coverage'],a,coat.outputs['Chip']),BaseN=g.encode(n.outputs['SubstrateN']),
          DetailN=g.encode(n.outputs['GrainN']),EnamelLinear=color.outputs[0])
        for name,val in values.items():
            aov=g.n('OutputAOV',name); aov.aov_name='P09_'+name
            put(t,aov.inputs['Color'],val)
    layout(t,294)
    return m

CASES={
 'dry':{'Strength':0},'local':{},'global':{'Whole':1},'edited':{'mask':'edited'},
 'dry_file':{'mask':'dry'},'rough_only':{'RoughOnly':1},'normal_only':{'NormalOnly':1},
 'no_wear':{'SkipWear':1},'no_oxide':{'SkipOxide':1},
 'linear':{'Linear':1},'bad_height':{'Leak':1},'bad_wear':{'UngatedWear':1},
 'bad_stain':{'UngatedStain':1},'bad_scope':{'IgnoreScope':1},
 'bad_gamma':{'mask_srgb':True},'bad_color':{'color_linear':True},
 'bad_average':{'Average':1},'bad_y':{'InvertY':1},'flat_detail':{'FlatDetail':1},'flat_base':{'FlatBase':1},
 'repeat':{}
}

def set_case(m,case):
    d=CASES[case];nodes=m.node_tree.nodes
    nodes['effects'].image=texfile(d.get('mask','effects'),d.get('mask_srgb',False))
    nodes['enamel'].image=texfile('enamel',not d.get('color_linear',False))
    mapping=['Linear SkipWear Leak','SkipOxide','Average InvertY FlatDetail FlatBase','Strength Whole IgnoreScope RoughOnly NormalOnly']
    for j,key in enumerate(groups):
        node=nodes[key]
        for k in mapping[j].split():node.inputs[k].default_value=d.get(k,1.0 if k=='Strength' else 0.)
        if j<2:node.inputs['Ungated'].default_value=d.get(['UngatedWear','UngatedStain'][j],0.)
    m['case']=case

def point(obj,target=(0,0,0)):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def camera(location=(0,0,1),target=(0,0,0),scale=SW):
    bpy.ops.object.camera_add(location=location)
    obj=bpy.context.object;scene.camera=obj; point(obj,target)
    back=(obj.location-Vector(target)).normalized()
    right=Vector((0,1,0)).cross(back).normalized()
    upward=back.cross(right)
    obj.rotation_euler=Matrix((right,upward,back)).transposed().to_euler()
    if scale: obj.data.type='ORTHO';obj.data.ortho_scale=scale
    return obj
def lamp(name,xyz,watts,tint,size=None,target=(0,0,0)):
    l=bpy.data.lights.new(name,'AREA' if size else 'POINT'); l.energy=watts;l.color=tint
    if size:l.shape='RECTANGLE';l.size,l.size_y=size
    else:l.shadow_soft_size=0.
    ob=bpy.data.objects.new(name,l);scene.collection.objects.link(ob)
    ob.location=xyz;point(ob,target);return ob
def plate(m,x=0,z=0):
    mesh=bpy.data.meshes.new('UniqueUV_Plaque')
    a,b=SW/2,SH/2
    mesh.from_pydata([(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0)],[],[(0,1,2,3)])
    mesh.update();uv=mesh.uv_layers.new(name='UVMap')
    for l,pt in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):l.uv=pt
    obj=bpy.data.objects.new('Enamel face | A',mesh);scene.collection.objects.link(obj)
    obj.location=(x,0,z);obj.data.materials.append(m)
    return obj

def aovs(names):
    scene.use_nodes=True;t=scene.node_tree;t.nodes.clear()
    for k in names:
        if k=='Image':continue
        a=scene.view_layers[0].aovs.add();a.name='P09_'+k;a.type='COLOR'
    panel=t.nodes.new('CompositorNodeRLayers')
    f=t.nodes.new('CompositorNodeOutputFile');f.format.file_format='OPEN_EXR'
    f.format.color_mode='RGB';f.format.color_depth='32';f.format.exr_codec='ZIP'
    f.file_slots.clear()
    for key in names:
        f.file_slots.new(key)
        t.links.new(panel.outputs[key if key=='Image' else 'P09_'+key],f.inputs[key])
    return f

def store_case(name,node,items):
    folder=out/'raw'/name;folder.mkdir(exist_ok=True,parents=True)
    node.base_path=str(folder)
    bpy.ops.render.render(write_still=False)
    for k in items:
        path=folder/(k+'0001.exr')
        im=bpy.data.images.load(str(path),check_existing=False)
        buf=np.empty(im.size[0]*im.size[1]*4,dtype=np.float32)
        im.pixels.foreach_get(buf)
        arr=buf.reshape(im.size[1],im.size[0],4)[::-1,:,:3].copy()
        assert np.isfinite(arr).all()
        bpy.data.images.remove(im)
        np.save(folder/(k+'.npy'),arr,allow_pickle=False)
        # EXR stays in the scratch run. This removes only internal redundant
        # intermediates for cases outside the raw linear receipt.
        if name!='local' or k not in ('RMH','NTS','BC','Image'):path.unlink()
    print('SIGNAL_RENDER',name,items,flush=True)

def signals():
    reset();define_groups()
    m=material();plate(m);camera()
    lamp('Point reference',(.073,-.016,.33),3.1,(1,.985,.954))
    all_aovs=['BC','RMH','NTS','WorldN','InputRGB','Controls','Weights','BaseN','DetailN','EnamelLinear','Image']
    node=aovs(all_aovs)
    for c in (args.cases or list(CASES)):
        set_case(m,c)
        store_case(c,node,all_aovs)
    meta={'version':bpy.app.version_string,'render':scene.render.engine,'device':scene.cycles.device,
          'W':W,'H':H,'samples':scene.cycles.samples,'seed':scene.cycles.seed,'filter':scene.cycles.pixel_filter_type,
          'max_bounces':scene.cycles.max_bounces,'active_view':scene.view_settings.view_transform,
          'sampling':'1:1 UV Closest, RGB EXR float32 before display transforms','cases':args.cases or list(CASES),
          'nodes':len(m.node_tree.nodes),'groups':{k:len(v.nodes) for k,v in groups.items()},
          'inputs':{im.name:[im.colorspace_settings.name,im.alpha_mode] for im in images.values()}}
    (proof/'render.json').write_text(json.dumps(meta,indent=2)+'\n')

def pair():
    reset();define_groups()
    first=material();second=first.copy()
    left=plate(first,-SW/2);right=left.copy();right.name='Enamel face | B';scene.collection.objects.link(right)
    right.location.x=SW/2
    for o in (left,right):o.material_slots[0].link='OBJECT'
    left.material_slots[0].material=first;right.material_slots[0].material=second
    camera(scale=SW*2);scene.render.resolution_x=W*2
    lamp('Scope probe',(0,-.05,.45),4.,(1,1,1))
    items=['RMH','Controls','NTS','Image'];file=aovs(items)
    meta={}
    for case in ['both_dry','only_left','shared_error']:
        set_case(first,'dry' if case=='both_dry' else 'local');set_case(second,'dry')
        right.material_slots[0].material=first if case=='shared_error' else second
        meta[case]=dict(shared_mesh=left.data==right.data,shared_material=left.active_material==right.active_material,
                        object_slots=[o.material_slots[0].link for o in (left,right)])
        store_case(case,file,items)
    (proof/'instances.json').write_text(json.dumps(meta,indent=2)+'\n')


def replay():
    reset();define_groups();m=material();set_case(m,'local');plate(m);camera()
    im=bpy.data.images.load(str(proof/'web_stroke.png'),check_existing=False)
    im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
    assert tuple(im.size)==(W,H) and im.channels==4
    m.node_tree.nodes['effects'].image=im
    lamp('Point reference',(.073,-.016,.33),3.1,(1,.985,.954))
    items=['InputRGB','Controls','BC','RMH','NTS','WorldN','Image']
    store_case('web_stroke',aovs(items),items)

if args.stage=='replay':replay()
if args.stage in ('signals','all'): signals()
if args.stage in ('pair','all'): pair()


def solid(name,color,metal,rough):
    m=bpy.data.materials.new(name);m.use_nodes=True
    n=m.node_tree.nodes.get('Principled BSDF')
    n.inputs['Base Color'].default_value=(*color,1);n.inputs['Metallic'].default_value=metal
    n.inputs['Roughness'].default_value=rough
    return m

def timber(index):
    m=solid('Cedar | '+str(index),(.24,.09,.047),0,.63);t=m.node_tree;g=Tree(t)
    d=g.n('TexCoord');coord=g.vec('MULTIPLY',d.outputs['Generated'],(1,.55,1))
    coord=g.vec('ADD',coord,(.27*index,.26*index,0))
    col=g.texture('cedar',coord,True,False);col.extension='REPEAT'
    nm=g.texture('cedar_n',coord,False,False);nm.extension='REPEAT'
    shader=t.nodes.get('Principled BSDF');put(t,shader.inputs['Base Color'],col.outputs[0])
    normal=g.n('NormalMap');normal.inputs['Strength'].default_value=.65;put(t,normal.inputs['Color'],nm.outputs[0])
    put(t,shader.inputs['Normal'],normal.outputs[0]);layout(t,300)
    return m

def block(name,loc,dims,mat,bevel=.001):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new('Small chamfer','BEVEL');b.width=bevel;b.segments=4;b.harden_normals=True
        o.modifiers.new('Clean planes','WEIGHTED_NORMAL')
    return o
def cylinder(name,loc,radius,depth,mat,vertices=48,bevel=.00036):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat)
    b=o.modifiers.new('Machined edge','BEVEL');b.width=bevel;b.segments=3;b.harden_normals=True
    o.modifiers.new('Clean planes','WEIGHTED_NORMAL')
    return o
def tube(name,coords,r,mat,close=False):
    geo=bpy.data.curves.new(name,'CURVE');geo.dimensions='3D';geo.bevel_depth=r;geo.bevel_resolution=4
    pts=geo.splines.new('POLY');pts.points.add(len(coords)-1);pts.use_cyclic_u=close
    for q,p in zip(pts.points,coords):q.co=(*p,1)
    ob=bpy.data.objects.new(name,geo);scene.collection.objects.link(ob);geo.materials.append(mat)
    return ob

def prop(m):
    frame=solid('Dark blue cast steel',(.031,.052,.064),.79,.37)
    zinc=solid('Worn zinc',(.38,.407,.393),.93,.36)
    brass=solid('Warm plated fixings',(.53,.321,.121),.93,.31)
    recess=solid('Slot',(.009,.014,.013),.51,.65)
    mat=solid('Matte slate wall',(.022,.033,.045),0,.79)
    block('Wall',(0,0,-.117),(5.,5.,.10),mat,.0)
    for i in [-1,0,1]:
        block('Cedar plank '+str(i),(0,i*.122,-.030),(.535,.120,.034),timber(i),.0030)
    for x in [-.252,.252]:
        block('Iron cleat',(x,0,-.05),(.026,.375,.024),frame,.0030)
        block('Side strap',(x,0,-.010),(.018,.362,.005),frame,.0017)
        for y in [-.151,-.061,.061,.151]:
            cylinder('Strap rivet',(x,y,-.0067),.004,.0025,brass,32)
        for y in [-.18,.18]:
            block('Reinforcement',(x,y,-.011),(.028,.010,.012),zinc,.0016)
    for x in [-.164,.164]:
        block('Hanger foot',(x,.18,-.031),(.041,.045,.010),frame,.002)
        points=[(x-.015,.176,-.03)]
        points+=[(x+.015*math.cos(t),.205+.015*math.sin(t),-.03) for t in np.linspace(math.pi,0,33)]
        points.append((x+.015,.176,-.03))
        tube('Suspension loop',points,.0038,brass)
        for dx in (-.015,.015):
            cylinder('Hanger pin',(x+dx,.19,-.024),.003,.004,zinc)
    block('Shadow gasket',(0,0,-.011),(.462,.312,.008),recess,.0035)
    block('Pressed tray',(0,0,-.0059),(.460,.310,.011),frame,.0040)
    for y in (-.1521,.1521):
        block('Folded edge',(0,y,-.0007),(.457,.0036,.0048),zinc,.0015)
    for x in (-.2271,.2271):
        block('Folded edge',(x,0,-.0007),(.0036,.306,.0048),zinc,.0015)
    plate(m,z=0)
    for x0 in (45,723):
        for y0 in (45,467):
            x=(x0/W-.5)*SW;y=(.5-y0/H)*SH
            cylinder('Gasket',(x,y,.0006),.009,.00115,recess)
            cylinder('Washer',(x,y,.00153),.00815,.00117,zinc)
            cylinder('Hex head',(x,y,.00318),.0062,.0032,brass,6,.00044)
            cylinder('Polished cap',(x,y,.00478),.0041,.00070,brass,32,.00025)
            slot=block('Screw slot',(x,y,.00515),(.0066,.00077,.00014),recess,.000064)
            slot.rotation_euler.z=.83+4.65*x+7.71*y
    for y in (-.166,.166):
        for x in (-.211,.211):
            cylinder('Cedar pin',(x,y,-.0125),.003,.00185,frame,32)
    return dict(objects=len(scene.objects),material_count=len(bpy.data.materials))

def save_image(name):
    scene.render.filepath=str(proof/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    print('STUDIO',name,scene.cycles.samples,flush=True)
def hero():
    reset();define_groups();m=material(False,False)
    set_case(m,'local')
    counts=prop(m)
    scene.cycles.samples=args.samples;scene.cycles.max_bounces=4
    scene.cycles.use_denoising=bool(getattr(bpy.app.build_options,'openimagedenoise',False))
    scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=3
    scene.cycles.pixel_filter_type='BLACKMAN_HARRIS'
    scene.render.resolution_x=args.width;scene.render.resolution_y=round(args.width*.74)
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.54,.66,.80,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.32
    cam=camera((.352,.233,1.032),(0,.008,-.013),None);cam.data.lens=59;cam.data.clip_start=.006
    lamp('Broad warm box',(-.41,.38,.40),5.1,(1,.846,.684),(.48,.31))
    light=lamp('Window reflected in wet film',(-.046,-.12,.435),.83,(.76,.91,1),(.075,.36),(.076,-.016,0))
    light.rotation_euler.rotate_axis('Z',-.28)
    lamp('Right edge',(.41,.11,.096),2.3,(.56,.75,1),(.097,.385))
    lamp('Top rim',(.032,.418,.046),2.1,(1,.786,.494),(.48,.08))
    if args.stage!='pack':
        for case in ['local','dry','global']:
            set_case(m,case);save_image('studio_'+case)
    set_case(m,'local')
    # Save an editable hero, without hidden Python, temporary paths or compositors.
    scene.render.filepath='//north_quay_'
    bpy.context.view_layer.objects.active=bpy.data.objects['Enamel face | A']
    for obj in scene.objects:obj.select_set(obj==bpy.context.view_layer.objects.active)
    for im in list(bpy.data.images):
        if im in images.values() and im.users>0:
            im.pack()
            name='//inputs/'+Path(im.filepath).name
            # Clear the old path tails in Blender's fixed-width saved fields.
            im.filepath_raw=name.ljust(max(len(im.filepath.encode()),len(name)))
            im.filepath_raw=name
            for chunk in im.packed_files:
                chunk.filepath=name.ljust(max(len(chunk.filepath.encode()),len(name)))
                chunk.filepath=name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and getattr(space,'params',None):
                    space.params.directory=b'//'.ljust(max(3,len(space.params.directory)))
                    space.params.directory=b'//'
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
                area.spaces.active.shading.color_type='TEXTURE'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(proof/'NorthQuay_07.blend'),compress=True,relative_remap=False)
    counts.update(version=bpy.app.version_string,device=scene.cycles.device,samples=scene.cycles.samples,
                  resolution=[scene.render.resolution_x,scene.render.resolution_y],max_bounces=scene.cycles.max_bounces,
                  denoise=scene.cycles.use_denoising,seed=scene.cycles.seed,view=scene.view_settings.view_transform,
                  texture_filter='Linear',render_cases=['local','dry','global'])
    if args.stage!='pack':(proof/'studio.json').write_text(json.dumps(counts,indent=2)+'\n')

def reopen():
    global scene
    bpy.ops.wm.open_mainfile(filepath=str(proof/'NorthQuay_07.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    imgs=[im for im in bpy.data.images if im.source=='FILE' and im.users>0]
    assert len(imgs)==10 and all(im.packed_file for im in imgs),[(im.name,im.filepath) for im in imgs]
    assert all(im.filepath.startswith('//inputs/') for im in imgs)
    assert all(c.filepath==im.filepath for im in imgs for c in im.packed_files)
    assert all(bytes(im.packed_file.data)==(source/Path(im.filepath).name).read_bytes() for im in imgs)
    assert scene.render.engine=='CYCLES' and scene.cycles.device=='CPU'
    assert len(bpy.data.texts)==0
    assert all(im.alpha_mode=='CHANNEL_PACKED' for im in imgs)
    assert bpy.data.objects['Enamel face | A'].active_material['case']=='local'
    scene.render.resolution_percentage=33;scene.cycles.samples=4
    save_image('reopened')
    meta=dict(packed_images=len(imgs),scripts=len(bpy.data.texts),packed=True,all_bytes_match=True,all_paths_relative=True,
              engine=scene.render.engine,images=[im.name for im in imgs],groups=[g.name for g in bpy.data.node_groups])
    (proof/'reopen.json').write_text(json.dumps(meta,indent=2)+'\n')

if args.stage in ('hero','all','pack'):hero()
if args.stage in ('reopen','all'):reopen()

