"""Synthetic material spheres and subpixel mixture comparison (not engine rendering)."""
from closure import *
from PIL import Image, ImageDraw
import io,base64
def run():
 W=180;H=180;x,y=np.meshgrid(np.linspace(-1,1,W),np.linspace(1,-1,H));z=np.sqrt(np.maximum(0,1-x*x-y*y));mask=x*x+y*y<=1
 N=np.stack([x,y,z],axis=-1);V=np.array([0.,0.,1.]);L=np.array([.69,.38,.61]);L/=np.linalg.norm(L)
 i=np.maximum(N@L,0);o=np.maximum(z,0);s=V@L-i*o;st=np.where(s>0,s/np.maximum(np.maximum(i,o),1e-7),s)
 F=np.stack([np.ones_like(i),st,h_exact(i)*h_exact(o)],axis=-1)
 rho=np.array([.88,.67,.44]);r=.9
 def shade(C):
  return evaluate(C,F)*i[...,None]*PI
 burley=rho*(1+(r*(1+V@L)-.5)*(1-o[...,None])**5)*(1+(r*(1+V@L)-.5)*(1-i[...,None])**5)*i[...,None]
 eon=shade(coef(r,rho))
 # authors vary co-normal diffuse roughness+color at subpixel scale, continuous macro fractional coverage.
 a=.5+.45*np.sin(5*x+3*y);r1=.04;r2=.96;c1=np.array([.08,.25,.55]);c2=np.array([.98,.64,.22])
 C=a[...,None,None]*coef(r1,c1)+(1-a[...,None,None])*coef(r2,c2)
 exact=shade(C)
 naive=np.empty_like(exact)
 for j in range(H):
  for k in range(W):
   p=a[j,k]
   naive[j,k]=evaluate(coef(p*r1+(1-p)*r2,p*c1+(1-p)*c2),F[j,k])*i[j,k]*PI
 out=Image.new('RGB',(W*4,H+28),(25,25,25));d=ImageDraw.Draw(out)
 for k,(A,title) in enumerate([(burley,'Burley · matte'),(eon,'EON · matte'),(naive,'Parameter mip'),(exact,'Coefficient mip')]):
  A=np.where(mask[...,None],A,0.022);A=np.clip(A,0,1)**(1/2.2)
  out.paste(Image.fromarray(np.uint8(A*255)),(W*k,28));d.text((W*k+10,8),title.replace('·','/'),fill=(240,240,240))
 b=io.BytesIO();out.save(b,format='PNG');s=base64.b64encode(b.getvalue()).decode()
 print('<svg xmlns="http://www.w3.org/2000/svg" width="720" height="208"><image width="720" height="208" href="data:image/png;base64,'+s+'"/></svg>')
if __name__=='__main__':run()
