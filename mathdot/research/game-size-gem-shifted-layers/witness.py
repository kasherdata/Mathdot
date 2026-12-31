"""Offline fitted fixed-environment shifted-layer gem texture, no runtime tracing.
Uses reference.py (unchanged prior source). Exact reference truncated at 64 paths.
Native hardware parity not established. Original virtual optical material only."""
import os,json,math
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsqr
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import reference as b
ROOT=Path(__file__).parent
OUT=ROOT/'out';OUT.mkdir(exist_ok=True)
N=24; LIMIT=1.5; TRAIN=[.2,1.25,2.3,3.35,4.4,5.45]; HOLD=[.73,2.85,4.95,5.87]
C=b.CUTS[0]; P=b.planes(C['cut'])
FRAME=(np.array([0.,0.,1.]),np.array([1.,0.,0.]),np.array([0.,1.,0.]))
oldsky=b.sky
def sky(d,p,blur=1.):
 return oldsky(d,0.2 if p<10 else 4.6,blur)
b.sky=sky
def samples(size,p,aa,env_changed=False):
 b.PATCH=size+14
 o,d,view,dist=b.camera(size,p,aa)
 nearest=np.sum(np.cross(o,d)**2,axis=1)<=1.0000001
 local,t,n=b.intersect(o[nearest],d[nearest],P)
 hits=np.flatnonzero(nearest)[local];mask=np.zeros(len(o),bool);mask[hits]=True
 v=o[hits]+t[local,None]*d[hits];dr=d[hits];Nn=n[local]
 pe=p+10 if env_changed else p
 eta=C['ior'];tr,rr,F,_=b.refract(dr,Nn,1,eta)
 E=b.radiance(v,rr,FRAME,pe,True)
 R=F[:,None]*E; W=1-F
 bg=b.radiance(o,d,FRAME,pe,True)
 ref,_,st=b.trace(v,dr,Nn,P,eta,C['absorb'],FRAME,pe,True,64,False)
 # Ordinary PBR-shaped glossy, analytical mean fill, and simple entry refraction.
 tint=C['tint'];F0=((eta-1)/(eta+1))**2;cos=np.clip(-np.sum(dr*Nn,-1),0,1)
 ordinary={}
 for metallic in (0.,.35,.70,1.):
  for fill in (.07,.18,.32,.5):
   for rough in (1.,.45):
    refl=b.radiance(v,rr,FRAME,pe,True,rough)
    f0=(1-metallic)*F0+metallic*tint;fr=f0+(1-f0)*(1-cos[:,None])**5
    ordinary[f'gloss_{metallic}_{fill}_{rough}']=fr*refl+(1-fr)*tint*fill
 z=b.radiance(v,tr,FRAME,pe,True)
 for strength in (.25,.65,1):
  for tone in (.5,1):
   ordinary[f'refract_{strength}_{tone}']=R+W[:,None]*(strength*z+(1-strength)*bg[hits])*tint*tone
 return {'v':v,'tr':tr,'R':R,'W':W,'ref':ref,'ordinary':ordinary,'bg':bg,'mask':mask,'patch':b.PATCH,'aa':aa,'tail':st['mean_tail_bound'],'tailmax':st['max_tail_bound']}
def render(q,x):
 a=q['bg'].copy();a[q['mask']]=x;P=q['patch'];aa=q['aa']
 return a.reshape(P,aa,P,aa,3).mean((1,3))
def coverage(q):
 P=q['patch'];aa=q['aa'];return q['mask'].reshape(P,aa,P,aa).mean((1,3))
def score(q,x):
 return b.metric(render(q,x),render(q,q['ref']),coverage(q))
def coords(q,mode):
 v=q['v'];tr=q['tr']
 if mode=='static':return [v[:,:2]]
 # Simple plane-coordinate shift from entry world position and Snell direction.
 # Clamp near-zero projected depth; near-grazing extrapolation deliberately untrusted.
 den=np.where(tr[:,2]>=0,1.,-1.)*np.maximum(abs(tr[:,2]),.20)
 slope=tr[:,:2]/den[:,None]
 zlist=[-.22,-.68] if mode=='2layers' else [.16,-.29,-.70]
 return [v[:,:2]+(z-v[:,2])[:,None]*slope for z in zlist]
def sparse_weights(q,mode):
 uv=coords(q,mode);count=len(q['v']);rows=[];cols=[];data=[]
 for j,w in enumerate(uv):
  u=np.clip((w/LIMIT*.5+.5)*N-.5,0,N-1);a=np.floor(u).astype(int);f=u-a
  for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
   col=(np.minimum(a[:,1]+dy,N-1)*N+np.minimum(a[:,0]+dx,N-1))+j*N*N
   weights=((f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1]))/len(uv)
   rows.extend(np.arange(count));cols.extend(col);data.extend(weights)
 return sparse.csr_matrix((data,(rows,cols)),shape=(count,len(uv)*N*N))
def fit(qs,mode,mean):
 mats=[sparse_weights(q,mode).multiply(q['W'][:,None]) for q in qs]
 A=sparse.vstack(mats,format='csr');Y=np.concatenate([q['ref']-q['R'] for q in qs]);k=A.shape[1]
 # Positive radiance maps. Ridge towards independently fitted zero-bounce fill.
 lam=.08;AA=sparse.vstack([A,math.sqrt(lam)*sparse.eye(k)],format='csr')
 X=np.empty((k,3))
 for ch in range(3):
  prior=np.full(k,mean[ch]);rhs=np.concatenate([Y[:,ch],math.sqrt(lam)*prior])
  x=np.clip(lsqr(AA,rhs,iter_lim=90,atol=1e-6,btol=1e-6)[0],0,12)
  # Diagonal preconditioned projected descent (row absolute sum upper bound), no oracle.
  rowbound=np.asarray(AA.T@np.asarray(AA.sum(axis=1)).ravel()).ravel()
  for _ in range(25):
   x=np.clip(x-(AA.T@(AA@x-rhs))/np.maximum(rowbound,1e-9),0,12)
  X[:,ch]=x
 # Actual 16-bit texture-shaped coefficients (float16). Clamp bilinear, LOD 0 only.
 return X.astype(np.float16).astype(float)
def predict(q,x,mode):
 return q['R']+q['W'][:,None]*(sparse_weights(q,mode)@x)
def main():
 # A single fixed virtual cut and mount, unlike dynamic scene claim.
 tr=[samples(40,p,1) for p in TRAIN];means={}
 keys=list(tr[0]['ordinary'])
 ordinary=min(keys,key=lambda k:np.mean([score(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 gloss=min((k for k in keys if k.startswith('gloss')),key=lambda k:np.mean([score(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 refra=min((k for k in keys if k.startswith('refract')),key=lambda k:np.mean([score(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 mean=np.maximum(0,sum(np.sum(q['W'][:,None]*(q['ref']-q['R']),axis=0) for q in tr)/sum(np.sum(q['W']**2) for q in tr))
 modes=['static','2layers','3layers'];maps={m:fit(tr,m,mean) for m in modes}
 for m,x in maps.items():np.save(OUT/(m+'.npy'),x.astype(np.float16))
 rows=[];images=[];labels=['Glossy','Refract','Mean fill','2 layers','3 layers','64 path ref']
 vismetrics={}
 for size in [16,32,64,128]:
  for p in HOLD:
   q=samples(size,p,2 if size<=64 else 1)
   methods={'gloss':q['ordinary'][gloss],'refract':q['ordinary'][refra],'ordinary':q['ordinary'][ordinary],'mean':q['R']+q['W'][:,None]*mean}
   methods.update({m:predict(q,maps[m],m) for m in modes})
   a={m:score(q,x) for m,x in methods.items()};rows.append({'size':size,'phase':p,'changed_env':False,'metrics':a,'tail_mean':q['tail'],'tail_max':q['tailmax']})
   if p==HOLD[1]:
    images.append((size,[render(q,methods[m]) for m in ('gloss','refract','mean','2layers','3layers')]+[render(q,q['ref'])]))
  # Out-of-domain different light, independently evaluated not admitted.
  q=samples(size,HOLD[1],1,True)
  methods={'ordinary':q['ordinary'][ordinary],'mean':q['R']+q['W'][:,None]*mean}
  methods.update({m:predict(q,maps[m],m) for m in modes})
  rows.append({'size':size,'phase':HOLD[1],'changed_env':True,'metrics':{m:score(q,x) for m,x in methods.items()},'tail_mean':q['tail'],'tail_max':q['tailmax']})
  print('finished',size,flush=True)
 W=158;im=Image.new('RGB',(W*6,48+sum(s+42 for s,_ in images)),(22,25,29));d=ImageDraw.Draw(im);d.text((8,8),'1:1 screen pixels, one mounted clear gem, fixed environment, CPU',(240,240,240))
 y=36
 for size,row in images:
  for i,a in enumerate(row):
   u=np.rint(np.clip(b.tone(a),0,1)*255).astype(np.uint8)
   im.paste(Image.fromarray(u),(i*W+(W-u.shape[1])//2,y));d.text((i*W+8,y+size+16),labels[i],(235,235,235))
  d.text((8,y+size+29),str(size)+'px',(180,190,200));y+=size+42
 im.save(OUT/'sheet.jpg',quality=96,subsampling=0)
 summary={}
 for s in [16,32,64,128]:
  q=[r for r in rows if r['size']==s and not r['changed_env']]
  summary[s]={m:float(np.mean([r['metrics'][m]['roi_RGB_RMS'] for r in q])) for m in q[0]['metrics']}
 print('summary',summary,'ordinary',ordinary,'gloss',gloss,'refra',refra,flush=True)
 (OUT/'results.json').write_text(json.dumps({'train':TRAIN,'hold':HOLD,'ordinary':ordinary,'gloss':gloss,'refra':refra,'mean':mean.tolist(),'size':N,'maps_bytes_float16':{m:x.size*2 for m,x in maps.items()},'summary':summary,'rows':rows},indent=2))
if __name__=='__main__':main()
