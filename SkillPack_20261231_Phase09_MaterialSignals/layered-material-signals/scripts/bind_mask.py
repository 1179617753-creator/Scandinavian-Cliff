"""Bind an exported data mask to a new copy of the original NorthQuay fixture.
Use a fresh Blender process. Refuses to overwrite an existing file or modify
other objects' material bindings. No third-party Python package is required.
"""
from pathlib import Path
import bpy,argparse,json,struct,sys,zlib

def validate_mask(path):
    if not path.is_file() or path.stat().st_size>3*1024*1024:
        raise ValueError('Expected a PNG under 3 MiB')
    data=path.read_bytes()
    if data[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('PNG signature')
    p=8;header=False;end=False
    while p+12<=len(data):
        n,tag=struct.unpack('>I4s',data[p:p+8])
        if p+n+12>len(data):raise ValueError('Truncated chunk')
        if zlib.crc32(data[p+4:p+8+n])!=struct.unpack('>I',data[p+8+n:p+12+n])[0]:
            raise ValueError('Invalid PNG CRC')
        if tag==b'IHDR':
            if p!=8 or n!=13 or struct.unpack('>2I5B',data[p+8:p+21])!=(768,512,8,6,0,0,0):
                raise ValueError('Needs an unmodified 768 x 512 RGBA8 non-interlaced PNG')
            header=True
        if tag==b'acTL':raise ValueError('Animated inputs are unsupported')
        if tag==b'IEND':
            end=n==0 and p+12==len(data)
            break
        p+=12+n
    if not header or not end:raise ValueError('Incomplete PNG')
    return data

def main(args):
    if not bpy.app.background:raise RuntimeError('Use an isolated background Blender process')
    original=args.scene.resolve();mask=args.mask.resolve();dest=args.output.resolve()
    if dest.suffix.lower()!='.blend' or dest.exists() or dest in (original,mask):
        raise ValueError('Choose a new .blend destination')
    data=validate_mask(mask)
    bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False,use_scripts=False)
    o=bpy.data.objects.get('Enamel face | A')
    if not o or not o.active_material or o.active_material.name!='M_NorthQuay_07':
        raise ValueError('This helper targets the supplied NorthQuay fixture only')
    prior=o.active_material
    if not prior.use_nodes or prior.node_tree.nodes.get('effects') is None or len(bpy.data.texts):
        raise ValueError('Unexpected material graph or scene')
    slot=o.material_slots[0]
    m=prior.copy();m.name='M_NorthQuay_07_Updated'
    slot.link='OBJECT';slot.material=m
    im=bpy.data.images.load(str(mask),check_existing=False)
    im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
    if tuple(im.size)!=(768,512) or im.channels!=4:raise ValueError('Dimensions')
    im.pack();name='//inputs/web_mask.png';im.name='Web edit / DATA'
    im.filepath_raw=name.ljust(max(len(im.filepath.encode()),len(name)))
    im.filepath_raw=name
    for chunk in im.packed_files:
        chunk.filepath=name.ljust(max(len(chunk.filepath.encode()),len(name)))
        chunk.filepath=name
    node=m.node_tree.nodes['effects'];node.image=im
    if bytes(im.packed_file.data)!=data or prior.node_tree.nodes['effects'].image==im:
        raise ValueError('Packing or copy isolation failed')
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type=='FILE_BROWSER' and getattr(space,'params',None):
                    space.params.directory=b'//'.ljust(max(3,len(space.params.directory)))
                    space.params.directory=b'//'
    bpy.context.preferences.filepaths.save_version=0
    dest.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
    o=bpy.data.objects['Enamel face | A'];m=o.active_material
    bound=m.node_tree.nodes['effects'].image
    assert bytes(bound.packed_file.data)==data and bound.colorspace_settings.name=='Non-Color' and bound.alpha_mode=='CHANNEL_PACKED'
    assert o.material_slots[0].link=='OBJECT' and m.name=='M_NorthQuay_07_Updated'
    assert all(f.filepath==bound.filepath for f in bound.packed_files)
    print('REBIND_OK',json.dumps(dict(object=o.name,slot=0,packed_bytes=len(data),byte_equal=True,
        color=bound.colorspace_settings.name,mode=bound.alpha_mode,binding=o.material_slots[0].link)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ['scene','mask','output']:p.add_argument(k,type=Path)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))

