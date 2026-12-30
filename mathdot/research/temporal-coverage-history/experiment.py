"""Geometry-conditioned temporal coverage transport: original isolated CPU model.
Exact rectangle visibility, one jittered shade/pixel/frame; no engine/GPU code.
"""
import numpy as np,json,argparse
from scipy.ndimage import gaussian_filter,maximum_filter
W,H,T=96,64,24
NID=3
Y,X=np.mgrid[:H,:W];L=np.array([.299,.587,.114])
def halton(i,b):
 x=0;f=1.
 while i:
  f/=b;x+=(i%b)*f;i//=b
 return x
def scene(family,seed):
 rng=np.random.default_rng(seed);j=rng.uniform(-.4,.4,2);off=rng.uniform(-1,1,2)
 c0=np.array([.14,.21,.27]);c1=np.array([.74,.47,.22]);c2=np.array([.23,.67,.48])
 motion=np.array([[0.,0.],[.47,.0],[-.61,.12]])
 rect=np.array([[0.,0.,W,H],[20.,13.,48.,52.],[1000.,1000.,1001.,1001.]])
 flat=np.array([True,True,True])
 if family=="thin":rect[1]=[30.2,7,30.72,57];motion[1]=[.43,0]
 if family=="overlap":rect[1]=[15.,13.,47.,51.];rect[2]=[54.,18.,72.,55.]
 if family=="portrait":rect[1]=[21.,8.,55.,58.];flat[:]=False
 if family=="stationary":rect[1]=[11.,7.,83.,58.];motion[:]=0;flat[:]=False
 if family=="lighting":rect[1]=[21.,10.,49.,54.];motion[1]=[.35,0]
 if family=="noise":rect[1]=[19.,10.,47.,54.];rect[2]=[62.,16.,78.,53.]
 rect[1:]+=np.tile(off,2)
 def boxes(t):return rect+np.concatenate((motion,motion),axis=1)*t
 def colors(t):
  c=np.stack((c0,c1,c2))
  if family=="lighting" and t>=T//2:c[1]*=np.array([.2,.5,1.4])
  return c
 def revision(t):return np.array([0,int(family=="lighting" and t>=T//2),0])
 def raster(t,px,py):
  boxes_t=boxes(t);C=colors(t);i=np.zeros(px.shape,dtype=np.int8)
  for k in [1,2]:
   a,b,c,d=boxes_t[k];i=np.where((px>=a)&(px<c)&(py>=b)&(py<d),k,i)
  v=C[i].copy()
  if family in ["portrait","stationary"]:
   u=px-motion[i,0]*t;vv=py-motion[i,1]*t
   back=.035*np.sin(1.7*u+.3*vv)+.035*np.cos(.9*vv+.9*u)
   v+=back[...,None]*(i==0)[...,None]
   if family=="portrait":
    R=rect[1];xx=u-(R[0]+R[2])/2;yy=vv-(R[1]+R[3])/2
    tex=.07*np.sin(2.7*xx+.22*yy)+.035*np.cos(3.4*yy-.5*xx)
    face=(xx*xx/12**2+(yy+9)**2/15**2<1)
    eyes=(np.abs(yy+13)<.7)&(np.abs(np.abs(xx)-4)<1.7)
    glint=.8*np.exp(-((xx-5-.1*t)**2+(yy+10)**2)/.6)
    v+=((.07*face+tex+glint)*(i==1))[...,None]
    v=np.where((eyes&(i==1))[...,None],np.array([.03,.04,.05]),v)
   else:
    tex=.16*np.sin(3.0*u+.35*vv)+.11*np.cos(2.7*vv+.2*u)
    v+=tex[...,None]*(i==1)[...,None]
  return np.maximum(v,1e-5),i
 def area(r):
  return np.maximum(0,np.minimum(X+1,r[2])-np.maximum(X,r[0]))*np.maximum(0,np.minimum(Y+1,r[3])-np.maximum(Y,r[1]))
 def coverage(t):
  R=boxes(t);r1,r2=R[1],R[2];cross=np.array([max(r1[0],r2[0]),max(r1[1],r2[1]),min(r1[2],r2[2]),min(r1[3],r2[3])])
  a2=area(r2);a1=area(r1)-area(cross)
  return np.stack((1-a1-a2,a1,a2),-1)
 C=[];I=[];V=[];R=[];Cov=[];Rev=[]
 for t in range(T):
  jitter=np.array([halton(t%16+1,2)-.5,halton(t%16+1,3)-.5])
  jitter=(jitter+j+.5)%1-.5
  c,i=raster(t,X+.5+jitter[0],Y+.5+jitter[1])
  if family=="noise":c=np.maximum(c+rng.uniform(-.055,.055,c.shape),1e-5)
  cv=coverage(t);assert cv.min()>=-1e-10 and np.max(abs(cv.sum(-1)-1))<1e-10
  if flat.all():ref=cv@colors(t)
  else:
   ref=np.zeros_like(c)
   for y in range(16):
    for x in range(16):ref+=raster(t,X+(x+.5)/16,Y+(y+.5)/16)[0]/256
  C.append(c);I.append(i);V.append(-motion[i]);R.append(ref);Cov.append(cv);Rev.append(revision(t))
 return np.array(C),np.array(I),np.array(V),np.array(R),np.array(Cov),np.array(Rev),flat
def neighbors(a):
 p=np.pad(a,((1,1),(1,1))+((0,0),)*(a.ndim-2),mode="edge")
 return np.stack([p[y:y+H,x:x+W] for y in range(3) for x in range(3)])
def taps(v,cat=False):
 xx=X+v[:,:,0];yy=Y+v[:,:,1];ix=np.floor(xx).astype(int);iy=np.floor(yy).astype(int);fx=xx-ix;fy=yy-iy
 def w(f):
  if not cat:return [1-f,f]
  return [-.5*f*(1-f)**2,1+f*f*(-2.5+1.5*f),.5*f+2*f*f-1.5*f*f*f,-.5*f*f*(1-f)]
 wx=w(fx);wy=w(fy);start=-1 if cat else 0
 return [(np.clip(iy+j+start,0,H-1),np.clip(ix+i+start,0,W-1),a*b) for j,b in enumerate(wy) for i,a in enumerate(wx)]
def sample(a,ts):
 return sum(a[y,x]*w[(...,)+(None,)*(a.ndim-2)] for y,x,w in ts)
def near(a,v):
 return a[np.clip(np.floor(Y+v[:,:,1]+.5).astype(int),0,H-1),np.clip(np.floor(X+v[:,:,0]+.5).astype(int),0,W-1)]
def clip(h,neigh,k):
 mu=neigh.mean(0);sd=np.sqrt(np.maximum(0,(neigh*neigh).mean(0)-mu*mu));d=h-mu
 frac=np.minimum(1,np.min(np.divide(sd*k[...,None],np.maximum(abs(d),1e-10)),axis=-1))
 return np.maximum(mu+d*frac[...,None],1e-8)
def ordinary(cur,prev,v,oldv,neigh,oldid,id0,rev,oldrev,mode):
 cat=mode in ["native","variance","geometry"]
 ts=taps(v,cat);h=np.maximum(sample(prev,ts),0)
 if mode=="native":
  # Nearest depth = highest ID in simple layered geometry. Current 3x3 velocity used for native variance only.
  ni=neighbors(id0);nv=neighbors(v);j=np.argmax(ni,axis=0)
  vc=nv[j,Y,X];speed=np.linalg.norm(vc/np.array([W,H]),axis=-1)
  s=np.clip(1-speed/.02,0,1);k=s*s*(3-2*s)
 else:k=np.full((H,W),1.25)
 hc=clip(h,neigh,k)
 dx=np.linalg.norm(near(oldv,v)-v,axis=-1);alpha=np.clip(1/16+.01*np.maximum(0,dx-2.5),0,1)
 outside=(X+v[:,:,0]<-.5)|(X+v[:,:,0]>W-.5)|(Y+v[:,:,1]<-.5)|(Y+v[:,:,1]>H-.5)
 alpha=np.where(outside,1,alpha)
 if mode in ["geometry","bilinear","candidate","uncorrected","direct","direct_temporal","direct_temporal_uncorrected"]:
  prev_id=near(oldid,v)
  alpha=np.where((prev_id!=id0)|(oldrev[prev_id]!=rev[id0]),1,alpha)
 if mode=="native":
  a=cur/(1+cur);b=hc/(1+hc);lum=lambda q:np.maximum(q@L,1e-4)
  diff=(1-np.abs(lum(a)-lum(b))/np.maximum(lum(a),np.maximum(lum(b),1.001)))**2
  alpha*=diff;z=b*(1-alpha[...,None])+a*alpha[...,None];return z/(1-z)
 if mode in ["variance","geometry"]:
  a=cur/(1+cur);b=hc/(1+hc);z=b*(1-alpha[...,None])+a*alpha[...,None];return z/(1-z)
 # Equal-kernel linear blend for candidate and direct comparator.
 return hc*(1-alpha[...,None])+cur*alpha[...,None]
def guides(neigh,ni,cov,flat):
 present=np.stack([(ni==k).any(0) for k in range(NID)],-1)
 needed=cov>1e-9
 pair=present|needed
 ok=(pair.sum(-1)<=2)&np.all(~needed|present,axis=-1)&np.all(~pair|flat,axis=-1)
 E=[]
 for k in range(NID):
  mask=(ni==k)[...,None];E.append((neigh*mask).sum(0)/np.maximum(mask.sum(0),1))
 return pair,ok,np.stack(E,-2)
def simulate(C,I,V,R,Cov,Rev,flat,mode,coverage_budget=None,noise_bound=None):
 out=[C[0].copy()];one=np.eye(NID)[I[0]];state=one.copy();valid=flat[I[0]]
 if mode in ["direct","direct_temporal","direct_temporal_uncorrected"]:
  pair,ok,est=guides(neighbors(C[0]),neighbors(I[0]),Cov[0],flat)
  out[0]=np.where(ok[...,None],(Cov[0][...,None]*est).sum(-2),C[0]);state=np.where(ok[...,None],Cov[0],one);valid=ok
 stats={"eligible":0,"corrected":0,"reset":0,"bad_revision":0,"support_refused":0,"coverage_identity_max":0.,"state_color_residual_max":0.,"risk_limited":0}
 for t in range(1,T):
  c=C[t];ii=I[t];v=V[t];ni=neighbors(ii);neigh=neighbors(c)
  if mode=="none":out.append(c.copy());continue
  z=ordinary(c,out[-1],v,V[t-1],neigh,I[t-1],ii,Rev[t],Rev[t-1],mode)
  if mode not in ["candidate","uncorrected","direct","direct_temporal","direct_temporal_uncorrected"]:out.append(z);continue
  pair,ok,est=guides(neigh,ni,Cov[t],flat);stats["eligible"]+=int(ok.sum())
  direct=(Cov[t][...,None]*est).sum(-2)
  if mode=="direct":out.append(np.where(ok[...,None],direct,z));continue
  # Four positive bilinear history taps. Use exactly same color work as strong bilinear path,
  # but extra metadata must be charged. Each valid tap is a convex mixture of <=2 stable surfaces.
  ts=taps(v,False);a=sample(state,ts);h=sample(out[-1],ts)
  good=np.ones((H,W),bool)
  for yy,xx,w in ts:
   good&=(w<=1e-12)|(valid[yy,xx]&np.all((state[yy,xx]<=1e-9)|pair,axis=-1))
  stable=np.all(~pair|(Rev[t]==Rev[t-1]),axis=-1)
  stats["bad_revision"]+=int((ok&~stable).sum())
  stats["support_refused"]+=int((ok&~good).sum())
  corr=h+((Cov[t]-a)[...,None]*est).sum(-2) if mode in ["candidate","direct_temporal"] else h
  outside=(X+v[:,:,0]<-.5)|(X+v[:,:,0]>W-.5)|(Y+v[:,:,1]<-.5)|(Y+v[:,:,1]>H-.5)
  approved=ok&good&stable&~outside&np.all(corr>=0,axis=-1)
  one=np.eye(NID)[ii]
  # On known-pair but uncertified source, reset to actual current shade (not invented hidden color).
  reset=ok&~approved
  f=1/16
  if coverage_budget is not None:
   assert mode=="direct_temporal" and noise_bound is not None and noise_bound>0
   delta=.5*np.sum(abs(Cov[t]-a),axis=-1)
   # Bound contribution from uncertain two-layer contrast to the blend, not total noise/history error.
   wh=np.minimum(1-f,coverage_budget/np.maximum(2*noise_bound*delta,1e-12))
   newly_visible=np.any((Cov[t]>1e-8)&(a<=1e-8),axis=-1)
   wh=np.where(newly_visible,0,wh)
   stats["risk_limited"]+=int((approved&(wh<1-f-1e-9)).sum())
   f=(1-wh)[...,None]
  is_direct=mode in ["direct_temporal","direct_temporal_uncorrected"]
  current=direct if is_direct else c
  current_cov=Cov[t] if is_direct else one
  z=np.where(approved[...,None],corr*(1-f)+current*f,np.where(reset[...,None],current,z))
  state=np.where(approved[...,None],(Cov[t] if mode in ["candidate","direct_temporal"] else a)*(1-f)+current_cov*f,current_cov)
  valid=ok
  stats["corrected"]+=int(approved.sum());stats["reset"]+=int(reset.sum())
  stats["coverage_identity_max"]=max(stats["coverage_identity_max"],float(np.max(abs(state.sum(-1)-1))))
  residual=abs(z-(state[...,None]*est).sum(-2))
  if np.any(ok):stats["state_color_residual_max"]=max(stats["state_color_residual_max"],float(residual[ok].max()))
  out.append(z)
 return np.array(out),stats
def rms(x):return float(np.sqrt(np.mean(x*x))) if x.size else 0.
def eval_metrics(ref,test,cov):
 a=ref/(1+ref);b=test/(1+test);E=b-a
 edge=(np.max(cov,axis=-1)<1-1e-9)
 char=(cov[:,:, :,1:].sum(-1)>.1)
 dis=np.zeros(edge.shape,bool);dis[1:]=(cov[1:,:,:,0]>.9)&(cov[:-1,:,:,0]<.5)
 # Matched-reference temporal errors (fixed display, separate edge/foreground).
 d=E[1:]-E[:-1]
 return {"linear_rms":rms(test-ref),"display_rms":rms(E),"edge_rms":rms(E[edge]),"char_rms":rms(E[char]),"disocclusion_rms":rms(E[dis]),"temporal_rms":rms(d),"temporal_char":rms(d[char[1:]]),"highband_rms":rms(E-gaussian_filter(E,(0,.8,.8,0),mode="nearest")),"peak":float(np.max(np.sqrt(np.mean(E**2,axis=-1))))}
def excess(ref,test,base):
 a=ref/(1+ref);c=test/(1+test)-a;b=base/(1+base)-a
 d=np.mean(c*c-b*b,axis=-1)
 t=np.mean(np.diff(c,axis=0)**2-np.diff(b,axis=0)**2,axis=-1)
 def bound(q,k):
  q=q.reshape(len(q),-1);return float(np.sqrt(max(0,np.max(np.partition(q,q.shape[1]-k,axis=1)[:,-k:].mean(1)))))
 return {"spatial":{str(k):bound(d,k) for k in [1,16,64]},"temporal":{str(k):bound(t,k) for k in [1,16,64]}}
MODES=["none","native","variance","geometry","bilinear","uncorrected","candidate","direct","direct_temporal_uncorrected","direct_temporal"]
def execute(preview=None):
 report={}
 for family in ["flat","thin","overlap","portrait","stationary","lighting","noise"]:
  rows=[]
  for seed in [37,93]:
   C,I,V,R,Cov,Rev,flat=scene(family,seed)
   outputs={k:simulate(C,I,V,R,Cov,Rev,flat,k) for k in MODES}
   q={k:eval_metrics(R,o,Cov)|{"stats":s,"excess_vs_bilinear":excess(R,o,outputs["bilinear"][0]),"excess_vs_direct":excess(R,o,outputs["direct"][0])} for k,(o,s) in outputs.items()}
   q["candidate"]["bit_equal_bilinear"]=bool(np.array_equal(outputs["candidate"][0],outputs["bilinear"][0]));q["direct_temporal"]["bit_equal_bilinear"]=bool(np.array_equal(outputs["direct_temporal"][0],outputs["bilinear"][0]))
   rows.append(q)
   if preview and family in ["thin","portrait","noise"] and seed==37:
    from PIL import Image
    def color(z):
     z=z/(1+z);return np.uint8(np.clip(z**(1/2.2),0,1)*255+.5)
    images=[R]+[outputs[k][0] for k in MODES]
    a=np.concatenate([np.concatenate([color(v[t]) for v in images],axis=1) for t in [11,12,20]],axis=0)
    Image.fromarray(a).save(preview+"-"+family+".png")
  report[family]=rows
 return report
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--preview");args=p.parse_args()
 print(json.dumps(execute(args.preview),indent=2))
