"""Authored roughness map phase/mip and quantization for one finite-source moment."""
from cone import *
from PIL import Image,ImageDraw
import io,base64,sys
SIZE=128;LEVELS=8
def mip(a):return a.reshape(a.shape[0]//2,2,a.shape[1]//2,2).mean((1,3))
def mips(a):
 arr=[a.copy()]
 for k in range(1,LEVELS):arr.append(mip(arr[-1]))
 return arr
def sample(M,uv,lod):
 l=int(lod);h=min(l+1,LEVELS-1);f=lod-l
 def s(A):
  n=len(A);p=uv*n-.5;i=np.floor(p).astype(int);w=p-i;i%=n;j=(i+1)%n
  return (1-w[1])*((1-w[0])*A[i[1],i[0]]+w[0]*A[i[1],j[0]])+w[1]*((1-w[0])*A[j[1],i[0]]+w[0]*A[j[1],j[0]])
 return (1-f)*s(M[l])+f*s(M[h])
def maps():
 y,x=np.mgrid[:SIZE,:SIZE]/SIZE
 f=.5+.5*np.sin(2*PI*(x*13+y*9)+1.2*np.sin(2*PI*x*3));g=.5+.5*np.cos(2*PI*(y*6-x*4))
 return [np.where(f>.3+.4*g,.14,.72),.18+.55*f,.35+.015*(2*f-1)]
def run():
 F=.04;anchor=10.;t=t_of(anchor);rng=np.random.default_rng(18);grid=np.linspace(.1,.9,4096)
 def lookup(r,model):
  return np.interp(r,grid,light_response(grid,t,F,model,128))
 for model in ['hammon','smith']:
  gr=light_response(grid,t,F,model,128)
  fig=Image.new('RGB',(SIZE*3,SIZE*3+25),(20,20,20));draw=ImageDraw.Draw(fig)
  for j,r in enumerate(maps()):
   M=mips(r);P=mips(mass(r,t));P16=[a.astype(np.float16).astype(float) for a in P];P8=[np.round(a*255)/255 for a in P]
   R=mips(np.interp(r,grid,gr));lo=mass(r.max(),t);hi=mass(r.min(),t)
   for lod in [0.,.5,1.2,2.5,4.5,7.]:
    a=[];b=[];q=[];z=[];ref=[];viol=0;admit=0
    for i in range(96):
     tau=i/96*2*PI;uv=np.array([.35+.75*np.sin(tau*.6),.2+.67*np.cos(tau*.7)])
     p=sample(P,uv,lod);p16=sample(P16,uv,lod);p8=sample(P8,uv,lod);rr=sample(M,uv,lod);ref.append(sample(R,uv,lod))
     a.append(np.interp(rr,grid,gr));b.append(F*p);q.append(F*p16);z.append(F*p8)
     # Same-weight UNORM8 error <=1/510. Conservative interval with p clipping to authored support.
     pl=np.clip(p8-1/510,lo,hi);ph=np.clip(p8+1/510,lo,hi)
     low=bound(pl,lo,hi,t,t,r.max(),F,model)[0];high=bound(ph,lo,hi,t,t,r.max(),F,model)[1]
     viol+=int(ref[-1]<low-1e-12 or ref[-1]>high+1e-12);admit+=int((high-low)/2<=.02*max(low,1e-30))
    R0=np.array(ref);N=lambda x:norm(np.array(x),R0);T=lambda x:norm(np.diff(x),np.diff(R0))
    print('TEXTURE',model,j,lod,'raw/ideal/f16/r8',','.join('%.7g'%N(x) for x in [a,b,q,z]),'motion',','.join('%.7g'%T(x) for x in [a,b,q,z]),'r8 guard admit',admit,'violate',viol,flush=True)
   # direct visual from lod2 baked average, no tone manipulations except same display gamma.
   def img(A):return Image.fromarray(np.uint8(np.clip(A/F,0,1)**(1/2.2)*255)).convert('RGB').resize((SIZE,SIZE),Image.Resampling.NEAREST)
   draw.text((j*SIZE+5,5),['binary','gradient','narrow'][j],fill='white')
   fig.paste(img(R[2]),(j*SIZE,25));fig.paste(img(np.interp(M[2],grid,gr)),(j*SIZE,25+SIZE));fig.paste(img(F*P[2]),(j*SIZE,25+2*SIZE))
  if model=='hammon' and '--svg' in sys.argv:
   b=io.BytesIO();fig.save(b,format='PNG');print('SVG <svg xmlns="http://www.w3.org/2000/svg" width="384" height="409"><image width="384" height="409" href="data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()+'"/></svg>')
if __name__=='__main__':run()
