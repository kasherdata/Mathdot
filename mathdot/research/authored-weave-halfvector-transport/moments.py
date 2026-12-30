from covariance import *
from dataclasses import replace
def momentprep(S,z):
 ids=z['ids'];p=z['p'];den=S['N'][ids]@z['N'];s=np.c_[S['N'][ids]@z['T'],S['N'][ids]@z['B']]/np.maximum(den[:,None],1e-5);G=np.c_[np.ones(len(p)),s[:,0],s[:,1],s[:,0]**2,s[:,0]*s[:,1],s[:,1]**2]
 U=np.c_[np.sqrt(p),z['basis']];U=np.linalg.qr(U,mode='reduced')[0]
 # align signs/bases to original factor coordinates: use original B0+V if nearly orthonormal, QR may flip sign otherwise.
 U0=np.c_[np.sqrt(p),z['basis']];cross=U.T@U0
 M=np.array([U.T@(G[:,i,None]*U) for i in range(6)])
 parts=[]
 for mask,w,frac in z['parts']:parts.append((mask,w,frac,G[mask].T@w))
 return s,G,U,cross,M,parts
def calc_mom(z,prep,a,b,av,al,v,l,th,ph):
 s,G,U,cross,M,parts=prep;p=z['p'];x=a*np.sqrt(p);y=b*np.sqrt(p);true=G.T@(p*a*b);A=U.T@x;B=U.T@y
 qa=np.einsum('i,kij,j->k',A,M,B)
 rx=x-U@A;ry=y-U@B;bounds=np.max(abs(G),axis=0)*(np.linalg.norm(rx)*np.linalg.norm(y)+np.linalg.norm(A)*np.linalg.norm(ry));bounds[0]=np.linalg.norm(rx)*np.linalg.norm(ry)
 violation=np.count_nonzero(abs(qa-true)>bounds+1e-10)
 ca=cross@lookup(z['LUT'],th,ph,v);cb=cross@lookup(z['LUT'],th,ph,l);ql=np.einsum('i,kij,j->k',ca,M,cb)
 # positive phase conditional geometry moments; both exact sampled and interpolated positive coefficients.
 phase=sum(gg*(a[m]@w)*(b[m]@w)*f for m,w,f,gg in parts)
 aa=lookup(z['PL'],th,ph,v);bb=lookup(z['PL'],th,ph,l);pl=sum(gg*max(0,x*y) for (_,_,_,gg),x,y in zip(parts,aa,bb))
 return {'true':true,'rank':qa,'rankLUT':ql,'phase':phase,'phaseLUT':pl},violation
def moment_f(E,z,m,v,l,kind='sigma5',coef=2.):
 W=m[0]
 if W<=1e-9 or not np.all(np.isfinite(m)):return np.zeros(3),False
 mu=m[1:3]/W;cov=np.array([[m[3],m[4]],[m[4],m[5]]])/W-np.outer(mu,mu)
 s,G,U,cross,M,parts=z['prep'];lo=s.min(0);hi=s.max(0);ev,V=np.linalg.eigh(cov);bad=(ev.min()<-1e-7) or np.any(mu<lo-.06) or np.any(mu>hi+.06) or W>1.01
 if bad:return local_brdf(E,z['N'][None],z['T'][None],z['B'][None],z['C'][None],v,l)[0]*max(0,min(1.,W)),True
 ev=np.clip(ev,0,1.5);mu=np.clip(mu,lo,hi);C=V@np.diag(ev)@V.T
 if kind=='broaden':
  E2=replace(E,rough_t=min(1.5,np.sqrt(E.rough_t**2+coef*C[0,0])),rough_b=min(1.5,np.sqrt(E.rough_b**2+coef*C[1,1])));P=mu[None];weights=np.ones(1)
 else:
  E2=E
  if kind=='sigma5':
   V2=V*np.sqrt(3*ev);P=np.vstack([mu,mu+V2.T,mu-V2.T]);weights=np.array([1/3]+[1/6]*4)
  elif kind=='sigma9':
   d=np.array([-np.sqrt(3),0,np.sqrt(3)]);g=np.stack(np.meshgrid(d,d,indexing='ij'),-1).reshape(-1,2);P=mu+g@(V*np.sqrt(ev)).T;weights=np.outer([1/6,2/3,1/6],[1/6,2/3,1/6]).ravel()
  else:P=mu[None];weights=np.ones(1)
 N=unit(z['N']+P[:,0,None]*z['T']+P[:,1,None]*z['B']);T=unit(z['T']-N*np.sum(N*z['T'],1)[:,None]);B=np.cross(N,T);colors=np.broadcast_to(z['C'],N.shape)
 f=local_brdf(E2,N,T,B,colors,v,l);return W*weights@f,False
def runmom():
 for kind in ['silk','linen','velvet','narrow']:
  E=fabric(kind);S=grid(E,64);th,ph,D,A=build_table(E,S,20);pairs=direction_set()[::2];data=[]
  for v,l in pairs:
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);r=render_pair(E,S,v,l,av,al).mean(0);data.append((v,l,av,al,r))
  for k in [4,8,16]:
   lab=clusters(S,k);reps=rep_cache(E,S,lab,A,th,ph,4)
   for z in reps:z['prep']=momentprep(S,z)
   err={};reject={};viol=0
   for v,l,av,al,r in data:
    outputs={}
    for z in reps:
     ids=z['ids'];p=z['p'];a=av[ids];b=al[ids];mom,vi=calc_mom(z,z['prep'],a,b,av,al,v,l,th,ph);viol+=vi;scale=z['area']/max(1e-20,v[2])
     f=local_brdf(E,z['N'][None],z['T'][None],z['B'][None],z['C'][None],v,l)[0];joint=(a*b)@p
     outputs['rep_exact']=outputs.get('rep_exact',0)+f*joint*scale
     for name,m in mom.items():
      for model,co in [('sigma5',2.),('sigma9',2.),('broaden',1.),('broaden',2.),('broaden',4.)]:
       v0,bad=moment_f(E,z,m,v,l,model,co);key=name+'_'+model+str(co);outputs[key]=outputs.get(key,0)+v0*scale;reject[key]=reject.get(key,0)+bad
    for key,p in outputs.items():err.setdefault(key,[]).append(np.linalg.norm(p-r)/max(1e-20,np.linalg.norm(r)))
   print('moment',kind,k,'bins',len(reps),'mean/max',[(z,round(float(np.mean(v)),4),round(float(max(v)),4)) for z,v in err.items()],'rejects',reject,'certificate viol',viol,flush=True)
if __name__=='__main__':runmom()
