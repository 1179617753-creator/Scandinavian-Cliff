"""Render the actual packed textures from the reopened file on CPU. No scene changes are saved."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

dest=Path(sys.argv[sys.argv.index('--')+1])
if (not bpy.app.background or dest.exists() or Path(bpy.data.filepath).name!='Workbench.blend'
        or dest.suffix.lower()!='.jpg'):
    raise RuntimeError('Use a new JPEG destination and the supplied workbench in background mode.')
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=128
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.015
s.cycles.adaptive_min_samples=24
s.cycles.seed=19
s.cycles.max_bounces=3
s.cycles.use_denoising=False
s.render.resolution_percentage=100
s.render.resolution_x=1600
s.render.resolution_y=1080
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=95
# The filename stamp also writes a JPEG comment when no visible stamping is enabled.
s.render.use_stamp_filename=False
s.render.use_stamp_hostname=False
s.render.use_stamp_date=False
s.render.filepath=str(dest)
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.78,.86,1.,1)
bg.inputs['Strength'].default_value=.53
aim=Vector((0,0,1.17))


def point(ob,position):
    ob.location=position
    ob.rotation_euler=(aim-ob.location).to_track_quat('-Z','Y').to_euler()


def lamp(label,position,energy,width,color):
    lamp_data=bpy.data.lights.new(label,'AREA')
    ob=bpy.data.objects.new(label,lamp_data)
    s.collection.objects.link(ob)
    point(ob,position)
    lamp_data.energy=energy
    lamp_data.shape='DISK'
    lamp_data.size=width
    lamp_data.color=color


def slab(label,position,size,rgb):
    bpy.ops.mesh.primitive_cube_add(size=1,location=position)
    obj=bpy.context.object
    obj.name=label
    obj.dimensions=size
    mat=bpy.data.materials.new(label+' paint')
    mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*rgb,1)
    obj.data.materials.append(mat)


slab('Render floor',(0,0,-.051),(16,16,.1),(.29,.37,.43))
slab('Render wall',(0,.43,2),(16,.1,12),(.37,.445,.47))
lamp('Window',(-3.6,-3.1,5.7),460.,2.6,(1.,.895,.76))
lamp('Bounce',(3.8,-2.8,3.1),235.,3.2,(.8,.9,1.))
cam=bpy.data.cameras.new('Review')
s.camera=bpy.data.objects.new('Review',cam)
s.collection.objects.link(s.camera)
cam.type='ORTHO'
cam.ortho_scale=4.63
point(s.camera,(2.65,-9.5,3.40))
bpy.ops.render.render(write_still=True)
if not dest.is_file():
    raise RuntimeError('JPEG was not produced')
if b'Blender:File:' in dest.read_bytes():
    raise RuntimeError('Unexpected source path in JPEG metadata')
