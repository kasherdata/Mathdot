from model import *
from PIL import Image,ImageDraw
import base64,io
def vis():
 sc=make_scene();m=make_scene(.12)
 cam=np.array([.18,1.65,.60]);a=.18
 # 3x3 coarse anchor cells cover 0.6m×.8m floor area including a moving reflected bench.
 xx=np.linspace(.9,1.5,3);yy=np.linspace(1.24,2.04,3);B1=16;B2=4
 C=np.empty((3,3,B1*B1,3))
 for i,x in enumerate(xx):
  for j,y in enumerate(yy):
   p=np.array([x,y,0.]);c=cache(sc,p,cam-p,a,B1,B2,1);C[i,j]=c['row'][:,0,:]
 means=C.mean(2)
 W,H=96,96;p=np.stack(np.meshgrid(np.linspace(xx[0],xx[-1],W),np.linspace(yy[0],yy[-1],H),indexing='xy'),-1).reshape(-1,2);P=np.c_[p,np.zeros(len(p))];V=unit(cam-P)
 q=(p-np.array([xx[0],yy[0]]))/np.array([xx[1]-xx[0],yy[1]-yy[0]])
 o=np.minimum(np.maximum(np.floor(q).astype(int),0),1);f=q-o
 ref=np.zeros((len(P),3));pt=np.zeros_like(ref);cv=pt.copy();near=pt.copy();stale=pt.copy();oracle=pt.copy()
 # 128 independently scrambled paths per pixel, use batches (same randomized seed per image? use independent pixel draws).
 rng=np.random.default_rng(723)
 U=qmc.Sobol(4,scramble=True,seed=251).random_base2(8)
 Ushift=rng.random((len(P),4))
 for k,u in enumerate(U):
  t=(u+Ushift)%1
  v,_,_,_=paths(m,P,V,a,t);ref+=v/len(U)
 # Four per pixel independent random; same ray samples for plain + candidate.
 S=qmc.Sobol(4,scramble=True,seed=73).random_base2(2);shift=rng.random((len(P),4))
 for i,j in [(0,0),(0,1),(1,0),(1,1)]:
  wt=(f[:,0] if i else 1-f[:,0])*(f[:,1] if j else 1-f[:,1]);stale+=wt[:,None]*means[o[:,0]+i,o[:,1]+j]
 for u in S:
  t=(u+shift)%1
  y,_,_,_=paths(m,P,V,a,t);j,_=ids(t,B1,B2)
  c=np.zeros_like(y)
  for i,k in [(0,0),(0,1),(1,0),(1,1)]:
   wt=(f[:,0] if i else 1-f[:,0])*(f[:,1] if k else 1-f[:,1]);c+=wt[:,None]*C[o[:,0]+i,o[:,1]+k,j]
  pt+=y/len(S);cv+=(y-c)/len(S)
  ni=np.clip(np.rint(q).astype(int),0,2)
  near+=(y-C[ni[:,0],ni[:,1],j])/len(S)
 cv+=stale;near+=means[ni[:,0],ni[:,1]]
 # identical rays and mean reference; display exposure only.
 img=Image.new('RGB',(W*5*2,(H+15)*2),(17,19,20));dr=ImageDraw.Draw(img);panels=[('Ref 256spp',ref),('Old anchor blend',stale),('Path 4spp',pt),('Nearest CV',near),('Bilinear CV',cv)]
 for n,(name,a1) in enumerate(panels):
  print('visual',name,'raw relative L2',np.linalg.norm(a1-ref)/np.linalg.norm(ref),'negative',np.count_nonzero(a1<0),flush=True)
  D=np.clip((np.maximum(a1,0)/(np.maximum(a1,0)+.42))**(1/2.2),0,1);I=Image.fromarray(np.uint8(255*D.reshape(H,W,3))).resize((W*2,H*2),Image.Resampling.NEAREST);img.paste(I,(n*W*2,30));dr.text((n*W*2+3,6),name,fill='white')
 b=io.BytesIO();img.quantize(colors=96).save(b,format='PNG',optimize=True);print('IMAGE '+base64.b64encode(b.getvalue()).decode(),flush=True)
if __name__=='__main__':vis()
