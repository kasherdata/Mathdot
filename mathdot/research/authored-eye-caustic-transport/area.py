from atlas import *
def rotmap(E,I,az):
 X,Y=coord(E,len(I));a=np.deg2rad(az);return bilinear(E,I,np.cos(a)*X+np.sin(a)*Y,-np.sin(a)*X+np.cos(a)*Y)
def sample_atlas(E,atlas,theta,az):
 keys=sorted(atlas)
 if theta<keys[0] or theta>keys[-1]:raise ValueError('outside atlas')
 if theta in atlas:M=atlas[theta]
 else:
  a=max(x for x in keys if x<theta);b=min(x for x in keys if x>theta);t=(theta-a)/(b-a);d=np.deg2rad(b-a)
  M=(np.sin((1-t)*d)*atlas[a]+np.sin(t*d)*atlas[b])/np.sin(d)
 return rotmap(E,M,az) if abs(az)>1e-9 else M
def cap_rule(theta,alpha,rule,az=0):
 th=np.deg2rad(theta);ph=np.deg2rad(az);L=np.array([np.sin(th)*np.cos(ph),np.sin(th)*np.sin(ph),np.cos(th)]);X=np.array([np.cos(th)*np.cos(ph),np.cos(th)*np.sin(ph),-np.sin(th)]);Y=np.array([-np.sin(ph),np.cos(ph),0.]);nodes=[]
 if rule==1:nodes=[(0,0,1)]
 elif rule==4:nodes=[(.5,2*np.pi*k/4,.25) for k in range(4)]
 elif rule==7:nodes=[(0,0,.25)]+[(2/3,2*np.pi*k/6,.75/6) for k in range(6)]
 elif rule in [12,24]:
  z,w=np.polynomial.legendre.leggauss(2 if rule==12 else 3);count=6 if rule==12 else 8
  nodes=[((u+1)/2,2*np.pi*(k+.5*i)/count,v/2/count) for i,(u,v) in enumerate(zip(z,w)) for k in range(count)]
 else:raise ValueError
 out=[]
 for u,eta,w in nodes:
  co=1-u*(1-np.cos(np.deg2rad(alpha)));si=np.sqrt(max(0,1-co*co));D=co*L+si*(np.cos(eta)*X+np.sin(eta)*Y);p=np.rad2deg(np.arccos(np.clip(D[2],-1,1)));a=np.rad2deg(np.arctan2(D[1],D[0]));out.append((p,a,w))
 return out
def run():
 E=eye();n=80;keys=np.arange(0,90.01,2.5);atlas={a:image(E,a,seed=616,pow2=19,n=n,soft=0.)[0] for a in keys};m=mask(E,n)
 from scipy.optimize import minimize_scalar
 for th,rad,az in [(20,1,0),(20,8,32),(50,3,0),(50,10,71),(75,1,0),(75,6,43),(78,10,120),(60,20,-45)]:
  ref,flux=image(E,th,seed=718,pow2=20,n=n,soft=rad,az=az);base=sample_atlas(E,atlas,th,az)
  opt=minimize_scalar(lambda s:rel(gaussian_filter(base,s,mode='constant'),ref,m),bounds=(.01,7),method='bounded')
  vals=[]
  for k in [1,4,7,12,24]:
   nodes=cap_rule(th,rad,k,az);pred=sum(w*sample_atlas(E,atlas,p,a) for p,a,w in nodes);vals.append((k,rel(pred,ref,m),abs(pred[m].sum()/ref[m].sum()-1)))
  print('angular',th,rad,az,'oracle gaussian sigma/error',opt.x,opt.fun,'positive quadrature',vals,flush=True)
 # Direct exact point-map nodes isolate atlas interpolation error for hardest moderate vs broad angular cases.
 for th,rad,az in [(75,6,43),(60,20,-45)]:
  ref,flux=image(E,th,seed=718,pow2=20,n=n,soft=rad,az=az)
  for k in [7,12,24]:
   pred=np.zeros_like(ref)
   for i,(p,a,w) in enumerate(cap_rule(th,rad,k,az)):pred+=w*image(E,p,seed=719+i,pow2=18,n=n,soft=0,az=a)[0]
   print('actual quadrature',th,rad,az,k,'rel',rel(pred,ref,m),'flux error',abs(pred[m].sum()/ref[m].sum()-1),flush=True)
if __name__=='__main__':run()
