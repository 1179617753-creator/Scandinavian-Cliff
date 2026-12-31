"""Run under Blender 4.3.2. No saved startup settings, downloads or external assets."""
import sys
from pathlib import Path
import argparse
from math import radians, sin, cos, tan, atan, degrees
import csv
import json
import gc

import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from model import SCENE, Model, elevation  # noqa: E402

VARIANTS = SCENE['variants']
CAMERAS = SCENE['poses']
CAM_BASE = SCENE['camera']


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--variants',default=','.join(VARIANTS))
    p.add_argument('--render',choices=('selected','all','off'),default='selected')
    p.add_argument('--poses',default='')
    p.add_argument('--scale',type=int,default=100,help='Render scale in percent, does not change nominal probe pixels')
    p.add_argument('--samples',type=int,default=48)
    p.add_argument('--skip-audit',action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert 5<=args.scale<=100 and 1<=args.samples<=512
    assert set(args.variants.split(',')) <= set(VARIANTS)
    assert not args.poses or set(args.poses.split(',')) <= set(CAMERAS)
    return args


def rgb(code):
    srgb = [int(code[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in srgb)


def material(code):
    if code in bpy.data.materials:
        return bpy.data.materials[code]
    color,_,power=code.partition('+')
    mat=bpy.data.materials.new(code)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value=(*rgb(color),1)
    node.inputs['Roughness'].default_value=.84
    node.inputs['Specular IOR Level'].default_value=.16
    if power:
        mat.cycles.emission_sampling='NONE'
        node.inputs['Emission Color'].default_value=(*rgb(color),1)
        node.inputs['Emission Strength'].default_value=float(power)
    return mat


def new_light(scene,name,kind,pos,power,color,radius):
    bulb=bpy.data.lights.new(name,kind)
    bulb.energy=power
    bulb.color=color
    if kind=='POINT':
        bulb.shadow_soft_size=radius
    elif kind=='SUN':
        bulb.angle=radius
    obj=bpy.data.objects.new(name,bulb)
    scene.collection.objects.link(obj)
    obj.location=pos
    if kind=='SUN':
        obj.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    return obj


def stage(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=args.samples
    s.cycles.sample_clamp_direct=6
    s.cycles.sample_clamp_indirect=3
    s.cycles.seed=SCENE['seed']
    s.cycles.max_bounces=1
    s.cycles.transparent_max_bounces=24
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=0
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=False
    s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=40
    s.render.resolution_percentage=100
    s.render.film_transparent=False
    s.view_settings.view_transform='Standard'
    s.view_settings.exposure=-.24
    s.world=bpy.data.worlds.new('Overcast sky')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.54,.74,1,1)
    bg.inputs['Strength'].default_value=.74
    new_light(s,'Sun through clouds','SUN',(-6,-4,11),2.18,(1,.91,.72),radians(13))
    data=bpy.data.cameras.new('Audit')
    cam=bpy.data.objects.new('View',data)
    s.collection.objects.link(cam)
    s.camera=cam
    # Edge-aware filtering in Blender's compositor. No external denoiser required.
    s.use_nodes=True
    tree=s.node_tree
    tree.nodes.clear()
    frame=tree.nodes.new('CompositorNodeRLayers')
    output=tree.nodes.new('CompositorNodeComposite')
    smooth=tree.nodes.new('CompositorNodeBilateralblur')
    smooth.iterations=1
    smooth.sigma_color=.112
    smooth.sigma_space=1.32
    tree.links.new(frame.outputs['Image'],smooth.inputs['Image'])
    tree.links.new(frame.outputs['Image'],smooth.inputs['Determinator'])
    tree.links.new(smooth.outputs['Image'],output.inputs['Image'])
    return s



def cut_shader(src, dual=False):
    """Screen-space cutout, only for primary camera rays. Keep opaque shadows."""
    key='cut:'+src.name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    mat=src.copy()
    mat.name=key
    tree=mat.node_tree
    new,link=tree.nodes.new,tree.links.new
    coord=new('ShaderNodeTexCoord')
    diff=new('ShaderNodeVectorMath')
    diff.name='Cut centre'
    diff.operation='SUBTRACT'
    link(coord.outputs['Window'],diff.inputs[0])
    scale=new('ShaderNodeVectorMath')
    scale.name='Frame pixels'
    scale.operation='MULTIPLY'
    link(diff.outputs[0],scale.inputs[0])
    dist=new('ShaderNodeVectorMath')
    dist.operation='LENGTH'
    link(scale.outputs[0],dist.inputs[0])
    test=new('ShaderNodeMath')
    test.name='Cut radius'
    test.operation='LESS_THAN'
    link(dist.outputs['Value'],test.inputs[0])
    ray=new('ShaderNodeLightPath')
    is_primary=new('ShaderNodeMath')
    is_primary.operation='MULTIPLY'
    if dual:
        delta=new('ShaderNodeVectorMath')
        delta.name='Danger centre'
        delta.operation='SUBTRACT'
        link(coord.outputs['Window'],delta.inputs[0])
        pixels=new('ShaderNodeVectorMath')
        pixels.name='Danger frame'
        pixels.operation='MULTIPLY'
        link(delta.outputs[0],pixels.inputs[0])
        dist2=new('ShaderNodeVectorMath')
        dist2.operation='LENGTH'
        link(pixels.outputs[0],dist2.inputs[0])
        test2=new('ShaderNodeMath')
        test2.name='Danger radius'
        test2.operation='LESS_THAN'
        link(dist2.outputs['Value'],test2.inputs[0])
        union=new('ShaderNodeMath')
        union.operation='MAXIMUM'
        link(test.outputs[0],union.inputs[0])
        link(test2.outputs[0],union.inputs[1])
        link(union.outputs[0],is_primary.inputs[0])
    else:
        link(test.outputs[0],is_primary.inputs[0])
    link(ray.outputs['Is Camera Ray'],is_primary.inputs[1])
    mix=new('ShaderNodeMixShader')
    transparent=new('ShaderNodeBsdfTransparent')
    link(is_primary.outputs[0],mix.inputs[0])
    link(tree.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
    link(transparent.outputs[0],mix.inputs[2])
    link(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    return mat


def actor_position(station):
    if station<0:
        return Vector(SCENE['probes']['hero']['center'])
    x,y=SCENE['follow'][station]
    return Vector((x,y,(elevation(y) if abs(x)<1.66 else 0)+.93))


def aperture(cam,station):
    p=actor_position(station)
    x,y,z=cam.project(p)
    radius=abs(cam.project(p+cam.right*CAM_BASE['aperture_m'])[0]-x)
    return x,y,radius


def danger_aperture(cam):
    p=Vector(SCENE['probes']['threat']['center'])
    x,y,z=cam.project(p)
    return x,y,abs(cam.project(p+cam.right*CAM_BASE['danger_radius_m'])[0]-x)


def update_masks(cam,station):
    x,y,r=aperture(cam,station)
    for mat in bpy.data.materials:
        if not mat.name.startswith('cut:'):
            continue
        nodes=mat.node_tree.nodes
        nodes['Cut centre'].inputs[1].default_value=(x/cam.w,1-y/cam.h,0)
        nodes['Frame pixels'].inputs[1].default_value=(cam.w,cam.h,0)
        nodes['Cut radius'].inputs[1].default_value=r
        if 'Danger centre' in nodes:
            a,b,d=danger_aperture(cam)
            nodes['Danger centre'].inputs[1].default_value=(a/cam.w,1-b/cam.h,0)
            nodes['Danger frame'].inputs[1].default_value=(cam.w,cam.h,0)
            nodes['Danger radius'].inputs[1].default_value=d


def for_pose(s,pose):
    station=CAMERAS[pose].get('station',-1)
    pivot=actor_position(station)-Vector((0,0,.07)) if station>=0 else None
    return Camera(s,pose,pivot),station


def add_meshes(s,m):
    neutral={'land':'617169','water':'488c97','bank':'506453','paving':'c0b28c','stairs':'ddd6bf',
             'bridgewood':'719493','gate':'a4563b','sun':'ffb931+.8','shrine':'468887','teahouse':'758780',
             'rubble_l':'847e75','rubble_r':'847e75','hero':'f9842f','chest':'d5ad60','threat':'cc593d'}
    for key,(pts,faces,cols) in m.parts.items():
        if m.flags.get('blockout'):
            if key in ('inlay','fallen','fence'):
                continue
            cols=[neutral.get(key,'52675f')]*len(faces)
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(pts,[],faces)
        mesh.update()
        lut={x:i for i,x in enumerate(sorted(set(cols)))}
        for v in lut:
            mesh.materials.append(cut_shader(material(v),m.flags.get('danger',False)) if key in m.flags.get('cut',[]) else material(v))
        mesh.polygons.foreach_set('material_index',[lut[v] for v in cols])
        obj=bpy.data.objects.new(key,mesh)
        s.collection.objects.link(obj)
    if not m.flags.get('blockout'):
        for n,params in enumerate(m.lights):
            new_light(s,'Practical.%02d'%n,'POINT',*params)


class Camera:
    """Explicit horizontal fit. The parallel ray origin depends on the image sample."""
    def __init__(self,s,pose,pivot=None):
        spec={**CAM_BASE,**CAMERAS[pose]}
        self.spec=spec
        self.w,self.h=spec['resolution']
        self.ratio=self.h/self.w
        self.d=spec['distance']
        self.width=spec['width']
        self.perspective=spec.get('perspective',False)
        self.pivot=Vector(pivot or spec['pivot'])
        yaw,pitch=radians(spec.get('yaw',0)),radians(spec['pitch'])
        self.right = Vector((cos(yaw),sin(yaw),0))
        self.fwd = Vector((-sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),-sin(pitch)))
        self.up = self.right.cross(self.fwd)
        self.eye=self.pivot-self.fwd*self.d
        self.near,self.far=spec['clip']
        cam=s.camera
        cam.matrix_world=Matrix((self.right,self.up,-self.fwd)).transposed().to_4x4()
        cam.location=self.eye
        data=cam.data
        data.type='PERSP' if self.perspective else 'ORTHO'
        data.sensor_fit='HORIZONTAL'
        data.sensor_width=36
        data.lens=36*self.d/self.width
        data.ortho_scale=self.width
        data.clip_start=self.near
        data.clip_end=self.far
        s.render.resolution_x=self.w
        s.render.resolution_y=self.h
        bpy.context.view_layer.update()
        self.scene=s

    def project(self,pt):
        q=Vector(pt)-self.eye
        depth=q.dot(self.fwd)
        size=self.width*depth/self.d if self.perspective else self.width
        return (self.w*(.5+q.dot(self.right)/size),self.h*(.5-q.dot(self.up)/(size*self.ratio)),depth)

    def blender_project(self,pt):
        p=world_to_camera_view(self.scene,self.scene.camera,Vector(pt))
        return p.x*self.w,(1-p.y)*self.h,p.z

    def ray(self,pt):
        q=Vector(pt)-self.eye
        dep=q.dot(self.fwd)
        direction=q.normalized() if self.perspective else self.fwd
        t=(dep-self.near)/direction.dot(self.fwd)
        return Vector(pt)-direction*t,direction,t

    def hud(self,px,py):
        u,v=px/self.w,py/self.h
        return next((k for k,(l,b,r,t) in self.spec['hud'].items() if l<=u<r and b<=v<t),'')


class Geometry:
    """One BVH per semantic group keeps self-exclusion explicit and queryable."""
    def __init__(self,m):
        self.trees={k:BVHTree.FromPolygons(v,f) for k,(v,f,_) in m.parts.items()}
        self.dual=m.flags.get('danger',False)
        self.cut=set(m.flags.get("cut",[]))
        self.count=sum(len(f) for _,f,_ in m.parts.values())

    def first(self,cam,pt,ignore):
        origin,direction,remaining=cam.ray(pt)
        nearest=''
        initial=remaining
        remaining-=.004
        if remaining<=0:
            return '',None
        for name,tree in self.trees.items():
            if name in ignore:
                continue
            _,_,_,dist=tree.ray_cast(origin,direction,remaining)
            if dist is not None and dist<remaining:
                remaining,nearest=dist,name
        return nearest,round(initial-remaining,5) if nearest else None


def inspect(cam,trees,variant,pose,target,spec,station=-1):
    centre=Vector(spec['center'])
    sx,sy=spec['spacing']
    hor=cam.right if spec['kind']=='billboard' else Vector((1,0,0))
    vert=Vector((0,1,0)) if spec['kind']=='plane' else Vector((0,0,1))
    ignore={spec['owner']}
    if station>=0:
        ignore.add('hero')  # Synthetic moving test, the stationary pawn is absent.
    hx,hy,radius=aperture(cam,station)
    dx,dy,dr=danger_aperture(cam) if trees.dual else (0,0,0)
    rows=[]
    for j in (-1,0,1):
        for i in (-1,0,1):
            pt=centre+hor*sx*i+vert*sy*j
            ax,ay,az=cam.project(pt)
            x,y,z=cam.blender_project(pt)
            err=max(abs(x-ax),abs(y-ay))
            assert err<.02 and abs(z-az)<.001, (err,pose,pt,ax,ay,x,y)
            frame=cam.near<=z<=cam.far and 0<=x<cam.w and 0<=y<cam.h
            hit,gap=trees.first(cam,pt,ignore) if frame else ('',None)
            removed=''
            cut=(x-hx)**2+(y-hy)**2<radius**2 or (x-dx)**2+(y-dy)**2<dr**2
            if frame and hit in trees.cut and cut:
                removed=hit
                hit,gap=trees.first(cam,pt,ignore|trees.cut)
            hud=cam.hud(x,y) if frame else ''
            back=spec['kind']=='sign' and cam.ray(pt)[1].y<=1e-5
            state='clip' if not frame else 'solid' if hit else 'back' if back else 'hud' if hud else 'clear'
            rows.append(dict(variant=variant,pose=pose,station=station,target=target,i=i,j=j,
                             x=round(pt.x,5),y=round(pt.y,5),z=round(pt.z,5),
                             px=round(x,4),py=round(y,4),depth=round(z,5),delta_px=round(err,7),
                             in_view=int(frame),cut=removed,hit=hit,gap_m=gap,hud=hud,back=int(back),state=state))
    return rows


def summarize(rows):
    a=rows[0]
    hits=sorted(set(r['hit'] for r in rows if r['hit']))
    return dict(variant=a['variant'],pose=a['pose'],station=a['station'],target=a['target'],n=len(rows),
                cut=sum(bool(r['cut']) for r in rows),
                in_view=sum(r['in_view'] for r in rows),
                unobstructed=sum(r['in_view'] and not r['hit'] for r in rows),
                **{state:sum(r['state']==state for r in rows) for state in ('clip','solid','back','hud','masked','clear')},
                blockers='|'.join(hits),span_x=round(max(r['px'] for r in rows)-min(r['px'] for r in rows),3),
                span_y=round(max(r['py'] for r in rows)-min(r['py'] for r in rows),3))


def run_audit(s,m,variant,raw,follow,summary,checks):
    trees=Geometry(m)
    for pose in CAMERAS:
        if 'station' in CAMERAS[pose]:
            continue
        cam=Camera(s,pose)
        start=len(raw)
        for target,spec in SCENE['probes'].items():
            rows=inspect(cam,trees,variant,pose,target,spec)
            raw.extend(rows)
            summary.append(summarize(rows))
        # Difference between translation parallel to camera forward and the local ray.
        p=Vector((4.6,-.36,.35))
        def drift(direction):
            a,b=cam.blender_project(p),cam.blender_project(p+direction*2)
            return ((a[0]-b[0])**2+(a[1]-b[1])**2)**.5
        axis,ray=drift(cam.fwd),drift(cam.ray(p)[1])
        assert ray<.004 and (cam.perspective or axis<.004)
        # Width of the same 1 m rightward interval on parallel depth planes.
        def ppm(d):
            c=cam.pivot+cam.fwd*d
            return cam.blender_project(c+cam.right)[0]-cam.blender_project(c)[0]
        checks.append(dict(variant=variant,pose=pose,projection='PERSP' if cam.perspective else 'ORTHO',
                           w=cam.w,h=cam.h,hfov_deg=round(degrees(2*atan(cam.width/(2*cam.d))),5) if cam.perspective else None,
                           nominal_width_m=cam.width,ppm_near4=round(ppm(-4),5),ppm_pivot=round(ppm(0),5),
                           ppm_far4=round(ppm(4),5),axis_drift_px=round(axis,6),ray_drift_px=round(ray,6),
                           max_delta_px=max(r['delta_px'] for r in raw[start:]),faces=trees.count))
    # Ten distinct views include both a locked oblique camera and rotated tactical ones.
    for idx,(x,y) in enumerate(SCENE['follow']):
        z=elevation(y) if abs(x)<1.66 else 0
        for pose in ('O0','O45','O90','O135','O180','O225','O270','O315','Top','P0'):
            cam=Camera(s,pose,(x,y,z+.86))
            spec={**SCENE['probes']['hero'],'center':[x,y,z+.93]}
            rows=inspect(cam,trees,variant,pose,'walker',spec,idx)
            follow.extend(rows)
            summary.append(summarize(rows))

    for pose in CAMERAS:
        if 'station' not in CAMERAS[pose]:
            continue
        cam,idx=for_pose(s,pose)
        for target in ('walker','sun'):
            spec=({**SCENE['probes']['hero'],'center':actor_position(idx)} if target=='walker' else SCENE['probes']['sun'])
            rows=inspect(cam,trees,variant,pose,target,spec,idx)
            # If the target itself is cut out, do not count it as a clear landmark.
            if spec['owner'] in trees.cut:
                hx,hy,radius=aperture(cam,idx)
                for row in rows:
                    if row['in_view'] and (row['px']-hx)**2+(row['py']-hy)**2<radius**2:
                        row['state']='masked'
            follow.extend(rows)
            summary.append(summarize(rows))

def main():
    args=arguments()
    out=args.out.resolve()
    (out/'views').mkdir(parents=True,exist_ok=True)
    (out/'data').mkdir(parents=True,exist_ok=True)
    vs=args.variants.split(',')
    all_rows,follow_rows,summary,checks=[],[],[],[]
    for variant in vs:
        print('Mistford variant',variant,flush=True)
        stage_scene=stage(args)
        model=Model(VARIANTS[variant]).build()
        renders=args.poses.split(',') if args.poses else SCENE['render_sets'].get(variant,[])
        if args.render=='all' and not args.poses:
            renders=list(CAMERAS)
        if not args.skip_audit and variant!='W':
            run_audit(stage_scene,model,variant,all_rows,follow_rows,summary,checks)
        if args.render!='off' and renders:
            add_meshes(stage_scene,model)
            for pose in renders:
                cam,station=for_pose(stage_scene,pose)
                stage_scene.objects['hero'].location=actor_position(station)-actor_position(-1)
                update_masks(cam,station)
                stage_scene.render.resolution_percentage=args.scale
                stage_scene.render.filepath=str(out/'views'/f'{variant}_{pose}.png')
                bpy.ops.render.render(write_still=True)
                stage_scene.render.resolution_percentage=100
        del model
        gc.collect()
    if not args.skip_audit and all_rows:
        for filename,rows in [('screen_samples',all_rows),('follow_samples',follow_rows),
                              ('visibility',summary),('camera_checks',checks)]:
            with (out/'data'/(filename+'.csv')).open('w',newline='',encoding='utf-8') as f:
                writer=csv.DictWriter(f,list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    print('MISTFORD_OK',','.join(vs),len(all_rows),len(follow_rows),flush=True)


if __name__=='__main__':
    main()
