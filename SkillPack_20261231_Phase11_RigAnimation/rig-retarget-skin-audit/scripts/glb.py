"""Narrow GLB 2.0 reader and CPU skin evaluator. Python + NumPy only, no Blender.
Unsupported extensions/layouts fail closed. This is NOT a general glTF validator.
"""
from pathlib import Path
import struct,json
import numpy as np

# Blender column coordinates -> glTF column coordinates. Joint frame changes on left.
C=np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],float)
TYPE={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

class Defect(ValueError):
    def __init__(self,code,msg=''):
        self.code=code
        super().__init__(code+': '+str(msg))

def need(ok,code,detail=''):
    if not ok: raise Defect(code,detail)

def rotmat(q):
    x,y,z,w=np.moveaxis(q,-1,0)
    h=np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),
                2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),
                2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],axis=-1)
    return h.reshape(q.shape[:-1]+(3,3))

def slerp(a,b,f):
    # glTF quaternions are XYZW. Choose the shortest arc and handle tiny angles.
    prod=(a*b).sum(axis=1,keepdims=True)
    b=np.where(prod<0,-b,b)
    theta=np.arccos(np.clip(abs(prod),0.,1.))
    sin=np.sin(theta)
    out=(np.sin((1-f)*theta)*a+np.sin(f*theta)*b)/np.maximum(sin,1e-10)
    out=np.where(sin<1e-7,(1-f)*a+f*b,out)
    return out/np.linalg.norm(out,axis=-1,keepdims=True)

class Asset:
    def __init__(self,path):
        self.path=Path(path)
        b=self.path.read_bytes()
        need(len(b)>=28 and struct.unpack_from('<4sII',b)==(b'glTF',2,len(b)),'HEADER')
        size,typ=struct.unpack_from('<I4s',b,12)
        need(typ==b'JSON' and size%4==0 and 28+size<=len(b),'JSON_CHUNK')
        self.js=j=json.loads(b[20:20+size])
        blen,tag=struct.unpack_from('<I4s',b,20+size)
        need(tag==b'BIN\0' and blen%4==0 and blen+28+size==len(b),'BIN_CHUNK')
        self.bin=bytearray(b[28+size:])
        need(j['asset']['version']=='2.0' and len(j['buffers'])==1 and 'uri' not in j['buffers'][0],'BUFFER')
        need(not j.get('extensionsRequired'),'REQUIRED_EXTENSION')
        need(0<=blen-j['buffers'][0]['byteLength']<=3,'BUFFER_LENGTH')
        self.nodes=j['nodes']
        self.parent={}
        for i,n in enumerate(self.nodes):
            for k in n.get('children',[]):
                need(0<=k<len(self.nodes) and k not in self.parent,'PARENT',k)
                self.parent[k]=i
        self.order=[]
        def walk(i,path):
            need(i not in path and i not in self.order,'NODE_CYCLE',i)
            self.order.append(i)
            for k in self.nodes[i].get('children',[]): walk(k,path+[i])
        for i in j['scenes'][j['scene']].get('nodes',[]): walk(i,[])
        need(len(self.order)==len(self.nodes),'UNREACHABLE_NODE')
        need(len(j.get('skins',[]))==len(j.get('animations',[]))==len(j.get('meshes',[]))==1,'PROFILE')
        self.skin=j['skins'][0]
        self.joints=self.skin['joints']
        need(len(set(self.joints))==len(self.joints) and all(0<=i<len(self.nodes) for i in self.joints),'JOINTS')
        self.prims=j['meshes'][0]['primitives']
        self.anim=j['animations'][0]
        owners=[i for i,n in enumerate(self.nodes) if n.get('skin')==0 and n.get('mesh')==0]
        need(len(owners)==1,'SKIN_OWNER')
        self.mesh=owners[0]

    def save(self,to):
        h=json.dumps(self.js,allow_nan=False,separators=(',',':')).encode('utf8')
        h+=b' '*((-len(h))%4)
        Path(to).write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(self.bin),len(h),b'JSON')+
                 h+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin)

    def raw(self,i):
        need(isinstance(i,int) and 0<=i<len(self.js['accessors']),'ACCESSOR_INDEX',i)
        a=self.js['accessors'][i]
        need('bufferView' in a and 'sparse' not in a,'SPARSE_UNSUPPORTED',i)
        need(0<=a['bufferView']<len(self.js['bufferViews']),'VIEW_INDEX',i)
        v=self.js['bufferViews'][a['bufferView']]
        need(a['type'] in WIDTH and a['componentType'] in TYPE and v['buffer']==0,'LAYOUT',i)
        need(a['type']!='MAT4' or a['componentType']==5126,'MATRIX_TYPE',i)
        typ=np.dtype(TYPE[a['componentType']]); cols=WIDTH[a['type']]; n=a['count']
        off=v.get('byteOffset',0); start=a.get('byteOffset',0); row=cols*typ.itemsize
        stride=v.get('byteStride',row)
        need(n>0 and stride>=row and stride%typ.itemsize==0 and start>=0 and off>=0 and
             (off+start)%typ.itemsize==0 and start+(n-1)*stride+row<=v['byteLength'] and
             off+v['byteLength']<=self.js['buffers'][0]['byteLength'],'ACCESSOR_BOUNDS',i)
        return np.ndarray((n,cols),dtype=typ,buffer=self.bin,offset=off+start,strides=(stride,typ.itemsize))

    def get(self,i):
        raw=self.raw(i)
        ar=raw.astype(np.float64)
        if self.js['accessors'][i].get('normalized'):
            need(raw.dtype.kind in 'iu','NORMALIZATION',i)
            ar=np.maximum(-1,ar/np.iinfo(raw.dtype).max)
        need(np.isfinite(ar).all(),'NONFINITE',i)
        return ar

    def geometry(self):
        P=[]; H=[]; W=[]; I=[]; tris=[]; start=0
        for prim in self.prims:
            a=prim['attributes']
            need(prim.get('mode',4)==4 and 'targets' not in prim,'TRIANGLE_PROFILE')
            need({'POSITION','_GID','JOINTS_0','WEIGHTS_0'}<=set(a),'SKIN_ATTRIBUTES')
            need(all(k in ('JOINTS_0','WEIGHTS_0') for k in a if k.startswith(('JOINTS_','WEIGHTS_'))),'INFLUENCE_SET')
            pos=self.get(a['POSITION']); gid=self.get(a['_GID']); joints=self.raw(a['JOINTS_0']); w=self.get(a['WEIGHTS_0'])
            need(pos.shape==(len(pos),3) and gid.shape==(len(pos),1) and w.shape==joints.shape==(len(pos),4),'COUNTS')
            need(joints.dtype.kind=='u' and joints.max()<len(self.joints),'PALETTE_INDEX')
            need(np.all((w>=0)&(w<=1)),'WEIGHT_RANGE')
            deviation=float(np.max(abs(w.sum(axis=1)-1)))
            need(deviation<1e-5,'WEIGHT_SUM',deviation)
            need(np.array_equal(gid,np.round(gid)),'GID')
            indices=self.raw(prim['indices']).reshape(-1)
            need(indices.dtype.kind=='u' and indices.max()<len(pos) and len(indices)%3==0,'INDICES')
            full=np.zeros((len(pos),len(self.joints)),float)
            for k in range(4):
                idx=(np.arange(len(pos)),joints[:,k])
                need(not np.any((full[idx]>0)&(w[:,k]>0)),'DUPLICATE_INFLUENCE')
                full[idx]+=w[:,k]
            P.append(pos); H.append(gid[:,0].astype(int)); W.append(full)
            I.append(joints); tris.append(indices.astype(int).reshape(-1,3)+start)
            start+=len(pos)
        self.P=np.concatenate(P)
        self.W=np.concatenate(W)
        self.gid=np.concatenate(H)
        self.tris=np.concatenate(tris)
        self.ibm=self.get(self.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        need(self.ibm.shape==(len(self.joints),4,4),'IBM_COUNT')
        need(np.allclose(self.ibm[:,3,:],[0,0,0,1],atol=1e-6),'IBM_AFFINE')
        return self

    def tracks(self,frames,fps):
        self.keys={}
        self.max_schedule_error=0.
        self.quat_error=0.
        for channel in self.anim['channels']:
            n=channel['target']['node']; kind=channel['target']['path']
            need(n in self.joints and kind in ('translation','rotation','scale') and (n,kind) not in self.keys,'TRACK')
            sam=self.anim['samplers'][channel['sampler']]
            need(sam.get('interpolation','LINEAR')=='LINEAR','INTERPOLATION')
            t=self.get(sam['input']).reshape(-1)
            need(len(t)==frames+1 and (np.diff(t)>0).all(),'SAMPLE_COUNT',len(t))
            err=float(np.max(np.abs(t-np.arange(frames+1)/fps)))
            self.max_schedule_error=max(self.max_schedule_error,err)
            need(err<1e-6,'SCHEDULE',err)
            v=self.get(sam['output'])
            need(v.shape==(len(t),4 if kind=='rotation' else 3),'CHANNEL_SHAPE')
            if kind=='rotation':
                lens=np.linalg.norm(v,axis=1,keepdims=True)
                self.quat_error=max(self.quat_error,float(abs(lens-1.).max()))
                need(self.quat_error<1e-5,'QUATERNION_NORM',self.quat_error)
                v=v/lens
            self.keys[n,kind]=(t,v)
        need(len(self.keys)==3*len(self.joints),'MISSING_CHANNEL')
        return self

    def fk(self,times=None):
        """Array of world-space joint transforms, ordered by skin.joints."""
        n=1 if times is None else len(times)
        worlds={}
        def channel(index,kind,default):
            if times is None or (index,kind) not in self.keys:
                return np.broadcast_to(self.nodes[index].get(kind,default),(n,len(default)))
            t,v=self.keys[index,kind]
            k=np.clip(np.searchsorted(t,times,side='right')-1,0,len(t)-2)
            f=np.clip((times-t[k])/(t[k+1]-t[k]),0,1)[:,None]
            if kind=='rotation': return slerp(v[k],v[k+1],f)
            return v[k]+f*(v[k+1]-v[k])
        for i in self.order:
            node=self.nodes[i]
            need('matrix' not in node,'MATRIX_NODE_UNSUPPORTED',i)
            xyz=channel(i,'translation',[0,0,0])
            q=channel(i,'rotation',[0,0,0,1])
            need(np.max(abs(np.linalg.norm(q,axis=1)-1))<1e-5,'QUATERNION_NORM',i)
            s=channel(i,'scale',[1,1,1])
            M=np.zeros((n,4,4)); M[:,:3,3]=xyz
            M[:,:3,:3]=rotmat(q)*s[:,None,:]; M[:,3,3]=1
            worlds[i]=worlds[self.parent[i]]@M if i in self.parent else M
        need(np.allclose(worlds[self.mesh],np.eye(4),atol=1e-6),'NON_IDENTITY_MESH')
        return np.stack([worlds[i] for i in self.joints],axis=1)

    def deform(self,G,rows=slice(None)):
        """Skin all specified rows in world space. Group repeated weight tuples."""
        v=self.P[rows]
        x=np.column_stack((v,np.ones(len(v))))
        w,inverse=np.unique(self.W[rows],axis=0,return_inverse=True)
        inverse=inverse.reshape(-1)
        matrices=G@self.ibm
        mix=np.einsum('kj,tjab->tkab',w,matrices[:,:,:3,:])
        for start in range(0,len(mix),6):
            yield start,np.einsum('tnij,nj->tni',mix[start:start+6,inverse],x)

def mutations(folder):
    """Separate files under negative/, no changes to positive assets."""
    out=folder/'negative'; out.mkdir(exist_ok=True)
    src=folder/'GLB'/'B_Walk_RM.glb'
    expected={'WeightSum':'WEIGHT_SUM','WrongJoint':'WEIGHT_MAP','BindShift':'BIND_IDENTITY',
              'RoleSwap':'BONE_ID','Retime':'SCHEDULE'}
    for name,code in expected.items():
        a=Asset(src)
        roles=[a.nodes[i]['extras']['p11_role'] for i in a.joints]
        if name in ('WeightSum','WrongJoint'):
            probe=a.nodes[a.mesh]['extras']['soleL'][0]
            changed=0
            for prim in a.prims:
                attrs=prim['attributes']
                ix=np.where(a.raw(attrs['_GID'])[:,0]==probe)[0]
                if not len(ix): continue
                weights=a.raw(attrs['WEIGHTS_0'])
                joints=a.raw(attrs['JOINTS_0'])
                need((weights[ix,0]==1.).all() and (joints[ix,0]==roles.index('footL')).all(),'FIXTURE_CHANGED')
                if name=='WeightSum': weights[ix,0]=.25
                else: joints[ix,0]=roles.index('footR')
                changed+=len(ix)
            need(changed>0,'MUTATION_MISSING')
        elif name=='BindShift':
            a.raw(a.skin['inverseBindMatrices'])[roles.index('thighL'),12]+=.05
        elif name=='RoleSwap':
            l,r=[a.nodes[a.joints[roles.index('thigh'+s)]]['extras'] for s in 'LR']
            l['p11_id'],r['p11_id']=r['p11_id'],l['p11_id']
        else:
            for index in {s['input'] for s in a.anim['samplers']}:
                vals=a.raw(index); vals[:]*=.8
                a.js['accessors'][index]['max']=[float(vals[-1,0])]
        a.save(out/('NEG_'+name+'.glb'))
    return expected
