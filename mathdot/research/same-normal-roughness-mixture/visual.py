import numpy as np
from PIL import Image,ImageDraw
import io,base64
n=224
Y,X=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
Z=np.sqrt(np.maximum(0,1-X*X-Y*Y));mask=X*X+Y*Y<=1
L=np.array([-.42,.23,.877]);L=L/np.linalg.norm(L);V=np.array([0,0,1]);H=(L+V)/np.linalg.norm(L+V)
nl=np.maximum(0,L[0]*X+L[1]*Y+L[2]*Z);nv=np.maximum(Z,1e-5);nh=np.clip(H[0]*X+H[1]*Y+H[2]*Z,0,1);lh=L@H
def spec(r):
 a=r*r;D=(a/(1-nh*nh+nh*nh*a*a))**2/np.pi
 G=.5/np.maximum(1e-12,2*nl*nv+(nl+nv-2*nl*nv)*a);F=.04+.96*(1-lh)**5
 return D*G*F*nl
p=np.clip(.14+.115*np.cos(12*X+9*Y)+.02*np.cos(24*Y),.005,.95)
q0=np.log(.18);q1=np.log(.62);off=np.linspace(-.03,.03,5)
ref=p*sum(spec(np.exp(q0+d)) for d in off)/5+(1-p)*sum(spec(np.exp(q1+d)) for d in off)/5
meanr=p*np.mean(np.exp(q0+off))+(1-p)*np.mean(np.exp(q1+off))
native=spec(meanr);two=p*spec(np.exp(q0))+(1-p)*spec(np.exp(q1))
img=Image.new('RGB',(3*n, n+32),(18,21,28));dr=ImageDraw.Draw(img)
for i,(title,b) in enumerate([('Explicit subpixel reference',ref),('Single mean roughness',native),('Two authored bands',two)]):
 radiance=np.maximum(0,.025+.06*nl+b)
 mapped=(radiance/(1+radiance))**(1/2.2)
 rgb=np.uint8(255*np.where(mask,mapped,0));tile=np.stack([rgb,np.uint8(rgb*.96),np.uint8(rgb*.87)],axis=-1);tile[~mask]=[18,21,28]
 img.paste(Image.fromarray(tile),(i*n,26));dr.text((i*n+8,5),title,fill='white')
b=io.BytesIO();img.save(b,format='PNG',optimize=True);print(base64.b64encode(b.getvalue()).decode())
# point motion under moving footprint crossing subpixel gloss fraction
a=np.linspace(0,4*np.pi,241);p=.15+.14*np.sin(a);r0=.18;r1=.62
# near mirror (normal surface) known response
k=lambda r: .04/(4*np.pi*r**4)
ref=p*k(r0)+(1-p)*k(r1);native=k(p*r0+(1-p)*r1)
print('motion relative rms',np.linalg.norm(np.diff(native)-np.diff(ref))/np.linalg.norm(np.diff(ref)),'mean bias',np.mean(native-ref))
