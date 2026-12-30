import numpy as np
from PIL import Image,ImageDraw
import io,base64
N=64;xx=np.arange(N)/N
h=.07*np.sin(6*np.pi*xx)+.015*np.cos(2*np.pi*xx)
W=330;H=220;x=np.linspace(.001,1.999,W);el=np.deg2rad(np.linspace(3,65,H));i=np.floor(x*N).astype(int);t=x*N-i
z=h[i%N]*(1-t)+h[(i+1)%N]*t;s=(h[(i+1)%N]-h[i%N])*N
j=i[:,None]+np.arange(1,N+1);p=np.maximum(0,np.max((h[j%N]-z[:,None])/(j/N-x[:,None]),1))
lz=np.sin(el)[:,None];lx=np.cos(el)[:,None]
nl=np.maximum(0,(lz-s[None,:]*lx)/np.sqrt(1+s*s)[None,:])
g=np.clip(lz/np.maximum(1e-30,nl/np.sqrt(1+s*s)[None,:]),0,1)
chi=nl*(-g**3+g*g+g);ref=nl*(lz>=p[None,:]*lx)
img=Image.new('RGB',(W*3,H+41),(22,24,29));dr=ImageDraw.Draw(img)
for k,(name,a) in enumerate([('Normal-map Lambert',nl),('Chiang terminator',chi),('Explicit relief horizon',ref)]):
 a=(.025+.8*a)**(1/2.2);rgb=np.uint8(np.clip(a[:,:,None]*np.array([255,202,150]),0,255))
 img.paste(Image.fromarray(rgb),(k*W,23));dr.text((k*W+8,5),name,fill='white');dr.text((k*W+8,H+25),'top: 3 deg; bottom: 65 deg elevation',fill='white')
b=io.BytesIO();img.save(b,format='PNG',optimize=True);print(base64.b64encode(b.getvalue()).decode())
