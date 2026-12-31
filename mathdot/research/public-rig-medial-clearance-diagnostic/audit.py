"""Public rig clearance audit: exact source glTF bind-coordinates, no inferred anatomy.
Scale normalize, weld seam duplicates for diagnostic only. Convex section gate.
"""
import sys,json,math,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from scipy.spatial import ConvexHull
from scipy.optimize import linprog
from glb import Model
def weld(V,F,tol):
 key=np.rint(V/tol).astype(np.int64);_,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
 v=V[ix];f=inv[F];keep=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]);f=f[keep]
 # Preserve directed triangles; duplicate geometry is counted, not silently used to cancel winding.
 canon=np.sort(f,axis=1);_,fi=np.unique(canon,axis=0,return_index=True);dups=len(f)-len(fi);f=f[np.sort(fi)]
 e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);E=np.sort(e,axis=1);c=Counter(map(tuple,E));orient=Counter(map(tuple,e))
 return v,f,{'degenerate':int((~keep).sum()),'duplicates':dups,'boundary':sum(n==1 for n in c.values()),'nonmanifold':sum(n>2 for n in c.values()),'orientation':sum(n==2 and (orient[k]!=1 or orient[k[::-1]]!=1) for k,n in c.items())}
def distance_winding(P,T):
 # Plane projection and segment minimum, exact finite face distances up to float arithmetic.
 A=T[:,0]-P;B=T[:,1]-P;C=T[:,2]-P
 U=B-A;V=C-A;N=np.cross(U,V);nn=np.einsum('ij,ij->i',N,N)
 dot=np.einsum('ij,ij->i',A,N);Q=N*np.divide(dot,nn,out=np.zeros_like(dot),where=nn>1e-28)[:,None]
 # Q is closest point on plane to origin. Barycentric check projected.
 D=Q-A;uu=np.einsum('ij,ij->i',U,U);uv=np.einsum('ij,ij->i',U,V);vv=np.einsum('ij,ij->i',V,V)
 du=np.einsum('ij,ij->i',D,U);dv=np.einsum('ij,ij->i',D,V);den=uu*vv-uv*uv
 a=np.divide(vv*du-uv*dv,den,out=np.zeros_like(du),where=den>1e-28);b=np.divide(uu*dv-uv*du,den,out=np.zeros_like(du),where=den>1e-28)
 dd=np.where((den>1e-28)&(a>=0)&(b>=0)&(a+b<=1),np.linalg.norm(Q,axis=1),np.inf)
 for X,Y in [(A,B),(B,C),(C,A)]:
  D=Y-X;d2=np.sum(D*D,axis=1);u=np.clip(np.divide(-np.sum(X*D,axis=1),d2,out=np.zeros_like(d2),where=d2>1e-28),0,1)
  dd=np.minimum(dd,np.linalg.norm(X+u[:,None]*D,axis=1))
 la=np.linalg.norm(A,axis=1);lb=np.linalg.norm(B,axis=1);lc=np.linalg.norm(C,axis=1)
 numer=np.einsum('ij,ij->i',A,np.cross(B,C));denom=la*lb*lc+np.sum(A*B,axis=1)*lc+np.sum(B*C,axis=1)*la+np.sum(C*A,axis=1)*lb
 wn=float(np.arctan2(numer,denom).sum()/(2*np.pi))
 return float(dd.min()),wn
def basis(n):
 a=np.eye(3)[np.argmin(abs(n))];u=np.cross(n,a);u/=np.linalg.norm(u);return u,np.cross(n,u)
def loops(T,p,n,tol=3e-6):
 U,V=basis(n);z=(T-p)@n;segs=[]
 # Deterministic tiny nudge at vertices, separately sampled in caller.
 if np.any(np.abs(z)<1e-10):p=p+n*1.1e-8;z=(T-p)@n
 for tri,d in zip(T,z):
  if np.all(d>0) or np.all(d<0):continue
  hits=[]
  for i,j in [(0,1),(1,2),(2,0)]:
   if (d[i]>0)!=(d[j]>0):
    x=(tri[i]+(tri[j]-tri[i])*(d[i]/(d[i]-d[j])))-p;hits.append(np.array([x@U,x@V]))
  if len(hits)!=2:return None,U,V,'degenerate slice'
  if np.linalg.norm(hits[1]-hits[0])>tol*.1:segs.append(hits)
 if not segs:return None,U,V,'empty'
 arr=np.array(segs).reshape(-1,2)
 # radius-nearest welding robust to bin edge: small grid neighbor search.
 keys=np.rint(arr/tol).astype(int);bins={};points=[];idx=[]
 for x,k in zip(arr,keys):
  z=None
  for i in [-1,0,1]:
   for j in [-1,0,1]:
    for q in bins.get((k[0]+i,k[1]+j),[]):
     if np.linalg.norm(x-points[q])<tol:z=q;break
    if z is not None:break
   if z is not None:break
  if z is None:z=len(points);points.append(x);bins.setdefault(tuple(k),[]).append(z)
  idx.append(z)
 edges={(min(a,b),max(a,b)) for a,b in np.array(idx).reshape(-1,2) if a!=b};adj=defaultdict(set)
 for a,b in edges:adj[a].add(b);adj[b].add(a)
 # Only simple closed components. Ignore open components only if disjoint from selected loop? reject all open to be conservative.
 if any(len(q)!=2 for q in adj.values()):return None,U,V,'open/branched slice'
 left=set(edges);polys=[]
 while left:
  a,b=next(iter(left));left.remove((a,b));cur=[a,b];prev=a;now=b
  while now!=a:
   nxt=next(v for v in adj[now] if v!=prev);e=tuple(sorted((now,nxt)))
   if e not in left:return None,U,V,'loop reuse'
   left.remove(e);prev,now=now,nxt
   if now!=a:cur.append(now)
   if len(cur)>len(points):return None,U,V,'bad loop'
  if len(cur)>=3:polys.append(np.array([points[i] for i in cur]))
 return polys,U,V,'closed'
def contains(p):
 a=p;b=np.roll(p,-1,axis=0);ang=np.arctan2(a[:,0]*b[:,1]-a[:,1]*b[:,0],np.sum(a*b,axis=1));return abs(ang.sum())>math.pi
def centers(poly):
 q=np.roll(poly,-1,axis=0);cross=poly[:,0]*q[:,1]-q[:,0]*poly[:,1];area=cross.sum()/2
 if abs(area)<1e-10:return None,'tiny'
 cen=np.sum((poly+q)*cross[:,None],axis=0)/(6*area);bbox=(poly.min(0)+poly.max(0))/2
 try:h=ConvexHull(poly)
 except Exception:return None,'hull failure'
 frac=abs(area)/h.volume
 if frac<.985 or frac>1.015:return {'area':cen,'bbox':bbox,'ratio':frac},'nonconvex'
 S=h.equations[:,:2];b=-h.equations[:,2];r=linprog([0,0,-1],A_ub=np.column_stack([S,np.ones(len(S))]),b_ub=b,bounds=[(None,None),(None,None),(0,None)],method='highs')
 if not r.success:return None,'LP'
 rad=r.x[2];eps=max(1e-5,.01*rad);l=[];u=[]
 for d in np.eye(2):
  a=linprog(d,A_ub=S,b_ub=b-rad+eps,bounds=[(None,None)]*2,method='highs');c=linprog(-d,A_ub=S,b_ub=b-rad+eps,bounds=[(None,None)]*2,method='highs')
  if not a.success or not c.success:return None,'LP extent'
  l.append(a.fun);u.append(-c.fun)
 med=(np.array(l)+u)/2
 if np.min(b-S@med)<rad-eps-1e-8:med=r.x[:2]
 return {'area':cen,'bbox':bbox,'med':med,'rad':rad,'ratio':frac,'locus':np.linalg.norm(np.array(u)-l),'actual':float(b.min()),'area_clear':float(np.min(b-S@cen)),'bbox_clear':float(np.min(b-S@bbox)),'med_clear':float(np.min(b-S@med))},'convex'
def inspect(m,name):
 scale=np.linalg.norm(np.ptp(m.V,axis=0));V=m.V/scale;B=m.bind[:,:3,3]/scale
 v,f,info=weld(V,m.F,1e-6);T=v[f]
 print('MESH',name,'scale source',scale,'V',len(v),'F',len(f),'weld',info,flush=True)
 for tol in [1e-7,1e-5]:
  vv,ff,ii=weld(V,m.F,tol);print('WELD sensitivity',name,tol,len(vv),len(ff),ii)
 out=[]
 for node,p in zip(m.joints,B):
  j=m.jmap[node];nm=m.nodes[node].get('name',str(node));wt=np.sum(np.where(m.J==j,m.W,0));d,wn=distance_winding(p,T)
  pr=m.parent.get(node);kids=[k for k in m.nodes[node].get('children',[]) if k in m.jmap]
  row={'name':nm,'node':node,'weight':float(wt),'dist':d,'winding':wn,'p':p.tolist(),'kind':'unknown','section':None}
  if pr not in m.jmap:row['kind']='root/control'
  elif len(kids)!=1:row['kind']='branch' if len(kids)>1 else 'leaf/end'
  else:
   vp=p-B[m.jmap[pr]];vc=B[m.jmap[kids[0]]]-p;lp=np.linalg.norm(vp);lc=np.linalg.norm(vc)
   if min(lp,lc)<.002:row['kind']='short/control'
   elif np.dot(vp/lp,vc/lc)<.55:row['kind']='bent/branch junction'
   else:
    n=vp/lp+vc/lc;n/=np.linalg.norm(n)
    # Sample three nearby planes, select unique loop containing original axis.
    rr=[];reason=[]
    for s in [-.035*min(lp,lc),0.,.035*min(lp,lc)]:
     pol,U,W,why=loops(T,p+s*n,n)
     if pol is None:reason.append(why);continue
     hit=[q for q in pol if contains(q)]
     if len(hit)!=1:reason.append('no unique containing loop');continue
     c,why=centers(hit[0])
     if c is None or 'med' not in c:reason.append(why);continue
     cv={k:(c[k][0]*U+c[k][1]*W) for k in ['med','area','bbox']}
     cv.update({k:float(c[k]) for k in ['rad','ratio','locus','actual','area_clear','bbox_clear','med_clear']});cv['loops']=len(pol)
     rr.append(cv);reason.append('convex')
    if len(rr)!=3:row['kind']='section refuse '+','.join(reason)
    else:
     med=np.median([q['med'] for q in rr],axis=0);area=np.median([q['area'] for q in rr],axis=0);bbox=np.median([q['bbox'] for q in rr],axis=0)
     rad=min(q['rad'] for q in rr);spread=max(np.linalg.norm(q['med']-med) for q in rr)
     agree=np.linalg.norm(med-area);locus=max(q['locus'] for q in rr);ratio=min(q['actual']/q['rad'] for q in rr)
     gate=spread<.20*rad and locus<.50*rad and agree<.18*rad
     row['kind']='section accepted' if gate else 'section uncertain'
     row['section']={'med':med.tolist(),'area':area.tolist(),'bbox':bbox.tolist(),'radius':rad,'spread':spread,'locus':locus,'section_clear_ratio':ratio,'world_clear_ratio':d/rad,'gate':bool(gate),'min_loops':int(min(q['loops'] for q in rr)),'max_loops':int(max(q['loops'] for q in rr))}
  print('JOINT',name,json.dumps(row),flush=True);out.append(row)
 # Entire declared bone line: near surface or exterior may be intentionally used for rig controls.
 for child in m.joints:
  par=m.parent.get(child)
  if par not in m.jmap:continue
  a=B[m.jmap[par]];b=B[m.jmap[child]];res=[distance_winding(a+t*(b-a),T) for t in np.linspace(0,1,11)]
  print('BONE',name,m.nodes[par].get('name'),m.nodes[child].get('name'),'min clear',min(q[0] for q in res),'outside winding proxy',sum(abs(w)<.5 for _,w in res),'of',len(res))
 return {'model':name,'scale':scale,'topology':info,'joints':out}
if __name__=='__main__':
 out=[inspect(Model(p),Path(p).stem) for p in sys.argv[1:]]
 print('RESULT_JSON '+json.dumps(out))
