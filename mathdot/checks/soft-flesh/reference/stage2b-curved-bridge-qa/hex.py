import numpy as np,math,itertools as it
R=.065
def mesh(n,m,a=.45):
    nz=n//2; assert n%2==0
    nodes=[];ids={};cells=[]
    def node(i,j,k,l):
        # grid on inner box and five outward radially mapped patches
        key=(i,j,k,l)
        if key in ids:return ids[key]
        p=np.array([a*(2*i/n-1),a*(2*j/n-1),a*k/nz])*R
        if l:p=(1-l/m)*p+(l/m)*R*p/np.linalg.norm(p)
        ids[key]=len(nodes);nodes.append(p);return ids[key]
    bits=list(it.product((0,1),repeat=3))
    for i,j,k in it.product(range(n),range(n),range(nz)):
        cells.append(tuple(node(i+x,j+y,k+z,0) for x,y,z in bits))
    # mapping local tangential coordinates + outward radial layer; enforce positive orientation below
    for ax,sg in [(0,0),(0,1),(1,0),(1,1),(2,1)]:
        axes=[x for x in range(3) if x!=ax]
        counts=[n,n,nz];fixed=counts[ax]*sg
        for i,j,l in it.product(range(counts[axes[0]]),range(counts[axes[1]]),range(m)):
            keys=[]
            for x,y,z in bits:
                at=[0]*3;at[ax]=fixed;at[axes[0]]=i+x;at[axes[1]]=j+y
                keys.append(node(*at,l+z))
            cells.append(tuple(keys))
    V=np.asarray(nodes);C=np.asarray(cells)
    # orientation sign center, flip parametric first axis if negative
    def dN(p):
        p=np.array(p);a=np.where(np.array(bits),p,1-p)
        s=np.where(np.array(bits),1.,-1.)
        return np.stack([s[:,j]*a[:,(j+1)%3]*a[:,(j+2)%3] for j in range(3)],axis=1)
    dc=dN(np.array([.5,.5,.5]))
    cj=np.linalg.det(np.einsum("cni,nj->cij", V[C],dc))
    C[cj<0]=C[cj<0][:,[4,5,6,7,0,1,2,3]]
    def shape(p):
        p=np.array(p);return np.prod(np.where(np.array(bits),p,1-p),axis=1)
    vol=np.zeros(len(C));mass=np.zeros(len(V))
    # exact for Q1 det*Ni on [0,1]^3
    g=(.5-.5/math.sqrt(3),.5+.5/math.sqrt(3))
    for p in it.product(g,repeat=3):
        d=np.linalg.det(np.einsum("cni,nj->cij",V[C],dN(p)))
        vol+=d/8
        np.add.at(mass,C.ravel(),(d[:,None]*shape(p)[None,:]/8).ravel())
    # degree2 det polynomial, convert values at 0,.5,1 to Bernstein coefficients along each axis
    vals=np.stack([np.linalg.det(np.einsum("cni,nj->cij",V[C],dN(p))) for p in it.product((0.,.5,1.),repeat=3)],axis=1).reshape(len(C),3,3,3)
    A=np.array([[1.,0.,0.],[-.5,2.,-.5],[0.,0.,1.]])
    B=np.einsum('ia,jb,kd,cabd->cijk',A,A,A,vals)
    # support areas: all element faces with z==0, each physical face occurs once
    support=np.zeros(len(V));face_count=0
    faces=[]
    b=np.array(bits)
    for ax in range(3):
      for side in (0,1):
        jj=np.where(b[:,ax]==side)[0];f=C[:,jj]
        for face in f[(V[f,2]==0).all(axis=1)]:
          # ordered 00,01,10,11 in residual coords
          W=V[face];aa=0.;ww=np.zeros(4)
          for u,v in it.product(g,repeat=2):
            w=np.array([(1-u)*(1-v),(1-u)*v,u*(1-v),u*v])
            dx=np.array([-(1-v),-v,1-v,v]);dy=np.array([-(1-u),1-u,-u,u])
            jac=np.cross(W.T@dx,W.T@dy)[2]
            aa+=abs(jac)/4;ww+=abs(jac)*w/4
          # convex planar faces orientation check is corner positivity
          corner_jacs=[]
          for u,v in it.product((0.,1.),repeat=2):
            dx=np.array([-(1-v),-v,1-v,v]);dy=np.array([-(1-u),1-u,-u,u])
            corner_jacs.append(np.cross(W.T@dx,W.T@dy)[2])
          assert min(corner_jacs)>0 or max(corner_jacs)<0
          np.add.at(support,face,ww);face_count+=1
    return dict(n=n,m=m,a=a,cells=len(C),points=len(V),vol_ratio=vol.sum()/(2*math.pi*R**3/3),min_mass=1000*mass.min(),min_vol=vol.min(),min_det_cert=B.min(),max_det_cert=B.max(),bad_bernstein=int((B.min(axis=(1,2,3))<=0).sum()),support_faces=face_count,support_area_ratio=support.sum()/(math.pi*R**2),sum_mass_rel=(mass.sum()/vol.sum()-1))
if __name__=='__main__':
 import json
 print(json.dumps([mesh(n,m,a) for n in (2,4,6,8) for m in (1,2,3) for a in (.35,.45,.5)],indent=2))
