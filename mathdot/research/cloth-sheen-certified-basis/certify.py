from probe import *
from fractions import Fraction as F
def add(a,b):
    c=a.copy()
    for k,x in b.items():c[k]=c.get(k,F(0))+x
    return {k:x for k,x in c.items() if x}
def mul(a,b):
    c={}
    for (i,j),x in a.items():
      for (k,l),y in b.items():c[i+k,j+l]=c.get((i+k,j+l),F(0))+x*y
    return {k:x for k,x in c.items() if x}
def scale(a,s):return {k:x*s for k,x in a.items()}
def exactpoly(m):
    A={(1,0):F(1,2),(0,1):F(1,2)};AZ={(0,0):F(1,2),(1,1):F(1,2)}
    AA=mul(A,A);qprev={(0,0):F(1)};q=A.copy();total=qprev.copy()
    for k in range(1,m+1):
        total=add(total,scale(q,F((-1)**k*math.comb(m,k))))
        if k==1:nxt=mul(A,AZ)
        else:nxt=scale(add(scale(mul(AZ,q),F(2*k-1)),scale(mul(AA,qprev),F(-(k-1)))),F(1,k))
        qprev,q=q,nxt
    return total
def bernstein(poly):
    dv=max(i for i,j in poly);dl=max(j for i,j in poly)
    b=np.empty((dv+1,dl+1))
    for k in range(dv+1):
      for l in range(dl+1):
        z=F(0)
        for (i,j),v in poly.items():
          if i<=k and j<=l:z+=v*F(math.comb(k,i),math.comb(dv,i))*F(math.comb(l,j),math.comb(dl,j))
        b[k,l]=float(z)
    # Conversion rounds to closest; this encloses exact fractions.
    return np.nextafter(b,-np.inf),np.nextafter(b,np.inf)
def split(a,axis,direction):
    # Split at dyadic midpoint, enclose each exact affine average outward.
    x=np.moveaxis(a,axis,-1);n=x.shape[-1];left=np.empty_like(x);right=np.empty_like(x)
    left[...,0]=x[...,0];right[...,-1]=x[...,-1]
    for k in range(1,n):
        x=np.nextafter((x[...,:-1]+x[...,1:])*.5,direction)
        left[...,k]=x[...,0];right[...,n-1-k]=x[...,-1]
    return np.moveaxis(left,-1,axis),np.moveaxis(right,-1,axis)
def boxes(b,nv,nl,direction):
    # vectorized subdivision; batch order left then right for each parent.
    a=b[None,:,:]
    for _ in range(int(np.log2(nv))):
        l,r=split(a,1,direction);a=np.stack([l,r],axis=1).reshape(-1,*b.shape)
    a=a[:,None,:,:]
    for _ in range(int(np.log2(nl))):
        l,r=split(a,3,direction);a=np.stack([l,r],axis=2).reshape(nv,-1,*b.shape)
    return a
def intervals(m,nv=128,nl=256):
    blo,bhi=bernstein(exactpoly(m))
    lo=np.maximum(0,boxes(blo,nv,nl,-np.inf).min(axis=(-1,-2)))
    hi=np.minimum(1,boxes(bhi,nv,nl,np.inf).max(axis=(-1,-2)))
    v0=np.arange(nv)/nv;v1=(np.arange(nv)+1)/nv;l0=np.arange(nl)/nl;l1=(np.arange(nl)+1)/nl
    # v,l endpoints exactly dyadic. ratio=l/(v+l-v*l), monotone ↑l, ↓v. Compute with nonnegative sum.
    # (1-v) exact dyadic; product of dyadics exactly representable at these grid sizes, sum exact too.
    ru=np.nextafter(l1[None,:]/(v0[:,None]+(1-v0[:,None])*l1[None,:]),np.inf)
    rl=np.nextafter(l0[None,:]/(v1[:,None]+(1-v1[:,None])*l0[None,:]),-np.inf)
    su=np.zeros(nv);sl=np.zeros(nv)
    for j in range(nl):
        su=np.nextafter(su+np.nextafter(hi[:,j]*ru[:,j]/nl,np.inf),np.inf)
        sl=np.nextafter(sl+np.nextafter(lo[:,j]*rl[:,j]/nl,-np.inf),-np.inf)
    return np.maximum(0,np.nextafter(sl*(m+1)/2,-np.inf)),np.nextafter(su*(m+1)/2,np.inf)
def envelope_cells(upper,margin_neighbors=1):
    # Piecewise-linear endpoint upper envelope; adjacent padding tolerates small coordinate shifts of at most one bin.
    n=len(upper);return np.array([np.max(upper[max(0,k-1-margin_neighbors):min(n,k+1+margin_neighbors)]) for k in range(n+1)])
def uphalf(x):
    h=np.float16(x);return np.where(h.astype(float)<x,np.nextafter(h,np.float16(np.inf)),h).astype(float)
def report_bounds():
    rows=[];env={}
    t=np.unique(np.concatenate([np.linspace(0,1,1025),np.geomspace(1e-7,.05,257),np.random.default_rng(12).uniform(0,1,257)]));tt=np.maximum(t,1e-12)
    for m in range(1,9):
        y=E_integer(m,tt,384)
        for nv,nl in [(32,128),(64,256),(128,512),(256,512)]:
            lo,hi=intervals(m,nv,nl);i=np.minimum((t*nv).astype(int),nv-1)
            vert=uphalf(envelope_cells(hi,1));est=np.interp(t,np.linspace(0,1,nv+1),vert)
            row=dict(m=m,nv=nv,nl=nl,upper_global=float(np.max(hi)),max_cell_excess=float(np.max(hi[i]-y)),max_envelope_excess=float(np.max(est-y)),mean_envelope_excess=float(np.mean(est-y)),observed_under=float(np.max(y-est)),bound_violations=int(np.sum((y<lo[i]-1e-10)|(y>hi[i]+1e-10))))
            rows.append(row)
            if nv==128:env[m]=dict(vertices=vert.tolist(),upper_cells=hi.tolist(),lower_cells=lo.tolist())
    return dict(rows=rows,envelope128=env)

def bern_poly_1(c):
    d=len(c)-1;b=[]
    for k in range(d+1):
        z=sum((F.from_float(float(c[i]))*F(math.comb(k,i),math.comb(d,i)) for i in range(k+1)),F(0))
        b.append(float(z))
    return np.nextafter(np.asarray(b),-np.inf)
def low_cells(c,nt):
    a=bern_poly_1(c)[None,:]
    for _ in range(int(np.log2(nt))):
        l,r=split(a,1,-np.inf);a=np.stack([l,r],axis=1).reshape(-1,a.shape[-1])
    return a.min(axis=-1)
def uv_upper(hi,nt,pad=1):
    nv=len(hi);out=[]
    for k in range(nt):
        lo=max(0,k-pad)/nt;hh=min(nt,k+1+pad)/nt
        i=int(lo*lo*nv);j=min(nv-1,int(hh*hh*nv))
        out.append(np.max(hi[min(i,nv-1):j+1]))
    return np.asarray(out)
def certify_fit(m,hi,degree=4,nt=512):
    t=np.linspace(0,1,513);y=E_integer(m,np.maximum(t*t,1e-12))
    c=np.polynomial.polynomial.polyfit(t,y,degree).astype(np.float32)
    upper=uv_upper(hi,nt,1)
    for it in range(3):
        low=low_cells(c,nt)
        need=float(np.max(upper-low))
        # Real-arithmetic polynomial coefficients represented exactly as FP32. Extra safety beyond ideal operation bound.
        gamma=(2*degree*2**-24)/(1-2*degree*2**-24)
        arith=float(gamma*np.sum(np.abs(c.astype(float))))
        if need+arith<=-1e-6:break
        c[0]=np.nextafter(np.float32(float(c[0])+max(0,need+arith+1e-5)),np.float32(np.inf))
    low=low_cells(c,nt)
    return c,float(np.min(low-upper)),arith
def poly_report():
    rows=[];coeffs={}
    t=np.unique(np.concatenate([np.linspace(0,1,2049),np.geomspace(1e-7,.05,257)]));y0=np.maximum(t,1e-12)
    for m in range(1,9):
        lo,hi=intervals(m,256,512);y=E_integer(m,y0,384)
        for deg in [3,4,5,6]:
            c,margin,arith=certify_fit(m,hi,deg)
            e=np.polynomial.polynomial.polyval(np.sqrt(t),c.astype(float))
            rows.append(dict(m=m,degree=deg,margin=margin,arith_bound=arith,coeff=c.tolist(),max_excess=float(np.max(e-y)),mean_excess=float(np.mean(e-y)),observed_under=float(np.max(y-e))))
            if deg==4:coeffs[m]=c.tolist()
    return dict(rows=rows,coeff4=coeffs)

if __name__=='__main__':
    import sys
    print(json.dumps((poly_report if len(sys.argv)>1 and sys.argv[1]=='poly' else report_bounds)(),separators=(',',':')))
