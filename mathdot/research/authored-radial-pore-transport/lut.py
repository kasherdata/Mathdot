from ring import *
def partition_nodes(xy,weights,K):
 # Equal probability bins in slope x relative to H azimuth; split sample weights at bin boundaries.
 ix=np.argsort(xy[:,0],kind='stable');x=xy[ix,0];y=np.abs(xy[ix,1]);z=weights[ix]
 tot=z.sum()
 if not tot:return np.zeros((K,2))
 z=z/tot;b=np.cumsum(z);a=b-z
 out=[]
 for j in range(K):
  lo=j/K;hi=(j+1)/K;w=np.maximum(0,np.minimum(hi,b)-np.maximum(lo,a))
  out.append([np.dot(w,x)*K,np.dot(w,y)*K])
 return np.array(out)
def bake(E,K,step=2.0,pack=True):
 N,A,xy=sample_normals(E.rho,64,384)
 maxth=np.rad2deg(np.arctan2(1,maxslope(E.rho)))-1e-5
 th=np.r_[np.arange(0,maxth,step),maxth];s,w=slope_nodes(E.rho,96)
 maps=[];md=[]
 for a in E.alpha:
  D=[];P=[]
  for t in th:
   h=vec(t,0);dd=A*Dggx(N@h,a);analytic=np.sum(w*np.sqrt(1+s*s)*ring_D(h[2],s,a))
   D.append(analytic);P.append(partition_nodes(xy,dd,K));md.append(abs(dd.sum()-analytic)/max(1e-20,analytic))
  maps.append(np.c_[D,np.stack(P).reshape(len(th),-1)])
 M=np.stack(maps)
 if pack:M=M.astype(np.float16).astype(float)
 return th,M,np.array(md)
def interp(th,M,t):
 i=np.clip(np.searchsorted(th,t)-1,0,len(th)-2);u=np.clip((t-th[i])/(th[i+1]-th[i]),0,1);return (1-u)*M[:,i]+u*M[:,i+1]
def eval_bake(E,v,l,tab,K):
 if not admitted(E,v,l):return np.nan
 h=unit(v+l);u,p=frame(h);th,M,_=tab;t=np.rad2deg(np.arccos(np.clip(h[2],0,1)));Y=interp(th,M,t)
 scale=fres(E,v,h)/(4*max(1e-20,v[2]));ans=0.
 for j,(a,w) in enumerate(zip(E.alpha,E.weights)):
  D=Y[j,0];P=Y[j,1:].reshape(K,2);xy=np.concatenate([P[:,0,None]*u+P[:,1,None]*p,P[:,0,None]*u-P[:,1,None]*p],axis=0)
  N=unit(np.c_[xy,np.ones(len(xy))]);g=np.mean(gmix(N,v,l,a))
  base=Dggx(h[2],a)*2/(smith(v[2],a)+smith(l[2],a));ans+=w*((1-E.fraction)*base+E.fraction*D*g)
 return scale*ans
def macro(E,v,l,alpha=None,weights=None):
 if alpha is None:alpha,weights=E.alpha,E.weights
 h=unit(v+l);return fres(E,v,h)/(4*max(1e-20,v[2]))*sum(w*Dggx(h[2],a)*2/(smith(v[2],a)+smith(l[2],a)) for a,w in zip(alpha,weights))
def fit_lobes(E,pairs,ref):
 alphas=np.geomspace(.022,1,72);F=np.array([[macro(E,v,l,[a],[1]) for a in alphas] for v,l in pairs])
 scale=np.maximum(ref,np.percentile(ref,25));X=F/scale[:,None];y=ref/scale
 # Strong positive fit, constrained near unit total weight (soft penalty), distinct training and test.
 selected=[];fits=[]
 for k in range(1,5):
  best=None
  for i in range(len(alphas)):
   if i in selected:continue
   ix=selected+[i];A=np.r_[X[:,ix],np.ones((1,len(ix)))*10];b=np.r_[y,10.]
   c,res=nnls(A,b)
   if best is None or res<best[0]:best=(res,i,c)
  selected.append(best[1]);fits.append((alphas[selected].copy(),best[2].copy()))
 return fits
def run_lut():
 for name in ['fine','medium','oily','deep','flat','needle']:
  E=preset(name);N,A,_=sample_normals(E.rho,96,512)
  train=[(v,l) for v,l in slab_pairs(5,128) if admitted(E,v,l)]
  fit=fit_lobes(E,train,np.array([spec_ref(E,v,l,N,A) for v,l in train]))
  s,w=slope_nodes(E.rho,64);var=E.fraction*np.dot(w,s*s)/2;ml=(1-E.fraction)+E.fraction*np.dot(w,1/np.sqrt(1+s*s))
  cov=np.sqrt(np.minimum(1,np.array(E.alpha)**2+2*var));tok=np.sqrt(np.minimum(1,np.array(E.alpha)**2+(1-ml)/max(1e-20,ml)))
  tabs={k:bake(E,k,2.0,True) for k in [1,2,4]};fine=bake(E,2,.5,True)
  for k,tab in tabs.items():print('bake',name,k,'bytes',tab[1].size*2,'max mass analytic vs sample',max(tab[-1]),flush=True)
  pairs=[(v,l) for v,l in slab_pairs(11,256) if admitted(E,v,l)]
  for label,ps in [('heldout',pairs)]+[('motion'+str(a),[(vec(50,a),vec(50,p)) for p in np.arange(0,360,2)]) for a in [0,45]]:
   if not all(admitted(E,v,l) for v,l in ps):print('motion refused',name,label,flush=True);continue
   ref=[];d={k:[] for k in ['native','moment','toksvig','ring4','ring8','pair1','pair2','pair4','pair2fine']+[f'fit{i}' for i in range(1,5)]}
   for v,l in ps:
    ref.append(spec_ref(E,v,l,N,A));d['native'].append(macro(E,v,l));d['moment'].append(macro(E,v,l,cov,E.weights));d['toksvig'].append(macro(E,v,l,tok,E.weights));d['ring4'].append(ring_est(E,v,l,4)[0]);d['ring8'].append(ring_est(E,v,l,8)[0])
    for k,tab in tabs.items():d['pair'+str(k)].append(eval_bake(E,v,l,tab,k))
    d['pair2fine'].append(eval_bake(E,v,l,fine,2))
    for i,(a,w) in enumerate(fit):d['fit'+str(i+1)].append(macro(E,v,l,a,w))
   R=np.array(ref)
   for k,P in d.items():
    P=np.array(P);er=np.abs(P-R)/np.maximum(1e-20,R)
    print('skin',name,label,k,'L2',np.linalg.norm(P-R)/np.linalg.norm(R),'mean/max relative',np.mean(er),max(er),'ordered diff',np.linalg.norm(np.diff(P)-np.diff(R))/max(1e-20,np.linalg.norm(np.diff(R))),flush=True)
  print('fit',name,[(np.round(a,4),np.round(w,4),float(w.sum())) for a,w in fit],flush=True)
if __name__=='__main__':run_lut()
