# Independent decoded morph dictionary + residual interval certificate.
# No engine/shader/GPU or private assets. Requires NumPy.
import numpy as np, json, math, sys
rng=np.random.default_rng(0x53731)
N=2048; S=24; BS=64; G=N//BS
U=2**-24
RANKS=(3,5,8,12)
def norm(a):
    return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-20)
def oct_round(a,tangent=False):
    # Source-shaped UNORM octahedral decode model, no native shader parity claimed.
    a=np.asarray(a,np.float32)
    p=a/np.sum(np.abs(a),axis=-1,keepdims=True,dtype=np.float32)
    x,y,z=[p[:,i] for i in range(3)]
    x0=x.copy();y0=y.copy()
    x=np.where(z<0,(1-np.abs(y0))*np.where(x0>=0,1.,-1.),x0).astype(np.float32)
    y=np.where(z<0,(1-np.abs(x0))*np.where(y0>=0,1.,-1.),y0).astype(np.float32)
    uv=np.stack((x*.5+.5,y*.5+.5),axis=1).astype(np.float32)
    if tangent:uv[:,1]=uv[:,1]*.5+.5
    q=np.clip(np.trunc(uv*np.float32(65535)),0,65535).astype(np.uint16)
    uv=q.astype(np.float32)/np.float32(65535)*np.float32(2)-np.float32(1)
    if tangent:uv[:,1]=np.abs(uv[:,1])*2-1
    z=(1-np.abs(uv[:,0])-np.abs(uv[:,1])).astype(np.float32)
    t=np.maximum(-z,0)
    uv=uv-t[:,None]*np.sign(uv)
    return norm(np.column_stack((uv,z))).astype(np.float32)
def make(cohort,seed):
    rr=np.random.default_rng(seed); xx,yy=np.meshgrid(np.linspace(-1,1,64),np.linspace(-1,1,32));x=xx.ravel();y=yy.ravel()
    basep=np.column_stack((.08*x,.10*y,.025*(1-.5*x*x-.7*y*y)))
    basen=norm(np.column_stack((.25*x,.3*y,np.ones(N))))
    baset=norm(np.cross(np.tile([0.,1.,0.],(N,1)),basen))
    b=np.column_stack((basep,oct_round(basen),oct_round(baset,True))).astype(np.float32)
    # Latent smooth deformation fields, shape amplitudes in meters.
    L=4 if cohort<2 else (8 if cohort==2 else S)
    fields=[];df=[]
    for k in range(L):
        cx=rr.uniform(-.8,.8);cy=rr.uniform(-.8,.8);sx=rr.uniform(.18,.6);sy=rr.uniform(.18,.6)
        z=np.exp(-((x-cx)/sx)**2-((y-cy)/sy)**2)
        p=rr.normal(size=3);p/=np.linalg.norm(p);p=p*.008*z[:,None]
        fields.append(p)
        df.append(np.column_stack((-.45*(x-cx)/sx*z,-.45*(y-cy)/sy*z,np.zeros(N))))
    F=np.array(fields);D=np.array(df);A=[]
    for j in range(S):
        coeff=rr.uniform(-1,1,L) if cohort<3 else np.eye(S)[j]*rr.uniform(.7,1.)
        pos=basep+np.einsum('k,kvi->vi',coeff,F)
        fac=0. if cohort==0 else (.10 if cohort==1 else .20)
        nn=norm(basen+fac*np.einsum('k,kvi->vi',coeff,D))
        tt=norm(np.cross(np.tile([0.,1.,0.],(N,1)),nn))
        if cohort==2:
            # weak independent shape detail not captured by the main latent fields
            pos+=rr.normal(0,.00008,(N,3))
        A.append(np.column_stack((pos,oct_round(nn),oct_round(tt,True))).astype(np.float32))
    return b,np.array(A,np.float32)
def dictionaries(A):
    # Fixed weighted fit (position in m; normals/tangents unit vectors).
    scale=np.array([100.,100.,100.,1.,1.,1.,1.,1.,1.])
    X=(A.astype(np.float64)*scale).reshape(S,-1).T
    residual=X.copy();ix=[]
    for r in range(max(RANKS)):
        norms=np.sum(residual*residual,axis=0);norms[ix]=-1
        j=int(np.argmax(norms));ix.append(j)
        B=X[:,ix];C=np.linalg.lstsq(B,X,rcond=1e-11)[0];residual=X-B@C
    # Strong SVD rank approximation comparator, different storage representation.
    Uu,s,Vh=np.linalg.svd(X,full_matrices=False)
    out=[]
    for r in RANKS:
        ii=ix[:r];B=A[ii].copy();C=np.linalg.lstsq(X[:,ii],X,rcond=1e-11)[0].astype(np.float32)
        out.append(('dict',r,B,C,ii))
        Bs=((Uu[:,:r]*s[:r]).T.reshape(r,N,9)/scale).astype(np.float32)
        Cs=Vh[:r].astype(np.float32)
        out.append(('svd',r,Bs,Cs,[]))
        out.append(('svd16',r,Bs.astype(np.float16).astype(np.float32),Cs,[]))
    return out
def gamma(n):return n*U/(1-n*U)
def source_sum(A,w):
    out=np.zeros((N,9),np.float32)
    for j in range(len(w)):
        if w[j]!=0:out=np.add(out,np.multiply(A[j],w[j],dtype=np.float32),dtype=np.float32)
    return out
def base_factor(w):
    s=np.float32(0)
    for x in w:
        if x!=0:s=np.float32(s+x)
    return np.float32(1-s)
def coeff_f32(C,w):
    a=np.zeros(C.shape[0],np.float32)
    for j in range(S):
        if w[j]!=0:a=np.add(a,np.multiply(C[:,j],w[j],dtype=np.float32),dtype=np.float32)
    return a
def block_stats(A,B,C,b):
    Af=A.astype(np.float64);Bf=B.astype(np.float64)
    R=Af-np.einsum('rs,rvd->svd',C.astype(np.float64),Bf)
    RR=R.reshape(S,G,BS,9)
    lo=RR.min(2);hi=RR.max(2);absr=np.maximum(abs(lo),abs(hi))
    Aabs=np.max(abs(Af).reshape(S,G,BS,9),axis=2)
    Babs=np.max(abs(Bf).reshape(len(B),G,BS,9),axis=2)
    babs=np.max(abs(b.astype(np.float64)).reshape(G,BS,9),axis=1)
    # Lower raw normal/tangent norm via triangle inequality in normalized blend mode.
    base_min=np.stack([np.min(np.linalg.norm(b[:,k:k+3].astype(np.float64),axis=1).reshape(G,BS),axis=1)for k in (3,6)],axis=1)
    delta=np.stack([np.max(np.linalg.norm(Af[:,:,k:k+3]-b[None,:,k:k+3],axis=2).reshape(S,G,BS),axis=2)for k in (3,6)],axis=2)
    return lo,hi,absr,Aabs,Babs,babs,base_min,delta
def assess(A,B,C,b,stats,w,kind):
    lo,hi,absr,Aabs,Babs,babs,base_min,delta=stats
    K=int(np.count_nonzero(w));r=len(B)
    a=coeff_f32(C,w)
    ae=C.astype(np.float64)@w.astype(np.float64)
    da=gamma(2*K)*np.sum(abs(C.astype(np.float64)*w.astype(np.float64)[None,:]),axis=1)+1e-14
    coeff_violation=int(np.sum(abs(a.astype(np.float64)-ae)>da))
    # Conservative coefficient-rounding contribution (native path must derive outward dot bound).
    coeff=np.einsum('r,rgd->gd',da,Babs)
    L=np.einsum('s,sgd->gd',w,np.where(w[:,None,None]>=0,lo,hi))
    H=np.einsum('s,sgd->gd',w,np.where(w[:,None,None]>=0,hi,lo))
    res=np.maximum(abs(L),abs(H))
    simple=np.einsum('s,sgd->gd',abs(w),absr)
    f=base_factor(w)
    # F32 multiply-add summation error and final base contribution, modeled conservative gamma.
    rd=gamma(2*K+4)*(np.einsum('s,sgd->gd',abs(w),Aabs)+abs(float(f))*babs)
    ra=gamma(2*r+4)*(np.einsum('r,rgd->gd',abs(a),Babs)+abs(float(f))*babs)
    bound=res+coeff+rd+ra+1e-12
    sbound=simple+coeff+rd+ra+1e-12
    est=np.linalg.norm(bound.reshape(G,3,3),axis=2)
    simple_est=np.linalg.norm(sbound.reshape(G,3,3),axis=2)
    # For raw normalized blend mode, n=base+sum w(shape-base). Original base_factor rounded;
    # include source weight-sum deviation and operation roundoff.
    sum_exact=float(np.sum(w.astype(np.float64)))
    sum_err=abs(float(f)-(1-sum_exact))
    lower=base_min-np.einsum('s,sgc->gc',abs(w),delta)-np.linalg.norm(rd[:,3:].reshape(G,2,3),axis=2)-sum_err*1.01
    angle=np.where((lower-est[:,1:])>0,np.arcsin(np.minimum(1.,est[:,1:]/np.maximum(lower-est[:,1:],1e-30)))*180/math.pi,180.)
    # Source-like raw float32 arrays, same base factor.
    raw0=np.add(np.multiply(b,f,dtype=np.float32),source_sum(A,w),dtype=np.float32)
    raw1=np.add(np.multiply(b,f,dtype=np.float32),source_sum(B,a),dtype=np.float32)
    err=abs(raw0.astype(np.float64)-raw1.astype(np.float64)).reshape(G,BS,9)
    raw_violation=int(np.sum(err>bound[:,None,:]+1e-10))
    pos=np.linalg.norm((raw0[:,:3]-raw1[:,:3]).astype(np.float64),axis=1).max()
    angles=[]
    for k in (3,6):
        n0=norm(raw0[:,k:k+3].astype(np.float64));n1=norm(raw1[:,k:k+3].astype(np.float64))
        angles.append(float(np.max(np.arccos(np.clip(np.sum(n0*n1,axis=1),-1,1))*180/math.pi)))
    angle_observed=max(angles);angle_bound=float(angle.max())
    # position multiplies by hypothetical max affine operator norm1.8; no actual skin pose here.
    pbound=float(est[:,0].max())*1.8;psimple=float(simple_est[:,0].max())*1.8
    # Packed dictionary uses source 20B/active morph (pos12+normal4+tangent4); SVD arbitrary F32 vector basis36B.
    bytes_raw=K*N*20;bytes_candidate=r*N*(20 if kind in ('dict','svd16') else 36)
    eligible=K>r and bytes_candidate<bytes_raw
    return dict(K=K,r=r,bytes_raw=bytes_raw,bytes_candidate=bytes_candidate,eligible=eligible,
                raw_violation=raw_violation,coeff_violation=coeff_violation,pos_observed=pos*1.8,pos_bound=pbound,pos_simple=psimple,
                angle_observed=angle_observed,angle_bound=angle_bound,angle_violation=int(angle_observed>angle_bound+1e-7),
                fine=eligible and pbound<=.00015 and angle_bound<=.25,
                relaxed=eligible and pbound<=.00075 and angle_bound<=1.)
def run():
    rows=[]
    for cohort in range(4):
      b,A=make(cohort,0x2121+cohort)
      opts=dictionaries(A)
      # Deterministic unseen pose weights; sparse and many active, signed, and near cancellation.
      poses=[]
      for K in (2,4,8,16,24):
        for p in range(12):
          w=np.zeros(S,np.float32);ix=rng.choice(S,K,replace=False);vals=rng.uniform(.03,1,K)
          if p%3==1:vals*=rng.choice([-1,1],K)
          vals=vals/np.sum(abs(vals))*(.25+.65*rng.random())
          if p==11:vals*=8.0 # nonordinary signed/large amplitude stress, may refuse angle bound
          w[ix]=vals.astype(np.float32);w[abs(w)<=np.float32(.0001)]=0;poses.append((K,p,w))
      for kind,r,B,C,ii in opts:
        stats=block_stats(A,B,C,b)
        for K,p,w in poses:
          a=assess(A,B,C,b,stats,w,kind);rows.append(dict(cohort=cohort,mode=kind,rank=r,poseK=K,pose=p,selected=ii,**a))
    return rows
def summary(rows):
    out={'nrows':len(rows),'raw_violations':sum(a['raw_violation']for a in rows),'coeff_violations':sum(a['coeff_violation']for a in rows),'angle_violations':sum(a['angle_violation']for a in rows),'cohorts':{}}
    for c in range(4):
      x={}
      for mode in ('dict','svd','svd16'):
        q=[a for a in rows if a['cohort']==c and a['mode']==mode]
        x[mode]={}
        for tier in ('fine','relaxed'):
          groups={}
          for a in q:groups.setdefault((a['poseK'],a['pose']),[]).append(a)
          selected=[]
          for k,ss in groups.items():
              eligible=[a for a in ss if a[tier]]
              chosen=min(eligible,key=lambda a:a['bytes_candidate']) if eligible else None
              selected.append(chosen)
          raw=sum(ss[0]['bytes_raw']for ss in groups.values())
          cost=sum(a['bytes_candidate'] if a else list(groups.values())[i][0]['bytes_raw']for i,a in enumerate(selected))
          acc=[a for a in selected if a]
          x[mode][tier]={'poses':len(selected),'admitted':len(acc),'accepted_by_K':{str(k):sum(a['poseK']==k for a in acc)for k in (2,4,8,16,24)},
                         'byte_proxy_reduction':1-cost/raw,'max_accepted_pos_error':max([a['pos_observed']for a in acc],default=0),
                         'max_accepted_angle_error':max([a['angle_observed']for a in acc],default=0),
                         'mean_bound_vs_l1':np.mean([a['pos_bound']/a['pos_simple']for a in acc if a['pos_simple']>0]).item() if acc else None}
      out['cohorts'][str(c)]=x
    return out
if __name__=='__main__':
 rows=run();print(json.dumps(summary(rows),indent=2))
 if '--rows' in sys.argv:open('rows.json','w').write(json.dumps(rows,indent=1))
