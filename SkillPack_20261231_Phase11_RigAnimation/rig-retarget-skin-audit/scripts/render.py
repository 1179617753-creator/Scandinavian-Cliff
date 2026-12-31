"""Render the actual animated Blender assets on a neutral stage. No external assets."""
import bpy, sys, math
from pathlib import Path
from mathutils import Vector

def aim(o,at):
    o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler()

def render(folder,mode):
    if not bpy.app.background: raise RuntimeError('Run in background mode.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    dst=folder/'visuals'; dst.mkdir(exist_ok=True)
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.render.fps=30
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.threads_mode='FIXED'
    sc.render.threads=6
    sc.cycles.samples=128 if mode=='hero' else (4 if mode=='quick' else 32)
    sc.cycles.max_bounces=3 if mode=='hero' else 2
    sc.cycles.sample_clamp_indirect=2.0
    sc.cycles.use_denoising=False
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.035
    sc.render.use_persistent_data=True
    sc.render.resolution_x,sc.render.resolution_y=(1920,1200) if mode=='hero' else ((880,550) if mode=='quick' else (1024,640))
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Sky')
    sc.world.use_nodes=True
    sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.23,.29,.38,1.)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=.40
    def lighting(name,loc,energy,color,size,aimat=(0,0,.8)):
        data=bpy.data.lights.new(name,type='AREA')
        data.energy=energy
        data.color=color
        data.shape='DISK'; data.size=size
        ob=bpy.data.objects.new(name,data)
        sc.collection.objects.link(ob)
        ob.location=loc
        aim(ob,aimat)
    lighting('Key',(-2.9,-3.8,4.4),440,(1.,.89,.77),3.2)
    lighting('Fill',(3.3,-2.1,2.8),255,(.68,.86,1.),3.1)
    lighting('Rim',(.7,2.8,3.6),575,(.77,.89,1.),2.2)
    lighting('Pin',(-3.3,1.6,1.9),165,(1.,.58,.25),1.4)
    ca=bpy.data.cameras.new('Portrait')
    cam=bpy.data.objects.new(ca.name,ca); sc.collection.objects.link(cam)
    sc.camera=cam
    cam.location=(0,-6.,2.26)
    aim(cam,(0,0,.79))
    ca.type='ORTHO'; ca.ortho_scale=3.44
    def matte(label,col,metal=.0,rough=.48):
        m=bpy.data.materials.new(label)
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*col,1.)
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
        return m
    deck=matte('Deck',(.025,.043,.065))
    base=matte('Turntable',(.078,.11,.146),.25)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.050))
    bpy.context.object.data.materials.append(deck)
    for i,tag in enumerate('AB'):
        with bpy.data.libraries.load(str(folder/'Blender'/('Moss_'+tag+'.blend')),link=False) as (a,b):
            b.objects=list(a.objects)
        for ob in b.objects:
            sc.collection.objects.link(ob)
        rig,=[ob for ob in b.objects if ob.type=='ARMATURE']
        x=[-.765,.765][i]
        rig.location.x=x
        rig.rotation_euler.z=math.radians([32,-34][i] if mode!='loop' else [40,63][i])
        bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.710,depth=.05,location=(x,0,-.025))
        obj=bpy.context.object; obj.data.materials.append(base)
        bevel=obj.modifiers.new('Rim','BEVEL'); bevel.width=.011; bevel.segments=3
        bpy.ops.mesh.primitive_torus_add(major_radius=.662,minor_radius=.0034,major_segments=96,minor_segments=8,location=(x,0,.0001))
        bpy.context.object.data.materials.append(matte('Index',[(.99,.285,.038),(.022,.52,.54)][i],.25))
    if mode=='loop':
        outdir=dst/'frames'; outdir.mkdir(exist_ok=True)
        sc.frame_start=0; sc.frame_end=39
        sc.render.filepath=str(outdir/'walk_')
        bpy.ops.render.render(animation=True)
    else:
        sc.frame_set(6)
        sc.render.filepath=str(dst/(mode+'.png'))
        bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    d,mode=sys.argv[sys.argv.index('--')+1:]
    render(Path(d).resolve(),mode)
