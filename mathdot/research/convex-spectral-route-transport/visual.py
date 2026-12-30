from spectral import *

import io,base64
from PIL import Image,ImageDraw
sh=SHAPES['cutgem'];N,b,*_=sh;sz=84
D=norm(np.array([.16,-.2,-1.]));Ex=norm(np.cross(D,[0,1,0]));Ey=np.cross(Ex,D)
wave=np.linspace(.4,.7,25);ns=sf11(wave);outputs=np.full((3,sz,sz,3),.03);incomplete=0;hits=0
for j in range(sz):
 for i in range(sz):
  origin=-D*3 + Ex*((i-(sz-1)/2)/(sz*.48)) + Ey*(((sz-1)/2-j)/(sz*.48))
  h=b-N@origin;v=N@D
  lo=np.divide(h,v,out=np.full(len(N),-np.inf),where=v< -1e-12);hi=np.divide(h,v,out=np.full(len(N),np.inf),where=v>1e-12)
  f=int(np.argmax(lo));t=lo[f]
  if t<=0 or t>=hi.min():continue
  x=origin+t*D;U=-N[f];svec=D-(D@U)*U;s=np.linalg.norm(svec);W=norm(svec) if s>1e-12 else Ex
  rays=[trace(N,b,x,f,U,W,s,n) for n in ns];hits+=1
  if any(not r[1] for r in rays):incomplete+=1;continue # mark all panels with same background, nonresolved not black transmission claim
  reflected=D-2*(D@N[f])*N[f]
  def radiance(z,l,n):
   Fe=fresnel(1,n,np.sqrt(max(0,1-s*s)),np.sqrt(max(0,1-(s/n)**2)))
   return signal(z,l,True)+Fe*spectral_env(reflected,l,True)
  ref=rgb([radiance(z,l,n) for z,l,n in zip(rays,wave,ns)],wave)
  m=rays[len(rays)//2];mono=rgb([radiance(m,l,ns[len(rays)//2]) for l in wave],wave)
  three=np.array([radiance(trace(N,b,x,f,U,W,s,sf11(l)),l,sf11(l)) for l in [.61,.545,.455]])
  outputs[:,j,i]=[mono,three,ref]
img=Image.new('RGB',(3*sz,sz+35),(25,26,29));dr=ImageDraw.Draw(img)
for k,name in enumerate(['Single IOR','Three bands','25 wavelength']):
 q=np.maximum(0,outputs[k]);q=(q/(1+q))**(1/2.2);arr=np.uint8(np.clip(255*q,0,255));tile=Image.fromarray(arr).resize((2*sz,2*sz))
# larger nearest upsample for readability
img=Image.new('RGB',(6*sz,2*sz+37),(25,26,29));dr=ImageDraw.Draw(img)
for k,name in enumerate(['Single IOR','3 channel wavelengths','25 wavelength reference']):
 q=np.maximum(0,outputs[k]);q=(q/(1+q))**(1/2.2);arr=np.uint8(np.clip(255*q,0,255));tile=Image.fromarray(arr).resize((2*sz,2*sz),Image.Resampling.NEAREST);img.paste(tile,(k*2*sz,22));dr.text((k*2*sz+4,5),name,fill='white')
dr.text((4,2*sz+24),'Synthetic SF11 dispersion, authored absorption, main transmitted/TIR branch only',fill='white')
buf=io.BytesIO();img.save(buf,format='PNG',optimize=True);print(base64.b64encode(buf.getvalue()).decode());print('hits',hits,'missing all panels',incomplete)
