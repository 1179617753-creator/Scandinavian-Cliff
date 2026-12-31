"""Extract raw values only. No builder or acceptance logic is needed to read a file."""
import bpy
import hashlib
import json
from pathlib import Path
import sys


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf8')


def prepare_save():
    """Keep imported file names relative in both image and packed-file records."""
    # Blender serializes fixed-size character buffers, including bytes past the first NUL.
    # Overwrite any old absolute path tail before setting the final relative reference.
    for image in bpy.data.images:
        if image.packed_file:
            image.filepath_raw='//'+' '*1000
            image.filepath_raw='//'+image.name
        for packed in image.packed_files:
            packed.filepath='//'+' '*1000
            packed.filepath='//'+image.name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and space.params is not None:
                    space.params.directory=b'//' + b' '*1000
                    space.params.directory=b'//'
    bpy.context.scene.render.filepath='//renders/'


def read_object(obj):
    m = obj.data
    m.calc_loop_triangles()
    uv = {lay.name: [list(loop.uv) for loop in lay.data] for lay in m.uv_layers}
    # Export a transient tangent basis computed by Blender, conditional on UV0.
    basis = []
    if uv:
        try:
            m.calc_tangents(uvmap=m.uv_layers[0].name)
            basis = [[*l.tangent, l.bitangent_sign] for l in m.loops]
        except RuntimeError:
            pass
    out = dict(name=obj.name, mesh=m.name, unit_m=float(bpy.context.scene.unit_settings.scale_length),
               matrix=[list(row) for row in obj.matrix_world], verts=[list(v.co) for v in m.vertices],
               loops=[l.vertex_index for l in m.loops], faces=[list(p.loop_indices) for p in m.polygons],
               tris=[[t.polygon_index, *t.loops] for t in m.loop_triangles],
               edges=[[*e.vertices, int(e.use_seam), int(e.use_edge_sharp)] for e in m.edges],
               normals=[list(n.vector) for n in m.corner_normals], tangents=basis, uv=uv, order=list(uv),
               active=m.uv_layers.active_index, render=[i for i,l in enumerate(m.uv_layers) if l.active_render],
               materials=[mat.name if mat else None for mat in m.materials])
    if basis:
        m.free_tangents()
    return out


def snapshot():
    bpy.context.view_layer.update()
    return dict(blender=bpy.app.version_string, objects={ob.name:read_object(ob)
                for ob in sorted(bpy.context.scene.objects, key=lambda x:x.name) if ob.type=='MESH'},
                images={im.name:dict(size=list(im.size), packed=im.packed_file is not None,
                         sha256=hashlib.sha256(im.packed_file.data).hexdigest() if im.packed_file else None)
                        for im in bpy.data.images if im.type=='IMAGE' and im.users})


if __name__=='__main__':
    # Open via the CLI before running this script, with --disable-autoexec.
    dest=Path(sys.argv[sys.argv.index('--')+1])
    if dest.exists():
        raise FileExistsError(dest)
    args=sys.argv[sys.argv.index('--')+2:]
    if args:
        obj=bpy.context.scene.objects.get(args[0])
        if not obj or obj.type!='MESH':
            raise ValueError('Expected one named mesh object in the current scene')
        if obj.modifiers or obj.data.shape_keys:
            raise ValueError('Create a static evaluated copy before inspecting modifiers or shape keys')
        bpy.context.view_layer.update()
        save_json(dest,read_object(obj))
    else:
        save_json(dest,snapshot())
