from response import *
def fields(kind,P):
 X,Y,Z=np.asarray(P).T;r=(X/7.6)**2+(Y/9.4)**2
 if kind=='ear':
  t=1.2+4.4*np.maximum(0,1-r)**.65+1*np.exp(-((X+2)/1.6)**2-((Y-1)/5)**2);mid=1.2*np.sin(X/3)+.7*np.sin(Y/4)+.6*np.exp(-((X-2)/1.4)**2-((Y+1)/3.4)**2);side=(r-1)*4
 elif kind=='wax':
  t=1.6+9.4*np.sqrt(np.maximum(0,1-r));mid=1.1*np.sin(X/4);side=(r-1)*4
 elif kind=='flat_thin':
  t=2.4+0*X;mid=0*X;side=np.maximum(abs(X)-7.5,abs(Y)-9.5)
 else:raise ValueError(kind)
 F=np.stack([Z-mid-t/2,mid-Z-t/2,side],1)
 return F
def grads(kind,P):
 eps=1e-4;return np.stack([(fields(kind,P+eps*np.eye(3)[i])-fields(kind,P-eps*np.eye(3)[i]))/(2*eps) for i in range(3)],2)
def correct_domain(kind,h):
 sc=domain(kind,h);P=sc['pos'];N=len(P);F=fields(kind,P)
 # Subcell material/volume quadrature: 27 deterministic subpoints. Positive volume fractions; approximate cut cells.
 VFrac=np.zeros(N);epi=np.zeros(N)
 for a in [-1/3,0,1/3]:
  for b in [-1/3,0,1/3]:
   for c in [-1/3,0,1/3]:
    x=P+h*np.array([a,b,c]);f=fields(kind,x);g=grads(kind,x);inside=np.max(f,1)<0;d=np.min(-f/np.maximum(1e-10,np.linalg.norm(g,axis=2)),1)
    VFrac+=inside/27;epi+=(inside&(d<.5))/27
 epi/=np.maximum(1e-20,VFrac);vol=VFrac*h**3
 if kind=='wax':mu=np.broadcast_to([.025,.055,.12],(N,3)).copy();D=np.broadcast_to(1/(3*(np.array([.025,.055,.12])+np.array([1.4,1.7,2.1]))),(N,3)).copy()
 else:
  mua=np.array([.12,.32,.58]);mub=np.array([.07,.18,.35]);Da=1/(3*(mua+[2.5,3.5,4.5]));Db=1/(3*(mub+[1.5,2.4,3.5]))
  mu=epi[:,None]*mua+(1-epi[:,None])*mub;D=1/(epi[:,None]/Da+(1-epi[:,None])/Db)
 sc['D']=D;sc['absorb']=mu*vol[:,None]
 # locate actual continuous boundary along each inside/outside neighboring center segment.
 pi=sc['pi'];n0=sc['n'];X=P[pi];lo=np.zeros(len(pi));hi=np.ones(len(pi))
 for _ in range(22):
  t=(lo+hi)/2;B=X+t[:,None]*h*n0;inside=np.max(fields(kind,B),1)<0;lo=np.where(inside,t,lo);hi=np.where(inside,hi,t)
 B=X+((lo+hi)/2)[:,None]*h*n0;f=fields(kind,B);j=np.argmax(f,1);g=grads(kind,B)[np.arange(len(B)),j];norm=g/np.maximum(1e-20,np.linalg.norm(g,axis=1,keepdims=True));cos=np.maximum(1e-8,np.sum(norm*n0,1))
 # Digital stair face corresponds to directional area measure |n_axis| dA; multiply by |n_axis| to approximate true area over all faces.
 area=h*h*cos;dist=np.maximum(1e-8,np.sum((B-X)*norm,1))
 beta=.5;leak=area[:,None]/(dist[:,None]/D[pi]+1/beta);kap=leak/np.maximum(1e-20,area[:,None]*beta)
 sc['pp']=B;sc['n']=norm;sc['leak']=leak;sc['area_port']=area;sc['kap']=kap
 # Update positive diffusion conductances with subface aperture.
 edges=[]
 for ax,(i,j,g) in enumerate(sc['edges']):
  center=(P[i]+P[j])/2;vars=[m for m in range(3) if m!=ax];ap=np.zeros(len(i))
  for a in [-1/3,0,1/3]:
   for b in [-1/3,0,1/3]:
    q=center+h*(a*np.eye(3)[vars[0]]+b*np.eye(3)[vars[1]]);ap+=(np.max(fields(kind,q),1)<0)/9
  g=2*D[i]*D[j]/(D[i]+D[j])*h*ap[:,None];edges.append((i,j,g))
 As=[]
 for ch in range(3):
  diag=sc['absorb'][:,ch].copy();np.add.at(diag,pi,leak[:,ch]);row=[];col=[];data=[]
  for i,j,g in edges:
   np.add.at(diag,i,g[:,ch]);np.add.at(diag,j,g[:,ch]);row.extend([i,j]);col.extend([j,i]);data.extend([-g[:,ch],-g[:,ch]])
  ids=np.arange(N);As.append(sparse.coo_matrix((np.concatenate(data+[diag]),(np.concatenate(row+[ids]),np.concatenate(col+[ids]))),shape=(N,N)).tocsr())
 sc['As']=As;sc['edges']=edges
 print('correct domain',kind,h,'N',N,'port area',area.sum(),'old face area',len(area)*h*h,'volume',vol.sum(),'epi fraction',np.sum(epi*vol)/vol.sum(),'min volume fraction',VFrac.min(),flush=True)
 return sc
def solve_correct(sc,case,robin=True):
 _,I=illum(sc,case);pi=sc['pi'];area=sc['area_port'][:,None];kap=sc['kap'] if robin else np.ones_like(I);q=np.zeros((sc['N'],3));np.add.at(q,pi,I*area*kap)
 u,it=full(sc,q,1e-10);exit=sc['leak']*u[pi]+I*area*(1-kap)
 p=ports(sc,int(round(.8/sc['h'])))
 a=np.zeros((p['M'],3));np.add.at(a,p['inv'],exit);X=np.zeros(tuple(p['shape'])+(3,));X[tuple(p['ij'].T)]=a
 energy=(exit.sum(0)+(sc['absorb']*u).sum(0))/np.maximum(1e-30,(I*area).sum(0))
 return X,energy
def run():
 for kind in ['flat_thin','ear','wax']:
  refs=[]
  for h in [.4,.2]:
   s=correct_domain(kind,h);rs={}
   for c in ['front','back','pattern','white']:
    for mode in [False,True]:
     X,en=solve_correct(s,c,mode);rs[c,mode]=X;print('correct',kind,h,c,mode,'exit',X.sum((0,1,2)),'energy',en,flush=True)
   refs.append(rs)
  for c in ['front','back','pattern','white']:
   for mode in [False,True]:
    A=refs[0][c,mode];B=refs[1][c,mode];print('correct convergence',kind,c,'robin',mode,'relative L2',err(A,B),'side',[err(A[i],B[i]) for i in range(2)],'integrated ratio',A.sum((0,1,2))/B.sum((0,1,2)),flush=True)
if __name__=='__main__':run()
