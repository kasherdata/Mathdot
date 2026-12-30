import numpy as np,json
import baked as B
M=B.M;R=B.R;N=128;HERE=B.HERE
def precomp(h,cap):
 s=len(h);k=np.fft.fftfreq(s)*2*np.pi;ky,kx=np.meshgrid(k,k,indexing='ij');sx=np.sin(kx);sy=np.sin(ky);den=sx*sx+sy*sy
 gain=np.minimum(cap,(sx*kx+sy*ky)/np.maximum(den,1e-18));gain=np.maximum(0,gain);gain[0,0]=1
 return np.fft.ifft2(np.fft.fft2(h)*gain).real
def height_mips(h,fmt):
 scale=max(abs(h).max(),1e-12);scale=float(np.float16(scale));payload=0;levels=[];a=h
 while True:
  if fmt=='R16F':
   D=a.astype(np.float16).astype(float);payload+=a.size*2
  else:
   D=(np.rint(np.clip(a/scale*.5+.5,0,1)*255).astype(np.uint8)/255*2-1)*scale;payload+=a.size
  levels.append(D-float(D.mean()))
  if len(a)==1:break
  a=B.mip(a[:,:,None])[:,:,0]
 # Per-level zero-mean metadata 2 B each rounded; actual correction in this CPU
 # model uses exact mean, later shader float/half mean must be validated.
 return levels,payload+16+4*len(levels)
def cat_weights(t):
 w=np.stack((-.5*t+t*t-.5*t**3,1-2.5*t*t+1.5*t**3,.5*t+2*t*t-1.5*t**3,-.5*t*t+.5*t**3),-1)
 d=np.stack((-.5+2*t-1.5*t*t,-5*t+4.5*t*t,.5+4*t-4.5*t*t,-t+1.5*t*t),-1)
 return w,d
def cubic(a,p,level=0):
 s=len(a);P=(p+.5)/2**level-.5;i=np.floor(P).astype(int);f=P-i
 wx,dx=cat_weights(f[:,0]);wy,dy=cat_weights(f[:,1]);h=np.zeros(len(p));gx=np.zeros(len(p));gy=np.zeros(len(p))
 for y in range(4):
  for x in range(4):
   z=a[(i[:,1]+y-1)%s,(i[:,0]+x-1)%s];h+=wx[:,x]*wy[:,y]*z;gx+=dx[:,x]*wy[:,y]*z/2**level;gy+=wx[:,x]*dy[:,y]*z/2**level
 return np.stack((h,gx,gy),-1)
def cubic_mips(H,p,lod):
 lod=np.clip(lod,0,len(H)-1);i=np.floor(lod).astype(int);f=lod-i;out=np.zeros((len(p),3))
 for j in range(len(H)):
  q=i==j
  if q.any():out[q]=cubic(H[j],p[q],j)*(1-f[q,None])+cubic(H[min(j+1,len(H)-1)],p[q],min(j+1,len(H)-1))*f[q,None]
 return out
def blend_exact(T,H,coords,C,W,seed=631,lod=None):
 shape=coords.shape[:-1];p=coords.reshape(-1,2);s=len(T['mips'][0]);q,qx,qy,offset=B.blend_plan(p,C,W,seed,s);D=T['mips'][0].shape[-1];out=np.zeros((len(p),D));slope=np.zeros((len(p),2));height=np.zeros(len(p))
 if lod is None:lod=np.zeros(len(p))
 for j in range(4):
  active=(q[:,j]!=0)|(qx[:,j]!=0)|(qy[:,j]!=0)
  if not active.any():continue
  a=p[active]+offset[j][active];z=B.sample_mips(T['mips'],a,lod[active]);g=cubic_mips(H,a,lod[active]);out[active]+=q[active,j,None]*z;height[active]+=q[active,j]*g[:,0]
  slope[active]+=q[active,j,None]*g[:,1:3]+np.stack((qx[active,j],qy[active,j]),-1)*g[:,0,None]
 F=B.unpack_shape(out,T['matrix']);F[:,5:7]=slope;F[:,7]=height
 return F.reshape(shape+(8,))
def exact_gradient_guard(T,H,C,W):
 rng=np.random.default_rng(930);p=rng.uniform(-32,256,(4096,2));p[:64,0]=(np.arange(64)%8)*C;p[64:128,1]=(np.arange(64)%8)*C
 F=blend_exact(T,H,p,C,W);err=0.;rel=0.
 for j in [0,1]:
  d=np.zeros(2);d[j]=1e-4;g=(blend_exact(T,H,p+d,C,W)[:,7]-blend_exact(T,H,p-d,C,W)[:,7])/(2e-4);e=g-F[:,5+j];err=max(err,float(abs(e).max()));rel=max(rel,float(np.sqrt(np.mean(e*e))/max(np.sqrt(np.mean(g*g)),1e-12)))
 return {'point_queries':8192,'gradient_FD_max':err,'gradient_relative_RMSE':rel}
def evaluate(asset,A,old,nativeold):
 D=[M.residual(A[y:y+N,x:x+N]) for x,y in [(0,0),(512,0),(0,512),(512,512)]];F,_=B.spectral_field(D,32,count=128);T=B.tile_codec(F,4,True);C=32;W=8
 models={}
 for cap in [1,2,4]:
  # cap1 is unmodified h (precomp gains <=1? use exact original).
  h=F[:,:,7] if cap==1 else precomp(F[:,:,7],cap)
  for fmt in ['R8','R16F']:
   H,b=height_mips(h,fmt);key=f'{fmt}-gain{cap}';models[key]=(H,b)
 out={'models':{k:{'height_bytes':b,**exact_gradient_guard(T,H,C,W)} for k,(H,b) in models.items()},'heldout':{}}
 for i,(x,y) in enumerate([(256,256),(768,768)]):
  source=A[y:y+N,x:x+N];native=[R.astc(q,6,True) for q in R.chain(source)[2:]];base=R.resize(native[0][0],N);y0,x0=np.mgrid[:N,:N];xy=np.stack((x0,y0),-1);res={}
  for k,(H,b) in models.items():
   field=blend_exact(T,H,xy,C,W,631+i);Q=M.compose(base,field[:,:,:7]);d=M.desc_error(M.descriptors(M.residual(source)),M.descriptors(M.features(Q)-M.features(base)));m=M.feature_stats(source,Q);m.update(M.sampled_metrics(source,Q));m['detail_stats']=d;m['bytes']=sum(z[1] for z in native)+T['bytes']+b
   g=B.gate(asset,old['train_diagnostics'],old['heldout'][str(i)],m,nativeold[str(i)]['low-direct-native']);m['gate_pass']=all(g.values());m['gate_failed']=[k for k,v in g.items() if not v];res[k]=m
  out['heldout'][str(i)]=res
 return out
if __name__=='__main__':
 old={};native={}
 for f in ['corrected-wood','corrected-fabric','corrected-rock-ood']:
  for l in (HERE/(f+'.txt')).read_text().splitlines():
   if l.startswith('ROW='):old.update(json.loads(l[4:]))
 for l in (HERE/'native-mips.txt').read_text().splitlines():
  if l.startswith('ROW='):native.update(json.loads(l[4:]))
 out={}
 for a in ['wood_floor','fabric_leather_01','rock_04']:
  A=R.public(a);r=evaluate(a,A,old[a],native[a]);out[a]=r;print(a,[(k,[v[k]['gate_failed'] for v in r['heldout'].values()]) for k in r['models']],flush=True);print('ROW='+json.dumps({a:r}),flush=True)
 print('RESULTS='+json.dumps(out))
