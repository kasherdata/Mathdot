"""Independent directional disk/cone quadrature, offset bounds and view/source negatives."""
from cone import *
def direction(deg):a=np.deg2rad(deg);return np.array([np.sin(a),np.cos(a),0.])
def cone_samples(axis,deg,N=128,M=256):
 z,w=roots_legendre(N);lo=np.cos(np.deg2rad(deg))
 mu=lo+(1-lo)*(z+1)/2;r=np.sqrt(1-mu*mu);phi=(np.arange(M)+.5)*2*PI/M
 tangent=np.cross(axis,np.array([0.,0.,1.]));tangent/=np.linalg.norm(tangent);bitan=np.cross(axis,tangent)
 L=(mu[:,None,None]*axis+r[:,None,None]*np.cos(phi)[None,:,None]*tangent+r[:,None,None]*np.sin(phi)[None,:,None]*bitan).reshape(-1,3)
 W=np.repeat(w*(1-lo)*PI/M,M)
 return L,W
def direct(r,V,axis,deg,F,model,N=128,M=256,nonuniform=False):
 L,W=cone_samples(axis,deg,N,M)
 if nonuniform:
  # finite source radiance varies radially: same integrated solid-angle radiance, arbitrary unknown profile otherwise.
  c=L@axis;mult=.2+np.exp((c-1)/max(1e-12,(1-np.cos(np.deg2rad(deg)))*.10))*8
  W=W*mult/(W@mult/W.sum())
 nl=np.maximum(L[:,1],0);nv=V[1]
 H=L+V;H/=np.maximum(np.linalg.norm(H,axis=1,keepdims=True),1e-30)
 nh=np.maximum(H[:,1],0);vh=np.clip(H@V,0,1)
 a=np.asarray(r,float)[...,None]**2
 D=a*a/(PI*(1-nh*nh+nh*nh*a*a)**2)
 if model=='hammon':vis=.5/np.maximum(1e-30,2*nl*nv+a*(nl+nv-2*nl*nv))
 else:vis=.5/np.maximum(1e-30,nl*np.sqrt(nv*nv+a*a*(1-nv*nv))+nv*np.sqrt(nl*nl+a*a*(1-nl*nl)))
 return (D*vis*(F+(1-F)*(1-vh)**5)*nl)@W
def run():
 x=np.array([.13,.25,.72]);w=np.array([.04,.32,.64]);F=.04
 for model in ['hammon','smith']:
  for anchor in [5.,10.,20.]:
   t=t_of(anchor);p=w@mass(x,t);l=mass(x.max(),t);h=mass(x.min(),t)
   ref=w@light_response(x,t,F,model,256);a=w@direct(x,direction(0),direction(0),anchor,F,model,256,256)
   print('ALIGNED direct vs transformed',model,anchor,ref,a,abs(ref-a))
   for delta in [.1,.25,.5,1.,2.,5.,10.]:
    V=direction(0);axis=direction(delta)
    R=w@direct(x,V,axis,anchor,F,model,128,256)
    fine=w@direct(x,V,axis,anchor,F,model,256,512)
    low,high=bound(p,l,h,t,t,x.max(),F,model,delta);mid=(low+high)/2;rad=(high-low)/2
    print('OFFSET',model,anchor,delta,'ref',fine,'quad diff',abs(R-fine),'naive relative',abs(ref-fine)/fine,
      'guard half relative',rad/max(low,1e-30),'admit',rad<=.02*low,'viol',not(low-1e-10<=fine<=high+1e-10),flush=True)
   for tilt in [1.,2.,5.,10.,20.,40.,65.]:
    V=direction(tilt);axis=direction(-tilt)
    R=w@direct(x,V,axis,anchor,F,model,128,256)
    fine=w@direct(x,V,axis,anchor,F,model,256,512)
    print('VIEW_TILT',model,anchor,tilt,'ref',fine,'quad diff',abs(R-fine),'aligned relative error',abs(ref-fine)/fine,flush=True)
   S=w@direct(x,direction(0),direction(0),anchor,F,model,256,512,True)
   print('RADIAL_NONUNIFORM',model,anchor,'ref',S,'uniform relative error',abs(S-ref)/S)
if __name__=='__main__':run()
