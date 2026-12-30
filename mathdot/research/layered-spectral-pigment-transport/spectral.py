from model import *
from scipy.optimize import nnls
from PIL import Image,ImageDraw
import io,base64
LAM=np.arange(400.,701.,5.)
def cie(l):
 # Published multi-Gaussian analytic approximation to 1931 matching curves (Wyman et al. 2013),
 # evaluated only on the selected visible grid, not a calibrated sensor.
 l=np.asarray(l)
 def g(c,a,b):return np.exp(-.5*((l-c)*np.where(l<c,a,b))**2)
 x=.362*g(442.,.0624,.0374)+1.056*g(599.8,.0264,.0323)-.065*g(501.1,.049,.0382)
 y=.821*g(568.8,.0213,.0247)+.286*g(530.9,.0613,.0322)
 z=1.217*g(437.,.0845,.0278)+.681*g(459.,.0385,.0725)
 return np.maximum(0,np.stack([x,y,z],axis=-1))
XYZ_TO_RGB=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.204,1.057]])
RGB_TO_XYZ=np.linalg.inv(XYZ_TO_RGB)
def normalize_light(L,lam=LAM):
 L=np.maximum(0,np.asarray(L));return L/max(1e-20,np.dot(L,cie(lam)[:,1]))
def planck(T,lam=LAM):return normalize_light(lam**-5/np.expm1(1.4387769e7/(lam*T)),lam)
def lights():
 train={'neutral':normalize_light(np.ones_like(LAM)),'warm3500':planck(3500),'cool7500':planck(7500),'warmLED':normalize_light(.6*gauss(LAM,460,17)+1.1*gauss(LAM,590,45)),'blueGreen':normalize_light(gauss(LAM,460,14)+gauss(LAM,545,20))}
 test={'warm2700':planck(2700),'day10000':planck(10000),'blue450':normalize_light(gauss(LAM,450,8)),'green545':normalize_light(gauss(LAM,545,7)),'red610':normalize_light(gauss(LAM,610,10)),'rose':normalize_light(gauss(LAM,435,12)+gauss(LAM,630,16)),'threeLED':normalize_light(gauss(LAM,455,7)+gauss(LAM,540,9)+gauss(LAM,605,7))}
 return train,test
def spectrum_data(S,M,params,B=6):
 params=np.asarray(params);out=np.zeros((len(params),B,len(LAM)));ess=[]
 ib=np.minimum(B-1,np.floor(-M['d'][:,2]*B).astype(int));mask=np.eye(B)[ib].T
 for i,l in enumerate(LAM):
  W0=scattering_weights(S,M,l);a=np.array([absorption(l,*p) for p in params])
  for j in range(0,len(params),12):
   A=a[j:j+12];W=W0[:,None]*np.exp(-(M['L']@A.T))
   out[j:j+len(A),:,i]=(mask@W).T
   ee=W.sum(0)**2/np.maximum(1e-30,np.sum(W*W,axis=0));ess.extend(ee)
 print('spectral data',len(params),B,'ESS min/median',min(ess),np.median(ess),flush=True)
 return out
def color(R,L):
 W=np.stack(list(L.values()))[:,:,None]*cie(LAM)[None,:,:]
 return np.einsum('...w,lwc->...lc',R,W)
def meta_lights(train_sample):
 # Construct two nonnegative known spectra, equal model XYZ sensor values, not infer spectrum from RGB.
 LED=np.array([gauss(LAM,c,6.5) for c in [420,455,490,530,565,600,650]])
 A=cie(LAM).T@LED.T;U,S,V=np.linalg.svd(A,full_matrices=True);null=V[3:].T
 rng=np.random.default_rng(481);w=np.ones(len(LED));best=None
 for _ in range(120):
  b=null@rng.normal(size=null.shape[1]);b=.95*b/max(1e-20,np.max(abs(b)))
  L0=normalize_light((w+b)@LED);L1=normalize_light((w-b)@LED)
  difference=np.linalg.norm(color(train_sample,{'a':L0})-color(train_sample,{'b':L1}))
  if best is None or difference>best[0]:best=(difference,L0,L1,w+b,w-b)
 return best[1],best[2]
def basis(idx):
 x=np.zeros((len(LAM),len(idx)))
 for i in range(len(idx)):
  e=np.eye(len(idx))[i];x[:,i]=np.interp(LAM,LAM[idx],e)
 return x
def score(P,E):
 err=np.linalg.norm(P-E,axis=-1)/np.maximum(1e-9,np.linalg.norm(E,axis=-1))
 return np.mean(err**2)+.08*np.max(err)**2
def choose(R,lights,K):
 target=color(R,lights);X=R.reshape(-1,len(LAM));W=np.stack(list(lights.values()))[:,:,None]*cie(LAM)[None,:,:];E=target.reshape(len(X),len(lights),3);idx=[0,len(LAM)-1]
 for k in range(2,K):
  best=None
  for q in range(1,len(LAM)-1):
   if q in idx:continue
   ii=sorted(idx+[q]);z=basis(ii);Q=np.einsum('wk,lwc->klc',z,W);P=np.einsum('sk,klc->slc',X[:,ii],Q)
   s=score(P,E)
   if best is None or s<best[0]:best=(s,q)
  idx=sorted(idx+[best[1]])
 return np.array(idx)
def rgb_baseline(R,L,xyz=False):
 white=normalize_light(np.ones_like(LAM));ref=color(R,{'white':white})[...,0,:];w=cie(LAM).T@white;lights=np.array([cie(LAM).T@x for x in L.values()])
 if xyz:return ref[...,None,:]/w*lights
 rr=ref@XYZ_TO_RGB.T;ww=w@XYZ_TO_RGB.T;ll=lights@XYZ_TO_RGB.T
 return (rr[...,None,:]/np.maximum(1e-12,ww)*ll)@RGB_TO_XYZ.T
def eval_errors(name,P,E):
 er=np.linalg.norm(P-E,axis=-1)/np.maximum(1e-9,np.linalg.norm(E,axis=-1));ch=lambda X:X/np.maximum(1e-9,np.sum(X,axis=-1,keepdims=True))
 chrom=np.linalg.norm(ch(P)-ch(E),axis=-1)
 print('color errors',name,'mean/max XYZ relative',np.mean(er),np.max(er),'mean/max chromatic',np.mean(chrom),np.max(chrom),'per-light mean',np.round(np.mean(er,axis=tuple(range(er.ndim-1))),5),flush=True)
def pca_reconstruct(train,test,K):
 X=train.reshape(-1,len(LAM));mu=X.mean(0);U,S,V=np.linalg.svd(X-mu,full_matrices=False)
 Y=test.reshape(-1,len(LAM));P=mu+(Y-mu)@V[:K].T@V[:K]
 return np.maximum(P,0).reshape(test.shape),np.mean(P<0)
def nmf_reconstruct(train,test,K):
 X=train.reshape(-1,len(LAM));rng=np.random.default_rng(602);W=rng.uniform(.2,.8,(len(X),K));H=rng.uniform(.2,.8,(K,len(LAM)))*X.mean()
 for _ in range(300):
  W*=((X@H.T)+1e-20)/((W@H@H.T)+1e-20);H*=((W.T@X)+1e-20)/((W.T@W@H)+1e-20)
 Y=test.reshape(-1,len(LAM));C=np.array([nnls(H.T,z)[0] for z in Y]);return (C@H).reshape(test.shape)
def run_spectral():
 S=Skin();M=make_mis(S,.7,45000);trainp=np.array([(m,b,o) for m in [.2,2.,6.] for b in [.25,1.2,2.4] for o in [.25,.8]])
 q=qmc.Sobol(3,scramble=True,seed=681).random_base2(5);testp=np.array([.1,.15,.1])+q*np.array([7.9,2.55,.85])
 T=spectrum_data(S,M,trainp);R=spectrum_data(S,M,testp)
 tr,te=lights();a,b=meta_lights(T[6].sum(0));te.update({'metaA':a,'metaB':b})
 print('metamer lights XYZ',cie(LAM).T@a,cie(LAM).T@b,'sensor difference',np.linalg.norm(cie(LAM).T@(a-b)),flush=True)
 E=color(R,te);rgb=rgb_baseline(R,te);eval_errors('RGB-white calibrated',rgb,E);eval_errors('XYZ-white calibrated',rgb_baseline(R,te,True),E)
 print('material meta XYZ relative differences mean/max',np.mean(np.linalg.norm(E[...,-1,:]-E[...,-2,:],axis=-1)/np.maximum(1e-9,np.linalg.norm(E[...,-2,:],axis=-1))),np.max(np.linalg.norm(E[...,-1,:]-E[...,-2,:],axis=-1)/np.maximum(1e-9,np.linalg.norm(E[...,-2,:],axis=-1))),flush=True)
 best={}
 for K in [4,6,8,12,16]:
  idx=choose(T,tr,K);uni=np.rint(np.linspace(0,len(LAM)-1,K)).astype(int)
  for name,ii in [('adaptive',idx),('uniform',uni)]:
   Rq=np.maximum(0,np.einsum('...k,wk->...w',R[...,ii],basis(ii)));P=color(Rq,te);eval_errors(name+str(K),P,E)
   print('knots',name,K,LAM[ii],flush=True)
   if name=='adaptive':best[K]=P
  P,neg=pca_reconstruct(T,R,K);eval_errors('PCA-oracle'+str(K),color(P,te),E);print('PCA clamped frac',neg,flush=True)
  if K in [6,8,12]:eval_errors('NMF-oracle'+str(K),color(nmf_reconstruct(T,R,K),te),E)
 # Neutral synthetic material swatches, integrated view bins (not faces); fixed shared display scale per light.
 img=Image.new('RGB',(1000,680),(22,24,28));dr=ImageDraw.Draw(img)
 dr.text((8,8),'Synthetic two-layer pigment: reference spectrum vs calibrated RGB vs positive spectral knots',fill=(240,240,240))
 inds=[0,7,15,23,31];ls=[0,2,3,4,7,8]
 for j,l in enumerate(ls):
  dr.text((8,35+j*102),list(te)[l],fill=(240,240,240))
  for i,p in enumerate(inds):
   for k,A in enumerate([E,rgb,best[8],best[12]]):
    # Sum angle bins then same exposure. Display gamut clamp separate.
    xyz=A[p,:,l,:].sum(0);z=np.clip(XYZ_TO_RGB@xyz,0,1)**(1/2.2)
    x=120+i*170+k*38;y=35+j*102;dr.rectangle([x,y,x+34,y+72],fill=tuple(np.uint8(z*255)))
  dr.text((120,110+j*102),'ref RGB 8 12 (each group)',fill=(200,200,200))
 buf=io.BytesIO();img.save(buf,format='PNG');print('IMAGE '+base64.b64encode(buf.getvalue()).decode(),flush=True)
if __name__=='__main__':run_spectral()
