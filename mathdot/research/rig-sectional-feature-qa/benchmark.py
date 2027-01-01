"""Original synthetic sectional shaft QA, no private code/assets."""
from pathlib import Path
import numpy as np, math, json
from scipy.optimize import minimize
from scipy.ndimage import distance_transform_edt
H=.009; Y=np.linspace(-.10,.10,9); SEG_Y=np.array([-.05,.05]); N=96

def inside(p,Q):
 p=np.atleast_2d(p);x=p[:,0,None];y=p[:,1,None];A=Q;B=np.roll(Q,-1,axis=0)
 cross=((A[:,1]>y)!=(B[:,1]>y)) & (x<(B[:,0]-A[:,0])*(y-A[:,1])/(B[:,1]-A[:,1]+1e-300)+A[:,0]);return np.count_nonzero(cross,axis=1)%2==1

def signed_distance(p,Q):
 p=np.atleast_2d(p);A=Q;B=np.roll(Q,-1,axis=0);V=B-A;d=p[:,None,:]-A[None,:,:];t=np.clip(np.einsum('ijk,jk->ij',d,V)/np.sum(V*V,axis=1),0,1);z=d-t[:,:,None]*V;dist=np.sqrt(np.min(np.sum(z*z,axis=2),axis=1));return np.where(inside(p,Q),dist,-dist)

def medial(Q,h=H):
 lo=Q.min(0)-h;hi=Q.max(0)+h;ax=[np.arange(lo[i],hi[i]+h,h/2) for i in range(2)];P=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,2);d=signed_distance(P,Q);best=(float(d.max()),P[np.argmax(d)])
 for x in np.vstack([P[np.argsort(d)[-5:]],Q.mean(0)]):
  s=minimize(lambda z:-signed_distance(z,Q)[0],x,method='Nelder-Mead',options={'xatol':1e-8,'fatol':1e-9,'maxiter':180});val=float(signed_distance(s.x,Q)[0]);
  if val>best[0]:best=(val,s.x)
 return best[1],best[0]

def generic_voxel(Q,h=H):
 lo=Q.min(0)-h;hi=Q.max(0)+h;ax=[np.arange(lo[i]+h/2,hi[i],h) for i in range(2)];P=np.stack(np.meshgrid(*ax,indexing='ij'),-1);mask=inside(P.reshape(-1,2),Q).reshape(P.shape[:2]);d=distance_transform_edt(mask)*h
 if not d.max():return Q.mean(0)
 return P[d>=d.max()-1e-12].mean(0)

def conic(P):
 x,y=P.T;A=np.stack([x*x,x*y,y*y,x,y,np.ones_like(x)],1);_,s,V=np.linalg.svd(A,full_matrices=True);a,b,c,d,e,f=V[-1];Q=np.array([[a,b/2],[b/2,c]]);l=np.array([d,e]);ev=np.linalg.eigvalsh(Q)
 if ev.max()<0:Q=-Q;l=-l;f=-f;ev=-ev[::-1]
 if ev.min()<=1e-7:return None
 center=-.5*np.linalg.solve(Q,l);level=center@Q@center-f
 if level<=0:return None
 Q=Q/level;r=1/np.sqrt(np.linalg.eigvalsh(Q))
 if r.min()<.15 or r.max()>3.5 or r.max()/r.min()>4 or np.linalg.norm(center)>2:return None
 return center,Q

def residual(P,fit):
 c,Q=fit;d=P-c;r=np.sqrt(np.maximum(0,np.einsum('ij,jk,ik->i',d,Q,d)));return np.abs(r-1)

def fit_lift(Q,seed):
 loc=Q.mean(0);sc=np.ptp(Q,axis=0).max()/2;P=(Q-loc)/sc;rng=np.random.default_rng(seed);best=None
 for t in range(180):
  z=conic(P[rng.choice(len(P),6,replace=False)])
  if z is None:continue
  e=residual(P,z);inl=e<.045;score=(int(inl.sum()),-float(np.median(e)))
  if best is None or score>best[0]:best=(score,z,inl)
 if best is None:return None
 z=best[1]
 for _ in range(3):
  inl=residual(P,z)<.045
  if inl.sum()<6:break
  t=conic(P[inl]);
  if t is None:break
  z=t
 e=residual(P,z);inl=e<.045;c,q=z;_,V=np.linalg.eigh(q);coords=(P[inl]-c)@V*np.sqrt(np.linalg.eigvalsh(q));phase=np.sort(np.arctan2(coords[:,1],coords[:,0]));gap=float(np.max(np.diff(np.r_[phase,phase[0]+2*np.pi]))) if len(phase) else 2*np.pi
 return {'center':c*sc+loc,'inlier_fraction':float(inl.mean()),'median_residual':float(np.median(e)),'max_phase_gap':gap}

def strong_all_ellipse(Q):
 c=Q.mean(0);s=np.ptp(Q,axis=0).max()/2;f=conic((Q-c)/s);return c if f is None else f[0]*s+c

def case(seed,family):
 rng=np.random.default_rng(seed);phi=rng.uniform(0,2*np.pi);r1=rng.uniform(.030,.065);r2=r1*rng.uniform(.60,1.0)
 if family=='thin':r1=.014;r2=.008
 t=np.arange(N)*2*np.pi/N;scale=np.ones(N);phase=rng.uniform(0,2*np.pi);dist=np.angle(np.exp(1j*(t-phase)))
 if family=='bulge':scale+=rng.uniform(.35,.80)*np.exp(-(dist/.52)**4)
 if family=='noisy':scale+=rng.normal(0,.012,N)
 if family=='fold':scale-=rng.uniform(.50,.78)*np.exp(-(dist/.45)**4)
 if family=='double':scale+=.46*np.cos(2*(t-phase))
 if family=='clothing':r1*=1.35;r2*=1.35
 A=np.array([[np.cos(phi),-np.sin(phi)],[np.sin(phi),np.cos(phi)]]);Q=(np.c_[r1*np.cos(t),r2*np.sin(t)]*scale[:,None])@A.T;shift=rng.uniform(-.035,.035,2);tilt=rng.uniform(-.15,.15,2);taper=rng.uniform(-.5,.5)
 return {'family':family,'seed':seed,'Q':Q,'shift':shift,'tilt':tilt,'taper':taper,'author_shaft':family in ['clean','bulge','noisy','fold','thin'],'closed':family!='open','a':r1,'b':r2}

def section(c,y):return c['Q']*(1+c['taper']*y)+c['shift']+c['tilt']*y
def body(c,y):return c['shift']+c['tilt']*y

def mesh(c):
 v=[];f=[]
 for y in Y:
  Q=section(c,y);v.extend(np.c_[Q[:,0],np.full(N,y),Q[:,1]].tolist())
 for j in range(len(Y)-1):
  for i in range(N):
   if not c['closed'] and 10<=i<20:continue
   a=j*N+i;b=j*N+(i+1)%N;d=(j+1)*N+i;e=(j+1)*N+(i+1)%N;f.extend([[a,d,b],[b,d,e]])
 for j,y in [(0,Y[0]),(len(Y)-1,Y[-1])]:
  g=len(v);center=body(c,y);v.append([center[0],y,center[1]])
  for i in range(N):
   a=j*N+i;b=j*N+(i+1)%N;f.append([g,a,b] if j==0 else [g,b,a])
 return np.array(v),np.array(f,dtype=int)

def point_tri_dist(p,T):
 a=T[:,0];b=T[:,1];c=T[:,2];u=b-a;v=c-a;w=p-a;n=np.cross(u,v);nn=np.sum(n*n,axis=1);assert np.all(nn>0);plane=np.sum(w*n,axis=1);q=w-n*(plane/nn)[:,None];uu=np.sum(u*u,axis=1);uv=np.sum(u*v,axis=1);vv=np.sum(v*v,axis=1);qu=np.sum(q*u,axis=1);qv=np.sum(q*v,axis=1);den=uu*vv-uv*uv;s=(vv*qu-uv*qv)/den;t=(uu*qv-uv*qu)/den;good=(s>=0)&(t>=0)&(s+t<=1);ds=np.where(good,plane*plane/nn,np.inf)
 for a,b in [(T[:,0],T[:,1]),(T[:,1],T[:,2]),(T[:,2],T[:,0])]:
  e=b-a;z=p-a;k=np.clip(np.sum(z*e,axis=1)/np.sum(e*e,axis=1),0,1);ds=np.minimum(ds,np.sum((z-k[:,None]*e)**2,axis=1))
 return float(np.sqrt(ds.min()))

def segment_distance(p,q,T):
 d=q-p;a=T[:,0];u=T[:,1]-a;v=T[:,2]-a;n=np.cross(u,v);den=np.sum(n*d,axis=1);num=np.sum(n*(a-p),axis=1);ii=abs(den)>1e-15;s=np.zeros_like(den);s[ii]=num[ii]/den[ii];x=p+s[:,None]*d-a;uu=np.sum(u*u,axis=1);uv=np.sum(u*v,axis=1);vv=np.sum(v*v,axis=1);xu=np.sum(x*u,axis=1);xv=np.sum(x*v,axis=1);D=uu*vv-uv*uv;alpha=(vv*xu-uv*xv)/D;beta=(uu*xv-uv*xu)/D
 if np.any(ii&(s>=0)&(s<=1)&(alpha>=0)&(beta>=0)&(alpha+beta<=1)):return 0.
 best=min(point_tri_dist(p,T),point_tri_dist(q,T));dd=np.dot(d,d)
 for A,B in [(T[:,0],T[:,1]),(T[:,1],T[:,2]),(T[:,2],T[:,0])]:
  e=B-A;w=p-A;ee=np.sum(e*e,axis=1);de=e@d;dw=w@d;ew=np.sum(e*w,axis=1);den=dd*ee-de*de;ok=den>1e-20;t=np.zeros_like(den);s=np.zeros_like(den);t[ok]=(de[ok]*ew[ok]-ee[ok]*dw[ok])/den[ok];s[ok]=(dd*ew[ok]-de[ok]*dw[ok])/den[ok];ok&=(t>=0)&(t<=1)&(s>=0)&(s<=1)
  if ok.any():best=min(best,float(np.sqrt(np.min(np.sum((w[ok]+t[ok,None]*d-s[ok,None]*e[ok])**2,axis=1)))))
  for a in [A,B]:
   t=np.clip((a-p)@d/dd,0,1);best=min(best,float(np.sqrt(np.min(np.sum((p+t[:,None]*d-a)**2,axis=1)))))
 return best

def cert_segment(p,q,T,required=.008,limit=64):
 A=point_tri_dist(p,T);B=point_tri_dist(q,T);stack=[(p,q,A,B)];lb=math.inf;checks=2
 while stack:
  a,b,x,y=stack.pop();L=np.linalg.norm(b-a);l=max(x-L,y-L,(x+y-L)/2)
  if l>=required:lb=min(lb,l);continue
  if min(x,y)<required or checks>=limit:return None,checks
  m=(a+b)/2;z=point_tri_dist(m,T);checks+=1;stack.extend([(a,m,x,z),(m,b,z,y)])
 return lb,checks

def pts2_to3(P):return np.c_[P[:,0],SEG_Y,P[:,1]]

def evaluate(c,baseline=None):
 Qs=[section(c,y) for y in [-.05,0,.05]];truth=np.array([body(c,y) for y in SEG_Y]);fits=[fit_lift(Q,c['seed']+i) for i,Q in enumerate(Qs)];base=np.array([generic_voxel(Q) for Q in [Qs[0],Qs[2]]]) if baseline is None else baseline(c);med=np.array([medial(Q)[0] for Q in [Qs[0],Qs[2]]]);ell=np.array([strong_all_ellipse(Q) for Q in [Qs[0],Qs[2]]]);v,f=mesh(c);T=v[f];candidate=None if any(x is None for x in fits) else np.array([fits[0]['center'],fits[2]['center']]);reason='PASS'
 if not c['closed']:reason='OPEN_SHELL'
 elif not c['author_shaft']:reason='NO_AUTHORED_SHAFT_ASSUMPTION'
 elif c['b']<2*H:reason='THIN_UNRESOLVED_VOXEL'
 elif candidate is None:reason='NO_ELLIPSE'
 elif any(x['inlier_fraction']<.65 or x['max_phase_gap']>2.0 or x['median_residual']>.035 for x in fits):reason='INCOMPLETE_SUPPORT'
 elif np.linalg.norm(fits[1]['center']-candidate.mean(0))>.2*c['b']:reason='UNSTABLE_SECTIONS'
 elif any(signed_distance(candidate[j],Qs[2*j])[0]<.80*signed_distance(med[j],Qs[2*j])[0] for j in range(2)):reason='INSUFFICIENT_CLEARANCE'
 elif np.max(np.linalg.norm(candidate-base,axis=1))<.4*H:reason='NO_MEANINGFUL_MOVEMENT'
 def metrics(P):
  err=np.linalg.norm(P-truth,axis=1);p,q=pts2_to3(P);inside_ends=all(inside(P[j],Qs[2*j])[0] for j in range(2));clear=segment_distance(p,q,T);cert,n=cert_segment(p,q,T) if c['closed'] and inside_ends else (None,0)
  if cert is not None:assert cert<=clear+1e-9
  return {'center_rms_m':float(np.sqrt(np.mean(err*err))),'center_peak_m':float(err.max()),'segment_clearance_m':float(clear) if c['closed'] and inside_ends else None,'clearance_lower_bound_m':cert,'certificate_point_checks':n,'inside_endpoints':inside_ends}
 B=metrics(base);M=metrics(med);E=metrics(ell);C=metrics(candidate) if candidate is not None else None
 if reason=='PASS' and (C['clearance_lower_bound_m'] is None or C['segment_clearance_m']+H*.50<(B['segment_clearance_m'] or 0)):reason='WHOLE_SEGMENT_CLEARANCE'
 return {'family':c['family'],'seed':c['seed'],'baseline':B,'medial':M,'all_ellipse':E,'lifted':C,'decision':reason,'fit_evidence':[{k:v for k,v in x.items() if k!='center'} if x else None for x in fits]}

def run(baseline=None):
 rows=[]
 for seed in range(6):
  for i,f in enumerate(['clean','bulge','noisy','fold','double','clothing','thin','open']):rows.append(evaluate(case(1000+97*seed+i,f),baseline))
 return rows

def summary(rows):
 for family in sorted(set(r['family'] for r in rows)):
  g=[r for r in rows if r['family']==family];acc=[r for r in g if r['decision']=='PASS'];print(family,'accepted',len(acc),'of',len(g),'baseline/medial/ellipse/lifted mm',*[round(1000*np.mean([r[k]['center_rms_m'] for r in g if r[k] is not None]),3) for k in ['baseline','medial','all_ellipse','lifted']],'accepted base→lift',[(round(r['baseline']['center_rms_m']*1000,2),round(r['lifted']['center_rms_m']*1000,2)) for r in acc],'reject',[r['decision'] for r in g if r['decision']!='PASS'])
 print('total accepted',sum(r['decision']=='PASS' for r in rows));return rows
if __name__=='__main__':
 r=summary(run());Path('results.json').write_text(json.dumps(r,separators=(',',':')))
