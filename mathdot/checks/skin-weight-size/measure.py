"""How far do vertices move because the engine cuts skin weights off to 16 bits instead of rounding them?

  python measure.py character.glb [more.glb ...]      needs numpy; prints millimeters for a character 1.8 m tall

Compares the exact weights of each file with three ways to store them: cut off (the engine), rounded, and rounded so that
the sum stays exact (GLTFDocument.mathdot_exact_skin_weight_packing). Poses: at rest, up to 12 animations of the file at 8
moments each, and 12 random poses in which every bone turns by 25 degrees (standard deviation). Doesn't read Draco meshes."""
import json,struct,sys,numpy as np,glob,os
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def load(p):
    b=open(p,'rb').read();assert b[:4]==b'glTF';l=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+l]);return j,b[28+l:]
def acc(j,b,i):
    a=j['accessors'][i];n=N[a['type']];d=np.dtype(CT[a['componentType']])
    if 'bufferView' not in a:return np.zeros((a['count'],n))
    v=j['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',d.itemsize*n)
    x=np.lib.stride_tricks.as_strided(np.frombuffer(b,np.uint8,offset=o),(a['count'],d.itemsize*n),(s,1)).copy().view(d).reshape(a['count'],n)
    return x.astype(np.float32)/np.iinfo(d).max if a.get('normalized') else x
def quat(q):
    x,y,z,w=(q/np.linalg.norm(q,axis=-1,keepdims=True)).T
    return np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],-1).reshape(-1,3,3)
def codes(w):
    w=w.astype(np.float32);t=np.zeros(len(w),np.float32)
    for k in range(w.shape[1]):t=t+w[:,k]
    n=np.where(t[:,None]>0,w/np.where(t>0,t,1)[:,None],w).astype(np.float32)
    cut=np.floor(np.clip(n*np.float32(65535),0,65535)).astype(int);rnd=np.floor(np.clip(n.astype(float)*65535,0,65535)+.5).astype(int)
    e=w.astype(float)/w.astype(float).sum(1,keepdims=True);x=e*65535;lr=np.floor(x).astype(int);rem=x-lr;need=65535-lr.sum(1)
    order=np.argsort(-rem,axis=1,kind='stable');rank=np.argsort(order,axis=1);lr=lr+(rank<need[:,None])
    return e,cut/65535,rnd/65535,lr/65535,65535-cut.sum(1),65535-rnd.sum(1)
def poses(j,b,rng):
    nodes=j['nodes'];par=[-1]*len(nodes)
    for i,n in enumerate(nodes):
        for c in n.get('children',[]):par[c]=i
    T=np.array([n.get('translation',[0,0,0]) for n in nodes],float);R=np.array([n.get('rotation',[0,0,0,1]) for n in nodes],float);S=np.array([n.get('scale',[1,1,1]) for n in nodes],float)
    order=[];st=[i for i in range(len(nodes)) if par[i]<0]
    while st:
        i=st.pop();order.append(i);st+=nodes[i].get('children',[])
    def world(T,R,S):
        L=np.zeros((len(nodes),4,4));L[:,:3,:3]=quat(R)*S[:,None,:];L[:,:3,3]=T;L[:,3,3]=1
        for i,n in enumerate(nodes):
            if 'matrix' in n:L[i]=np.array(n['matrix']).reshape(4,4).T
        W=np.zeros_like(L)
        for i in order:W[i]=L[i] if par[i]<0 else W[par[i]]@L[i]
        return W
    yield 'rest',world(T,R,S)
    ans=j.get('animations',[])
    for a in ans[:12]:
        end=max(acc(j,b,s['input'])[-1,0] for s in a['samplers'])
        ch=[(c['target']['node'],c['target']['path'],acc(j,b,a['samplers'][c['sampler']]['input'])[:,0],acc(j,b,a['samplers'][c['sampler']]['output']),a['samplers'][c['sampler']].get('interpolation')) for c in a['channels'] if 'node' in c['target'] and c['target']['path']!='weights']
        for f in np.linspace(0,1,8):
            t,r,s=T.copy(),R.copy(),S.copy()
            for n,p,i,o,ip in ch:
                if ip=='CUBICSPLINE':o=o[1::3]
                k=min(np.searchsorted(i,f*end),len(i)-1);{'translation':t,'rotation':r,'scale':s}[p][n]=o[k]
            yield 'animation',world(t,r,s)
    js={k for s in j.get('skins',[]) for k in s['joints']}
    for _ in range(12):
        r=R.copy()
        for k in js:
            ax=rng.normal(size=3);ax/=np.linalg.norm(ax);an=np.radians(rng.normal()*25);q=np.r_[ax*np.sin(an/2),np.cos(an/2)];x,y,z,w=r[k];a,bb,c,d=q
            r[k]=[w*a+x*d+y*c-z*bb,w*bb-x*c+y*d+z*a,w*c+x*bb-y*a+z*d,w*d-x*a-y*bb-z*c]
        yield 'random 25 deg',world(T,r,S)
rng=np.random.default_rng(1);tot=[]
print('model verts infl maxdeficit meandef | mm at 1.8 m: cut max, p99, mean | rounded max | exact-sum max | crack max (coincident)')
for p in sys.argv[1:]:
    try:
        j,b=load(p)
        if not j.get('skins'):continue
        prim=[]
        for n in j['nodes']:
            if 'mesh' in n and 'skin' in n:
                for q in j['meshes'][n['mesh']]['primitives']:
                    a=q['attributes']
                    if 'WEIGHTS_0' not in a or 'extensions' in q and 'KHR_draco_mesh_compression' in q['extensions']:continue
                    w=acc(j,b,a['WEIGHTS_0']);jn=acc(j,b,a['JOINTS_0'])
                    if 'WEIGHTS_1' in a:w=np.hstack([w,acc(j,b,a['WEIGHTS_1'])]);jn=np.hstack([jn,acc(j,b,a['JOINTS_1'])])
                    sk=j['skins'][n['skin']];ib=acc(j,b,sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
                    prim.append((acc(j,b,a['POSITION']).astype(float),w,jn.astype(int),np.array(sk['joints']),ib))
        if not prim:continue
        V=sum(len(x[0]) for x in prim);cd=[codes(x[1]) for x in prim];ds=np.concatenate([c[4] for c in cd]);dr=np.concatenate([abs(c[5]) for c in cd])
        rec={};H=None;crack=0;far=0
        for kind,W in poses(j,b,rng):
            P=[];E=[[],[],[]]
            for (v,w,jn,sj,ib),c in zip(prim,cd):
                M=(W[sj]@ib)[:,:3];vh=np.c_[v,np.ones(len(v))];q=np.einsum('nkij,nj->nki',M[jn],vh)
                t=np.einsum('nk,nki->ni',c[0],q);P.append(t)
                for m in range(3):E[m].append(np.einsum('nk,nki->ni',c[m+1],q)-t)
            P=np.concatenate(P);E=[np.concatenate(e) for e in E]
            if H is None:
                H=np.ptp(P,axis=0).max();_,inv=np.unique(np.round(P/H*1e6).astype(int),axis=0,return_inverse=True);o=np.argsort(inv.ravel(),kind='stable');same=inv.ravel()[o][1:]==inv.ravel()[o][:-1]
            far=max(far,np.linalg.norm(P,axis=1).max()/H)
            k=1800/H;gap=(E[0][o][1:]-E[0][o][:-1])[same];tg=np.linalg.norm((P[o][1:]-P[o][:-1])[same],axis=1)<1e-6*H
            if tg.any():crack=max(crack,np.linalg.norm(gap[tg],axis=1).max()*k)
            rec.setdefault(kind,[]).append([np.linalg.norm(e,axis=1)*k for e in E])
        for kind,x in rec.items():
            A=np.concatenate([y[0] for y in x]);B=np.concatenate([y[1] for y in x]);C=np.concatenate([y[2] for y in x])
            r=[A.max(),np.percentile(A,99),A.mean(),B.max(),C.max(),crack]
            tot.append((kind,*r,ds.max(),ds.mean(),far));print(os.path.basename(p),V,prim[0][1].shape[1],ds.max(),round(ds.mean(),2),kind.ljust(13),' '.join(f'{z:.4f}' for z in r),f'round deficit {dr.max()} reach {far:.1f}H')
    except Exception as e:print('skip',os.path.basename(p),repr(e)[:90])
print('\nsummary over models:')
for kind in ('rest','animation','random 25 deg'):
    a=np.array([t[1:] for t in tot if t[0]==kind]);
    if len(a):print(kind,len(a),'models; max of',np.round(a.max(0),4),'median',np.round(np.median(a,0),4))
