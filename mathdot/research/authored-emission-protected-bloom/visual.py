import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import convolve1d
from scipy.special import erf
import io,base64
N=192;K=np.array([.0285,.0672,.124,.179,.2024,.179,.124,.0672,.0285]);LUMA=np.array([.299,.587,.114])
def blur(x,norm=True):
 k=K/K.sum() if norm else K
 return convolve1d(convolve1d(x,k,mode='nearest',axis=0),k,mode='nearest',axis=1)
def native(x):
 y=blur(x/(1+(x@LUMA)[...,None]/12),False);y/=1-(y@LUMA)[...,None]/12
 t=np.clip((y.max(2)-1)/2,0,1);return np.minimum(12,y*t[...,None]**2*(3-2*t[...,None]))
def g(x,y,sig,e,color):
 b=np.arange(N+1);q=lambda a:.5*np.diff(erf((b-a)/(np.sqrt(2)*sig)))
 return e*q(y)[:,None,None]*q(x)[None,:,None]*np.asarray(color)[None,None,:]
Y,X=np.mgrid[:N,:N];B=np.zeros((N,N,3))+[.012,.022,.04]
B[(Y>55)&(Y<140)&(X>18)&(X<174)]=[.035,.03,.028]
E=np.zeros_like(B)
for j in range(4):
 for i in range(6):
  E+=g(35+24*i+.15*(j%2),65+20*j,.14,14,[1.,.41,.08])
R=B.copy();R[25,148]+=np.array([100,85,110]);x=R+E
out=[x+.4*native(x),x+.4*blur(x),x+.4*blur(E)+.4*native(R)]
img=Image.new('RGB',(N*3,N+42),(20,23,28));d=ImageDraw.Draw(img)
for j,(name,a) in enumerate(zip(['Native first glow','Linear all radiance','Protected emission'],out)):
 a=np.clip((a/(1+a))**(1/2.2),0,1);img.paste(Image.fromarray(np.uint8(255*a)),(j*N,24));d.text((j*N+5,7),name,fill='white')
 d.text((j*N+5,N+27),'same base, different glow',fill='white')
buf=io.BytesIO();img.save(buf,format='PNG',optimize=True);print(base64.b64encode(buf.getvalue()).decode())
