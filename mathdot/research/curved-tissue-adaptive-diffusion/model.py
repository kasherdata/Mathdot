
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import cg,spsolve, LinearOperator
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
from scipy.optimize import minimize_scalar
from scipy.interpolate import RegularGridInterpolator
from PIL import Image, ImageDraw
import io,base64,time
def domain(kind='ear',h=.4):
 x=np.arange(-8+h/2,8,h);y=np.arange(-10+h/2,10,h);z=np.arange(-8+h/2,8,h)
 X,Y,Z=np.meshgrid(x,y,z,indexing='ij');r=(X/7.6)**2+(Y/9.4)**2
 mask2=r<1
 if kind=='flat':
  t=6+0*X;mid=0*X;mask2=(abs(X)<7.5)&(abs(Y)<9.5)
 elif kind=='flat_thin':
  t=2.4+0*X;mid=0*X;mask2=(abs(X)<7.5)&(abs(Y)<9.5)
 elif kind=='ear':
  t=1.2+4.4*np.maximum(0,1-r)**.65+1.0*np.exp(-((X+2)/1.6)**2-((Y-1)/5)**2);mid=1.2*np.sin(X/3)+.7*np.sin(Y/4)+.6*np.exp(-((X-2)/1.4)**2-((Y+1)/3.4)**2)
 elif kind=='posed':
  t=1.2+4.4*np.maximum(0,1-r)**.65+.6*np.exp(-((X+1)/1.8)**2-((Y-1)/5)**2);mid=2.1*np.sin(X/2.8)+1.05*np.sin(Y/4)+.9*np.exp(-((X-2)/1.2)**2-((Y+1)/3.1)**2)
 elif kind=='wax':
  t=1.6+9.4*np.sqrt(np.maximum(0,1-r));mid=1.1*np.sin(X/4)
 elif kind=='split':
  t=7+0*X;mid=0*X
 else:raise ValueError(kind)
 mask=mask2&(abs(Z-mid)<t/2)
 if kind=='split':mask&=(abs(Z)>.55)
 depth=t/2-abs(Z-mid)
 if kind=='split':depth=np.minimum(depth,abs(Z)-.55)
 ids=np.full(mask.shape,-1,int);ids[mask]=np.arange(mask.sum());loc=np.argwhere(mask);pos=np.c_[x[loc[:,0]],y[loc[:,1]],z[loc[:,2]]];N=len(loc)
 # physical synthetic coefficients, not measured skin fit. layer assignment by vertical depth.
 epidermis=depth[mask]<.5
 mu=np.where(epidermis[:,None],np.array([.12,.32,.58]),np.array([.07,.18,.35]))
 mus=np.where(epidermis[:,None],np.array([2.5,3.5,4.5]),np.array([1.5,2.4,3.5]))
 if kind=='wax':mu[:]=[.025,.055,.12];mus[:]=[1.4,1.7,2.1]
 D=1/(3*(mu+mus));absorb=mu*h**3
 # neighbor grid, boundary ports at each outward voxel face.
 pad=np.pad(ids,1,constant_values=-1);i0=np.arange(N);edges=[];ports=[]
 for ax in range(3):
  for sig in [-1,1]:
   nxt=loc+1;nxt[:,ax]+=sig;j=pad[tuple(nxt.T)];mask0=j<0
   norm=np.zeros(3);norm[ax]=sig
   for i in i0[mask0]:ports.append((i,ax,sig))
   if sig==1:
    i=i0[~mask0];k=j[~mask0];g=2*D[i]*D[k]/(D[i]+D[k])*h
    edges.append((i,k,g))
 p=np.array(ports);pi=p[:,0];n=np.eye(3)[p[:,1]]*p[:,2,None];pp=pos[pi]+n*h/2
 # diffuse Robin escape, unit boundary incoming source; beta synthetic fixed.
 beta=.5;leak=h*h/(h/(2*D[pi])+1/beta)
 # all exposed faces assigned to front/back for projected display. top/bottom z-defined closest in layered shells.
 side=(pp[:,2]>=mid[mask][pi]).astype(int)
 if kind=='split':side=(pp[:,2]>=0).astype(int)
 As=[];Az=[]
 for ch in range(3):
  diag=absorb[:,ch].copy();np.add.at(diag,pi,leak[:,ch]);diagz=diag.copy();row=[];col=[];data=[];rz=[];cz=[];dz=[]
  for a,(i,j,g_) in enumerate(edges):
   g=g_[:,ch];np.add.at(diag,i,g);np.add.at(diag,j,g);row.extend([i,j]);col.extend([j,i]);data.extend([-g,-g])
   if a==2:
    np.add.at(diagz,i,g);np.add.at(diagz,j,g);rz.extend([i,j]);cz.extend([j,i]);dz.extend([-g,-g])
  def spm(r,c,d,dd):return sparse.coo_matrix((np.concatenate(d+[dd]),(np.concatenate(r+[i0]),np.concatenate(c+[i0]))),shape=(N,N)).tocsr()
  As.append(spm(row,col,data,diag));Az.append(spm(rz,cz,dz,diagz))
 # contiguous runs: do not connect disconnected columns
 runs=[]
 for i in range(len(x)):
  for j in range(len(y)):
   zz=np.flatnonzero(ids[i,j]>=0)
   for block in np.split(zz,np.where(np.diff(zz)>1)[0]+1):
    if len(block):runs.append(ids[i,j,block])
 return locals()
def illum(sc,case):
 p=sc['pp'];n=sc['n'];x,y,z=p.T
 if case=='front':
  L=np.array([.35,.18,.919]);pattern=.14+.86*(x+0.18*y>-1.4);color=np.array([1.,.88,.73])
 elif case=='back':
  L=np.array([-.18,.22,-.959]);pattern=np.exp(-((x-1.2)/3.3)**2-((y+1.8)/6.2)**2);color=np.array([1.,.82,.60])
 elif case=='rim':
  L=np.array([.90,.32,-.29]);pattern=.1+.9*(np.sin(2*y+.4*x)>0);color=np.array([.87,1.,.9])
 elif case=='pattern':
  L=np.array([.12,-.18,.976]);pattern=.06+.94*((np.sin(x*2.4)*np.sin(y*1.7))>0);color=np.array([.75,.87,1.])
 elif case=='white':
  L=np.array([0.,0,1]);pattern=np.ones(len(x));color=np.ones(3)
 elif case=='split':
  L=np.array([0.,0,1]);pattern=(z>0).astype(float);color=np.ones(3)
 else:raise ValueError(case)
 I=(np.maximum(0,n@L)*pattern)[:,None]*color[None,:]
 q=np.zeros((sc['N'],3));np.add.at(q,sc['pi'],I*sc['h']**2)
 return q,I
def full(sc,q,tol=1e-11):
 out=[];iters=[]
 for a,b in zip(sc['As'],q.T):
  count=[0];M=sparse.diags(1/a.diagonal())
  u,info=cg(a,b,M=M,rtol=tol,callback=lambda x:count.__setitem__(0,count[0]+1))
  if info:raise ValueError(info)
  out.append(u);iters.append(count[0])
 return np.stack(out,1),iters
def basis(sc,k,ch,kind='hat',boundary=False):
 row=[];col=[];val=[];m=0
 for run in sc['runs']:
  n=len(run)
  if kind=='constant':
   knots=np.arange(min(n,k));bands=np.minimum(k-1,np.floor(np.arange(n)*k/n).astype(int));row.extend(run);col.extend(m+bands);val.extend(np.ones(n));m+=min(n,k);continue
  if n<=k:select=np.arange(n)
  elif k==1:select=np.array([n//2])
  else:
   select=np.unique(np.rint(np.linspace(0,n-1,k)).astype(int))
  if boundary:
   selected=set(select.tolist())|set(np.flatnonzero(np.isin(run,sc['pi'])).tolist());select=np.array(sorted(selected))
  u=np.arange(n)
  if kind=='resistance':
   D=sc['D'][run,ch];s=np.r_[0,np.cumsum((1/D[:-1]+1/D[1:])/2)]
  else:s=u
  for j,p in enumerate(select):
   w=np.interp(s,s[select],np.eye(len(select))[j]);good=w>1e-14
   row.extend(run[good]);col.extend(np.full(good.sum(),m+j));val.extend(w[good])
  m+=len(select)
 return sparse.coo_matrix((val,(row,col)),shape=(sc['N'],m)).tocsr()
def reduced(sc,q,k,kind='resistance',lump=True,boundary=False,smooth=0):
 out=[];info=[]
 for ch,a in enumerate(sc['As']):
  P=basis(sc,k,ch,kind,boundary)
  R=(P.T@a@P).tocsr()
  rr=R.tocoo();j=(rr.row!=rr.col)&(rr.data>0);pos=sparse.coo_matrix((rr.data[j],(rr.row[j],rr.col[j])),shape=R.shape).tocsr();maxp=pos.data.max(initial=0.);npositive=pos.nnz
  if lump:R=R-pos+sparse.diags(np.asarray(pos.sum(1)).ravel())
  count=[0];b=P.T@q[:,ch];M=sparse.diags(1/R.diagonal());u,err=cg(R,b,M=M,rtol=1e-11,callback=lambda x:count.__setitem__(0,count[0]+1))
  if err:raise ValueError(err)
  z=P@u
  # optional positive fine Jacobi iterations, not energy-conserving per sweep; compare raw error.
  for _ in range(smooth):z+=.8*(q[:,ch]-a@z)/a.diagonal()
  out.append(z);info.append([P.shape[1],R.nnz,count[0],npositive,maxp,np.min(u),np.min(np.asarray(R.sum(1)).ravel()),P.nnz])
 return np.stack(out,1),np.array(info)
def surfaces(sc,u,q=None,I=None):
 # map exit energy to front/back image plane (include stair-side faces assigned to closest sheet).
 l=sc['loc'][sc['pi']];side=sc['side'];shape=(2,len(sc['x']),len(sc['y']),3);out=np.zeros(shape)
 np.add.at(out,(side,l[:,0],l[:,1]),sc['leak']*u[sc['pi']]/sc['h']**2)
 if I is not None:
  src=np.zeros(shape);np.add.at(src,(side,l[:,0],l[:,1]),I);return out,src
 return out
def energy(sc,u,q):
 a=(sc['absorb']*u).sum(0);l=(sc['leak']*u[sc['pi']]).sum(0);return (a+l)/np.maximum(1e-20,q.sum(0))
def err(a,b):
 return np.linalg.norm(a-b)/max(1e-20,np.linalg.norm(b))
def run():
 for kind in ['flat','flat_thin','ear','posed','wax','split']:
  sc=domain(kind);print('DOMAIN',kind,sc['N'],'runs',len(sc['runs']),'nnz',sc['As'][0].nnz,'depth min-max',min(map(len,sc['runs'])),max(map(len,sc['runs'])),flush=True)
  for case in (['split'] if kind=='split' else ['front','back','rim','pattern']):
   q,I=illum(sc,case);u,it=full(sc,q);ref=surfaces(sc,u);print('case',case,'CG iter',it,'input',q.sum(0),'exit',np.sum(ref,axis=(0,1,2))*sc['h']**2,'back/front exit',np.sum(ref,axis=(1,2))*sc['h']**2,'energy',energy(sc,u,q),flush=True)
   for k,mode,l in [(1,'constant',True),(2,'constant',True),(2,'hat',True),(2,'resistance',False),(2,'resistance',True),(3,'resistance',True),(4,'resistance',True)]:
    z,b=reduced(sc,q,k,mode,l);a=surfaces(sc,z);print('  reduced',k,mode,l,'err',err(a,ref),'side', [err(a[i],ref[i]) for i in range(2)],'min',z.min(),'energy dev',max(abs(energy(sc,z,q)-1)),'nodes nnz iter & pos',b[0,:5], 'estimated work ratio',np.sum(b[:,1]*b[:,2]+2*b[:,7])/(sc['As'][0].nnz*sum(it)),flush=True)
if __name__=='__main__':run()
