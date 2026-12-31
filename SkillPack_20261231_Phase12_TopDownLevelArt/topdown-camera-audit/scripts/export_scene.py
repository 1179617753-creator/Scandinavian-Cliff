"""Create a self-contained editable .blend from original geometry. No external assets.
Run in a new background process only. The output uses 16:9 static cameras.
"""
from pathlib import Path
import sys
import argparse
import json
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import SCENE, VARIANTS, CAMERAS, Camera, stage, Model, add_meshes, elevation


def layer(scene,name,hide=False):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    c.hide_render=hide
    return c


def move(obj,c):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    c.objects.link(obj)


def labels(scene):
    dest=layer(scene,'08 Guides - hidden in render',True)
    for name,(x,y) in SCENE['nodes'].items():
        z=elevation(y) if abs(x)<1.66 else 0.
        marker=bpy.data.objects.new('Anchor.'+name,None)
        dest.objects.link(marker)
        marker.location=(x,y,z+.18)
        marker.empty_display_type='CIRCLE'
        marker.empty_display_size=.33
        marker.show_name=True
        marker.show_in_front=True
        marker['anchor_id']=name
        marker['floor']='yard'
        marker['negative_control']=name=='bad_loot'
    for name,nodes in SCENE['routes'].items():
        data=bpy.data.curves.new('Route.'+name,type='CURVE')
        data.dimensions='3D'
        data.bevel_depth=.037
        data.resolution_u=1
        points=[]
        for a,b in zip(nodes,nodes[1:]):
            x,y=SCENE['nodes'][a]
            u,v=SCENE['nodes'][b]
            count=max(1,int(((u-x)**2+(v-y)**2)**.5*12))
            for i in range(count):
                r=i/count
                points.append((x+(u-x)*r,y+(v-y)*r))
        points.append(SCENE['nodes'][nodes[-1]])
        spl=data.splines.new('POLY')
        spl.points.add(len(points)-1)
        for target,(x,y) in zip(spl.points,points):
            z=elevation(y) if abs(x)<1.66 else 0.
            target.co=(x,y,z+.13,1.)
        obj=bpy.data.objects.new(data.name,data)
        obj.show_in_front=True
        obj['route_id']=name
        obj['anchor_order']=' > '.join(nodes)
        dest.objects.link(obj)
    dest.hide_viewport=True


def build(out,variant):
    if out.exists() or out.suffix.lower()!='.blend':
        raise ValueError('Specify a new .blend file.')
    out.parent.mkdir(exist_ok=True,parents=True)
    scene=stage(argparse.Namespace(samples=48))
    scene.name='Mistford.'+variant
    scene.render.filepath='//Mistford.png'
    scene.render.use_persistent_data=False
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene['fixture']='Original Mistford geometry / independent camera tests'
    scene['variant']=variant
    scene['basis']='X east | Y north | Z up | metres'
    scene['guides']='Toggle the viewport switch on 08 Guides. Lines do not imply navigation.'
    model=Model(VARIANTS[variant]).build()
    add_meshes(scene,model)
    terrain=layer(scene,'01 Ground and water')
    buildings=layer(scene,'02 Architecture')
    details=layer(scene,'03 Small props')
    plants=layer(scene,'04 Vegetation')
    targets=layer(scene,'05 Gameplay and landmarks')
    lighting=layer(scene,'06 Lighting')
    cams=layer(scene,'07 Cameras - static 16x9')
    for obj in list(scene.objects):
        if obj.type=='LIGHT':
            move(obj,lighting)
        elif obj.type=='MESH':
            name=obj.name
            if name in ('hero','sun','threat','chest'):
                dst=targets
            elif name in ('bamboo','undergrowth','petals','fallen'):
                dst=plants
            elif name in ('gate','bridgewood','shrine','teahouse','veil','stairs'):
                dst=buildings
            elif name in ('land','bank','water','paving','inlay','creek','grid'):
                dst=terrain
            else:
                dst=details
            obj['semantic_group']=name
            move(obj,dst)
    base=scene.camera
    move(base,cams)
    slots=[k for k,p in CAMERAS.items() if 'station' not in p and 'resolution' not in p]
    for i,k in enumerate(slots):
        obj=base if i==0 else base.copy()
        if i:
            obj.data=base.data.copy()
            cams.objects.link(obj)
        obj.name='Cam.'+k
        obj.data.name='Lens.'+k
        obj['pose_id']=k
        scene.camera=obj
        Camera(scene,k)
    scene.camera=scene.objects['Cam.O0']
    labels(scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.region_3d.view_perspective='CAMERA'
                sp.shading.type='SOLID'
                sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False
    for mat in bpy.data.materials:
        if mat.use_nodes:
            bsdf=mat.node_tree.nodes.get('Principled BSDF')
            if bsdf:
                mat.diffuse_color=bsdf.inputs['Base Color'].default_value
    bpy.context.view_layer.update()
    assert len(cams.objects)==16
    assert not bpy.data.libraries and not bpy.data.texts
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=False,copy=True,check_existing=False)
    print('MODEL_WRITTEN',len(slots),'static cameras',len(scene.objects),'objects')


def check(path,variant):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    assert s['variant']==variant and s.camera.name=='Cam.O0'
    assert not bpy.data.libraries and not bpy.data.texts
    assert not [im for im in bpy.data.images if im.source=='FILE' and im.filepath]
    assert sum(o.type=='CAMERA' for o in s.objects)==16
    assert sum(o.name.startswith('Anchor.') for o in s.objects)==len(SCENE['nodes'])
    assert sum(o.name.startswith('Route.') for o in s.objects)==3
    assert s.objects['Cam.P0'].data.type=='PERSP'
    assert s.objects['Cam.O0'].data.type=='ORTHO'
    assert bpy.data.collections['08 Guides - hidden in render'].hide_render
    assert s.render.filepath=='//Mistford.png'
    n=sum(len(o.data.polygons) for o in s.objects if o.type=='MESH')
    print('MODEL_VERIFIED',variant,n,'mesh faces',len(s.objects),'objects')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--file',required=True,type=Path)
    p.add_argument('--variant',choices=['A','B','C','D','E','F','G','W'],default='B')
    p.add_argument('--check',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    path=a.file.resolve()
    if a.check:
        check(path,a.variant)
    else:
        build(path,a.variant)
        check(path,a.variant)
