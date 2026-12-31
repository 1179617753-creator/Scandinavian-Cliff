"""Two small-aperture negative controls. Compare to K_O0 and K_O45 in the views directory."""
import argparse
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import stage, add_meshes, VARIANTS, Model, for_pose, CAM_BASE, bpy, update_masks

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    old=CAM_BASE['aperture_m']
    try:
        CAM_BASE['aperture_m']=.47
        scene=stage(argparse.Namespace(samples=48))
        add_meshes(scene,Model(VARIANTS['K']).build())
        for pose in ('O0','O45'):
            q,station=for_pose(scene,pose)
            assert station==-1
            update_masks(q,station)
            scene.render.resolution_percentage=100
            scene.render.filepath=str(out/f'K_{pose}_047.png')
            bpy.ops.render.render(write_still=True)
    finally:
        CAM_BASE['aperture_m']=old
    print('APERTURE_IMAGES_OK')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]).out.resolve())
