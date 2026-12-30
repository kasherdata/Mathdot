"""Offline adjacent-mip coverage transport, original CPU fixture only.
Source models: Mathdot bf41ec6f core/io/image.cpp; applied-research-4/cutouts.gd/main.gd.
No GPU or native bit parity claim. All test parameters frozen before first run.
"""
import numpy as np,json,argparse
N=256
TS=[160,128,96,67.2,48,33.6,24,17.6]
TH=0.5
def quant(a):return np.floor(np.clip(a,0,1)*255+.5).astype(np.uint8)
def avg(a):
 if len(a)==1:return a
 z=a.astype(np.uint16);return ((z[::2,::2]+z[1::2,::2]+z[::2,1::2]+z[1::2,1::2]+2)>>2).astype(np.uint8)
def source(kind):
 y,x=np.mgrid[:N,:N]
 if kind=="wire_shift":x=x+3;y=y+5
 if kind in ["wire","wire_shift"]:a=1.6-np.minimum(abs((x+y)%32-16),abs((x-y)%32-16))
 elif kind=="grass":a=1.6-abs(x%16-7.5+2*np.sin(y*.03))
 elif kind=="leaf":
  px=(x+(y//32)*16)%32-16;py=y%32-16;ang=.6+.4*(x//32%3);u=px*np.cos(ang)-py*np.sin(ang);v=px*np.sin(ang)+py*np.cos(ang)
  a=(1-u*u/190-v*v/28)*4
 elif kind=="twigs":a=1.3-abs((x+9*np.sin(y*.1))%21-10)
 elif kind=="holes":a=np.hypot(x%32-15.5,y%32-15.5)-7
 elif kind=="irregular":
  # Nonperiodic broken, tapering strands/leaf islands, intentionally clamp-addressed.
  a=np.maximum(1.1-abs(x-42-14*np.sin(.045*y))*1.2,1.35-abs(x-151-.31*y+7*np.cos(.08*y)))
  a=np.where((y>16)&(y<241),a,0);a=np.maximum(a,1-((x-180)/26)**2-((y-90)/14)**2)
  a=np.where((x>12)&(x<244),a,0)
 else:raise ValueError(kind)
 return quant(a)
def sample(a,u,v,repeat=True):
 n=len(a);x=u*n-.5;y=v*n-.5;ix=np.floor(x).astype(np.int32);iy=np.floor(y).astype(np.int32);fx=x-ix;fy=y-iy
 def idx(q):return q%n if repeat else np.clip(q,0,n-1)
 x0,x1,y0,y1=idx(ix),idx(ix+1),idx(iy),idx(iy+1)
 q=a.astype(np.float32)/255. if a.dtype==np.uint8 else a
 return (q[y0,x0]*(1-fx)+q[y0,x1]*fx)*(1-fy)+(q[y1,x0]*(1-fx)+q[y1,x1]*fx)*fy
def area8(a,th):
 z=a.astype(np.float32)/255;right=np.roll(z,-1,axis=1);down=np.roll(z,-1,axis=0);both=np.roll(down,-1,axis=1);total=0.
 for i in range(8):
  t=(i+.5)/8;left=z+(down-z)*t;r=right+(both-right)*t
  hi=left>=th;hj=r>=th
  with np.errstate(divide="ignore",invalid="ignore"):
   q=np.where(hi&hj,1.,np.where(hi,(left-th)/(left-r),np.where(hj,(r-th)/(r-left),0.)))
  total+=q.mean(dtype=np.float64)
 return total/8
def native_measure(a,th,scale):
 n=len(a);cw=max(1,n-1);rowstep=cw
 yy,xx=np.mgrid[:cw,:cw];i=yy*rowstep+xx;right=int(n>1);down=n if n>1 else 0
 z=np.minimum(a.ravel().astype(np.float32)/255*scale,1.)
 A,B,C,D=z[i],z[i+right],z[i+down],z[i+right+down];s=0
 for y in range(4):
  fy=(y+.5)/4
  for x in range(4):
   fx=(x+.5)/4;s+=int(((A*(1-fx)*(1-fy)+B*fx*(1-fy)+C*(1-fx)*fy+D*fx*fy)>th).sum())
 return s/(cw*cw*16)
def native_scale(a,th,want):
 lo,hi=0.,4.;scale=1.;best=1.;error=1e9
 for i in range(10):
  cov=native_measure(a,th,scale);e=abs(cov-want)
  if e<error:best,error=scale,e
  if cov<want:lo=scale
  elif cov>want:hi=scale
  else:break
  scale=(lo+hi)*.5
 return quant(np.minimum(a.astype(np.float32)/255*best,1))
def area_scale(a,th,want):
 if want<=0 or want>=1:return a.copy()
 lo,hi=0.,16.;alo=0.;ahi=area8(quant(a.astype(np.float32)/255*hi),th)
 for i in range(20):
  s=(lo+hi)*.5;ac=area8(quant(a.astype(np.float32)/255*s),th)
  if ac<want:lo,alo=s,ac
  else:hi,ahi=s,ac
 return quant(a.astype(np.float32)/255*(hi if abs(ahi-want)<abs(alo-want) else lo))
def chains(base,th,repeat):
 plain=[base];native=[base];wanted=native_measure(base,th,1.)
 while len(plain[-1])>1:
  plain.append(avg(plain[-1]));native.append(native_scale(avg(native[-1]),th,wanted))
 want=area8(base,th);area=[base]+[area_scale(a,th,want) for a in plain[1:]]
 # Strong fractional coverage representation: true thresholded base reconstruction integral
 # within each source texel footprint, supersample 8x8, then average immutable counts.
 y,x=np.mgrid[:N,:N];p=np.zeros((N,N),float)
 for dy in range(8):
  for dx in range(8):
   p+=(sample(base,(x+(dx+.5)/8)/N,(y+(dy+.5)/8)/N,repeat)>=th)/64
 cv=[p]
 while len(cv[-1])>1:
  z=cv[-1];cv.append((z[::2,::2]+z[1::2,::2]+z[::2,1::2]+z[1::2,1::2])*.25)
 coverage=[quant(a) for a in cv]
 return dict(plain=plain,native=native,area=area,coverage=coverage)
def grid(n,shift=(.5,.5)):
 y,x=np.mgrid[:n,:n];return (x+shift[0])/n,(y+shift[1])/n
def quantile_cut(a,target):
 z=a.ravel();n=len(z);k=int(round((1-target)*n));k=np.clip(k,1,n-1);p=np.partition(z,(k-1,k));lo,hi=p[k-1],p[k]
 if hi>lo:return (lo+hi)*.5,False
 # Tied plateau can be excluded or included, never claim fractional tie recovery.
 v=hi;inc=np.mean(z>=v);exc=np.mean(z>v)
 return (v if abs(inc-target)<=abs(exc-target) else np.nextafter(v,np.inf)),True
def fit_lut(base,area,th,repeat,steps=16):
 u,v=grid(512);tu,tv=grid(1536,(.319,.577));target=area8(base,th) if repeat else float(np.mean(sample(base,tu,tv,repeat)>=th));curves=[]
 values=[sample(a,u,v,repeat) for a in area]
 for l in range(len(area)-1):
  A,B=values[l:l+2];qs=[];ties=0
  for i in range(steps+1):
   t=i/steps;f=A+(B-A)*t
   q,tie=quantile_cut(f,target);ties+=int(tie)
   if i in [0,steps]:q=th # never change MIP endpoint threshold
   qs.append(float(q))
  # Uniform endpoint or unachievable area at a sampled node: refuse interval.
  q=np.array(np.clip(qs,0,1),dtype=np.float32).astype(float);q[0]=q[-1]=th
  e=[float(np.mean((A+(B-A)*i/steps)>=q[i])-target) for i in range(steps+1)]
  ok=np.ptp(A)>1/255 and np.ptp(B)>1/255 and max(map(abs,e))<=max(.006,.08*target)
  curves.append(dict(q=q.tolist(),eligible=bool(ok),fit_max_err=max(map(abs,e)),ties=ties,L=float(np.max(abs(A-B)))))
 # Independent phase and intermediate t values, not retuned.
 uu,vv=grid(768,(.219,.673));target2=target;vals=[sample(a,uu,vv,repeat) for a in area]
 for l,c in enumerate(curves):
  A,B=vals[l:l+2];a=[];b=[]
  for t in np.linspace(0,1,33):
   M=A+(B-A)*t;cut=np.interp(t,np.linspace(0,1,steps+1),c["q"])
   a.append(float(np.mean(M>=th)-target2));b.append(float(np.mean(M>=cut)-target2))
  c.update(validation_base_max=max(map(abs,a)),validation_lut_max=max(map(abs,b)),validation_base_min=min(a),validation_lut_min=min(b),validation_base_mean=float(np.mean(abs(np.array(a)))),validation_lut_mean=float(np.mean(abs(np.array(b)))))
 return target,curves
def tri(chain,lod,u,v,repeat):
 l=min(int(np.floor(max(0,lod))),len(chain)-1);t=np.clip(lod-l,0,1);r=min(l+1,len(chain)-1)
 a=sample(chain[l],u,v,repeat);b=sample(chain[r],u,v,repeat)
 return a+(b-a)*t,a,b,l,t
def bayer(n=8):
 a=np.array([[0]])
 while len(a)<n:a=np.block([[4*a,4*a+2],[4*a+3,4*a+1]])
 return (a+.5)/(n*n)
BAYER=bayer()
def render_case(base,cs,curves,kind,th,size,frames,aspect=1,mode_shift=None):
 repeat=kind!="irregular";reps=2 if repeat else 1;ang=.12;co=np.cos(ang);si=np.sin(ang);side=int(np.ceil(size*.76))+2
 Y,X=np.mgrid[-side:side+1,-side:side+1]
 lod=np.log2(N*reps/size)
 # Explicit modeled anisotropically filtered taps: minor axis LOD, equally spaced major axis samples.
 # Not a hardware implementation; ordinary trilinear comparator still matches candidate taps.
 nt=int(aspect)
 modes=["plain","native","area","threshold","nearest_area","dither_fixed","dither_temporal","a2c_raw","a2c_coverage","coverage_float","hashed_coverage","oracle_binary","oracle_a2c","a2c_dither4","a2c_dither8","a2c_dither8_temporal"]
 if "joint" in cs:modes.append("joint")
 per={m:[] for m in modes};refs=[]
 for fi in range(frames):
  shift=((fi*.7549)%1,(fi*.5698)%1)
  def local(px,py):
   x=co*(px+shift[0])+si*(py+shift[1]);y=-si*(px+shift[0])+co*(py+shift[1])
   return x/size+.5,y/(size/aspect)+.5
  u,v=local(X+.5,Y+.5);inside=(u>=0)&(u<1)&(v>=0)&(v<1);u,v=u*reps,v*reps
  ref=np.zeros(X.shape,float)
  for sy in range(8):
   for sx in range(8):
    uu,vv=local(X+(sx+.5)/8,Y+(sy+.5)/8);ok=(uu>=0)&(uu<1)&(vv>=0)&(vv<1)
    ref+=((sample(base,uu*reps,vv*reps,repeat)>=th)&ok)/64
  refs.append(ref)
  samples={}
  for m in ["plain","native","area","coverage"]+(["joint"] if "joint" in cs else []):
   C=cs[m];z=np.zeros_like(u);a=z.copy();b=z.copy()
   for i in range(nt):
    off=((i+.5)/nt-.5)*reps*aspect/size
    q,qa,qb,l,t=tri(C,lod,u,v+off,repeat);z+=q/nt;a+=qa/nt;b+=qb/nt
   samples[m]=(z,a,b,l,t)
  for m in ["plain","native","area"]+(["joint"] if "joint" in cs else []):per[m].append((samples[m][0]>=th)*inside)
  z,a,b,l,t=samples["area"];c=curves[min(l,len(curves)-1)]
  cutoff=np.interp(t,c.get("nodes",np.linspace(0,1,len(c["q"]))),c["q"]) if c["eligible"] else th
  # Deliberately evaluate isotropic LUT under explicit anisotropic negative control too.
  per["threshold"].append((z>=cutoff)*inside)
  per["nearest_area"].append(((a if t<.5 else b)>=th)*inside)
  d=BAYER[Y%8,X%8];d2=BAYER[(Y+3*fi)%8,(X+5*fi)%8]
  per["dither_fixed"].append(np.where(d<t,b>=th,a>=th)*inside)
  per["dither_temporal"].append(np.where(d2<t,b>=th,a>=th)*inside)
  # Ideal normalized coverage fractions of 8× MSAA alpha-to-coverage, not device mask patterns.
  raw=samples["plain"][0];cv=samples["coverage"][0]
  per["a2c_raw"].append(np.round(raw*8)/8*inside)
  per["a2c_coverage"].append(np.round(cv*8)/8*inside)
  per["coverage_float"].append(cv*inside)
  # Stochastic/ordered fractional sample-count rounding; no actual device sample mask claim.
  for ns,name,noise in [(4,"a2c_dither4",d),(8,"a2c_dither8",d),(8,"a2c_dither8_temporal",d2)]:
   scaled=cv*ns;lo=np.floor(scaled);cnt=lo+(noise<scaled-lo)
   per[name].append(cnt/ns*inside)
  # Stable screen-space hash Bernoulli comparison, not the full Wyman object-space scheme.
  with np.errstate(over="ignore"):
   h=(X.astype(np.uint32)*np.uint32(0x9e3779b1))^(Y.astype(np.uint32)*np.uint32(0x85ebca77))
   h=(h^(h>>np.uint32(16)))*np.uint32(0x7feb352d);h=(h^(h>>np.uint32(15)))*np.uint32(0x846ca68b);h=h^(h>>np.uint32(16))
  per["hashed_coverage"].append((cv>(h.astype(float)+.5)/2**32)*inside)
  # Information-oracle lower bound: among all binary images with K ones, select top K true coverages.
  K=int(np.round(ref.sum()));o=np.zeros(ref.size)
  if K>0:o[np.argpartition(ref.ravel(),ref.size-K)[-K:]]=1
  per["oracle_binary"].append(o.reshape(ref.shape))
  per["oracle_a2c"].append(np.round(ref*8)/8)
 R=np.array(refs);rr=R.sum()/frames;region=(R>0)&(R<1)
 out={}
 for m,seq in per.items():
  A=np.array(seq);E=A-R;D=np.diff(E,axis=0)
  out[m]=dict(ratio=float(A.sum()/max(R.sum(),1e-10)),rms=float(np.sqrt(np.mean(E*E))),edge_rms=float(np.sqrt(np.mean(E[region]**2))) if region.any() else 0.,temporal=float(np.sqrt(np.mean(D*D))) if len(D) else 0.,frame_area_std=float(np.std(A.sum((1,2)))/max(rr,1e-10)),peak=float(abs(E).max()))
 return out
def run(kind,th=.5,frames=8):
 repeat=kind!="irregular";base=source(kind);cs=chains(base,th,repeat);target,curves=fit_lut(base,cs["area"],th,repeat)
 out=dict(kind=kind,threshold=th,target=target,mips={k:[{"size":len(a),"area8":area8(a,th),"min":int(a.min()),"max":int(a.max())} for a in seq] for k,seq in cs.items()},curves=curves,render={})
 for size in TS:
  out["render"][str(size)]=render_case(base,cs,curves,kind,th,size,frames)
 # Same major/minor geometry and explicit model, not true hardware anisotropy.
 out["aniso"]={str(size):render_case(base,cs,curves,kind,th,size,frames,4) for size in [67.2,33.6,24]}
 return out
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("kind");p.add_argument("--threshold",type=float,default=.5);p.add_argument("--frames",type=int,default=8);a=p.parse_args();print(json.dumps(run(a.kind,a.threshold,a.frames),indent=2))
