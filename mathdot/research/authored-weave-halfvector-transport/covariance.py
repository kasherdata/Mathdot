from model import *
def table_dirs(naz=20):
 zen=np.array([0,12,24,36,48,60,70,78,85,88.]);az=np.arange(naz)*360/naz;D=np.array([dvec(t,p) for t in zen for p in az]);return zen,az,D
def build_table(E,S,naz=20,step=.015):
 th,ph,D=table_dirs(naz);A=np.stack([direction_factor(E,S,d,visibility(E,S,d,step)) for d in D])
 return th,ph,D,A
def lookup(grid,th,ph,d):
 t=np.rad2deg(np.arccos(np.clip(d[2],0,1)));p=np.rad2deg(np.arctan2(d[1],d[0]))%360
 i=np.clip(np.searchsorted(th,t)-1,0,len(th)-2);f=(t-th[i])/(th[i+1]-th[i]);f=np.clip(f,0,1);z=p/(360/len(ph));j=int(np.floor(z))%len(ph);g=z-np.floor(z)
 a=grid[i,j];b=grid[i,(j+1)%len(ph)];c=grid[i+1,j];e=grid[i+1,(j+1)%len(ph)];return (1-f)*((1-g)*a+g*b)+f*((1-g)*c+g*e)
def clusters(S,k):
 lab=np.full(len(S['x']),-1,int);off=0
 for kind in range(3):
  idx=np.flatnonzero(S['cls']==kind)
  if not len(idx):continue
  if kind==2:lab[idx]=off;off+=1;continue
  Z=np.c_[S['N'][idx],S['T'][idx]*1.7]
  # fixed seeded k-means on geometry only, no heldout light data.
  _,L=kmeans2(Z,min(k,len(idx)),iter=30,minit='++',seed=41+kind);lab[idx]=L+off;off+=min(k,len(idx))
 return lab
def rep_cache(E,S,lab,A,th,ph,maxrank=4):
 reps=[]
 for k in np.unique(lab):
  ids=np.flatnonzero(lab==k);weights=S['A'][ids];area=weights.sum()/len(lab);p=weights/weights.sum();N=unit(np.sum(S['N'][ids]*p[:,None],0));T=np.sum(S['T'][ids]*p[:,None],0);T=unit(T-N*np.dot(N,T));B=np.cross(N,T);C=np.sum(S['C'][ids]*p[:,None],0)
  a=A[:,ids];mu=a@p;Z=(a-mu[:,None])*np.sqrt(p)[None,:]
  U,s,V=np.linalg.svd(Z,full_matrices=False);basis=V[:maxrank].T;coeff=Z@basis;coef=np.c_[mu,coeff]
  # represented half quant; signed coefficient dot and clamped nonnegative.
  LUT=coef.reshape(len(th),len(ph),-1).astype(np.float16).astype(float)
  # intuitive positive phase partition: split into up to four equal-area bins by along-yarn periodic phase.
  typ=S['cls'][ids[0]];phase=(S['x'][ids] if typ==0 else S['y'][ids])%2
  seg=np.minimum(3,np.floor(phase*2).astype(int));parts=[];plut=[]
  for j in range(4):
   mask=seg==j
   if not mask.any():continue
   w=p[mask];f=w.sum();w=w/f;parts.append((mask,w,f));plut.append((a[:,mask]@w)*np.sqrt(f))
  pl=np.stack(plut,1).reshape(len(th),len(ph),-1).astype(np.float16).astype(float)
  reps.append(dict(ids=ids,area=area,p=p,N=N,T=T,B=B,C=C,basis=basis,LUT=LUT,parts=parts,PL=pl))
 return reps
def prediction(E,reps,th,ph,v,l,av,al):
 out={k:np.zeros(3) for k in ['rep_exact','ind_exact','r1_exact','r2_exact','r4_exact','ind_LUT','r1_LUT','r2_LUT','r4_LUT','phase_exact','phase_LUT']};bound=0.;viol=0;interr=0;negative=0;projV=0;projL=0
 for z in reps:
  i=z['ids'];p=z['p'];f=local_brdf(E,z['N'][None],z['T'][None],z['B'][None],z['C'][None],v,l)[0]*z['area']/max(1e-10,v[2])
  a=av[i];b=al[i];ma=a@p;mb=b@p;A=(a-ma)*np.sqrt(p);B=(b-mb)*np.sqrt(p);ca=A@z['basis'];cb=B@z['basis'];joint=(a*b)@p
  out['rep_exact']+=f*joint;out['ind_exact']+=f*ma*mb
  aa=lookup(z['LUT'],th,ph,v);bb=lookup(z['LUT'],th,ph,l);projV+=z['area']*aa[0];projL+=z['area']*bb[0]
  out['ind_LUT']+=f*aa[0]*bb[0]
  for k in [1,2,4]:
   val=ma*mb+ca[:k]@cb[:k];r=np.linalg.norm(A-z['basis'][:,:k]@ca[:k])*np.linalg.norm(B-z['basis'][:,:k]@cb[:k]);viol+=int(abs(joint-val)>r+1e-10)
   if k==2:bound+=r*np.linalg.norm(f)
   out['r'+str(k)+'_exact']+=f*max(0,val);v2=aa[:k+1]@bb[:k+1];negative+=int(v2<0);out['r'+str(k)+'_LUT']+=f*max(0,v2)
   if k==2:interr+=abs(v2-val)*np.linalg.norm(f)
  a1=sum((a[x]@w)*(b[x]@w)*f1 for x,w,f1 in z['parts']);out['phase_exact']+=f*a1
  a2=lookup(z['PL'],th,ph,v)@lookup(z['PL'],th,ph,l);out['phase_LUT']+=f*max(0,a2)
 # optional reciprocal projected-area normalization, avoid when invalid small
 for k in ['ind_LUT','r1_LUT','r2_LUT','r4_LUT','phase_LUT']:
  out[k+'_norm']=out[k]*(v[2]/max(projV,1e-10))*(l[2]/max(projL,1e-10))
 return out,bound,interr,viol,negative
def test():
 pairs=direction_set()
 for kind in ['silk','linen','velvet','flat','narrow']:
  E=fabric(kind);S=grid(E,64);start=time.time();th,ph,D,A=build_table(E,S,20);print('table',kind,'seconds',time.time()-start,'proj area relative median/max',np.median(abs(A@S['A']/len(S['A'])-D[:,2])/D[:,2]),np.max(abs(A@S['A']/len(S['A'])-D[:,2])/D[:,2]),flush=True)
  data=[]
  for v,l in pairs:
   av=direction_factor(E,S,v);al=direction_factor(E,S,l);r=render_pair(E,S,v,l,av,al).mean(0);normal=render_pair(E,S,v,l,np.maximum(0,S['N']@v),np.maximum(0,S['N']@l)).mean(0)
   data.append((v,l,av,al,r,normal))
  for k in [4,8,16,32]:
   lab=clusters(S,k);reps=rep_cache(E,S,lab,A,th,ph,4);err={};errg={};bounds=[];intr=[];vi=0;neg=0
   for v,l,av,al,r,normal in data:
    out,b,inter,viol,n=prediction(E,reps,th,ph,v,l,av,al);out['normalmap']=normal;bounds.append(b/max(1e-20,np.linalg.norm(r)));intr.append(inter/max(1e-20,np.linalg.norm(r)));vi+=viol;neg+=n
    for method,p in out.items():
     e=np.linalg.norm(p-r)/max(1e-20,np.linalg.norm(r));err.setdefault(method,[]).append(e)
     if min(v[2],l[2])<.27:errg.setdefault(method,[]).append(e)
   print('weave result',kind,k,'bins',len(reps),'mean/max',[(z,round(float(np.mean(v)),4),round(float(max(v)),4)) for z,v in err.items()],'grazing mean',[(z,round(float(np.mean(v)),4)) for z,v in errg.items()],'rank2 certificate viol',vi,'negative dot',neg,'mean relative bound/interpolation',np.mean(bounds),np.mean(intr),flush=True)
if __name__=='__main__':test()
