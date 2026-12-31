"""FBX transport fixtures: freeze reference loop triangles, export separately, then reimport."""
import sys
from pathlib import Path
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_io import read_object,save_json

mode,folder=sys.argv[sys.argv.index('--')+1:]
dest=Path(folder)
keys=('A_Arc','B_Screen','B_Trim')
if not bpy.app.background:
    raise RuntimeError('Background Blender required')
if mode=='write':
    if Path(bpy.data.filepath).resolve()!=(dest/'Workbench.blend').resolve():
        raise RuntimeError('Expected generated Workbench.blend')
    raw={k:read_object(bpy.data.objects[k]) for k in keys}
    # A fresh, unsaved background scene keeps the source's absolute filename out of FBX metadata.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1.
    for key in keys:
        path=dest/(key+'.fbx')
        if path.exists():
            raise FileExistsError(path)
        src=raw[key]
        ordered=[i for t in src['tris'] for i in t[1:]]
        m=bpy.data.meshes.new('SM_'+key)
        m.from_pydata(src['verts'],[],[[src['loops'][i] for i in t[1:]] for t in src['tris']])
        if m.validate():
            raise RuntimeError('Unexpected conversion fix')
        m.update()
        for p in m.polygons:
            p.use_smooth=True
        sharp={tuple(sorted((v,w))) for v,w,seam,hard in src['edges'] if hard}
        for e in m.edges:
            e.use_edge_sharp=e.key in sharp
        for layer in src['order']:
            target=m.uv_layers.new(name=layer,do_init=False)
            for index,li in enumerate(ordered):
                target.data[index].uv=src['uv'][layer][li]
        m.uv_layers.active_index=0
        m.uv_layers[0].active_render=True
        m.normals_split_custom_set([src['normals'][i] for i in ordered])
        m.update()
        for old in bpy.context.selected_objects:
            old.select_set(False)
        ob=bpy.data.objects.new('SM_'+key,m)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active=ob
        ob.select_set(True)
        bpy.context.view_layer.update()
        status=bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},
                use_mesh_modifiers=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
                global_scale=1.,axis_forward='-Y',axis_up='Z',mesh_smooth_type='EDGE',
                use_tspace=True,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',
                embed_textures=False,use_custom_props=False,use_metadata=False)
        if 'FINISHED' not in status or not path.is_file():
            raise RuntimeError('export failed '+key)
elif mode=='read':
    if bpy.data.filepath or (dest/'fbx_import.json').exists():
        raise RuntimeError('Use a fresh background process and output path')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1.
    raw={}
    for key in keys:
        status=bpy.ops.import_scene.fbx(filepath=str(dest/(key+'.fbx')),use_image_search=False,
                         use_custom_normals=True,use_anim=False,use_custom_props=False,global_scale=1.)
        bpy.context.view_layer.update()
        if 'FINISHED' not in status:
            raise RuntimeError('import failed '+key)
        raw[key]=read_object(bpy.data.objects['SM_'+key])
    save_json(dest/'fbx_import.json',dict(blender=bpy.app.version_string,objects=raw))
else:
    raise ValueError(mode)
