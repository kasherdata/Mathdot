from model import *
def incoming(sc,pos,L,u2): 
 M=len(L);X=np.broadcast_to(np.asarray(pos,float),(M,3))
 j,t=hit(sc,X,L,skip=4);ok=(L[:,2]>0)&(j>=0)
 c=np.zeros((M,3));c[ok]=sc['C'][j[ok]]
 q=np.flatnonzero(ok&(sc['spec'][np.maximum(j,0)]>0));k=np.maximum(j[q],0)
 if len(q):
  X2=X[q]+t[q,None]*L[q];L2,w2,f2=vndf(sc['N'][k],-L[q],sc['rough'][k],u2[q]);j2,t2=hit(sc,X2,L2);ok2=(w2>0)&(j2>=0)
  m=np.maximum(j2[ok2],0);f0=np.array([.88,.71,.53]);fc=f0+(1-f0)*f2[ok2,None]
  c[q[ok2]]+=sc['spec'][k[ok2],None]*w2[ok2,None]*fc*sc['C'][m]
 return c
def basisSH(D,l):
 theta=np.arccos(np.clip(D[:,2],-1,1));phi=np.mod(np.arctan2(D[:,1],D[:,0]),2*np.pi);K=[]
 for n in range(l+1):
  for m in range(-n,n+1):
   v=sph_harm_y(n,abs(m),theta,phi)
   K.append(v.real if m==0 else np.sqrt(2)*(v.real if m>0 else v.imag))
 return np.stack(K,1)
def probes(s,m):
 anchor=np.array([1.1,1.62,0.]);view=np.array([-.85,.05,.526]);a=.18
 # fit full hemisphere (not just lobe samples) via actual ray-traced 2-bounce incident radiance.
 U=qmc.Sobol(4,scramble=True,seed=928).random_base2(16)
 z=U[:,0];phi=2*np.pi*U[:,1];r=np.sqrt(1-z*z);D=np.c_[r*np.cos(phi),r*np.sin(phi),z];v=incoming(s,anchor,D,U[:,2:])
 B=basisSH(D,8);fits={}
 for l in [2,4,8]:
  k=(l+1)**2;fits[l]=np.linalg.lstsq(B[:,:k],v,rcond=1e-8)[0]
 U=qmc.Sobol(4,scramble=True,seed=159).random_base2(17)
 for name,ss,p,V,rough in [('anchor',s,anchor,view,a),('near',s,[1.2,1.62,0],view,a),('far',s,[1.9,1.62,0],view,a),('view large',s,anchor,[-.55,.32,.77],a),('rough .35',s,anchor,view,.35),('moved bench',m,anchor,view,a)]:
  p=np.asarray(p);V=np.broadcast_to(unit(np.asarray(V)),(len(U),3));d,w,f=vndf([0.,0,1.],V,rough,U[:,:2]);W=w[:,None]*(np.array([.85,.89,.91])+f[:,None]*(1-np.array([.85,.89,.91])))
  R=incoming(ss,p,d,U[:,2:])*W;mu=R.mean(0);den=np.linalg.norm(mu)
  # ideal box projection: room boundary hit with no furniture, reproject to old probe.
  roomSc=scene('empty');roomSc['rects']=roomSc['rects'][:6];_,t=hit(roomSc,np.broadcast_to(p,d.shape),d,skip=4);t=np.where(np.isfinite(t),t,0);d2=unit(p+t[:,None]*d-anchor)
  vals={'ideal anchor':incoming(s,anchor,d,U[:,2:]),'ideal box reprojection':incoming(s,anchor,d2,U[:,2:])}
  B0=basisSH(d,8);B1=basisSH(d2,8)
  for l,coef in fits.items():
   for key,b in [('SH',B0),('box SH',B1)]:
    vals[key+str(l)]=np.maximum(0,b[:,:len(coef)]@coef)
  print('probe',name,'actual mean',mu,'relative mean bias',[(k,round(float(np.linalg.norm((x*W).mean(0)-mu)/den),5)) for k,x in vals.items()],flush=True)
if __name__=='__main__':
 s=make_scene();m=make_scene(.12);probes(s,m)
