"""Cross-check native Blender telemetry, GLB bytes and the GLB re-export. No bpy."""
import argparse,csv,json,sys,platform,hashlib
from pathlib import Path
import numpy as np
from glb import Asset,C,Defect,need,mutations

# Project gates, not defaults imposed by any interchange format or game engine.
LIMIT={'weight':1.e-5,'max_influences':4,'world_m':2.e-5,'matrix':2.e-5,'contact_xy_mm':.25,
       'contact_z_mm':.50,'integer_xy_mm':.01,'swing_mm':80.,'ring_ratio':.60,'triangle_ratio':.20,
       'time_s':1.e-6,'timing_fps':30,'frames':40}
CLIPS=('Walk_RM','Walk_IP','Idle')
NEG=('NEG_LocalCopy','NEG_AlignedFK','NEG_Twist')
def read(p): return json.loads(Path(p).read_text(encoding='utf8'))
def dump(p,d): Path(p).write_text(json.dumps(d,indent=2,ensure_ascii=False,allow_nan=False,default=lambda x:x.item())+'\n',encoding='utf8')
def sheet(p,rows):
    with Path(p).open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def norm(v): return np.linalg.norm(v,axis=-1)
def worst(v): return float(norm(v).max())
def vector_area(ring):
    q=ring-ring.mean(axis=-2,keepdims=True)
    return norm(np.cross(q,np.roll(q,-1,axis=-2)).sum(axis=-2))*.5
def areas(v,tri):
    a,b,c=[v[...,tri[:,j],:] for j in range(3)]
    return .5*norm(np.cross(b-a,c-a))

def contact(series,clip,stride,side):
    """One continuous support window. Unwrap R across f40/0, exactly once."""
    steps=len(series)-1
    t=np.arange(steps+1)/steps
    ip=clip=='Walk_IP'
    fixed=clip in ('Idle','NEG_Twist')
    raw=series.astype(float).copy()
    placed=raw.copy()
    if ip: placed[:,:,1]-=t[:,None]*stride
    if fixed: stance=(t>=0)
    elif side=='L': stance=t<=.6+1e-10
    else: stance=(t>=.5-1e-10)|(t<=.1+1e-10)
    origin=0 if side=='L' or fixed else steps//2
    def drift(x,travel):
        q=x.copy()
        if origin: q[:origin,:,1]-=travel
        return norm(q[:,:,:2]-q[origin,:,:2]).max(axis=1)*1e3
    d=drift(placed,0 if fixed else stride)
    uncorrected=drift(raw,0 if fixed or ip else stride)
    z=placed[:,:,2]*1e3
    integer=np.isclose(t*40,np.round(t*40),rtol=0,atol=1e-6)
    stats={'xy_mm':float(d[stance].max()),'key_xy_mm':float(d[stance&integer].max()),
           'raw_xy_mm':float(uncorrected[stance].max()),'z_abs_mm':float(abs(z[stance]).max()),
           'z_min_mm':float(z.min()),'clearance_mm':float(z.min(axis=1).max())}
    return stats,(stance,d,uncorrected,z,placed)
def merged_contact(data):
    return {k:float((min if k in ('z_min_mm','clearance_mm') else max)(x[k] for x in data)) for k in data[0]}

def weight_check(W):
    need(np.isfinite(W).all() and W.min()>=0 and W.max()<=1,'WEIGHT_RANGE')
    sums=abs(W.sum(axis=1)-1)
    count=(W>0).sum(axis=1)
    need(sums.max()<LIMIT['weight'],'WEIGHT_SUM',sums.max())
    need(count.min()>=1 and count.max()<=LIMIT['max_influences'],'INFLUENCE_CAP',count.max())
    return dict(vertices=len(W),multi=int(np.count_nonzero(count>1)),max_influences=int(count.max()),
                weight_sum_error=float(sums.max()))

def phase_gates(stats,clip):
    errors=[]
    if min(stats['min_knee_ratio'],stats['min_waist_ratio'])<LIMIT['ring_ratio'] or stats['min_tri_ratio']<LIMIT['triangle_ratio']:
        errors.append('COLLAPSE')
    if stats['xy_mm']>LIMIT['contact_xy_mm'] or stats['key_xy_mm']>LIMIT['integer_xy_mm']: errors.append('SLIDE')
    if stats['z_abs_mm']>LIMIT['contact_z_mm'] or stats['z_min_mm']<-LIMIT['contact_z_mm']: errors.append('FLOOR')
    if clip not in ('Idle','NEG_Twist') and stats['clearance_mm']<LIMIT['swing_mm']: errors.append('SWING')
    return errors

def check_native(folder,m,V,W,tri,clip,series,shapes):
    tag=m['params']['tag']; key=tag+'_'+clip
    with np.load(folder/'telemetry'/(key+'.npz')) as f:
        v=f['verts'].astype(float); J=f['joints']; B=f['bind']
    marks=m['marks']; stride=m['params']['stride']
    need(v.shape==(81,len(V),3) and J.shape==(81,len(m['roles']),4,4) and
         np.isfinite(v).all() and np.isfinite(J).all(),'CAPTURE',key)
    need(np.allclose(B,[m['bones'][r]['bind'] for r in m['roles']],rtol=0,atol=1e-7),'BIND_RECORD')
    root=J[:,m['roles'].index('root'),:3,3]
    hip=J[:,m['roles'].index('pelvis'),:3,3]-root
    expected=stride if clip in ('Walk_RM','NEG_LocalCopy','NEG_AlignedFK') else 0.
    path=np.zeros_like(root); path[:,1]=-np.linspace(0,expected,len(root))
    need(worst(root-path)<LIMIT['world_m'],'ROOT',key)
    seam=worst((v[-1]-v[0])-(root[-1]-root[0]))
    need(seam<LIMIT['world_m'],'SEAM',seam)
    # Independent native LBS check, including the collapsing NEG fixture.
    w,idx=np.unique(W,axis=0,return_inverse=True); idx=idx.reshape(-1)
    M=J@np.linalg.inv(B)
    predicted=np.einsum('kj,tjab->tkab',w,M[:,:,:3,:])
    predicted=np.einsum('tnij,nj->tni',predicted[:,idx],np.column_stack((V,np.ones(len(V)))))
    err=worst(v-predicted)
    need(err<LIMIT['world_m'],'NATIVE_LBS',err)
    ring={}
    for k in ('kneeL','kneeR','waist'):
        ids=marks[k]
        ring[k]=vector_area(v[:,ids])/vector_area(V[ids])
    basearea=areas(V,tri)
    need(basearea.min()>1e-10,'REST_TRIANGLE',basearea.min())
    tratio=areas(v,tri)/basearea
    for i in range(len(v)):
        shapes.append(dict(asset=key,frame=i/2,root_y_m=root[i,1],pelvis_local_z_m=hip[i,2],
                           left_ring_ratio=ring['kneeL'][i],right_ring_ratio=ring['kneeR'][i],
                           waist_ratio=ring['waist'][i],min_triangle_ratio=tratio[i].min(),
                           max_triangle_ratio=tratio[i].max()))
    feet=[]
    for s in 'LR':
        pts=v[:,marks['sole'+s]]
        fx,(stance,d,raw,z,adj)=contact(pts,clip,stride,s)
        feet.append(fx)
        for i in range(len(pts)):
            series.append(dict(asset=key,side=s,frame=i*.5,time_s=i*.5/m['fps'],stance=int(stance[i]),
                               world_x_m=pts[i,:,0].mean(),world_y_m=pts[i,:,1].mean(),adjusted_y_m=adj[i,:,1].mean(),
                               min_z_mm=z[i].min(),max_z_mm=z[i].max(),
                               adjusted_drift_mm=d[i] if stance[i] else '',raw_drift_mm=raw[i] if stance[i] else ''))
    result=dict(asset=key,root_travel_m=-float(root[-1,1]-root[0,1]),
                pelvis_z_range_mm=float(np.ptp(hip[:,2])*1000),
                pelvis_x_range_mm=float(np.ptp(hip[:,0])*1000),
                seam_m=seam,skin_m=err,min_knee_ratio=float(min(ring['kneeL'].min(),ring['kneeR'].min())),
                min_waist_ratio=float(ring['waist'].min()),min_tri_ratio=float(tratio.min()),max_tri_ratio=float(tratio.max()),
                zero_area_occurrences=int((tratio<1e-6).sum()),**merged_contact(feet))
    errors=phase_gates(result,clip)
    if clip in CLIPS:
        need(not errors,'NATIVE_GATE',(key,errors,result))
        need(result['pelvis_z_range_mm']>5 and worst(J[:,m['roles'].index('foreL'),:3,3]-J[0,m['roles'].index('foreL'),:3,3])>.005,'MOTION',key)
    else:
        need(('COLLAPSE' if clip=='NEG_Twist' else 'SLIDE') in errors,'MISSED_NATIVE_CONTROL',key)
    result['status']='PASS' if not errors else 'EXPECTED_FAIL:'+'+'.join(errors)
    return result

def canonical_faces(t):
    # Preserve winding and multiplicity, independently of start corner and ordering.
    k=np.argmin(t,axis=1)
    t=np.take_along_axis(t,(k[:,None]+np.arange(3))%3,axis=1)
    return t[np.lexsort(t.T[::-1])]

def audit_glb(path,folder,m,V,W,tri,clip,detail,logmap):
    tag=m['params']['tag']; key=tag+'_'+clip
    a=Asset(path).geometry().tracks(m['end'],m['fps'])
    need(a.anim['name']==key,'CLIP_NAME')
    roles=[]; palette={}
    for k,i in enumerate(a.joints):
        n=a.nodes[i]; ex=n.get('extras',{}); role=ex.get('p11_role')
        need(role in m['roles'] and role not in roles,'BONE_ROLE',role)
        b=m['bones'][role]
        need(ex.get('p11_id')==b['uid'] and n['name']==b['name'],'BONE_ID',role)
        need(abs(ex.get('p11_length_m',0)-b['length'])<1e-6 and ex.get('p11_roll_deg')==b['roll_deg'],'BONE_METRIC',role)
        parent=a.parent.get(i)
        actual=a.nodes[parent]['extras']['p11_role'] if parent is not None else None
        need(actual==b['parent'],'BONE_PARENT',role)
        roles.append(role); palette[role]=(k,i)
    need(set(roles)==set(m['roles']),'ROSTER')
    order=[m['roles'].index(r) for r in roles]
    need(np.array_equal(np.unique(a.gid),np.arange(len(V))),'GID_RANGE')
    need(np.array_equal(canonical_faces(a.gid[a.tris]),canonical_faces(tri)),'TRI_TOPOLOGY')
    weight_check(a.W)
    err_w=float(abs(a.W-W[a.gid,:][:,order]).max())
    need(err_w<LIMIT['weight'],'WEIGHT_MAP',err_w)
    bind=a.fk()[0]
    identity_err=float(np.abs(bind@a.ibm-np.eye(4)).max())
    need(identity_err<LIMIT['matrix'],'BIND_IDENTITY',identity_err)
    B=np.array([m['bones'][r]['bind'] for r in roles])
    rest_basis=float(abs(bind-C@B).max())
    need(rest_basis<LIMIT['matrix'],'BIND_AXES',rest_basis)
    rest_m=worst(a.P@C[:3,:3]-V[a.gid])
    need(rest_m<LIMIT['world_m'],'BIND_POSITION',rest_m)
    with np.load(folder/'telemetry'/(key+'.npz')) as ref:
        native=ref['verts']; joints=ref['joints'][:,order]
    # 120 Hz for the soles. Every second sample (60 Hz) for every vertex and joint.
    times=np.arange(4*m['end']+1)/(4*m['fps'])
    dense=a.fk(times)
    G=dense[::2]
    epose=abs(G-C@joints)
    matrix_err=float(epose.max())
    need(matrix_err<LIMIT['matrix'],'POSE_MATRIX',matrix_err)
    joint_err=norm(G[:,:,:3,3]-(C@joints)[:,:,:3,3]).max(axis=1)
    errors=[]; total=0.; nn=0
    for start,rows in a.deform(G):
        dist=norm(rows@C[:3,:3]-native[start:start+len(rows),a.gid])
        total+=float((dist**2).sum()); nn+=dist.size
        for z,row in enumerate(dist):
            i=z+start
            gid=int(a.gid[row.argmax()])
            errors.append(float(row.max()))
            detail.append(dict(stage=path.parent.name,asset=key,frame=i/2.,time_s=i/(2*m['fps']),
                               joint_m=joint_err[i],skin_m=row.max(),gid_of_worst=gid))
    need(max(errors)<LIMIT['world_m'],'POSE_SKIN',max(errors))
    contact_stats=[]
    for side in 'LR':
        members=m['marks']['sole'+side]
        idx=np.where(np.isin(a.gid,members))[0]
        need(set(a.gid[idx])==set(members),'SOLE_IDS')
        verts=np.concatenate([v for i,v in a.deform(dense,idx)])@C[:3,:3]
        stats,_=contact(verts,clip,m['params']['stride'],side)
        contact_stats.append(stats)
    feet=merged_contact(contact_stats)
    need(feet['xy_mm']<=LIMIT['contact_xy_mm'] and feet['key_xy_mm']<=LIMIT['integer_xy_mm'] and
         feet['z_abs_mm']<=LIMIT['contact_z_mm'] and feet['z_min_mm']>=-LIMIT['contact_z_mm'],'GLB_FOOT',feet)
    if clip!='Idle': need(feet['clearance_mm']>=LIMIT['swing_mm'],'GLB_SWING',feet)
    for k,i in enumerate(a.joints):
        role=roles[k]
        logmap.append(dict(stage=path.parent.name,asset=key,role=role,id=m['bones'][role]['uid'],
                           gltf_node=i,palette_index=k,ibm_row=k,
                           rest_matrix_abs_max=abs(bind[k]-C@B[k]).max(),pose_matrix_abs_max=epose[:,k].max()))
    return dict(stage=path.parent.name,asset=key,joints=len(a.joints),primitives=len(a.prims),triangles=len(a.tris),
                split_vertices=len(a.P),unique_ids=len(np.unique(a.gid)),channels=len(a.keys),samples=len(G),
                first_s=0.,duration_s=float(a.keys[next(iter(a.keys))][0][-1]),
                schedule_error_s=a.max_schedule_error,max_q_norm_error=a.quat_error,weight_error=err_w,
                bind_identity=identity_err,bind_axes=rest_basis,bind_m=rest_m,pose_abs=matrix_err,
                joint_m=float(joint_err.max()),skin_m=max(errors),skin_rms_m=float(np.sqrt(total/nn)),point_trials=nn,**feet)

def compare_modes(folder,ab,tag):
    t=folder/'telemetry'
    with np.load(t/(tag+'_Walk_RM.npz')) as rm,np.load(t/(tag+'_Walk_IP.npz')) as ip:
        x=rm['verts']; y=ip['verts']
        root=rm['joints'][:,0,:3,3]
        e=worst(x-y-root[:,None])
        need(e<LIMIT['world_m'],'RM_IP_EQUIVALENCE',e)
    return e

def transfer_test(folder,ab,clip):
    # Goals come from the sampled source, centered at that side's hip socket.
    t=folder/'telemetry'
    with np.load(t/('A_'+clip+'.npz')) as fa,np.load(t/('B_'+clip+'.npz')) as fb:
        A=fa['joints'][::2]; B=fb['joints'][::2]
        Ar=fa['bind']; Br=fb['bind']
    a=ab['A']['params']; b=ab['B']['params']
    scale=b['leg']/a['leg']; roles=ab['A']['roles']
    errors=[]; altered=[]
    for s,sign in (('L',1),('R',-1)):
        k=roles.index('foot'+s)
        wanted=(A[:,k,:3,3]-[a['gap']*sign,0,a['ankle']])*scale+[b['gap']*sign,0,b['ankle']]
        errors.append(worst(wanted-B[:,k,:3,3]))
        j=roles.index('shin'+s)
        altered.append(worst((A[:,j,:3,3]-Ar[j,:3,3])*scale-(B[:,j,:3,3]-Br[j,:3,3])))
    arm=[]
    for r in ('spine','head','armL','armR','foreL','foreR'):
        k=roles.index(r)
        arm.append(float(abs(A[:,k,:3,:3]@Ar[k,:3,:3].T-B[:,k,:3,:3]@Br[k,:3,:3].T).max()))
    need(max(errors)<LIMIT['world_m'] and max(arm)<LIMIT['matrix'] and min(altered)>.001,'TRANSFER',clip)
    return dict(clip=clip,ankle_goal_m=max(errors),upper_delta_max=max(arm),
                knee_difference_vs_uniform_m=max(altered),leg_scale=scale)

def audit(folder,report,create_negative=False):
    folder=Path(folder); report=Path(report)
    report.mkdir(exist_ok=True,parents=True)
    t=folder/'telemetry'
    ab={tag:read(t/(tag+'.json')) for tag in 'AB'}
    series=[]; shape=[]; native=[]; glbs=[]; imported=[]; detail=[]; logmap=[]
    bones=[]; anatomy=[]; controls=[]; weight_fails=[]
    for tag,m in ab.items():
        with np.load(t/(tag+'_rest.npz')) as r: V=r['V']; W=r['W']; tri=r['tri']
        wc=weight_check(W)
        need(len(m['roles'])==14 and len({b['uid'] for b in m['bones'].values()})==14,'DUPLICATE_ID')
        need(m['fps']==LIMIT['timing_fps'] and m['start']==0 and m['end']==LIMIT['frames'] and
             m['rest_error']<LIMIT['world_m'] and wc['multi']>0,'NATIVE_PROFILE')
        need(m['duty']==.6,'DUTY')
        for r,b in m['bones'].items():
            o=np.array(b['bind'])
            need(np.allclose(o[:3,1]*b['length'],np.array(b['tail'])-b['head'],atol=1e-6),'LOCAL_Y',r)
            need(np.allclose(o[:3,:3].T@o[:3,:3],np.eye(3),atol=1e-6) and np.linalg.det(o)>.99999,'BASIS',r)
            bones.append(dict(rig=tag,role=r,id=b['uid'],name=b['name'],parent_role=b['parent'],connected=b['connected'],
                 length_m=b['length'],edit_roll_deg=b['roll_deg'],head=b['head'],tail=b['tail'],
                 axis_x=o[:3,0].tolist(),axis_y=o[:3,1].tolist(),axis_z=o[:3,2].tolist()))
        anatomy.append(dict(rig=tag,bones=len(m['roles']),triangles=len(tri),rest_m=m['rest_error'],**wc))
        for clip in list(CLIPS)+(list(NEG) if tag=='B' else []):
            key=tag+'_'+clip
            act=m['actions'][clip]
            need(act['range']==[0,40] and act['curves']==62 and act['keys']==62*41,'FCURVES',key)
            n=check_native(folder,m,V,W,tri,clip,series,shape)
            native.append(n)
            if clip in NEG:
                reason=n['status'].split(':')[-1]
                controls.append(dict(test=key,stage='Blender',expected='COLLAPSE' if clip=='NEG_Twist' else 'SLIDE',
                                     observed=reason,detected=True,details='xy_mm=%.6g knee_ratio=%.6g'%(n['xy_mm'],n['min_knee_ratio'])))
                continue
            r=read(t/(key+'_reimport.json'))
            need(r['range']==[0,40] and r['fps']==30 and r['bones']==14 and len(r['frames'])==81 and
                 r['unique_ids']==len(V) and r['ids']=={role:b['uid'] for role,b in m['bones'].items()},'IMPORT_PROFILE',key)
            need(max(r[x] for x in ('max_position_m','rest_m','max_joint_m'))<LIMIT['world_m'] and
                 r['import_weight_max']<LIMIT['weight'],'BLENDER_IMPORT',key)
            imported.append({k:v for k,v in r.items() if k not in ('frames','ids')})
            for stage in ('GLB','reexport'):
                glbs.append(audit_glb(folder/stage/(key+'.glb'),folder,m,V,W,tri,clip,detail,logmap))
    # With V, W and tri from B test a balanced five-way weight vector.
    for label,weights,why in [('FiveInfluences',[.2]*5,'INFLUENCE_CAP'),('Unbound',[],'WEIGHT_SUM')]:
        bad=W.copy(); bad[0]=0.; bad[0,:len(weights)]=weights
        try: weight_check(bad)
        except Defect as e:
            need(e.code==why,'INCORRECT_DIAGNOSIS',label)
            controls.append(dict(test=label,stage='native array',expected=why,observed=e.code,detected=True,details=str(e)))
        else: raise Defect('MISSED_WEIGHT_CONTROL',label)
    expected={'WeightSum':'WEIGHT_SUM','WrongJoint':'WEIGHT_MAP','BindShift':'BIND_IDENTITY','RoleSwap':'BONE_ID','Retime':'SCHEDULE'}
    if create_negative: need(mutations(folder)==expected,'NEG_FIXTURE')
    for name,code in expected.items():
        path=folder/'negative'/('NEG_'+name+'.glb')
        try: audit_glb(path,folder,ab['B'],V,W,tri,'Walk_RM',[],[])
        except Defect as e:
            need(e.code==code,'WRONG_REJECTION',str(e))
            controls.append(dict(test=path.stem,stage='GLB',expected=code,observed=e.code,detected=True,details=str(e)))
        else: raise Defect('MISSED_GLB_CONTROL',name)
    for tag in 'AB':
        need(ab[tag]['roles']==ab['A']['roles'],'ROLE_ORDER')
    for role,x in ab['A']['bones'].items():
        y=ab['B']['bones'][role]
        need(x['uid']==y['uid'] and x['parent']==y['parent'] and x['name']!=y['name'],'MAPPING',role)
    transfer=[transfer_test(folder,ab,clip) for clip in CLIPS]
    equivalence={tag:compare_modes(folder,ab,tag) for tag in 'AB'}
    summary=dict(status='PASS',scope='Blender and glTF only. UE 5.9 NOT RUN.',limits=LIMIT,environment={
        'blender':ab['A']['blender'],'addon':ab['A']['addon'],'python':platform.python_version(),'numpy':np.__version__},
        profile=anatomy,native=native,transfer=transfer,rm_vs_ip_m=equivalence,
        glbs=glbs,imports=imported,controls=controls,
        total_points_compared=sum(x['point_trials'] for x in glbs))
    for name,rows in [('profile',anatomy),('bones',bones),('native',native),('retarget',transfer),
            ('contact',series),('shape',shape),('glb',glbs),('reimport',imported),('errors',detail),
            ('palette',logmap),('negative',controls)]:
        sheet(report/(name+'.csv'),rows)
    dump(report/'audit.json',summary)
    print('PASS',len(native),'native evaluations including 3 expected failures,',len(glbs),'GLBs,',
          summary['total_points_compared'],'point comparisons,',len(controls),'controls caught.')
    return summary

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('results',type=Path)
    ap.add_argument('new_report',type=Path)
    ap.add_argument('--make-controls',action='store_true',help='Build malformed GLBs only in a new run')
    args=ap.parse_args()
    if args.new_report.exists(): ap.error('Use a new path for the report')
    if args.make_controls and (args.results/'negative').exists(): ap.error('Negative fixtures already exist')
    audit(args.results,args.new_report,args.make_controls)
