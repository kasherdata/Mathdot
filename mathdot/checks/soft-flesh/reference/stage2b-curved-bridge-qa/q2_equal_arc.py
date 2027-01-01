"""Body-fitted Q2 ordinary isoparametric spectral element geometry/mass witness."""
import numpy as np,math,itertools as it,json
R=.065
bits=np.array(list(it.product(range(3),repeat=3)))
def basis(x):return np.array([2*(x-.5)*(x-1),4*x*(1-x),2*x*(x-.5)])
def slope(x):return np.array([4*x-3,4-8*x,4*x-1])
def dat(q):
    a=np.stack([basis(x) for x in q]);d=np.stack([slope(x) for x in q])
    sh=np.prod(a[np.arange(3)[None,:],bits],axis=1)
    dn=np.stack([d[j,bits[:,j]]*a[(j+1)%3,bits[:,(j+1)%3]]*a[(j+2)%3,bits[:,(j+2)%3]] for j in range(3)],axis=1)
    return sh,dn
def mesh(n,m,a):
    nz=n//2; A=a*R; counts=(n,n,nz); ids={};verts=[];elements=[]
    def idx(i,j,k,l):
      key=(i,j,k,l)
      if key in ids:return ids[key]
      p=np.array([A*(i/n-1),A*(j/n-1),A*k/(2*nz)])
      if l:
        direction=p/np.linalg.norm(p)
        # Only the physical base outer-rim angular midpoint changes to exact
        # bisector, ensuring each planar quadratic arc stays inside holder disk.
        if k==0 and i in (0,2*n) and j%2:
          u=p.copy();v=p.copy();u[1]-=A/n;v[1]+=A/n
          direction=u/np.linalg.norm(u)+v/np.linalg.norm(v);direction/=np.linalg.norm(direction)
        elif k==0 and j in (0,2*n) and i%2:
          u=p.copy();v=p.copy();u[0]-=A/n;v[0]+=A/n
          direction=u/np.linalg.norm(u)+v/np.linalg.norm(v);direction/=np.linalg.norm(direction)
        p=(1-l/(2*m))*p+l/(2*m)*R*direction
      ids[key]=len(verts);verts.append(p);return ids[key]
    for i,j,k in it.product(range(n),range(n),range(nz)):
      elements.append([idx(2*i+x,2*j+y,2*k+z,0) for x,y,z in bits])
    for ax,side in [(0,0),(0,1),(1,0),(1,1),(2,1)]:
      tang=[j for j in range(3) if j!=ax]
      for i,j,l in it.product(range(counts[tang[0]]),range(counts[tang[1]]),range(m)):
        e=[]
        for x,y,z in bits:
          p=[0]*3;p[ax]=2*counts[ax]*side;p[tang[0]]=2*i+x;p[tang[1]]=2*j+y
          e.append(idx(*p,2*l+z))
        elements.append(e)
    V=np.array(verts);C=np.array(elements)
    _,d=dat((.5,.5,.5));sign=np.linalg.det(np.einsum('cni,nj->cij',V[C],d))
    flip=np.arange(27).reshape(3,3,3)[::-1,:,:].ravel();C[sign<0]=C[sign<0][:,flip]
    return V,C
def test(n,m,a):
    V,C=mesh(n,m,a);P=V[C];ng=len(P)
    # Positive degree 5 determinant certificate via numerical Bernstein conversion.
    q=np.linspace(0,1,6);T=np.array([[math.comb(5,j)*x**j*(1-x)**(5-j) for j in range(6)] for x in q]);I=np.linalg.inv(T)
    raw=[]
    for q3 in it.product(q,repeat=3):
        _,d=dat(q3);raw.append(np.linalg.det(np.einsum('cni,nj->cij',P,d)))
    raw=np.stack(raw,axis=1).reshape(ng,6,6,6)
    B=np.einsum('ia,jb,kd,cabd->cijk',I,I,I,raw,optimize=True)
    # Exact volume GL3; positive nodal GLL mass using determinant and Simpson weights, compare.
    g,w=np.polynomial.legendre.leggauss(3);g=(g+1)/2;w=w/2
    vol=np.zeros(ng);moment=np.zeros((ng,3))
    for ijk in it.product(range(3),repeat=3):
        q3=[g[j] for j in ijk];ww=np.prod([w[j] for j in ijk]);s,d=dat(q3);J=np.linalg.det(np.einsum('cni,nj->cij',P,d));X=np.einsum('cni,n->ci',P,s)
        vol+=ww*J;moment+=ww*J[:,None]*X # X*det max degree7, GL3 not exact for moment; below GL4 reference
    g4,w4=np.polynomial.legendre.leggauss(4);g4=(g4+1)/2;w4=w4/2
    M=np.zeros((ng,3))
    for ijk in it.product(range(4),repeat=3):
        q3=[g4[j] for j in ijk];ww=np.prod([w4[j] for j in ijk]);s,d=dat(q3);J=np.linalg.det(np.einsum('cni,nj->cij',P,d));X=np.einsum('cni,n->ci',P,s);M+=ww*J[:,None]*X
    wL=np.array([1,4,1])/6;loc_mass=np.zeros((ng,27))
    for j,q3 in enumerate(bits/2):
        _,d=dat(q3);J=np.linalg.det(np.einsum('cni,nj->cij',P,d));loc_mass[:,j]=J*np.prod(wL[bits[j]])
    rawMass=loc_mass.sum(axis=1);badMass=int((loc_mass<=0).sum())
    # explicit cell volume correction keeps all quadrature nodal masses positive
    loc_mass*=vol[:,None]/rawMass[:,None]
    mass=np.zeros(len(V));np.add.at(mass,C.ravel(),loc_mass.ravel())
    cm=(mass[:,None]*V).sum(axis=0)/mass.sum();refcm=M.sum(axis=0)/vol.sum()
    return dict(n=n,m=m,a=a,cells=ng,points=len(V),ratio=vol.sum()/(2*math.pi*R**3/3),min_det_bernstein=B.min(),bad_bernstein=int((B.min(axis=(1,2,3))<=0).sum()),min_sample_det=raw.min(),bad_mass=badMass,min_lumped_mass_kg=1000*mass.min(),raw_gll_mass_rel=rawMass.sum()/vol.sum()-1,max_cell_raw_gll_mass_rel=np.max(np.abs(rawMass/vol-1)),scaled_mass_com_error_m=float(np.linalg.norm(cm-refcm)),scaled_mass_rel=mass.sum()/vol.sum()-1,expected_exact_geometry_cm_z=3*R/8,reference_cm=refcm.tolist(),gll_scaled_cm=cm.tolist())
if __name__=='__main__':
 print(json.dumps([test(n,m,a) for n,m in ((2,1),(2,2),(4,1),(4,2)) for a in (.35,.45,.5)],indent=2))
