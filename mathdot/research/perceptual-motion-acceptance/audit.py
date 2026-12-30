"""Independent small deterministic perceptual/motion quality audit.
Run with Python 3, NumPy, SciPy. Optional pinned official FLIP v1.2 source (see README).
No trained/perceptual-human claims; exact reference and semantic masks are synthetic.
"""
import argparse,json,hashlib,types,sys
import numpy as np
from scipy.ndimage import gaussian_filter,correlate,maximum_filter,minimum_filter
from scipy.signal import fftconvolve
from pathlib import Path
W,H,T,S=128,96,12,4
LUMA=np.array([.2126,.7152,.0722],dtype=np.float32)
# Frozen BEFORE test: common noninferiority gate for diagnostic proxy vector.
# Each metric reports normalized display-code RMS; allow 10% or 0.001 additive floor.
# Global linear RMS must improve >=5%; no high perceptual score can compensate failed guard.
FLOOR=.001; REL=1.10
def rms(x):return float(np.sqrt(np.mean(x.astype(np.float64)**2)))
def tone(x,exposure=1.):
 x=np.maximum(x*exposure,0);x=x/(1+x)
 return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def blur(x,s):return gaussian_filter(x, sigma=(0,s,s,0) if x.ndim==4 else (s,s,0),mode="nearest")
def masks_rms(e,m):return rms(e[m]) if np.any(m) else float("nan")
def render(family,seed):
 rng=np.random.default_rng(seed);x,y=np.meshgrid((np.arange(W*S)+.5)/S,(np.arange(H*S)+.5)/S)
 phase=rng.uniform(0,6.28);frames=[];masks=[];glints=[]
 dx=2 if family=="dense" else 1
 scale=.78 if family=="dense" else 1.25 if family=="portrait" else 1.
 exp=.3 if family=="dark" else 1.
 def down(z):
  return z.reshape(H,S,W,S,*z.shape[2:]).mean((1,3))
 for t in range(T):
  X=(x-(48+dx*t))/scale;Y=(y-48)/scale
  bg=(.25+.055*np.sin(x*.82+phase)+.045*np.cos(y*.47+x*.31)+.06*np.sin(x*.11-y*.09))[:,:,None]*np.array([.94,1.0,1.05])
  if family=="dense":
   lattice=(np.abs(np.sin(x*.27))<.07)|(np.abs(np.sin(y*.34+x*.09))<.07)
   bg+=lattice[:,:,None]*np.array([.28,.22,.08])
  skin=(X*X/15**2+(Y+13)**2/18**2)<1
  body=(X*X/24**2+(Y-14)**2/30**2)<1
  hair=(Y<-14)&(Y>-32)&(abs(X)<18)&((np.abs(np.sin((X+.15*(Y+25)**2)*1.7))<.28)|skin)
  braid=(Y>-24)&(Y<17)&(abs(X-15-np.sin(Y*.28)*2)<.65)
  collar=body&(abs(Y+1-.12*X**2)<1.1)
  eye=skin&(abs(Y+14)<.8)&(abs(abs(X)-5)<2.4)
  mouth=skin&(abs(Y+6+.035*X**2)<.55)&(abs(X)<4)
  mask=skin|body|hair|braid
  tex=(.055*np.sin(X*2.7+Y*.35+phase)+.036*np.cos(Y*3.2-X*.62))
  cloth=(.21+.11*np.sin(X*1.6+Y*1.3+phase)+.045*np.cos(4*X-3*Y))[:,:,None]*np.array([.75,.45,1.2])
  face=(.39+.06*np.sin(X*.15)+.08*np.cos(Y*.1)+tex)[:,:,None]*np.array([1.28,.83,.65])
  C=np.where(body[:,:,None],cloth,bg)
  C=np.where(skin[:,:,None],face,C)
  C=np.where((hair|braid)[:,:,None],np.array([.055,.035,.025])+(np.sin(X*2.1+Y*.13)**2*.055)[:,:,None],C)
  C=np.where(collar[:,:,None],np.array([.7,.54,.15]),C)
  C=np.where(eye[:,:,None],np.array([.035,.041,.044]),C);C=np.where(mouth[:,:,None],np.array([.30,.095,.09]),C)
  # Small specular spot and collar glint (lighting varies continuously in authored reference).
  g=(.8*np.exp(-((X-(7+.35*t))**2+(Y+18)**2)/.7)*skin+1.2*np.exp(-((X+2-.1*t)**2+(Y+1-.12*X*X)**2)/.35)*collar)[:,:,None]*np.array([1,.9,.65])
  C=(C+g)*exp
  frames.append(down(C));glints.append(down(g*exp))
  cov=down(mask.astype(float));fc=down(skin.astype(float));texcov=down((body&~skin&~collar).astype(float))
  masks.append((cov,fc,texcov))
 ref=np.array(frames,dtype=np.float32);g=np.array(glints,dtype=np.float32)
 m=np.array(masks,dtype=np.float32);cov=m[:,0];face=m[:,1];tex=m[:,2]
 edge=np.array([(maximum_filter(v,5)-minimum_filter(v,5))>.1 for v in cov])
 char=cov>.15;faceinner=(face>.98)&~edge;texture=(tex>.95)&~edge
 glint=np.linalg.norm(g,axis=3)>max(.015*exp,.003)
 dis=np.zeros((T,H,W),bool)
 dis[1:]=(cov[1:]<.05)&(cov[:-1]>.15)
 return ref,dict(edge=edge,char=char,face=faceinner,texture=texture,glint=glint,dis=dis,cov=cov),g,dx,exp
def variants(ref,m,g,seed,dx,exp):
 rng=np.random.default_rng(seed+271);y,x=np.mgrid[:H,:W]
 # Smooth persistent background error plus small deterministic time-varying residual.
 phase=rng.uniform(0,6.28)
 e0=(.042*np.sin(.19*x+.09*y+phase)+.026*np.cos(.13*y-.11*x))[:,:,None]*np.array([1,.9,.77])
 e=np.array([e0+(.005*np.sin(.31*x+.42*y+.65*t))[:,:,None] for t in range(T)],np.float32)*exp
 base=np.clip(ref+e,0,None);reduced=np.clip(ref+.25*e,0,None)
 out={"baseline":base,"positive":np.clip(ref+.45*e,0,None)}
 # Local defects deliberately replace broad noise with lower residual; no candidate-dependent mask.
 prev=np.concatenate([ref[:1],ref[:-1]],0)
 union=(m["char"]|np.concatenate([m["char"][:1],m["char"][:-1]],0))
 out["ghost"]=np.clip(reduced+.58*(prev-ref)*union[:,:,:,None],0,None)
 shifted=np.roll(ref,1,axis=2)
 out["silhouette"]=np.clip(reduced+.68*(shifted-ref)*m["edge"][:,:,:,None],0,None)
 out["glint_drop"]=np.clip(reduced-.72*g,0,None)
 sm=blur(ref,1.1)
 out["face_blur"]=np.clip(reduced+.85*(sm-ref)*m["face"][:,:,:,None],0,None)
 # Fine texture switched every other frame, with fixed material mask.
 fine=ref-blur(ref,.85)
 out["texture_pop"]=np.clip(reduced-.9*fine*m["texture"][:,:,:,None]*(np.arange(T)%2)[:,None,None,None],0,None)
 # Isoluminant-ish local chroma drift; grayscale SSIM is not enough.
 out["chroma"]=np.clip(reduced+np.array([.092,-.02734,0],np.float32)*exp*m["face"][:,:,:,None],0,None)
 # Matched absolute error but temporal sign reversal, persistent vs flicker.
 static=(.021*np.cos(x*.21+y*.1+phase))[:,:,None]*np.array([1,.8,.7])*exp
 out["static_bias"]=np.clip(reduced+static,0,None)
 out["flicker"]=np.clip(reduced+static*(1-2*(np.arange(T)%2))[:,None,None,None],0,None)
 # All-zero baseline not creditable, explicit identity positive control.
 out["identity"]=ref.copy()
 return out
def ssim(a,b):
 # Standard single-scale SSIM formula, Gaussian 11x11 sigma1.5, valid interior.
 y=np.dot(a,LUMA);z=np.dot(b,LUMA)
 def G(x):return gaussian_filter(x,1.5,truncate=10/3,mode="nearest")
 m=G(y);n=G(z);v=G(y*y)-m*m;w=G(z*z)-n*n;c=G(y*z)-m*n
 q=(2*m*n+.0001)*(2*c+.0009)/((m*m+n*n+.0001)*(v+w+.0009))
 return q
def load_flip(path):
 # Use pinned historical official BSD3 code; only replace absent OpenCV filter with its
 # mathematical correlation/nearest-border equivalent. No external code redistributed.
 raw=Path(path).read_bytes()
 return flip_from_bytes(raw)
def flip_from_bytes(raw):
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="e0fd050e15fa90ed095e7a27249f636ef3067a27"
 class CV:
  BORDER_REPLICATE=1
  @staticmethod
  def filter2D(a,ddepth,kernel,borderType):
   assert ddepth==-1 and borderType==1 and all(k%2==1 for k in kernel.shape)
   pad=tuple((k//2,k//2) for k in kernel.shape)
   return fftconvolve(np.pad(a,pad,mode="edge"),kernel[::-1,::-1],mode="valid").astype(a.dtype)
 # No unused file I/O/HDR loading via OpenEXR.
 src=raw.decode().replace("import cv2 as cv","").replace("from data import *","")
 ns={"cv":CV};exec(compile(src,"official_flip_api.py","exec"),ns)
 return ns["compute_ldrflip"]
def audit(ref,test,m,dx,flip=None):
 q={"linear_rms":rms(test-ref)}
 # Fixed exposure + low exposure for highlight; not HDR-FLIP.
 A=tone(ref);B=tone(test);E=B-A
 y=np.dot(A,LUMA);ey=np.dot(E,LUMA)
 c=np.stack((E[:,:,:,0]-E[:,:,:,1],E[:,:,:,2]-E[:,:,:,1]),axis=3)
 # Simple local contrast-normalized error; common denominator from reference, never candidate.
 local=.05+gaussian_filter(y,(0,1.3,1.3),mode="nearest")
 contrast=E/local[:,:,:,None]
 q.update(display_rms=rms(E),contrast_rms=rms(contrast),edge=masks_rms(E,m["edge"]),character=masks_rms(E,m["char"]),glint=masks_rms((tone(test,.25)-tone(ref,.25)),m["glint"]),chroma=masks_rms(c,m["face"]),disocclusion=masks_rms(E,m["dis"]))
 # Difference of high-band display luminance in fixed reference texture and face masks.
 hi=ey-gaussian_filter(ey,(0,.8,.8),mode="nearest")
 q["texture_band"]=masks_rms(hi,m["texture"]);q["face_band"]=masks_rms(hi,m["face"])
 # Max tile RMS, keep tiny local artifacts from being diluted by scene area.
 tile=E.reshape(T,H//8,8,W//8,8,3)
 q["tile_max"]=float(np.sqrt(np.mean(tile**2,axis=(2,4,5))).max())
 # Temporal error rather than raw video change. Identical spatial error produces no screen flicker.
 te=E[1:]-E[:-1]
 q["temporal_screen"]=rms(te);q["temporal_char"]=masks_rms(te,m["char"][1:])
 # Known integer material correspondence on opaque same-surface interior; disocclusions separate.
 oldcov=np.roll(m["cov"][:-1],dx,axis=2);old=np.roll(E[:-1],dx,axis=2)
 same=(m["cov"][1:]>.98)&(oldcov>.98)&~m["edge"][1:]&~np.roll(m["edge"][:-1],dx,axis=2);same[:,:,:dx]=False
 q["temporal_material"]=masks_rms(E[1:]-old,same)
 # Fixed short 3-frame temporal contrast bands (not the psychophysical VideoVDP model).
 slow=(E[2:]-E[:-2])*.5;fast=(E[2:]-2*E[1:-1]+E[:-2])*.25
 q["temporal_slow"]=rms(slow);q["temporal_fast"]=rms(fast)
 s=np.array([ssim(a,b) for a,b in zip(A,B)]);q["ssim_error"]=float(1-s[:,5:-5,5:-5].mean());q["ssim_char_error"]=float(1-s[m["char"]].mean())
 if flip:
  fm=[]
  for t in [1,5,9]:
   for ppd in [35,67]:
    f=flip(A[t].transpose(2,0,1).astype(np.float32),B[t].transpose(2,0,1).astype(np.float32),ppd).reshape(H,W)
    fm.append((ppd,float(f.mean()),float(np.quantile(f,.95)),float(f[m["char"][t]].mean()),float(f[m["edge"][t]].mean())))
  q["flip"]={str(ppd):dict(mean=float(np.mean([r[1] for r in fm if r[0]==ppd])),p95=float(np.mean([r[2] for r in fm if r[0]==ppd])),character=float(np.mean([r[3] for r in fm if r[0]==ppd])),edge=float(np.mean([r[4] for r in fm if r[0]==ppd]))) for ppd in [35,67]}
 return q
KEYS=["display_rms","contrast_rms","edge","character","glint","chroma","disocclusion","texture_band","face_band","tile_max","temporal_screen","temporal_char","temporal_material","temporal_slow","temporal_fast"]
def gate(a,b):
 if not all(np.isfinite(a[k]) and np.isfinite(b[k]) for k in KEYS):return ["unknown_scope"]
 failed=[k for k in KEYS if a[k]>max(b[k]*REL,b[k]+FLOOR)]
 if not a["linear_rms"]<=.95*b["linear_rms"]:failed.insert(0,"linear_rms")
 return failed
def execute(flip=None):
 results={}
 for family,seed in [("portrait",411),("dense",811),("dark",1337),("ordinary",2718)]:
  R,M,G,dx,exp=render(family,seed);V=variants(R,M,G,seed,dx,exp)
  q={k:audit(R,c,M,dx,flip) for k,c in V.items()}
  for k in q:
   q[k]["fail"]=gate(q[k],q["baseline"]) if k!="baseline" else []
  results[family]=q
 return results
if __name__=="__main__":
 parser=argparse.ArgumentParser();parser.add_argument("--flip-api");parser.add_argument("--preview");args=parser.parse_args()
 f=load_flip(args.flip_api) if args.flip_api else None
 if args.preview:
  from PIL import Image
  R,M,G,dx,exp=render("dense",811);V=variants(R,M,G,811,dx,exp)
  panels=[("reference",R)]+list(V.items())
  # Two frames separated by one motion step; output has fixed tone-map and mode order.
  a=np.concatenate([np.concatenate([(tone(v[t])*255+.5).astype(np.uint8) for k,v in panels],axis=1) for t in [5,6]],axis=0)
  Image.fromarray(a).save(args.preview);print(json.dumps([k for k,v in panels]))
 else:print(json.dumps(execute(f),indent=2))
