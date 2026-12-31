"""Independent direct base texel area expansion, and procedural texture visual strips."""
from generate import *
from PIL import Image,ImageDraw
import io,base64
def direct_weight(uv,lod):
 # Expand each bilinear tap at each mip into its complete base box, independent of mip build.
 W=np.zeros((SIZE,SIZE));k=int(np.floor(lod));t=lod-k
 for level,wl in [(k,1-t),(min(k+1,LEVELS-1),t)]:
  block=2**level;n=SIZE//block
  p=(uv%1)*n-.5;i=np.floor(p).astype(int);w=p-i
  for yy in [0,1]:
   for xx in [0,1]:
    bx=((i[0]+xx)%n)*block;by=((i[1]+yy)%n)*block
    wt=(w[0] if xx else 1-w[0])*(w[1] if yy else 1-w[1])*wl/(block*block)
    W[by:by+block,bx:bx+block]+=wt
 return W
def run():
 raw,exact,packed,gates=build();M=maps();rng=np.random.default_rng(19);errs=[];vio=0;maxcompact=0
 for j,(r,c) in enumerate(M):
  C=components(r,c)
  for i in range(64):
   uv=rng.uniform(-2,3,2);lod=rng.uniform(0,7);W=direct_weight(uv,lod)
   V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
   S,hi,ho=angular_model(V,L,h_exact)
   # Direct per-original texel evaluation, not a filtered coefficient.
   A=1/(1+AL*r);B=r*A;avg=1-D*B;mi=B*hi;mo=B*ho
   rm=c*c*avg[...,None]/(1-c*(1-avg[...,None]))
   direct=c*(A+B*S)[...,None]+rm*(mi*mo/np.maximum(1e-30,1-avg))[...,None]
   R=np.sum(W[...,None]*direct,axis=(0,1))*L[1]/PI
   got=evaluate_sample({n:sample(exact[n][j],uv,lod) for n in TEX},V,L,False,True,True,True)
   errs.append(np.max(abs(R-got[0,:3])))
   err=np.max(abs(R-got[1,:3]));vio+=int(err>gates[j]+1e-12)
   if gates[j]<=.001:maxcompact=max(maxcompact,err)
 print('direct base expansion',len(errs),'max exact closure',max(errs),'global gate violations',vio,'max admitted approximation',maxcompact)
 # Visual all seven authored base texture maps, then point radiance at fixed moving light near-grazing
 out=Image.new('RGB',(SIZE*7,SIZE*4+25),(24,24,24));d=ImageDraw.Draw(out)
 L=direction(np.array(.28),np.array(.55));V=direction(np.array(.13),np.array(.7));S,hi,ho=angular_model(V,L,h_exact)
 for j,(r,c) in enumerate(M):
  C=components(r,c);d.text((j*SIZE+5,5),NAMES[j],fill='white')
  def img(a):return Image.fromarray(np.uint8(np.clip(a,0,1)**(1/2.2)*255))
  out.paste(img(c),(j*SIZE,25));out.paste(img(np.repeat(r[...,None],3,axis=-1)),(j*SIZE,25+SIZE))
  # Expand actual 4x4 averaged mips to view large-scale differences
  A={n:exact[n][j][2] for n in TEX}
  base=A['base'];p=(A['U']+A['m']*(1+S)+A['T']*hi*ho)*L[1]
  m0=base[...,:3]*base[...,3,None]/(1+AL*base[...,3,None])
  o=(base[...,:3]-AL*m0+m0*S+K(base[...,:3],m0)*hi*ho)*L[1]
  out.paste(img(p).resize((SIZE,SIZE),Image.Resampling.NEAREST),(j*SIZE,25+SIZE*2))
  out.paste(img(o).resize((SIZE,SIZE),Image.Resampling.NEAREST),(j*SIZE,25+SIZE*3))
 if '--svg' in sys.argv:
  b=io.BytesIO();out.save(b,format='PNG');s=base64.b64encode(b.getvalue()).decode()
  print('<svg xmlns="http://www.w3.org/2000/svg" width="896" height="537"><image width="896" height="537" href="data:image/png;base64,'+s+'"/></svg>')
if __name__=='__main__':run()
