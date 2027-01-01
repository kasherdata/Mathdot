"""Actual neutral dome boundary mapping. Numerical closest search; no dynamics."""
import argparse,sys,json,math,heapq,itertools,time
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
base=Path(__file__).resolve().parent.parent
for d in (base/'stage2b-curved-bridge-qa',base/'stage2b-curved-bridge'):
 if (d/'q2_equal_arc.py').exists():sys.path.insert(0,str(d));break
from q2_equal_arc import mesh,R,bits,dat,basis,slope
T=np.array([[1,0,0],[-.5,2,-.5],[0,0,1.]])
b2=np.array(list(itertools.product(range(3),repeat=2)))
def bdat(p):
 a=np.stack([basis(x) for x in p]);d=np.stack([slope(x) for x in p])
 return np.prod(a[np.arange(2)[None,:],b2],axis=1),np.stack((d[0,b2[:,0]]*a[1,b2[:,1]],a[0,b2[:,0]]*d[1,b2[:,1]]),axis=1)
def eval2(P,p):
 s,d=bdat(p);return s@P,P.T@d
def bez(P):return np.einsum('ia,jb,abk->ijk',T,T,P.reshape(3,3,3))
def lb(B,p):
 lo=B.min(axis=(0,1));hi=B.max(axis=(0,1));return np.linalg.norm(np.maximum(0,np.maximum(lo-p,p-hi)))
def split(B,axis):
 if axis==1:
  a,b=split(B.transpose(1,0,2),0);return a.transpose(1,0,2),b.transpose(1,0,2)
 x,y,z=B;u=.5*(x+y);v=.5*(y+z);k=.5*(u+v)
 return np.stack((x,u,k)),np.stack((k,v,z))
def patch_children(B,rect):
 u0,u1,v0,v1=rect;um=(u0+u1)*.5;vm=(v0+v1)*.5
 a,b=split(B,0);aa,ab=split(a,1);ba,bb=split(b,1)
 return [(aa,(u0,um,v0,vm)),(ab,(u0,um,vm,v1)),(ba,(um,u1,v0,vm)),(bb,(um,u1,vm,v1))]
def edge_uv(ax,side,t):
 p=[0.,0.];p[ax]=side;p[1-ax]=t;return np.array(p)
def edge_closest(P,ax,side,p):
 idx=np.where(b2[:,ax]==2*side)[0];a,b,c=P[idx];p0=a-p;p1=-3*a+4*b-c;p2=2*a-4*b+2*c
 coeff=[np.dot(p0,p1),np.dot(p1,p1)+2*np.dot(p0,p2),3*np.dot(p1,p2),2*np.dot(p2,p2)]
 rt=np.polynomial.polynomial.polyroots(coeff)
 ts=[0.,1.]+[float(r.real) for r in rt if abs(r.imag)<1e-10 and 0<r.real<1]
 out=[]
 for t in ts:
  uv=edge_uv(ax,side,t);x,J=eval2(P,uv);out.append((float(np.linalg.norm(x-p)),uv))
 return min(out,key=lambda x:x[0])
class Model:
 def __init__(self,n,m=1,a=.45,support_radius=None):
  self.n=n;self.m=m;self.a=a;self.V,self.C=mesh(n,m,a);self.P=[];self.faces=[];self.labels={};self.ori={}
  self.scaled_nodes=0;self.support_radius=support_radius
  if support_radius is not None:
   mask=(self.V[:,2]==0)&(np.abs(np.linalg.norm(self.V,axis=1)-R)<1e-12)
   self.scaled_nodes=int(mask.sum());self.V[mask]*=support_radius/R
  # q2_equal_arc.mesh cell generation order: core then five face patches, radial layer last
  off=n*n*(n//2);count=[n,n,n//2]
  for axis,side in [(0,0),(0,1),(1,0),(1,1),(2,1)]:
   tang=[j for j in range(3) if j!=axis]
   for i,j,l in itertools.product(range(count[tang[0]]),range(count[tang[1]]),range(m)):
    if l==m-1:
      ix=self.C[off][bits[:,2]==2];f=len(self.faces);self.faces.append((off,ix));self.P.append(self.V[ix]);self.labels[(axis,side,i,j)]=f
      # Original local first axis reversal chosen by positive-volume orientation.
      p=np.zeros(3);p[axis]=(2*side-1)*a*R if axis!=2 else a*R
      for v,k in zip(tang,[i,j]):p[v]=(-a*R+2*a*R*k/n) if v!=2 else a*R*k/(n//2)
      want=R*p/np.linalg.norm(p)
      self.ori[f]=bool(np.linalg.norm(self.V[ix[0]]-want)>np.linalg.norm(self.V[ix[6]]-want))
    off+=1
  assert off==len(self.C)
  self.P=np.array(self.P);self.B=np.array([bez(p) for p in self.P]);self.blo=self.B.min(axis=(1,2));self.bhi=self.B.max(axis=(1,2));self.edge_co={};self.rim=[]
  for f,(_,ix) in enumerate(self.faces):
   for ax in range(2):
    for side in (0,1):
     e=ix[b2[:,ax]==2*side];key=tuple(sorted(e));self.edge_co.setdefault(key,[]).append((f,ax,side,e))
     if np.all(self.V[e,2]==0):self.rim.append((f,ax,side,e))
  assert all(len(v) in (1,2) for v in self.edge_co.values())
  assert len(self.rim)==sum(len(v)==1 for v in self.edge_co.values())
  self.gs=np.stack([bdat(q)[0] for q in itertools.product(np.linspace(0,1,5),repeat=2)])
  self.guv=np.array(list(itertools.product(np.linspace(0,1,5),repeat=2)))
  self.gpts=np.einsum('qn,fnk->fqk',self.gs,self.P)
  X=self.V;self.A=np.array([[.12,.13,-.07],[-.08,-.03,.05],[.11,-.04,.09]]);self.b=np.array([.003,.002,.001])
  self.Uaff=X@self.A.T+self.b
  # A fixed smooth, non-affine displacement field; no physical load claim.
  x,y,z=(X[:,j]/R for j in range(3));self.Unon=.006*np.stack((x*y+.4*z*z,np.sin(1.5*y)*z+.2*x*x,.7*x*z+.3*y*y),axis=1)
 def nominal(self,p):
  axis=int(np.argmax(np.abs(p)));side=int(p[axis]>=0);q=self.a*R*p/max(np.abs(p));tang=[j for j in range(3) if j!=axis]
  coord=[(q[t]+self.a*R)/(2*self.a*R)*self.n if t!=2 else q[t]/(self.a*R)*(self.n//2) for t in tang]
  counts=[self.n if t!=2 else self.n//2 for t in tang]
  ij=[min(c-1,max(0,math.floor(x))) for x,c in zip(coord,counts)];uv=np.clip(np.array(coord)-ij,0,1)
  f=self.labels[(axis,side,*ij)]
  if self.ori[f]:uv[0]=1-uv[0]
  return f,uv
 def opt(self,f,p,uv):
  P=self.P[f]
  def fun(q):
   x,J=eval2(P,q);e=x-p;return .5*np.dot(e,e)/R**2,J.T@e/R**2
  r=minimize(fun,uv,jac=True,bounds=((0,1),(0,1)),method='L-BFGS-B',options={'ftol':1e-15,'gtol':1e-12,'maxiter':100,'maxls':30})
  return float(np.linalg.norm(eval2(P,r.x)[0]-p)),r.x
 def closest(self,p,tol,nom,maxnodes):
  f,uv=nom;d,uv=self.opt(f,p,uv);best=(d,f,uv);candidates={}
  lower=np.linalg.norm(np.maximum(0,np.maximum(self.blo-p,p-self.bhi)),axis=1)
  for f in np.argsort(lower):
   if lower[f]>best[0]+tol:break
   grid=self.guv[np.argmin(np.linalg.norm(self.gpts[f]-p,axis=1))]
   d,uv=self.opt(int(f),p,grid)
   candidates[int(f)]=(d,uv)
   if d<best[0]:best=(d,int(f),uv)
  queue=[];serial=0
  for f,L in enumerate(lower):
   if L<best[0]-tol:
    heapq.heappush(queue,(float(L),serial,f,self.B[f],(0.,1.,0.,1.)));serial+=1
  work=0;pruned_min=best[0]
  while queue and queue[0][0]<best[0]-tol and work<maxnodes:
   bot,_,f,B,rect=heapq.heappop(queue);work+=1
   for K,xy in patch_children(B,rect):
    L=lb(K,p)
    if L>=best[0]-tol:pruned_min=min(pruned_min,L);continue
    u0,u1,v0,v1=xy;uv=np.array([(u0+u1)*.5,(v0+v1)*.5]);x=eval2(self.P[f],uv)[0];d=float(np.linalg.norm(x-p))
    if d<best[0]:
      d,uv=self.opt(f,p,uv)
      if d<best[0]:best=(d,f,uv);candidates[f]=(d,uv)
    if L<best[0]-tol:heapq.heappush(queue,(float(L),serial,f,K,xy));serial+=1
    else:pruned_min=min(pruned_min,L)
  # Every wholly pruned root lower bound >= initial threshold. Use conservative
  # final best-tol floor; if budget exhausted, use min unresolved queue.
  gap=max(0.,best[0]-min(best[0],best[0]-tol,queue[0][0] if queue else best[0]-tol))
  budget=bool(queue and queue[0][0]<best[0]-tol)
  return best,gap,work,budget,candidates
 def rim_fit(self,p):
  out=[]
  for f,ax,side,e in self.rim:
   d,uv=edge_closest(self.P[f],ax,side,p);out.append((d,f,uv,ax,side))
  return min(out,key=lambda x:x[0])
 def eval(self,f,uv,p):
  ci,_=self.faces[f];q=np.array([uv[0],uv[1],1.]);sh,d=dat(q);ix=self.C[ci];X=sh@self.V[ix];J=self.V[ix].T@d;n=np.cross(J[:,0],J[:,1]);n/=np.linalg.norm(n)
  if np.dot(n,X)<0:n=-n
  residual=p-X;dist=float(np.linalg.norm(residual));signed=float(np.dot(residual,n));tangent=float(np.linalg.norm(residual-signed*n))
  af=sh@self.Uaff[ix];G=self.Uaff[ix].T@d@np.linalg.inv(J);expected=self.A@p+self.b
  aff_only=float(np.linalg.norm(af-expected));aff_transport=float(np.linalg.norm(af+G@residual-expected))
  non=sh@self.Unon[ix];Gn=self.Unon[ix].T@d@np.linalg.inv(J);transport=Gn@residual
  # dimensionless projected KKT at face param, divided by R to length scale.
  grad=J[:,:2].T@(X-p)/R**2;kkt=float(np.linalg.norm(uv-np.clip(uv-grad,0,1))*R)
  return dict(x=X,residual=residual,dist=dist,signed=signed,tangent=tangent,kkt_m=kkt,aff_only=aff_only,aff_transport=aff_transport,non=non,nontransport=non+transport,correction=float(np.linalg.norm(transport)),det=float(np.linalg.det(J)))
 def seams(self):
  out=[];der=[]
  for vals in self.edge_co.values():
   if len(vals)!=2:continue
   f,ax,side,e=vals[0];g,bx,bs,ee=vals[1];reverse=not np.array_equal(e,ee)
   assert np.array_equal(e,ee[::-1]) if reverse else np.array_equal(e,ee)
   for t in np.linspace(0,1,17):
    u=edge_uv(ax,side,float(t));v=edge_uv(bx,bs,float(1-t if reverse else t));X=eval2(self.P[f],u)[0]
    n=X/np.linalg.norm(X);p=X+.0005*n
    A=self.eval(f,u,p);B=self.eval(g,v,p)
    out.append((np.linalg.norm(A['x']-B['x']),np.linalg.norm(A['non']-B['non']),np.linalg.norm(A['nontransport']-B['nontransport'])))
  return dict(edges=sum(len(v)==2 for v in self.edge_co.values()),samples=len(out),position_max=float(np.max(np.array(out)[:,0])),nonaffine_displacement_max=float(np.max(np.array(out)[:,1])),nonaffine_residual_transport_jump_max=float(np.max(np.array(out)[:,2])),residual_offset_m=.0005)
 def geometry_metrics(self):
  P=self.V[self.C];ng=len(P);q=np.linspace(0,1,6)
  TT=np.array([[math.comb(5,j)*x**j*(1-x)**(5-j) for j in range(6)] for x in q]);I=np.linalg.inv(TT)
  raw=[]
  for q3 in itertools.product(q,repeat=3):
   _,d=dat(q3);raw.append(np.linalg.det(np.einsum('cni,nj->cij',P,d)))
  raw=np.stack(raw,axis=1).reshape(ng,6,6,6)
  B=np.einsum('ia,jb,kd,cabd->cijk',I,I,I,raw,optimize=True);vol={}
  for order in (3,4):
   g,w=np.polynomial.legendre.leggauss(order);g=(g+1)/2;w=w/2;z=np.zeros(ng)
   for ijk in itertools.product(range(order),repeat=3):
    _,d=dat([g[j] for j in ijk]);z+=np.prod([w[j] for j in ijk])*np.linalg.det(np.einsum('cni,nj->cij',P,d))
   vol[order]=z
  # full physical support base faces, positive determinant polynomial magnitude
  F=[]
  for ax in range(3):
   for side in (0,2):
    ix=np.where(bits[:,ax]==side)[0];faces=self.C[:,ix];F.extend(faces[(self.V[faces,2]==0).all(axis=1)])
  F=np.array(F);W=self.V[F,:2];_,d=bdat((.5,.5));J=np.linalg.det(np.einsum('cni,nj->cij',W,d));W[J<0]=W[J<0][:,np.arange(9).reshape(3,3)[::-1,:].ravel()]
  q=np.linspace(0,1,4);TT=np.array([[math.comb(3,j)*x**j*(1-x)**(3-j) for j in range(4)] for x in q]);I=np.linalg.inv(TT)
  z=[]
  for q2 in itertools.product(q,repeat=2):
   _,d=bdat(q2);z.append(np.linalg.det(np.einsum('cni,nj->cij',W,d)))
  BB=np.einsum('ia,jb,cab->cij',I,I,np.stack(z,axis=1).reshape(len(F),4,4))
  g,w=np.polynomial.legendre.leggauss(4);g=(g+1)/2;w=w/2;area=0.
  for i,j in itertools.product(range(4),repeat=2):
   _,d=bdat((g[i],g[j]));area+=w[i]*w[j]*np.linalg.det(np.einsum('cni,nj->cij',W,d)).sum()
  return dict(scaled_nodes=self.scaled_nodes,support_radius=self.support_radius,volume_ratio=float(vol[3].sum()/(2*math.pi*R**3/3)),max_cell_gl4_rel=float(np.max(np.abs(vol[4]/vol[3]-1))),min_det_bernstein=float(B.min()),bad_det=int((B.min(axis=(1,2,3))<=0).sum()),support_area_ratio=float(area/(math.pi*R**2)),min_support_bernstein=float(BB.min()),bad_support=int((BB.min(axis=(1,2))<=0).sum()))
 def polygon_support(self,eq):
  # exact Q2 arc halfspace extrema vs actual CCW polygon; report violation.
  signed_min=1e99;worst=None;bad=0
  for f,ax,side,e in self.rim:
   a,b,c=self.V[e,:2];coef=np.stack((a,-3*a+4*b-c,2*a-4*b+2*c))
   ok=True
   for ii in range(len(eq)):
    u=eq[ii,:2];v=eq[(ii+1)%len(eq),:2];d=v-u;normal=np.array([-d[1],d[0]])/np.linalg.norm(d)
    cc=coef@normal;cc[0]-=u@normal
    ts=[0.,1.];t=-cc[1]/(2*cc[2]) if cc[2]!=0 else -1
    if 0<t<1:ts.append(t)
    mi=min(float(np.polynomial.polynomial.polyval(t,cc)) for t in ts)
    if mi<signed_min:signed_min=mi;worst=(f,ax,side,ii)
    if mi<0:ok=False
   bad+=not ok
  return dict(rim_edges=len(self.rim),edges_violating_actual_polygon=bad,worst_signed_inward_margin_m=signed_min,worst=worst)
def summaries(data):
 out={};keys=['dist','signed','tangent','kkt_m','aff_only','aff_transport','correction','det']
 for k in keys:
  x=np.asarray([r[k] for r in data]);out[k]={'min':float(x.min()),'max':float(x.max()),'rms':float(np.sqrt(np.mean(x*x))),'p95':float(np.percentile(np.abs(x),95))}
 return out
def run(model,probe,tol,maxnodes):
 V=np.asarray(probe['vertices'],float)[:probe['cap_vertex']]-np.array([probe['center'],0,0]);e=probe['equator_start'];N=len(V)
 assert e==721 and N==769 and np.all(V[e:,2]==0) and np.all(V[:e,2]>0)
 rows=[];nom=[];fit=[];raw=[];eqraw=[];eqfit=[];gaps=[];budgets=0;works=[];ambig=[]
 for i,p in enumerate(V):
  f,uv=model.nominal(p);a=model.eval(f,uv,p);nom.append(a)
  (d,fc,vc),gap,work,budget,candidates=model.closest(p,tol,(f,uv),maxnodes)
  b=model.eval(fc,vc,p);raw.append(b);gaps.append(gap);works.append(work);budgets+=budget
  if i>=e:
   d,fc,vc,ax,side=model.rim_fit(p);fitrow=model.eval(fc,vc,p)
   # constrained edge residual uses only tangent derivative KKT
   _,J=eval2(model.P[fc],vc);g=(J[:,1-ax]@(fitrow['x']-p))/R**2;t=vc[1-ax]
   fitrow['kkt_m']=abs(t-np.clip(t-g,0.,1.))*R
   eqraw.append(b);eqfit.append(fitrow)
  else:fitrow=b
  fit.append(fitrow);rows.append(dict(vertex=i,face=int(fc),uv=vc.tolist(),nominal_face=int(f),nominal_uv=uv.tolist(),gap_bound=gap,budget=bool(budget),work=work,dist=fitrow['dist'],signed=fitrow['signed'],x=fitrow['x'].tolist(),aff_only=fitrow['aff_only'],aff_transport=fitrow['aff_transport'],correction=fitrow['correction']))
  for g,(dd,vv) in candidates.items():
   if g==fc or dd>raw[-1]['dist']+tol:continue
   B=model.eval(g,vv,p);ambig.append((np.linalg.norm(B['x']-raw[-1]['x']),np.linalg.norm(B['non']-raw[-1]['non']),np.linalg.norm(B['nontransport']-raw[-1]['nontransport'])))
 return dict(center=probe['center'],vertices=N,equator=e,nominal=summaries(nom),unconstrained=summaries(raw),fitted_support_mask=summaries(fit),equator_unconstrained=summaries(eqraw),equator_constrained=summaries(eqfit),unconstrained_equator_nonzero_z=sum(abs(a['x'][2])>1e-10 for a in eqraw),unconstrained_equator_max_z=float(max(abs(a['x'][2]) for a in eqraw)),constrained_equator_max_z=float(max(abs(a['x'][2]) for a in eqfit)),non_equator_fitted_zero_z=sum(abs(a['x'][2])<=1e-10 for a in fit[:e]),gap_bound_max=max(gaps),budget_exhausted=budgets,work_max=max(works),work_mean=float(np.mean(works)),near_tie_candidates=len(ambig),near_tie_position_max=float(max((a[0] for a in ambig),default=0)),near_tie_displacement_max=float(max((a[1] for a in ambig),default=0)),near_tie_transport_max=float(max((a[2] for a in ambig),default=0)),actual_polygon_support=model.polygon_support(V[e:]),rows=rows)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--safe-polygon',action='store_true');p.add_argument('--n',type=int,required=True);p.add_argument('--probe',type=int,default=0);p.add_argument('--tol',type=float,default=2e-6);p.add_argument('--maxnodes',type=int,default=4000);p.add_argument('--output',type=Path,required=True);p.add_argument('--input',type=Path,default=Path(__file__).with_name('source-probes.json'));args=p.parse_args()
 t=time.perf_counter();source=json.loads(args.input.read_text());radius=None
 if args.safe_polygon:
  rr=[]
  for probe in source['probes']:
   eq=np.asarray(probe['vertices'][probe['equator_start']:probe['cap_vertex']],float)[:,:2]-np.array([probe['center'],0.])
   for i,u in enumerate(eq):
    v=eq[(i+1)%len(eq)];d=v-u;normal=np.array([-d[1],d[0]])/np.linalg.norm(d);rr.append(float(-u@normal))
  radius=min(rr)-5e-9 # explicit 5nm float64 numerical inward margin, not interval proof
 model=Model(args.n,support_radius=radius)
 result=dict(n=args.n,probe=args.probe,tolerance_m=args.tol,seams=model.seams(),geometry=model.geometry_metrics() if args.safe_polygon else None,result=run(model,source['probes'][args.probe],args.tol,args.maxnodes),elapsed_s=time.perf_counter()-t)
 args.output.write_text(json.dumps(result,indent=2,default=lambda v:v.item())+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='result'},default=lambda v:v.item()));print(json.dumps({k:v for k,v in result['result'].items() if k!='rows'},default=lambda v:v.item()))
