"""Independent actual SH basis and quantized joint-moment residual verification."""
import numpy as np,math,json
from pathlib import Path
rng=np.random.default_rng(731901)
N=32;levels=int(math.log2(N))+1;Q=2048
C=np.array([.886227,1.023327,.858086,.247708,.429043])
d0=.15;d1=.85;D=d1-d0;tol=.001
def unit(n):return n/np.linalg.norm(n,axis=-1,keepdims=True)
def phi(n):
    x,y,z=np.moveaxis(n,-1,0)
    return np.stack([x,y,z,x*y,y*z,3*z*z-1,x*z,x*x-y*y],axis=-1)
def textures(fam):
    y,x=np.mgrid[0:N,0:N];u=x/N;v=y/N
    if fam=='constant':
        m=(np.sin(8*np.pi*u)>.0).astype(float);n=np.broadcast_to(unit(np.array([.15,.1,1.])),(N,N,3))
    elif fam=='fixed_classes':
        m=((x//4+y//4)%2).astype(float);n=np.where(m[...,None]>0,unit(np.array([.8,.1,1.])),unit(np.array([-.7,.2,1.])))
    elif fam=='coherent_stripe':
        m=(np.sin(8*np.pi*u)>.0).astype(float);n=unit(np.stack([.45*(2*m-1)+.22*np.sin(4*np.pi*v),.08*np.cos(4*np.pi*v),np.ones_like(u)],axis=-1))
    elif fam=='root_stripe':
        m=((x%8)<4).astype(float);u=(x+.5)/N;v=(y+.5)/N
        n=np.where(m[...,None]>0,unit(np.stack([.55+.028*np.sin(2*np.pi*u),.03*np.cos(2*np.pi*v),np.full_like(u,.8)],axis=-1)),unit(np.stack([np.full_like(u,-.5),.15*np.sin(2*np.pi*v),np.full_like(u,.8)],axis=-1)))
    elif fam=='correlated_random':
        n=unit(np.concatenate([rng.normal(0,.8,(N,N,2)),rng.uniform(.15,1.5,(N,N,1))],axis=-1));m=(n[...,0]>.1).astype(float)
    elif fam=='independent_random':
        n=unit(np.concatenate([rng.normal(0,.8,(N,N,2)),rng.uniform(.15,1.5,(N,N,1))],axis=-1));m=rng.integers(0,2,(N,N)).astype(float)
    else:
        m=((x//2+y//2)%2).astype(float);n=unit(np.stack([.9*np.sin(8*np.pi*u)+.5*(2*m-1),.8*np.cos(6*np.pi*v),np.ones_like(u)*.6],axis=-1))
    return n,m
def mips(a):
    out=[a]
    while len(out)<levels:
        a=(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])*.25
        out.append(a)
    return out
def recursive_mask(a):
    out=[np.round(a*255)/255]
    while len(out)<levels:
        a=out[-1];a=(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])*.25
        out.append(np.round(a*255)/255)
    return out
def weights():
    uv=rng.random((Q,2));lod=rng.uniform(0,levels-1,Q);return uv,lod
def gather(pyr,uv,lod):
    out=np.zeros((len(uv),)+pyr[0].shape[2:])
    for j in range(levels):
        w=np.maximum(1-np.abs(lod-j),0);sel=w>0
        if not np.any(sel):continue
        a=pyr[j];sz=a.shape[0];p=uv[sel]*sz-.5;ij=np.floor(p).astype(int);f=p-ij
        for dy in [0,1]:
            for dx in [0,1]:
                ii=(ij+[dx,dy])%sz
                wf=w[sel]*(f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1])
                out[sel]+=a[ii[:,1],ii[:,0]]*wf.reshape((-1,)+(1,)*(out.ndim-1))
    return out
def qhalf(a):return a.astype(np.float16).astype(float)
def halfup(a):
    s=a.astype(np.float16);s=np.where(s.astype(float)<a,np.nextafter(s,np.float16(np.inf)),s)
    return s.astype(float)
def lights(Q):
    sh=rng.normal(0,.28,(Q,9));sh[:,0]=rng.uniform(.8,1.6,Q)
    M=rng.normal(size=(Q,3,3));R=np.linalg.qr(M)[0];sg=np.linalg.det(R);R[:,:,0]*=sg[:,None]
    # actual Forward+ SH coefficient ordering: y,z,x,xy,yz,(3z²−1),xz,(x²−y²).
    c0=C[0]*sh[:,0]-C[3]*sh[:,6]
    l=C[1]*sh[:,[3,1,2]]
    A=np.zeros((Q,3,3));A[:,0,0]=C[4]*sh[:,8];A[:,1,1]=-C[4]*sh[:,8];A[:,2,2]=3*C[3]*sh[:,6]
    A[:,0,1]=A[:,1,0]=C[2]*sh[:,4]/2;A[:,1,2]=A[:,2,1]=C[2]*sh[:,5]/2;A[:,0,2]=A[:,2,0]=C[2]*sh[:,7]/2
    lr=np.einsum('qji,qj->qi',R,l);Ar=np.einsum('qki,qkl,qlj->qij',R,A,R)
    xy=(Ar[:,0,0]+Ar[:,1,1])/2;Z=(Ar[:,2,2]-xy)/3
    L0=c0+xy+Z
    L=np.column_stack([lr,2*Ar[:,0,1],2*Ar[:,1,2],Z,2*Ar[:,0,2],(Ar[:,0,0]-Ar[:,1,1])/2])
    return sh,R,L0,L
def actual_sh(sh,n):
    x,y,z=np.moveaxis(n,-1,0)
    return C[0]*sh[...,0]+C[1]*(sh[...,1]*y+sh[...,2]*z+sh[...,3]*x)+C[2]*(sh[...,4]*x*y+sh[...,5]*y*z+sh[...,7]*x*z)+C[3]*sh[...,6]*(3*z*z-1)+C[4]*sh[...,8]*(x*x-y*y)
def check_stats(ref,pred,bound):
    err=np.abs(pred-ref);accept=bound<=tol
    return dict(rms=float(np.sqrt(np.mean(err**2))),max=float(err.max()),accepted=int(accept.sum()),violations=int(np.sum(err>bound+1e-12)),false_accept=int(np.sum(accept&(err>tol+1e-12))),max_accepted=float(err[accept].max()) if np.any(accept) else None)
def scalar(L,V):return np.sum(L*V,axis=-1)
def main():
    out={}
    for family in ['constant','fixed_classes','coherent_stripe','correlated_random','independent_random','checker_varied','root_stripe']:
        n,m=textures(family);v=phi(n);pp=mips(m[...,None]);vv=mips(v);jj=mips(m[...,None]*v)
        uv,ld=weights();p=gather(pp,uv,ld)[:,0];V=gather(vv,uv,ld);J=gather(jj,uv,ld)
        sh,R,L0,L=lights(Q)
        ref=L0*(d0+D*p)+scalar(L,d0*V+D*J)
        # Independent raw actual shader polynomial and directly expanded base texture; 16 queries/family.
        max_source=0.
        for i in range(16):
            world=np.einsum('ij,xyj->xyi',R[i],n);b=(d0+D*m)*actual_sh(sh[i],world)
            val=float(gather(mips(b[...,None]),uv[i:i+1],ld[i:i+1])[0,0])
            max_source=max(max_source,abs(val-ref[i]))
        assert max_source<1e-12
        mean_n=unit(V[:,:3]);independent=(d0+D*p)*(L0+scalar(L,V));ordinary=(d0+D*p)*(L0+scalar(L,phi(mean_n)))
        # Strong authored fixed-class metadata mask-only, exact only if each class constant across footprint.
        v1=(v*m[...,None]).sum((0,1))/max(m.sum(),1)
        v0=(v*(1-m[...,None])).sum((0,1))/max((1-m).sum(),1)
        mask_only=(1-p)*d0*(L0+scalar(L,np.broadcast_to(v0,V.shape)))+p*d1*(L0+scalar(L,np.broadcast_to(v1,V.shape)))
        static_base=(d0+D*m)*(L0[0]+np.einsum('i,xyi->xy',L[0],v))
        static_ref=L0[0]*(d0+D*p)+scalar(np.broadcast_to(L[0],V.shape),d0*V+D*J)
        static_pred=gather(mips(static_base[...,None]),uv,ld)[:,0]
        assert np.max(np.abs(static_pred-static_ref))<1e-12
        out[family]={'actual_source_maxdiff':max_source,'independent_rms':float(np.sqrt(np.mean((independent-ref)**2))),'ordinary_rms':float(np.sqrt(np.mean((ordinary-ref)**2))),'mask_only_rms':float(np.sqrt(np.mean((mask_only-ref)**2))),'mask_only_max':float(np.max(np.abs(mask_only-ref))),'static_max':float(np.max(np.abs(static_pred-static_ref))),'static_dynamic_wrong_rms':float(np.sqrt(np.mean((static_pred-ref)**2)))}
        B=[j-pv*v1 for j,pv in zip(jj,pp)]
        mat=np.concatenate([b.reshape(-1,8) for b in B],axis=0);_,_,U=np.linalg.svd(mat,full_matrices=False);U=U.T
        Vh=[qhalf(vv) for vv in vv];Vq=gather(Vh,uv,ld)
        # Analytic final-only half error: first, cross, diag-diff ≤1, 3z²−1 ∈[-1,2].
        ep=np.full(8,2**-12);ep[5]=2**-11;boundV=abs(d0)*scalar(np.abs(L),np.broadcast_to(ep,L.shape))
        # Per-level global actual quantization norm (no extra texture).
        ev=[np.max(np.linalg.norm(a-b,axis=-1)) for a,b in zip(vv,Vh)];Vactual=abs(d0)*np.linalg.norm(L,axis=-1)*np.interp(ld,np.arange(levels),ev)
        for rank in [0,1,2,4]:
            basis=U[:,:rank];Z=[b@basis for b in B];Rideal=[np.linalg.norm(b-z@basis.T,axis=-1)[...,None] for b,z in zip(B,Z)]
            z=gather(Z,uv,ld);Jpred=p[:,None]*v1+z@basis.T
            ideal=L0*(d0+D*p)+scalar(L,d0*V+D*Jpred);idealB=abs(D)*np.linalg.norm(L,axis=-1)*gather(Rideal,uv,ld)[:,0]
            rr={'ideal':check_stats(ref,ideal,idealB)}
            for name,pm in [('half',[qhalf(x) for x in pp]),('R8_recursive',recursive_mask(m[...,None]))]:
                p_hat=gather(pm,uv,ld)[:,0];vh=v1.astype(np.float32).astype(float);uh=basis.astype(np.float32).astype(float)
                Zh=[qhalf(x) for x in Z];zq=gather(Zh,uv,ld);Jq=p_hat[:,None]*vh+zq@uh.T
                pred=L0*(d0+D*p_hat)+scalar(L,d0*Vq+D*Jq)
                # Incorrect naive bound (real-algebra residual, ignores packing).
                naive=check_stats(ref,pred,idealB)
                # Exact final packed 9-vector residual, including p constant and all metadata/coeff rounding.
                Rjoint=[halfup(np.linalg.norm(np.concatenate([pv-ph,j-(ph*vh+zh@uh.T)],axis=-1),axis=-1))[...,None] for pv,ph,j,zh in zip(pp,pm,jj,Zh)]
                boundJ=abs(D)*np.linalg.norm(np.column_stack([L0,L]),axis=-1)*gather(Rjoint,uv,ld)[:,0]
                safe=check_stats(ref,pred,boundV+boundJ);safe_global=check_stats(ref,pred,Vactual+boundJ)
                assert safe['violations']==safe_global['violations']==0
                rr[name]={'naive':naive,'safe_analytic_total':safe,'safe_global_total':safe_global,'max_p_error':float(np.max(np.abs(p-p_hat)))}
            out[family][f'rank{rank}']=rr
        print(family,'mask-only max',out[family]['mask_only_max'],'ordinary RMS',out[family]['ordinary_rms'],'rank2',out[family]['rank2'])
    Path('results.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main()
