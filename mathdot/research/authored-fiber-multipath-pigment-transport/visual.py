from dual import *
from PIL import Image,ImageDraw
import io,base64
def angular_map(R,sig,A=36,P=1,B=None,which='all'):
 G,ab,pb=xbins(R,A,P,B);L=R[1];O=R[2];valid=R[-1]&(O>0)
 if which=='single':valid&=O==1
 if which=='dual':valid&=O<=2
 out=np.zeros((A,P,len(sig)));ss=np.expm1(np.linspace(0,np.log1p(40),8))/10
 for a in range(A):
  for p in range(P):
   xx=L[valid&(ab==a)&(pb==p)]
   out[a,p]=interval_lut(xx,ss,np.array(sig),True,True)[2] if which=='lut' else exact(xx,np.array(sig))
 return out/len(L)
def run_visual():
 B=bundle('medium');R=trace(B,35,0,240000,seed=172);Q=trace(B,35,0,240000,seed=283);A,P=36,32
 img=Image.new('RGB',(1000,5*170+90),(24,26,32));dr=ImageDraw.Draw(img)
 dr.text((8,8),'Aligned dielectric fiber bundle: RGB directional flux (direct geometric optics)',fill=(240,240,240))
 dr.text((8,25),'Each panel: horizontal = projected ray position, vertical = exit azimuth; same scale per pigment.',fill=(200,200,200))
 for k,titles in enumerate(['Independent reference','First fiber only','First two fibers','8-knot log-Laplace','Far average only']):dr.text((8+200*k,60),titles,fill=(245,245,245))
 for i,(name,s) in enumerate(PALETTES.items()):
  E=angular_map(R,s,A,P,B);Y=angular_map(Q,s,A,P,B);S=angular_map(Q,s,A,P,B,'single');D=angular_map(Q,s,A,P,B,'dual');H=angular_map(Q,s,A,P,B,'lut');F=np.repeat(Y.mean(1,keepdims=True),P,axis=1)
  def rel(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)
  print('near cross section',name,'single/dual/lut/MC/far avg',*[round(rel(x,E),5) for x in [S,D,H,Y,F]],'lut versus same paths',round(rel(H,Y),6),flush=True)
  scale=max(1e-10,np.quantile(E,.985))
  for k,x in enumerate([E,S,D,H,F]):
   z=np.clip(x/scale,0,1)**(1/2.2);m=Image.fromarray(np.uint8(np.clip(z,0,1)*255)).resize((192,144),Image.Resampling.NEAREST);img.paste(m,(4+k*200,80+i*170))
  dr.text((8,226+i*170),name,fill=(240,240,240))
 buf=io.BytesIO();img.save(buf,format='PNG');print('IMAGE '+base64.b64encode(buf.getvalue()).decode(),flush=True)
def angular_holdout(physical=False):
 sig=np.array([.015,.065,.32,1.2])
 for kind in ['medium','gaps','elliptic']:
  B=bundle(kind)
  for t in [0,65]:
   for step in [30,15,5]:
    for a in ([step*.5] if physical else [step*.5,60+step*.5]):
     r=trace(B,a,t,60000,seed=104);q=trace(B,a-step/2,t,60000,seed=209);v=trace(B,a+step/2,t,60000,seed=307)
     ref=angular_map(r,sig,72,1,B);q0=angular_map(q,sig,72,1,B,'lut');v0=angular_map(v,sig,72,1,B,'lut')
     if physical:ref*=r[-2]*len(r[1]);q0*=q[-2]*len(q[1]);v0*=v[-2]*len(v[1])
     pred=.5*(q0+v0);z=step/2/5
     def shift(x,d):
      n=int(np.floor(d));g=d-n;return (1-g)*np.roll(x,n,axis=0)+g*np.roll(x,n+1,axis=0)
     rot=.5*(shift(q0,z)+shift(v0,-z))
     def rel(x):return np.linalg.norm(x-ref)/np.linalg.norm(ref)
     print('angular holdout',physical,kind,t,step,a,'raw/co-rotated',round(rel(pred),5),round(rel(rot),5),flush=True)
if __name__=='__main__':run_visual();angular_holdout();angular_holdout(True)
