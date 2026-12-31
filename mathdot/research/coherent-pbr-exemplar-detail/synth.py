from pathlib import Path
import numpy as np
from scipy.ndimage import zoom
from PIL import Image,ImageDraw,ImageFont
import json,time,hashlib,sys,math
ROOT=Path(__file__).parent
S=4;N=256;P=32;STEP=16
def srgb_decode(v):v=np.asarray(v,float);return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def srgb_encode(v):v=np.clip(v,0,1);return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
def down(a,s=S):
 h,w,c=a.shape;assert h%s==0 and w%s==0;return a.reshape(h//s,s,w//s,s,c).mean((1,3))
def up(a,s=S):
 return zoom(a,(s,s,1),order=3,mode='grid-wrap',grid_mode=True,prefilter=True)
def cells(a,s):
 h,w,c=a.shape;return a.reshape(h//s,s,w//s,s,c).transpose(0,2,1,3,4).copy()
def uncells(a):
 h,w,s,_,c=a.shape;return a.transpose(0,2,1,3,4).reshape(h*s,w*s,c)
def bump(s,smooth=True):
 # Sample a tensor C1 polynomial bubble with zero analytic value and derivative at cell edges.
 # This is a discrete sampled correction, not a guarantee the exported bilinear texture is C1.
 if not smooth:return np.ones((s,s))
 t=(np.arange(s)+.5)/s;v=16*t*t*(1-t)*(1-t);w=v[:,None]*v[None,:];return w/w.mean()
def zero(a,s=S,smooth=True):
 c=cells(a,s);w=bump(s,smooth)[None,None,:,:,None];return uncells(c-c.mean((2,3),keepdims=True)*w)
def project(a,lo,s=S,smooth=True):
 # Bump-weighted coarse mean correction, exact bounded additive projection for color/rough.
 # Prior hard mean subtraction can add macro-grid seams; retain it as comparison.
 c=cells(a,s);t=lo[:,:,None,None,:];w=bump(s,smooth)[None,None,:,:];c+=(t-c.mean((2,3),keepdims=True))*w[...,None]
 for ch in [0,1,2,5]:
  x=c[...,ch];target=lo[...,ch];assert np.all((target>=0)&(target<=1))
  l=np.min(-x/w,axis=(2,3))-1.;r=np.max((1-x)/w,axis=(2,3))+1.
  for _ in range(42):
   m=(l+r)*.5;v=np.clip(x+m[:,:,None,None]*w,0,1).mean((2,3));q=v<target;l=np.where(q,m,l);r=np.where(q,r,m)
  c[...,ch]=np.clip(x+(l+r)[:,:,None,None]*.5*w,0,1)
 b=uncells(c);assert np.max(np.abs(down(b,s)-lo))<2e-8
 return b
def base(a,s=S):return project(up(a,s),a,s)
def normal_from_slope(s):
 v=np.concatenate((-s[...,:1],s[...,1:2],np.ones(s.shape[:-1]+(1,))),axis=-1);return v/np.linalg.norm(v,axis=-1,keepdims=True)
def src_load(name,meta):
 p=ROOT/'public'/name;imgs={}
 for k,m in meta.items():
  q=p/(k+'.'+m['format']);b=q.read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256']
  im=Image.open(q)
  if k=='Rough':
   v=np.asarray(im);v=v[:,:,0] if v.ndim==3 else v
   vmax=65535 if v.dtype==np.uint16 or int(v.max())>255 else 255
   imgs[k]=v.astype(float)/vmax
  else:imgs[k]=np.asarray(im.convert('RGB'),float)/255.
 assert len({x.shape[:2] for x in imgs.values()})==1
 a=srgb_decode(imgs['Diffuse']);n=imgs['nor_gl']*2-1;n/=np.maximum(1e-12,np.linalg.norm(n,axis=-1,keepdims=True))
 # OpenGL tangent normal +y maps to image -v; image slope x=-nx/z, y=+ny/z.
 z=n[:,:,2];den=np.maximum(z,.05);sl=np.stack((-n[:,:,0]/den,n[:,:,1]/den),-1)
 r=imgs['Rough'][...,None];F=np.concatenate((a,sl,r),-1)
 return F,{'shape':list(F.shape),'source_near_horizon_fraction':float(np.mean(z<.05)),'roughness_range':[float(r.min()),float(r.max())]}
def bands(F):
 lo=down(F,4);b=base(lo,4);mid=base(down(F,2),2)
 m=zero(mid-b,4);f=zero(F-mid,2)
 # Since b and mid share exact coarse mean, this is the actual multi-scale residual up to numerical tolerance.
 assert np.max(np.abs((m+f)-(F-b)))<1e-7
 return lo,b,m,f
def desc(z,scale,mu):
 # Spatially aligned low-frequency patch features: 4x4 coarse constituent cell means,
 # separate mean and gradient statistics, all channels jointly normalized.
 v=(z-mu)/scale;small=v.reshape(4,2,4,2,6).mean((1,3))
 g1=np.diff(v,axis=1);g2=np.diff(v,axis=0)
 return np.concatenate((small.ravel(),2*v.mean((0,1)),np.sqrt(np.mean(g1*g1,axis=(0,1))),np.sqrt(np.mean(g2*g2,axis=(0,1)))))
def library(F):
 lo,b,m,f=bands(F);r=m+f;scale=np.maximum(lo.std((0,1)),np.array([.008,.008,.008,.035,.035,.015]));mu=lo.mean((0,1));rs=np.maximum(np.sqrt(np.mean(r*r,axis=(0,1))),1e-5)
 ps=[];ms=[];fs=[];ds=[];coords=[]
 for y in range(0,len(F)-P+1,STEP):
  for x in range(0,len(F)-P+1,STEP):
   ps.append(r[y:y+P,x:x+P]);ms.append(m[y:y+P,x:x+P]);fs.append(f[y:y+P,x:x+P]);ds.append(desc(lo[y//S:y//S+P//S,x//S:x//S+P//S],scale,mu));coords.append((x,y))
 return {'total':np.array(ps,np.float32),'mid':np.array(ms,np.float32),'fine':np.array(fs,np.float32),'desc':np.array(ds,np.float32),'coords':coords,'scale':scale,'mu':mu,'rs':rs,'mid_rms':np.sqrt(np.mean(m*m,axis=(0,1))),'fine_rms':np.sqrt(np.mean(f*f,axis=(0,1))),'total_rms':np.sqrt(np.mean(r*r,axis=(0,1))),'train_residual':r}
def rms(a):return np.sqrt(np.mean(a*a,axis=(0,1)))
def fit(a,target,period,smooth=True):
 a=zero(a,period,smooth);std=rms(a);gain=np.clip(target/np.maximum(std,1e-8),.65,1.5);return a*gain,gain
def quilt(lib,lo,n,conditioned,seed,multiscale=True,smooth=True):
 rng=np.random.default_rng(seed);W=np.sin(np.pi*(np.arange(P)+.5)/P)**2;W=W[:,None]*W[None,:];w=W[...,None]
 accum=np.zeros((n,n,6));am=accum.copy();af=accum.copy();weight=np.zeros((n,n));w2=weight.copy();used=np.zeros(len(lib['desc']),np.int32);picks=[];desc_errors=[]
 for y in range(0,n,STEP):
  for x in range(0,n,STEP):
   iy=(np.arange(y,y+P)%n);ix=(np.arange(x,x+P)%n);iy0=(np.arange(y//S,y//S+P//S)%len(lo));ix0=(np.arange(x//S,x//S+P//S)%len(lo))
   wd=weight[np.ix_(iy,ix)];existing=accum[np.ix_(iy,ix)]/np.maximum(wd[...,None],1e-12);mask=wd>.015
   td=desc(lo[np.ix_(iy0,ix0)],lib['scale'],lib['mu']);dd=np.mean((lib['desc']-td)**2,axis=1)
   idx=np.argsort(dd)[:24] if conditioned else rng.choice(len(dd),size=min(24,len(dd)),replace=False)
   cand=lib['total'][idx]
   if np.any(mask):err=np.mean(((cand[:,mask]-existing[mask])/lib['rs'])**2,axis=(1,2))
   else:err=np.zeros(len(idx))
   score=err+(.4*dd[idx] if conditioned else 0)+.025*used[idx]
   k=int(idx[np.argmin(score)]);used[k]+=1;picks.append({'output':[x,y],'source':lib['coords'][k]});desc_errors.append(float(dd[k]))
   a=np.ix_(iy,ix);accum[a]+=w*lib['total'][k];am[a]+=w*lib['mid'][k];af[a]+=w*lib['fine'][k];weight[a]+=W;w2[a]+=W*W
 assert weight.min()>0
 # Smooth blend with capped variance restoration; same weights across all channels and bands.
 blend=weight/np.maximum(np.sqrt(w2),1e-12);gain=np.minimum(blend,1.5)
 if multiscale:
  m,gm=fit(am/weight[...,None]*gain[...,None],lib['mid_rms'],4,smooth);f,gf=fit(af/weight[...,None]*gain[...,None],lib['fine_rms'],2,smooth);r=m+f
 else:r,g=fit(accum/weight[...,None]*gain[...,None],lib['total_rms'],4,smooth);gm=gf=g
 return zero(r,4,smooth),{'picks':picks,'unique_patches':int(np.count_nonzero(used)),'mean_descriptor_error':float(np.mean(desc_errors)),'mid_gain':gm.tolist(),'fine_gain':gf.tolist(),'blend_gain_range':[float(gain.min()),float(gain.max())]}
def grad_project(sl):
 n=len(sl);k=np.fft.fftfreq(n);dx=(np.exp(2j*np.pi*k)-1)[None,:];dy=(np.exp(2j*np.pi*k)-1)[:,None];d=np.abs(dx)**2+np.abs(dy)**2
 sx=np.fft.fft2(sl[:,:,0]);sy=np.fft.fft2(sl[:,:,1]);h=np.zeros_like(sx);ok=d>1e-14;h[ok]=(np.conj(dx)*sx+np.conj(dy)*sy)[ok]/d[ok]
 return np.stack((np.fft.ifft2(dx*h).real,np.fft.ifft2(dy*h).real),-1)
def curl(sl):return np.roll(sl[:,:,1],-1,1)-sl[:,:,1]-(np.roll(sl[:,:,0],-1,0)-sl[:,:,0])
def integrable(r):
 # Alternating orthogonal projections onto periodic gradient and cell-zero-mean subspaces.
 x=r[:,:,3:5].copy();initial=x.copy();rows=[]
 for k in range(64):
  x=zero(grad_project(x),4,False)
  if k in [0,7,31,63]:rows.append({'iter':k+1,'curl_rms':float(np.sqrt(np.mean(curl(x)**2))),'coarse_mean_max':float(np.max(np.abs(down(x,4))))})
 q=r.copy();q[:,:,3:5]=x
 return q,{'before_curl_rms':float(np.sqrt(np.mean(curl(initial)**2))),'iterations':rows,'slope_energy_ratio':float(np.linalg.norm(x)/max(np.linalg.norm(initial),1e-12))}
def audit():
 rng=np.random.default_rng(17);a=rng.random((8,8,6));a[:,:,3:5]=rng.normal(size=(8,8,2));lo=down(a);b=project(rng.normal(size=a.shape),lo)
 assert np.max(np.abs(down(b)-lo))<2e-8 and np.min(b[:,:,[0,1,2,5]])>=0 and np.max(b[:,:,[0,1,2,5]])<=1
 h=rng.normal(size=(16,16));g=np.stack((np.roll(h,-1,1)-h,np.roll(h,-1,0)-h),-1);err=float(np.max(np.abs(grad_project(g)-g)));assert err<1e-11
 return {'bounded_projection_max_abs':float(np.max(np.abs(down(b)-lo))),'periodic_gradient_projection_max_abs':err}
def seam_ratio(a,period):
 if a.ndim==2:a=a[...,None]
 d=np.linalg.norm(np.diff(a,axis=1),axis=-1);dy=np.linalg.norm(np.diff(a,axis=0),axis=-1);ids=np.arange(1,len(a))%period==0
 return float((d[:,ids].mean()+dy[ids,:].mean())/max(d[:,~ids].mean()+dy[~ids,:].mean(),1e-10))
def feature_stats(F,b,reference):
 r=F-b;ref=reference-b;std=rms(r);rst=rms(ref)
 lum=lambda x:x@np.array([.2126,.7152,.0722])
 Y=lum(r[:,:,:3]);refY=lum(ref[:,:,:3]);sl=r[:,:,3:5];rf=ref[:,:,3:5]
 def ss(x):
  f=np.fft.fft2(x);pow=np.abs(f)**2/(len(x)**4);k=np.fft.fftfreq(len(x));Y,X=np.meshgrid(k,k,indexing='ij');rho=np.sqrt(X*X+Y*Y);return [float(pow[(rho>=a)&(rho<b)].sum()) for a,b in [(0,.08),(.08,.18),(.18,.32),(.32,.71)]]
 def corr(y,s,r):
  z=np.stack((y,np.linalg.norm(s,axis=-1),r),-1).reshape(-1,3);return np.corrcoef(z,rowvar=False)
 def rep(x,shift):
  x=x-x.mean();return float(np.mean(x*np.roll(x,shift,axis=1))/max(np.mean(x*x),1e-15)),float(np.mean(x*np.roll(x,shift,axis=0))/max(np.mean(x*x),1e-15))
 d=np.linalg.norm(np.diff(r,axis=1),axis=-1);dy=np.linalg.norm(np.diff(r,axis=0),axis=-1);ids=np.arange(1,N)%STEP==0
 seam=float((d[:,ids].mean()+dy[ids,:].mean())/max(d[:,~ids].mean()+dy[~ids,:].mean(),1e-10))
 a=normal_from_slope(F[:,:,3:5]);c=normal_from_slope(reference[:,:,3:5]);nang=np.degrees(np.arccos(np.clip(np.sum(a*c,axis=-1),-1,1)))
 return {'coarse_mean_error':float(np.max(np.abs(down(F)-down(reference)))),'residual_rms':std.tolist(),'reference_residual_rms':rst.tolist(),'rms_ratio':(std/np.maximum(rst,1e-8)).tolist(),'luminance_spectrum':ss(Y),'reference_luminance_spectrum':ss(refY),'slope_spectrum':[ss(sl[:,:,0]),ss(sl[:,:,1])],'reference_slope_spectrum':[ss(rf[:,:,0]),ss(rf[:,:,1])],'cross_channel_corr':corr(Y,sl,r[:,:,5]).tolist(),'reference_cross_channel_corr':corr(refY,rf,ref[:,:,5]).tolist(),'repeat_corr_64':rep(Y,64),'reference_repeat_corr_64':rep(refY,64),'patch_boundary_gradient_ratio':seam,'macro_seam_ratio_luma':seam_ratio(Y,4),'macro_seam_ratio_slope':seam_ratio(sl,4),'reference_macro_seam_ratio_luma':seam_ratio(refY,4),'reference_macro_seam_ratio_slope':seam_ratio(rf,4),'patch_seam_ratio_luma':seam_ratio(Y,STEP),'patch_seam_ratio_slope':seam_ratio(sl,STEP),'residual_curl_rms':float(np.sqrt(np.mean(curl(sl)**2))),'reference_residual_curl_rms':float(np.sqrt(np.mean(curl(rf)**2))),'pixel_albedo_rms_to_true':float(np.sqrt(np.mean((F[:,:,:3]-reference[:,:,:3])**2))),'pixel_rough_rms_to_true':float(np.sqrt(np.mean((F[:,:,5]-reference[:,:,5])**2))),'normal_rms_deg_to_true':float(np.sqrt(np.mean(nang*nang)))}
def native(F):
 n=normal_from_slope(F[:,:,3:5]);a=np.rint(srgb_encode(F[:,:,:3])*255).astype(np.uint8);nm=np.rint((n*.5+.5)*255).astype(np.uint8);r=np.rint(np.clip(F[:,:,5],0,1)*255).astype(np.uint8)
 return a,nm,r
def tex_chain(F):
 a,n,r=native(F);v=np.concatenate((srgb_decode(a/255.),n[:,:,:2]/127.5-1,r[...,None]/255.),-1);out=[v]
 while len(v)>1:v=down(v,2);out.append(v)
 return out
def sample(a,u,v):
 n=len(a);x=u*n-.5;y=v*n-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);fx=(x-ix)[...,None];fy=(y-iy)[...,None]
 return (1-fy)*((1-fx)*a[iy%n,ix%n]+fx*a[iy%n,(ix+1)%n])+fy*((1-fx)*a[(iy+1)%n,ix%n]+fx*a[(iy+1)%n,(ix+1)%n])
def tri(ch,u,v,l):
 l=float(np.clip(l,0,len(ch)-1));i=int(l);return (1-l+i)*sample(ch[i],u,v)+(l-i)*sample(ch[min(i+1,len(ch)-1)],u,v)
def render(ch,view,phase=0,side=256):
 # Actual CPU shaded material sample on a plane under shared fixed camera/light, NOT a GPU screenshot.
 theta=np.deg2rad(8 if view=='close' else (55 if view=='grazing' else 63));extent=.66 if view=='close' else (.48 if view=='grazing' else 1.15)
 if view=='distant':theta+=phase*.003
 y,x=np.mgrid[:side,:side];u=(x+.5)/side*extent+.5-extent/2+phase*.37/N;ve=extent/max(np.cos(theta),.1);v=(y+.5)/side*ve+.5-ve/2+phase*.23/N
 du=extent/side;dv=ve/side;lod=max(0.,math.log2(max(1e-9,min(du,dv)*N)));taps=4 if view!='close' else 1
 tex=sum(tri(ch,u,v+o*dv,lod) for o in (np.arange(taps)+.5)/taps-.5)/taps
 albedo=tex[:,:,:3];xy=tex[:,:,3:5];z=np.sqrt(np.maximum(0,1-np.sum(xy*xy,axis=-1,keepdims=True)));nn=np.concatenate((xy,z),-1);nn/=np.maximum(1e-8,np.linalg.norm(nn,axis=-1,keepdims=True));rough=np.clip(tex[:,:,5],.08,1)
 V=np.array([0,-np.sin(theta),np.cos(theta)]);baseL=np.array([-.55,-.26,.79]) if view=='close' else np.array([.64,-.57,.28]);baseL/=np.linalg.norm(baseL)
 c=albedo*.17;nv=np.maximum(nn@V,1e-5);a2=rough**4;F0=.04
 for off in [-.12,0,.12]:
  L=baseL+np.array([off,-off*.4,0]);L/=np.linalg.norm(L);H=L+V;H/=np.linalg.norm(H)
  nl=np.maximum(nn@L,0);nh=np.maximum(nn@H,0);vh=max(float(V@H),0);D=a2/(np.pi*np.maximum(1e-8,nh*nh*(a2-1)+1)**2)
  # Smith GGX correlated visibility (dielectric). No self-shadow or geometry.
  vis=.5/np.maximum(1e-6,nl*np.sqrt(nv*nv*(1-a2)+a2)+nv*np.sqrt(nl*nl*(1-a2)+a2));f=F0+(1-F0)*(1-vh)**5
  term=2.5/3*(albedo*(1-F0)/np.pi+(D*vis*f)[...,None])*nl[...,None];c+=term
 return c
def display(x):return np.rint(srgb_encode(np.clip(x/(1+x),0,1))*255).astype(np.uint8)
def render_stats(a,b):
 l=lambda x:x@np.array([.2126,.7152,.0722])
 x=l(a);y=l(b);dx=np.diff(x,axis=1);dy=np.diff(x,axis=0);rx=np.diff(y,axis=1);ry=np.diff(y,axis=0)
 return {'pixel_rms_linear':float(np.sqrt(np.mean((a-b)**2))),'edge_rms':float(np.sqrt((np.mean(dx*dx)+np.mean(dy*dy))*.5)),'reference_edge_rms':float(np.sqrt((np.mean(rx*rx)+np.mean(ry*ry))*.5)),'luma_p05_p50_p95':np.percentile(x,[5,50,95]).tolist(),'reference_luma_p05_p50_p95':np.percentile(y,[5,50,95]).tolist()}
def sheet(rows,labels,path,title,row_labels):
 pad=28;side=256;W=len(labels)*side;H=40+len(rows)*(side+pad);out=Image.new('RGB',(W,H),(24,27,31));d=ImageDraw.Draw(out)
 try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
 except OSError:font=bold=ImageFont.load_default()
 d.text((12,7),title,fill=(242,242,242),font=bold)
 for i,row in enumerate(rows):
  for j,img in enumerate(row):
   out.paste(Image.fromarray(img).resize((side,side),Image.Resampling.LANCZOS),(j*side,40+i*(side+pad)))
   d.text((j*side+7,40+i*(side+pad)+side+4),labels[j]+" / "+row_labels[i],fill=(240,240,240),font=font)
 out.save(path,quality=88,subsampling=1)
def save_maps(out,name,F):
 a,n,r=native(F);p=out/name;p.mkdir(exist_ok=True)
 Image.fromarray(a).save(p/'albedo.png');Image.fromarray(n).save(p/'normal-gl.png');Image.fromarray(r).save(p/'roughness.png')
def run(name,meta):
 st=time.time();F,src=src_load(name,meta)
 if min(F.shape[:2])<1664:raise RuntimeError('Expected 2K source')
 train=F[128:640,128:640].copy();ref=F[1408:1664,1408:1664].copy();assert train.shape==(512,512,6) and ref.shape==(N,N,6)
 lo,b,rm,rf=bands(ref);lib=library(train);low=up(lo,4);low[:,:,[0,1,2,5]]=np.clip(low[:,:,[0,1,2,5]],0,1)
 # Strong native tiled detail: periodic seamless 64x64 multiscale example quilt, same channel indices, repeat and training variance match.
 tilelo=down(train)[8:24,8:24];tr,ti=quilt(lib,tilelo,64,False,1181);tr=np.tile(tr,(4,4,1));tr,g=fit(tr,lib['total_rms'],4)
 ur,ui=quilt(lib,lo,N,False,1917);cr,ci=quilt(lib,lo,N,True,1917);hr,hi=quilt(lib,lo,N,True,1917,smooth=False);pr,pi=integrable(cr)
 Fs={'reference':ref,'upsample':low,'detail_tile':project(b+tr,lo),'unconditioned_quilt':project(b+ur,lo),'conditioned_hard':project(b+hr,lo,smooth=False),'conditioned_multiscale':project(b+cr,lo),'integrable_residual':project(b+pr,lo)}
 for key,Fx in Fs.items():
  assert np.isfinite(Fx).all()
 out=ROOT/'results'/name;out.mkdir(parents=True,exist_ok=True)
 ch={k:tex_chain(v) for k,v in Fs.items()};looks={k:{v:render(ch[k],v,0) for v in ['close','grazing','distant']} for k in Fs}
 labels=['Known high-res','Coarse bicubic','Seamless detail tile','Unconditioned quilt','Hard macro PBR','Smooth macro PBR','Projected slopes']
 order=list(Fs)
 sheet([[display(looks[k][v]) for k in order] for v in ['close','grazing']],labels,out/'look.jpg',name+' | matched CPU dielectric PBR shading (actual CC0 source, synthesized detail)',['close','grazing'])
 # Map sheet: albedo and normals, visually inspect aligned high-frequency changes.
 a=[native(Fs[k]) for k in order];sheet([[z[0] for z in a],[z[1] for z in a]],labels,out/'maps.jpg',name+' | albedo (top), tangent normal (bottom)',['albedo','normal'])
 # Motion frames of grazing, same two phases, actual deterministic CPU material sampling.
 motion={}
 for k in Fs:
  f0=looks[k]['grazing'];f1=render(ch[k],'grazing',1);f2=render(ch[k],'distant',1)
  a0=looks['reference']['grazing'];a1=render(ch['reference'],'grazing',1);b0=looks['reference']['distant'];b1=render(ch['reference'],'distant',1)
  motion[k]={'grazing_temporal_rms':float(np.sqrt(np.mean((f1-f0)**2))),'reference_grazing_temporal_rms':float(np.sqrt(np.mean((a1-a0)**2))),'grazing_temporal_error_to_true':float(np.sqrt(np.mean(((f1-f0)-(a1-a0))**2))),'distant_temporal_rms':float(np.sqrt(np.mean((f2-looks[k]['distant'])**2))),'reference_distant_temporal_rms':float(np.sqrt(np.mean((b1-b0)**2)))}
 sheet([[display(looks[k]['grazing']) for k in order],[display(render(ch[k],'grazing',1)) for k in order]],labels,out/'motion.jpg',name+' | same grazing view, phase 0 and +0.37/+0.23 texels',['phase 0','phase 1'])
 for k in ['reference','conditioned_multiscale','integrable_residual']:save_maps(out,k,Fs[k])
 rec={'source':src,'training_crop':[128,128,512,512],'heldout_crop':[1408,1408,N,N],'low_size':64,'library_size':len(lib['desc']),'tile':ti,'unconditioned':ui,'conditioned':ci,'conditioned_hard':hi,'integrable':pi,'metrics':{k:feature_stats(v,b,ref) for k,v in Fs.items()},'render':{k:{v:render_stats(looks[k][v],looks['reference'][v]) for v in looks[k]} for k in Fs},'motion':motion,'seconds':time.time()-st}
 # Correlation on zero-detail maps may produce NaN; emit JSON null rather than nonportable NaN.
 def clean(v):
  if isinstance(v,float) and not math.isfinite(v):return None
  if isinstance(v,list):return [clean(x) for x in v]
  if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
  return v
 rec=clean(rec);(out/'results.json').write_text(json.dumps(rec,indent=2,allow_nan=False))
 print(name,'seconds',round(rec['seconds'],2),'source',src,'residual slope ratios',[(k,rec['metrics'][k]['rms_ratio'][3:5],rec['render'][k]['grazing']['edge_rms']) for k in Fs],flush=True)
if __name__=='__main__':
 meta=json.loads((ROOT/'sources.json').read_text());(ROOT/'math-audit.json').write_text(json.dumps(audit(),indent=2))
 for k,v in meta.items():
  if len(sys.argv)==1 or k==sys.argv[1]:run(k,v)
