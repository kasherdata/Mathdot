"""Exact inherited optical atlas, independent references, represented CPU hardware targets."""
from pathlib import Path
import sys,json,base64,io
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'research'/'fiber-orientation-coarea-transport'))
from model import *
from compact import pack,approx_i0e
from PIL import Image

NMu=17;NPhi=65;NP=5;HI=.999
THRESHOLD=1e-5
IGrid=np.linspace(0,8,129)
IH=i0e(IGrid).astype(np.float16).astype(float)

def enc(a):return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()

def bilinear(A,mu,phi,quant=False):
    # Shape: mu × phi × palette × RGB; actual positive half table.
    u=np.arcsin(np.clip(mu,0,HI))/np.arcsin(HI)*(NMu-1)
    v=np.clip(phi/PI,0,1)*(NPhi-1)
    i=np.clip(np.floor(u).astype(int),0,NMu-2);j=np.clip(np.floor(v).astype(int),0,NPhi-2)
    s=u-i;t=v-j
    a=A[i,j];b=A[i+1,j];c=A[i,j+1];d=A[i+1,j+1]
    err=(np.maximum(abs(b-a),abs(d-c))+np.maximum(abs(c-a),abs(d-b)))/256
    if quant:s=np.round(s*256)/256;t=np.round(t*256)/256
    s=s[...,None,None];t=t[...,None,None]
    return (1-s)*((1-t)*a+t*c)+s*((1-t)*b+t*d),err

def normalizer(k,quant=False):
    if k>=8:return (1+1/(8*k)+9/(128*k*k)+225/(3072*k*k*k))/np.sqrt(2*PI*k),0.,0
    x=k/8*128;i=min(127,int(np.floor(x)));t=x-i
    err=abs(IH[i+1]-IH[i])/256
    if quant:t=np.round(t*256)/256
    return (1-t)*IH[i]+t*IH[i+1],err,1

def evalnode(D,V,k,pmax,A,n,quant=False,r=None,N=None,cancel=False):
    """Single outgoing point or analytically cancelled chord node. All palettes evaluated."""
    if r is None:
        q=D-V;r=np.linalg.norm(q);N=q/r
    z=np.array([0.,0.,1.]);P=z-N*N[2];a=np.linalg.norm(P)
    e1=P/a if a>1e-10 else unit(np.cross(N,np.array([1.,0,0])))
    e2=np.cross(N,e1);K=k*a
    base=k*np.exp(k*(a-1))/(-np.expm1(-2*k))
    if not cancel:base/=r
    bound=base*pmax
    skip=bound.max(1)<=THRESHOLD
    if np.all(skip):return np.zeros((NP,3)),np.zeros((NP,3)),np.ones(NP,bool),np.zeros(NP,int),np.ones(NP,int)
    iv,ie,ir=normalizer(K,quant)
    psi,w=conditional_nodes(np.array([K]),n,'gh');psi=psi[0];w=w[0]
    T=np.cos(psi)[:,None]*e1+np.sin(psi)[:,None]*e2
    axial=T@D;mu=np.abs(axial);ss=np.sqrt(np.maximum(0,1-mu*mu))
    invalid=np.max(mu)>HI or np.min(ss)<1e-10
    if invalid:
        ok=skip.copy()
        return np.where(ok[:,None],0.,-1.)*np.ones((NP,3)),np.zeros((NP,3)),ok,np.zeros(NP,int),skip.astype(int)
    # Stable source-to-outgoing chord: cos(phi) = -1 + r²/(2s²).
    phi=2*np.arccos(np.clip(r/(2*ss),0,1))
    L,err=bilinear(A,mu,phi,quant)
    W=w*ss
    m=np.sum(W[:,None,None]*L,0);de=np.sum(W[:,None,None]*err,0)
    y=base*iv*m
    allowance=base*(iv*de+m*ie+de*ie)
    y[skip]=0.;allowance[skip]=0.
    reads=np.where(skip,0,n+ir)
    return y,allowance,np.ones(NP,bool),reads,skip.astype(int)

def sector(D,r0,r1,p0,p1,nq):
    x,w=leggauss(nq)
    rs=r0+(x+1)/2*(r1-r0);ps=p0+(x+1)/2*(p1-p0)
    R,P=np.meshgrid(rs,ps,indexing='ij')
    U=unit(np.array([0.,0.,1.])-D*D[2]);W=np.cross(D,U)
    radial=np.cos(P)[...,None]*U+np.sin(P)[...,None]*W
    rt=np.sqrt(np.maximum(0,1-R*R/4))
    N=R[...,None]/2*D-rt[...,None]*radial
    V=(1-R*R/2)[...,None]*D+(R*rt)[...,None]*radial
    return V.reshape(-1,3),R.ravel(),N.reshape(-1,3),(np.outer(w,w)*(r1-r0)*(p1-p0)/4).ravel()

def evaluate_sector(D,k,bounds,pmax,A,n,quant=False):
    V,R,N,W=sector(D,*bounds,3)
    data=[evalnode(D,v,k,pmax,A,n,quant,r,nn,True) for v,r,nn in zip(V,R,N)]
    y=np.array([x[0] for x in data]);e=np.array([x[1] for x in data])
    ok=np.all([x[2] for x in data],axis=0)
    a=np.sum(y*W[:,None,None],0);b=np.sum(e*W[:,None,None],0)
    return np.where(ok[:,None],a,-1.),b,ok,np.sum([x[3] for x in data],axis=0),np.sum([x[4] for x in data],axis=0)

def reference_sector(D,k,b,tab,nq=9,n=128):
    V,R,N,W=sector(D,*b,nq)
    C,_=coarea(D,V,k,tab,n,'uniform')
    return np.sum(C.sum(1)*(R*W)[:,None,None],0)

def shader_truth(D,V,k,mode,b,pmax,A,n,quant):
    return evalnode(D,V,k,pmax,A,n,quant) if mode==0 else evaluate_sector(D,k,b,pmax,A,n,quant)

def run():
    tab=build()
    A=pack(tab,NMu,NPhi,'angle')[0].astype(np.float32)
    Ahalf=np.concatenate([A,np.ones(A.shape[:3]+(1,),float)],axis=-1).transpose(2,0,1,3).astype('<f2')
    pmax=tab[1].sum(2).max((0,1)).astype(np.float32)
    pmax=np.nextafter(pmax,np.float32(np.inf)).astype(float)
    P=np.concatenate([pmax,pmax.max(1)[:,None]],1).astype('<f4')
    queries=[];expected=[];counts={}
    rng=np.random.default_rng(71039);motion=[]
    for k,tilt in [(30,0),(120,35),(300,65)]:
        D0=np.array([np.cos(np.deg2rad(tilt)),0,np.sin(np.deg2rad(tilt))],dtype='<f4');D=unit(D0.astype(float))
        z=np.r_[rng.uniform(-1,1,56),np.clip(rng.normal(D[2],1/np.sqrt(k),56),-.999,.999)]
        phi=rng.uniform(-PI,PI,len(z));V=np.column_stack([np.sqrt(1-z*z)*np.cos(phi),np.sqrt(1-z*z)*np.sin(phi),z])
        # Moving view with all azimuths, fixed axial elevation, including across forward exclusion.
        va=np.linspace(0,2*PI,48,endpoint=False)
        vz=np.clip(D[2]+.10,-.98,.98);Vmove=np.column_stack([np.sqrt(1-vz*vz)*np.cos(va),np.sqrt(1-vz*vz)*np.sin(va),np.full(48,vz)])
        V=np.r_[V,Vmove];mode_records=[]
        for i,v in enumerate(V):
            vf=v.astype('<f4');vv=unit(vf.astype(float));r=np.linalg.norm(D-vv)
            if r<=.20:
                mode_records.append((0,vf,np.zeros(4,dtype='<f4'),None,None,None,i>=112));continue
            R,_=coarea(D,vv[None],k,tab,192,'uniform');R=R[0].sum(0)
            C=[shader_truth(D,vv,k,0,None,pmax,A,n,False) for n in [3,5]]
            H=[shader_truth(D,vv,k,0,None,pmax,A,n,True) for n in [3,5]]
            mode_records.append((0,vf,np.zeros(4,dtype='<f4'),R,C,H,i>=112))
        # Finite source-centered angular sectors, not broad full cap; r=0 allowed only as finite interval.
        for r0,r1 in [(0,.025),(0,.08),(0,.15),(.07,.18)]:
            for center in np.linspace(0,2*PI,6,endpoint=False):
                p0=center-.15;p1=center+.15;b=np.array([r0,r1,p0,p1],dtype='<f4')
                b64=b.astype(float)
                R=reference_sector(D,k,b64,tab,9)
                R7=reference_sector(D,k,b64,tab,7)
                C=[shader_truth(D,None,k,1,b64,pmax,A,n,False) for n in [3,5]]
                H=[shader_truth(D,None,k,1,b64,pmax,A,n,True) for n in [3,5]]
                mode_records.append((1,np.array([0,0,1],dtype='<f4'),b,R,C,H,False))
                # independent high-order outer convergence (same optical table).
                print('forward-ref',k,tilt,tuple(b64),'7vs9',rel(R7,R),flush=True)
        for mode,label in [(0,'point'),(1,'sector')]:
            records=[x for x in mode_records if x[0]==mode];sums=np.zeros(4);den=np.zeros(2);maxratio=0;num=np.zeros(2,int);reads=np.zeros(2);zeros=np.zeros(2,int)
            for _,vf,b,R,C,H,mov in records:
                for p in range(NP):
                    queries.append([[*D0,k],[*vf,p],[mode,1,1,1],b])
                    if R is None:
                        expected.append([-1.]*3+[0.]+[-1.]*3+[0.]+[0.]*4+[-1.]*3+[mode]+[0.]*6);continue
                    yy=[];tols=[];diag=[];statuses=[]
                    for a in range(2):
                        x,E,ok,nr,skip=C[a];h,_,okh,rr,ss=H[a]
                        assert ok[p]==okh[p] and nr[p]==rr[p] and skip[p]==ss[p]
                        statuses.append(int(ok[p]));yy.extend([*x[p],float(ok[p])]);diag.append((nr[p],skip[p]));tols.extend(E[p])
                        if ok[p]:
                            num[a]+=1;den[a]+=np.sum(R[p]**2);reads[a]+=nr[p];zeros[a]+=skip[p]
                            sums[a]+=np.sum((x[p]-R[p])**2);sums[a+2]+=np.sum((h[p]-R[p])**2)
                            maxratio=max(maxratio,np.max(abs(h[p]-x[p])/np.maximum(E[p]+1e-8,1e-9)))
                    expected.append(yy+[diag[0][0],diag[1][0],diag[0][1],diag[1][1]]+list(R[p])+[mode]+tols)
                    if mov and all(statuses) and p in [0,2,4]:motion.append([k,p,*R[p],*C[1][0][p]])
            quality=np.sqrt(sums/np.r_[den,den])
            print('profile',k,tilt,label,'candidate3/5 packed+8bit3/5 L2',quality,'valid3/5',num,'total',len(records)*NP,
                  'avg sample reads',reads/np.maximum(num,1),'skips',zeros,'allowance ratio',maxratio,flush=True)
            counts[str(k)+'-'+label]={'quality':quality.tolist(),'valid':num.tolist(),'total':len(records)*NP}
    # Invalid point singular, broad/conflated material/unsupported κ and nonunit/NaN controls.
    baseD=[1,0,0,120];baseV=[0,1,0,0];baseM=[0,1,1,1];baseB=[0,0,0,0]
    neg=[(baseD,[1,0,0,0],baseM,baseB),([1,0,0,10],baseV,baseM,baseB),([1,0,0,400],baseV,baseM,baseB),
         (baseD,[0,1,0,5],baseM,baseB),(baseD,[0,1,0,.5],baseM,baseB),
         (baseD,baseV,[0,0,1,1],baseB),(baseD,baseV,[0,1,0,1],baseB),(baseD,baseV,[0,1,1,0],baseB),
         (baseD,baseV,[1,1,1,1],[0,.1,0,2*PI]),(baseD,baseV,[1,1,1,1],[0,0,0,.3]),
         (baseD,baseV,[1,1,1,1],[0,.3,0,.3]),([0,0,1,120],baseV,baseM,baseB),
         ([2,0,0,120],baseV,baseM,baseB),([float('nan'),0,0,120],baseV,baseM,baseB)]
    for q in neg:
        queries.append(q);m=q[2][0]
        expected.append([-1.]*3+[0.]+[-1.]*3+[0.]+[0.]*4+[-1.]*3+[m]+[0.]*6)
    print('DATA_BEGIN')
    print(json.dumps({'query_count':len(queries),'profiles':counts,'palette_count':NP,
      'atlas_rgba16f':enc(Ahalf),'normalizer_r16f':enc(IH.astype('<f2')),'params_f32':enc(P),
      'queries_f32':enc(np.array(queries,dtype='<f4')),'expected_f32':enc(np.array(expected,dtype='<f4')),
      'motion':motion},separators=(',',':')))
    print('DATA_END')
if __name__=='__main__':run()
