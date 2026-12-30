from port import *
from PIL import Image,ImageDraw
import io,base64
def run_color():
 mu=.63;M=12;P=24
 depths=[.3,1.,2.];lights={'white':[1.,1.,1.],'warm':[1.,.65,.35],'cool':[.35,.65,1.]}
 pigments={'bright':[.92,.90,.86],'warm':[.80,.68,.48],'dark':[.45,.40,.28]}
 dat={};free=[]
 for depth in depths:
  spectral=[]
  for c in [0,1,2]:
   S=preset(depth,c);A=trace(S,mu,100000,seed=52+c,mode='black');B=trace(S,mu,180000,seed=121+c,mode='bottom');F=trace(S,mu,120000,seed=481+c,mode='full')
   T=bottom_mass(A);r=bottom_mass(B);u=hist(B,M,P);black=hist(A,M,P);multi=hist(A,M,P,minscatter=2);poiss,_=poisson_fit(multi);one=single_bins(S,mu,M,P)
   spectral.append((T,r,u,black,one,poiss,F))
   Z=trace(S,mu,100000,seed=451+c,mode='free')
   free.append((depth,c,hist(Z,M,P,side=1).sum(),hist(Z,M,P,side=2).sum(),Z['direct'],Z['unresolved']))
  for pn,rhos in pigments.items():
   F0=[];F1=[];F2=[];F3=[]
   for c,(T,r,u,black,one,poiss,Q) in enumerate(spectral):
    rho=rhos[c];exact=hist(Q,M,P,rho);port=rho*T*u/(1-rho*r)
    F0.append(exact);F1.append(one+poiss+port);F2.append(black+rho*T*u);F3.append(one+port)
   rows=[np.stack(z,axis=-1) for z in [F0,F1,F2,F3]]
   dat[depth,pn]=rows
   for ln,light in lights.items():
    y=[x*np.array(light)[None,None,:] for x in rows];ref=y[0];ref0=ref.sum((0,1));cv=ref0/ref0.sum()
    print('color',depth,pn,ln,'ref RGB flux',ref0,'candidate/no_feedback/single relative',*[np.linalg.norm(q-ref)/np.linalg.norm(ref) for q in y[1:]],'chromatic error',*[np.linalg.norm(q.sum((0,1))/q.sum()-cv) for q in y[1:]],flush=True)
 print('enamel alone reflected body / transmitted / surface:',free,flush=True)
 # Visualize angular curves in colored neutral synthetic plate panels; not a real tooth render.
 img=Image.new('RGB',(960,1010),(20,22,27));dr=ImageDraw.Draw(img)
 dr.text((8,7),'Synthetic enamel directional body flux (azimuth average; no direct highlight)',fill=(240,240,240))
 dr.text((8,25),'Rows within each tile: view cosine 1 to 0; columns: thickness .3, 1, 2 mm; same exposure per pigment/light.',fill=(200,200,200))
 for j,pn in enumerate(pigments):
  for i,(ln,light) in enumerate(lights.items()):
   y=40+(j*3+i)*108
   ref=np.stack([dat[t,pn][0].sum(1) for t in depths],1)*np.array(light)[None,None,:]
   # convert outgoing bin flux to average BRDF-like value by cosine and equal solid-angle weight; clamp display only.
   muo=(np.arange(M)+.5)/M;ref=ref/np.maximum(.06,muo[:,None,None]);scale=max(.001,np.max(ref))
   for k in range(4):
    q=np.stack([dat[t,pn][k].sum(1) for t in depths],1)*np.array(light)[None,None,:];q=q/np.maximum(.06,muo[:,None,None]);q=np.clip(q/scale,0,1)**(1/2.2)
    im=Image.fromarray(np.uint8(q[::-1]*255)).resize((204,83),Image.Resampling.NEAREST);img.paste(im,(8+k*225,y+15))
   dr.text((8,y),f'{pn} substrate, {ln} light',fill=(240,240,240))
 for k,s in enumerate(['Independent rays','Rank1 + Poisson','No interface returns','Single-scatter top']):dr.text((8+k*225,992),s,fill=(235,235,235))
 buf=io.BytesIO();img.save(buf,format='PNG');print('IMAGE '+base64.b64encode(buf.getvalue()).decode(),flush=True)
if __name__=='__main__':run_color()
