"""Independent four-way landmark test. Blender 4.3.2, no external scene or assets.
The moving hero is a rigid translated BVH. Sample each version in the same camera.
"""
from pathlib import Path
import argparse
import csv
from math import tau, sin, cos
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_blender import (SCENE, VARIANTS, CAMERAS, Model, Camera, Geometry, stage, Vector, add_meshes, bpy)

# (top x,y,z, radius of the disk, support height). Units in metres.
CUES={'paving':(0,1.00,.065,.433,.011),'crown':(0,7.33,6.28,.535,.80),
      'west':(-2.62,2.55,1.355,.381,.105),'east':(2.62,2.55,1.355,.381,.105),
      'thin':(-2.62,2.55,1.255,.381,.005)}
KINDS={'base':(), 'paving':('paving',),'crown':('crown',),'west':('west',),'east':('east',),'pair':('west','east'),'thin':('thin',)}
CAMERA={'fit':(25.2,(1440,810)), 'near':(17.2,(1440,810)), 'half':(12.6,(720,810))}
# Same start/end positions only once for the shared centre. Positive offset is on an arm.
SITES={'X0':(0,0)}
for code,x,y in [('S',0,-1),('E',1,0),('N',0,1),('W',-1,0)]:
    for t in range(1,7):
        SITES[code+str(t)]=(x*t*.25,y*t*.25)
TRAIN=dict(SITES)
HOLD={}
for code,x,y in [('S',0,-1),('E',1,0),('N',0,1),('W',-1,0)]:
    for t in range(1,7):
        HOLD[code+'h'+str(t)]=(x*(t-.5)*.25,y*(t-.5)*.25)
SITES.update(HOLD)
CAMERA.update({k:CAMERA['fit'] for k in ('tilt38','tilt58')})
SHOTS=[('base','X0',180),('pair','X0',180),('crown','X0',180),('pair','X0',90),
       ('paving','N4',0),('pair','N4',0), ('pair','X0',135), ('crown','N6',180)]
SHOTS=[(*s,'O') for s in SHOTS]+[('pair','X0',180,'P'),('thin','X0',180,'P')]


def crest(m,name):
    x,y,z,r,h=CUES[name]
    m.g='cue_'+name
    if name=='crown':
        m.beam((x,y,z-h),(x,y,z-.24),.135,'633428',10,.109)
        m.beam((x,y,z-.30),(x,y,z-.19),.196,'e2ad54',10,.159)
        m.beam((x,y,z-.216),(x,y,z-.069),.207,'824126',16,r*.96)
    m.beam((x,y,z-(.084 if name=='crown' else h)),(x,y,z-.002),r,'622920',32)
    m.disk(x,y,z-.001,(.001,r*.914),'813423',40)
    m.disk(x,y,z,(r*.53,r*.746),'ffc250+.94',40)
    m.face([(x+r*.332*cos(tau*i/32),y+r*.332*sin(tau*i/32),z) for i in range(32)],'ffd57f+.98')
    for n in range(8):
        a=tau*n/8
        m.face([(x+cos(a+b)*r*f,y+sin(a+b)*r*f,z) for b,f in [(-.149,.795),(0,.973),(.149,.795)]]+[(x+cos(a)*r*.773,y+sin(a)*r*.773,z)],'f1b055+.40')
    # A northern lug is present on the actual ring. It is outside the nine tested points.
    m.face([(x-.13*r,y+.26*r,z+.0008),(x+.13*r,y+.26*r,z+.0008),(x,y+.54*r,z+.0008)],'ffd57f+.98')


def unit(name):
    m=Model({})
    for cue in KINDS[name]:
        crest(m,cue)
    return m


def view(scene,cfg,proj,yaw,site):
    width,res=CAMERA[cfg]
    CAMERAS['rotary']=dict(width=width,resolution=res,yaw=yaw,perspective=proj=='P',pitch=int(cfg[-2:]) if cfg.startswith('tilt') else 48)
    x,y=SITES[site]
    return Camera(scene,'rotary',(x,y+1.10,.86))


def target_points(cam,x,y):
    for name,(ax,ay,az,r,h) in CUES.items():
        # Place endpoints inside the gold annulus. Skip the medallion's own face only.
        yield name,[(ax,ay,az+.002)]+[(ax+r*.636*cos(tau*i/8),ay+r*.636*sin(tau*i/8),az+.002) for i in range(8)]
    p=SCENE['probes']['sun']
    ax,ay,az=p['center']
    yield 'sun',[(ax+i*.32,ay,az+j*.28) for j in (-1,0,1) for i in (-1,0,1)]
    yield 'walker',[Vector((x,y,.93+j*.62))+cam.right*.21*i for j in (-1,0,1) for i in (-1,0,1)]
    q=SCENE['probes']['threat']['center']
    yield 'ring',[(q[0]+.84*cos(tau*i/32),q[1]+.84*sin(tau*i/32),.099) for i in range(32)]
    p=SCENE['probes']['neck']
    ax,ay,az=p['center']
    yield 'neck',[(ax+i*.92,ay+j*.32,az) for j in (-1,0,1) for i in (-1,0,1)]


def audit(scene,folder):
    model=Model(VARIANTS['B']).build()
    base=Geometry(model)
    actor=base.trees.pop('hero')
    addons={c:Geometry(unit(c)).trees['cue_'+c] for c in CUES}
    del model
    records=[]
    details=[]
    errors=[]
    witnesses=[]
    for cfg in CAMERA:
        held=cfg.startswith('tilt')
        for proj in ('O','P'):
            for heading in range(0,360,45):
                yaw=heading+22.5 if held else heading
                for site,(x,y) in (HOLD if held else TRAIN).items():
                    cam=view(scene,cfg,proj,yaw,site)
                    movement=Vector((x,y+.56,0))
                    data={k:dict(profile=cfg,projection=proj,yaw=yaw,site=site,x_m=x,y_m=y,kind=k)
                          for k in KINDS}
                    for name,points in target_points(cam,x,y):
                        evidence={k:set() for k in KINDS}
                        ub=[]
                        vb=[]
                        stats={k:[0,0,0,0,0,0,0] for k,added in KINDS.items() if name not in CUES or name in added}
                        for idx,pos in enumerate(points):
                            p=Vector(pos)
                            ax,ay,dep=cam.project(p)
                            u,v,z=cam.blender_project(p)
                            ub.append(u)
                            vb.append(v)
                            errors.append(max(abs(u-ax),abs(v-ay)))
                            inside=cam.near<=z<=cam.far and 0<=u<cam.w and 0<=v<cam.h
                            hud=cam.hud(u,v) if inside else ''
                            org,direction,length=cam.ray(p)
                            back=name=='sun' and direction.y<=1e-5
                            if inside:
                                ignore={'sun'} if name=='sun' else {'threat'} if name=='ring' else set()
                                hit=base.first(cam,p,ignore)[0]
                                moving=name!='walker' and actor.ray_cast(org-movement,direction,length-.004)[3] is not None
                                shields=set(k for k,tree in addons.items() if k!=name and
                                            tree.ray_cast(org,direction,length-.004)[3] is not None)
                            else:
                                hit=''
                                moving=False
                                shields=set()
                            for k,t in stats.items():
                                added=shields.intersection(KINDS[k])
                                # Count the actor penalty only if it is the sole loss of an otherwise clear point.
                                state=('clip' if not inside else 'solid' if hit or added else 'back' if back else
                                       'hud' if hud else 'actor' if moving else 'clear')
                                t[['clear','clip','solid','back','hud','actor'].index(state)]+=1
                                t[6]+=int(bool(added) and not (hit or moving or back or hud))
                                if state!='clear' and (name in CUES or name=='sun'):
                                    evidence[k].add((hit or '|'.join(sorted(added))) if state=='solid' else state)
                                if cfg=='fit' and (k,site,yaw,proj) in SHOTS:
                                    details.append(dict(kind=k,site=site,yaw=yaw,projection=proj,target=name,sample=idx,
                                      u=round(u,3),v=round(v,3),state=state,original_blocker=hit,moving_actor=int(moving),
                                      add_blocker='|'.join(sorted(added)),ui=hud))
                        for k,t in stats.items():
                            assert sum(t[:6])==len(points)
                            row=data[k]
                            row[name]=t[0]
                            row[name+'_actor']=t[5]
                            row[name+'_lost']=t[6]
                            if name in CUES or name=='sun':
                                row[name+'_reasons']='|'.join(sorted(evidence[k]))
                                row[name+'_span_px']=round(min(max(ub)-min(ub),max(vb)-min(vb)),3)
                            if name in CUES:
                                for i,key in enumerate(['clip','solid','back','hud'],1):
                                    row[name+'_'+key]=t[i]
                    for k,added in KINDS.items():
                        r=data[k]
                        cues=['sun',*added]
                        r['best']=max(r[c] for c in cues)
                        r['best_no_actor']=max(r[c]+r[c+'_actor'] for c in cues)
                        r['any_full']=int(r['best']==9)
                        r['new_full']=int(r['best']==9 and data['base']['sun']<9)
                        r['both_shoulders']=int(k=='pair' and r['west']==r['east']==9)
                        for t in ('walker','neck','ring','sun'):
                            assert r[t]+r[t+'_lost']==data['base'][t],(k,t,site)
                        if k=='thin' and r['best']<9:
                            witnesses.append({key:r[key] for key in ('profile','projection','yaw','site','x_m','y_m','sun','sun_reasons','thin','thin_reasons')})
                        records.append(r)
    assert max(errors)<.002
    assert len(records)==13776 and len(SITES)==49 and len(errors)==204672
    totals=[]
    for cfg in CAMERA:
        for proj in ('O','P'):
            for k in KINDS:
                items=[r for r in records if (r['profile'],r['projection'],r['kind'])==(cfg,proj,k)]
                assert len(items)==(192 if cfg.startswith('tilt') else 200)
                n=lambda field:sum(r[field] for r in items)
                totals.append(dict(profile=cfg,projection=proj,kind=k,n=len(items),full=n('any_full'),
                    at_least_five=sum(r['best']>=5 for r in items),at_least_one=sum(r['best']>=1 for r in items),
                    additions=n('new_full'),without_actor=sum(r['best_no_actor']==9 for r in items),
                    partial=sum(0<r['best']<9 for r in items),absent=sum(r['best']==0 for r in items),
                    pair_both=n('both_shoulders') if k=='pair' else '',
                    **{t+'_lost':n(t+'_lost') for t in ('walker','neck','ring','sun')}))
    for label,rows in [('compass_views',records),('compass_summary',totals),('compass_shots',details),('compass_failures',witnesses)]:
        with (folder/'data'/(label+'.csv')).open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
            writer.writeheader()
            writer.writerows(rows)
    print('COMPASS profiles',len(records),'projection probes',len(errors),'max_delta_px',max(errors),
          'shot probes',len(details),flush=True)


def main(a):
    folder=a.out.resolve()
    (folder/'data').mkdir(parents=True,exist_ok=True)
    (folder/'compass').mkdir(exist_ok=True)
    if not a.skip_audit:
        audit(stage(argparse.Namespace(samples=1)),folder)
    if a.render=='off':
        return
    for name,site,yaw,proj in SHOTS:
        key=f'{name}_{site}_{yaw}'+('_P' if proj=='P' else '')
        if a.only and key not in a.only.split(','):
            continue
        scene=stage(argparse.Namespace(samples=48))
        model=Model(VARIANTS['B']).build()
        for cue in KINDS[name]:
            crest(model,cue)
        add_meshes(scene,model)
        x,y=SITES[site]
        scene.objects['hero'].location=(x,y+.56,0)
        cam=view(scene,'fit',proj,yaw,site)
        scene.render.filepath=str(folder/'compass'/(key+'.png'))
        bpy.ops.render.render(write_still=True)
        del model
    print('COMPASS_IMAGES_OK',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--render',choices=('selected','off'),default='selected')
    p.add_argument('--skip-audit',action='store_true')
    p.add_argument('--only',default='')
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
