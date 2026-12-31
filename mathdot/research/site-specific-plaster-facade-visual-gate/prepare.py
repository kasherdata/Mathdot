"""Prepare matched 512² PBR facade charts from actual verified CC0 source.
python prepare.py ASSETS OUT [candidate.npz]
Rows top-to-bottom, x=(U-.5)*6, z=(1-row)*3.8.
Only maps change. Candidate masks are supplied by independent offline drainage lane.
"""
from pathlib import Path
from PIL import Image
import numpy as np,json,sys,hashlib
ASSETS=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(parents=True,exist_ok=True)
N=512;xx,zz=np.meshgrid((np.arange(N)+.5)/N*6-3,3.8*(1-(np.arange(N)+.5)/N))
mask=np.ones((N,N),bool)
for c in (-2,0,2):
 dx=abs(xx-c);opening=(dx<.65)&(zz<=1.60+np.sqrt(np.maximum(0,.65**2-dx**2)));mask &= ~opening
srcmeta=json.loads((Path(__file__).with_name('sources.json')).read_text())
def mapread(name,mode):
 f=ASSETS/(name+'.png');data=f.read_bytes();assert hashlib.md5(data).hexdigest()==srcmeta['files'][name]['md5']
 im=Image.open(f).convert(mode).resize((86,135),Image.Resampling.LANCZOS);return np.asarray(im,dtype=float)/255.
def tiled(a):
 # actual 1m source chart period. Periodic bilinear after area-ish downsample.
 h,w=a.shape[:2];u=(xx+3+.27)*w-.5;v=(3.8-zz+.19)*h-.5
 ix=np.floor(u).astype(int);iy=np.floor(v).astype(int);fx=u-ix;fy=v-iy
 if a.ndim==3:fx=fx[...,None];fy=fy[...,None]
 return ((1-fy)*((1-fx)*a[iy%h,ix%w]+fx*a[iy%h,(ix+1)%w])+fy*((1-fx)*a[(iy+1)%h,ix%w]+fx*a[(iy+1)%h,(ix+1)%w]))
def srgb2lin(c):return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def lin2srgb(c):return np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,0)**(1/2.4)-.055)
base=srgb2lin(tiled(mapread('Diffuse','RGB')))
rough=tiled(mapread('Rough','L'))
normal=tiled(mapread('nor_gl','RGB'))*2-1;normal=normal/np.maximum(1e-6,np.linalg.norm(normal,axis=-1,keepdims=True))
def save_png(path,a):Image.fromarray(np.rint(np.clip(a,0,1)*255).astype(np.uint8)).save(path)
save_png(OUT/'normal.png',normal*.5+.5)
# Strong ordinary hand-painted-style mask, manually located ledge streaks + damp foundation.
# Not random adversarial placement. Independent of candidate numeric runoff model.
runoff=np.zeros((N,N));damp=np.zeros_like(runoff);dust=np.zeros_like(runoff)
def streak(x0,z0,length,width,strength,phase):
    drop=z0-zz;valid=drop>=0
    drift=.04*np.sin(4*drop+phase)*np.minimum(1,drop)+.016*np.sin(16*drop+phase)*np.minimum(1,drop)
    envelope=np.exp(-np.maximum(0,drop)/length)*(1-np.exp(-np.maximum(0,drop)/.07))
    v=strength*envelope*np.exp(-((xx-x0-drift)/(width*(1+.30*np.maximum(0,drop))))**2)
    return v*valid
# Ledge ends and attachment samples are intentional artistic placement.
for q in [(-2.72,3.40,.65,.07,.66,.2),(-1.33,3.40,.78,.075,.65,.7),(.44,3.40,.58,.082,.5,1.4),(1.31,3.40,.86,.065,.55,2.0),(2.77,3.40,.79,.09,.69,3.4)]:
 runoff+=streak(*q)
for j,c in enumerate([-2,0,2]):
 for k,dx in enumerate([-.80,-.59,.55,.80]):
    runoff+=streak(c+dx,2.60,.64+.16*((j+k)%3),.035+.022*((j+k)%3),.43+.12*((j+2*k)%3),j*.9+k*.8)
# Thin soft general old wall streaks, no special hydrology.
for q in [(-2.94,3.1,1.6,.035,.18,1.0),(-.97,2.83,1.4,.045,.22,2.2),(1.05,3.12,1.3,.043,.23,.7),(2.94,3.0,1.7,.04,.18,2.1)]:
 runoff+=streak(*q)
baseh=.27+.12*(.5+.5*np.sin(4.1*xx+1))+.045*np.sin(13.3*xx)
damp=.72*np.exp(-(zz/np.maximum(.08,baseh))**1.35)
# Damp around arch jamb feet, hand-drawn wider patches.
for c in [-2,0,2]:
 for side in [-1,1]:
  damp+=.22*np.exp(-((xx-(c+side*.68))/.22)**2-(zz/.65)**2)
# Dust retained in ledge shelter strips and wall foot; sparse warm subtle patches.
dust=.36*np.exp(-((zz-3.33)/.085)**2)
for c in [-2,0,2]:dust+=.35*np.exp(-((xx-c)/.75)**6-((zz-2.55)/.078)**2)
dust+=.12*np.exp(-(zz/.20)**2)
# Slight irregularity, correlated with wall map's actual color (same all options).
pattern=.85+.15*np.sin(5.9*xx+2*zz)*np.sin(4.7*zz+1)
manual=np.stack([np.clip(runoff*pattern,0,1),np.clip(damp*pattern,0,1),np.clip(dust*pattern,0,1)],axis=-1)
manual*=mask[...,None];np.savez_compressed(OUT/'manual.npz',runoff=manual[:,:,0].astype(np.float32),damp=manual[:,:,1].astype(np.float32),dust=manual[:,:,2].astype(np.float32))
def fit_mean(a,target,cap):
 # Same mean dose over valid wall, preserve support and cap at ordinary artist maximum. This
 # prevents a candidate from claiming simply more dirt or saturation as a method win.
 a=np.clip(a,0,1)*mask
 if np.mean(a[mask])<1e-8:return a,0.
 lo,hi=0.,32.
 for i in range(48):
  mid=(lo+hi)/2
  if np.mean(np.minimum(cap,a[mask]*mid))<target:lo=mid
  else:hi=mid
 scale=(lo+hi)/2;return np.minimum(cap,a*scale),scale
receipts={}
def bake(name,vals):
 run,wet,dus=np.moveaxis(vals,-1,0)
 # Same final material palette for all variants, no runtime extra texture.
 col=base*(1-.50*run[...,None]*(1-np.array([.60,.52,.43])))*(1-.60*wet[...,None]*(1-np.array([.55,.64,.57])))
 col*=1+.35*dus[...,None]*(np.array([1.08,1.01,.89])-1)
 rr=rough.copy();rr=rr*(1-.50*run)+.74*.50*run;rr=rr*(1-.60*wet)+.56*.60*wet;rr=rr*(1-.35*dus)+.90*.35*dus
 save_png(OUT/(name+'_base.png'),lin2srgb(np.clip(col,0,1)));save_png(OUT/(name+'_rough.png'),rr)
 receipts[name]={'means':vals[mask].mean(axis=0).tolist(),'p95':np.percentile(vals[mask],95,axis=0).tolist(),'maxima':vals[mask].max(axis=0).tolist(),'valid_wall_pixels':int(mask.sum())}
bake('aged',np.zeros_like(manual));bake('manual',manual)
if len(sys.argv)>3:
 c=np.load(sys.argv[3]);fields=[];scales=[]
 for i,k in enumerate(['flow','damp','shelter']):
  a=np.asarray(c[k],dtype=float);assert a.shape==(N,N) and np.isfinite(a).all();v,s=fit_mean(a,float(np.mean(manual[:,:,i][mask])),float(np.max(manual[:,:,i][mask])));fields.append(v);scales.append(s)
 candidate=np.stack(fields,axis=-1);bake('site',candidate);receipts['site']['dose_match_scales']=scales
 # record if support insufficient, do not silently claim equal dose
 receipts['site']['dose_match_max_abs_error']=float(np.max(np.abs(candidate[mask].mean(axis=0)-manual[mask].mean(axis=0))))
(OUT/'mask_receipts.json').write_text(json.dumps(receipts,indent=2));print(json.dumps(receipts,indent=2))
