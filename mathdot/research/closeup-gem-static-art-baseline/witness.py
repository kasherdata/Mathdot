"""Original virtual faceted gem, close-up fixed inspection-view baked internal color.
No runtime ray tracing. A rasterized surface local position maps into one 2D texture.
Measured CPU image reference, not native GPU. One cut, gold mount, fixed lights."""
import os,json,math
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image,ImageDraw
from pathlib import Path
import reference as b
ROOT=Path(__file__).parent;OUT=ROOT/'out';OUT.mkdir(exist_ok=True)
b.FOV=40.;b.FOCAL=1080/(2*math.tan(math.radians(40)/2))
C=b.CUTS[0];P=b.planes(C['cut']);FRAME=(np.array([0.,0.,1.]),np.array([1.,0.,0.]),np.array([0.,1.,0.]))
oldsky=b.sky
def sky(d,p,blur=1.0): return oldsky(d,.2 if p<10 else 4.6,blur)
b.sky=sky
def state(p):
 a=.7+math.radians(p);e=math.radians(67-0.18*abs(p));V=np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)])
 r,u=b.basis(V)
 return V,r,u,0.,0.
b.state=state
V0,R0,U0,_,_=state(0)
N=256;BDS=240;BD=math.sqrt((2*b.FOCAL/BDS)**2+1)
def sample(size,p=0,aa=1,changed=False,bake=False,steps=64,ordinary=True):
 b.PATCH=N if bake else size+14
 o,d,view,dist=b.camera(size,p,aa)
 near=np.sum(np.cross(o,d)**2,axis=1)<=1.0000001
 local,t,n=b.intersect(o[near],d[near],P);hits=np.flatnonzero(near)[local]
 mask=np.zeros(len(o),bool);mask[hits]=True
 v=o[hits]+t[local,None]*d[hits];dr=d[hits];Nn=n[local]
 pe=10 if changed else 0;bg=b.radiance(o,d,FRAME,pe,True)
 tr,rr,F,_=b.refract(dr,Nn,1,C['ior']);E=b.radiance(v,rr,FRAME,pe,True)
 R=F[:,None]*E;W=1-F
 ref,_,st=b.trace(v,dr,Nn,P,C['ior'],C['absorb'],FRAME,pe,True,steps,False)
 candidates={}
 if ordinary:
  tint=C['tint'];F0=((C['ior']-1)/(C['ior']+1))**2;c=np.clip(-np.sum(dr*Nn,-1),0,1);z=b.radiance(v,tr,FRAME,pe,True)
  # Tunable bright faced glossy dielectric and conventional metallic artist controls.
  for metallic in (0.,.35,.7,1.):
   for fill in (.12,.24,.42,.65):
    for rough in (1.,.45):
     refl=b.radiance(v,rr,FRAME,pe,True,rough);f0=(1-metallic)*F0+metallic*tint;fr=f0+(1-f0)*(1-c[:,None])**5
     candidates[f'gloss_{metallic}_{fill}_{rough}']=fr*refl+(1-fr)*tint*fill
  for strength in (.25,.65,1.):
   for tone in (.75,1.,1.3):
    candidates[f'refract_{strength}_{tone}']=R+W[:,None]*(strength*z+(1-strength)*bg[hits])*tint*tone
 return {'v':v,'tr':tr,'R':R,'W':W,'ref':ref,'ordinary':candidates,'bg':bg,'mask':mask,'patch':b.PATCH,'aa':aa,'tail_mean':st['mean_tail_bound'],'tail_max':st['max_tail_bound']}
def render(q,x):
 a=q['bg'].copy();a[q['mask']]=x;n=q['patch'];aa=q['aa'];return a.reshape(n,aa,n,aa,3).mean((1,3))
def coverage(q):
 n=q['patch'];aa=q['aa'];return q['mask'].reshape(n,aa,n,aa).mean((1,3))
def metric(q,x):
 return b.metric(render(q,x),render(q,q['ref']),coverage(q))
def projected(v):
 den=np.maximum(BD-v@V0,1e-6)
 return np.stack([b.FOCAL*(v@R0)/den+N/2-.5,-b.FOCAL*(v@U0)/den+N/2-.5],axis=1)
def sample_tex(t,uv):
 n=len(t);p=np.clip((uv+.5)*n/N-.5,0,n-1);a=np.floor(p).astype(int);f=p-a;z=np.zeros((len(p),3))
 # Fixed canonical projection, normal filtering (encoded linear interpolation followed by decode).
 for dx,dy in ((0,0),(1,0),(0,1),(1,1)):
  z+=t[np.minimum(a[:,1]+dy,n-1),np.minimum(a[:,0]+dx,n-1)]*((f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1]))[:,None]
 return 12*z*z
def encode(t): return np.rint(np.sqrt(np.clip(t/12,0,1))*255).astype(np.uint8)
def bake(q):
 m=q['mask'].reshape(N,N);v=np.zeros((N*N,3));v[q['mask']]=np.maximum(q['ref']-q['R'],0)/np.maximum(q['W'][:,None],1e-8)
 v=v.reshape(N,N,3)
 # Texture interpolation at the exterior boundary only: duplicate nearest valid baked sample.
 iy,ix=distance_transform_edt(~m,return_distances=False,return_indices=True);v[~m]=v[iy[~m],ix[~m]]
 return v
def authored():
 # Crisp ordinary artist-shaped radial facet pattern, not reconstruction. Exact scene lighting unknown.
 y,x=np.mgrid[:N,:N];x=(x+.5-N/2)/(BDS/2);y=(y+.5-N/2)/(BDS/2);r=np.hypot(x,y);a=np.arctan2(y,x)
 wedge=(a/(2*np.pi)*16)%16;w=np.floor(wedge).astype(int);f=wedge-w
 ring=np.where(r<.43,0,np.where(r<.72,1,2));sub=(f>.5).astype(int);rng=np.random.default_rng(951)
 palette=np.array([[.035,.05,.09],[.16,.21,.30],[.26,.34,.46],[.52,.64,.83],[1.10,1.25,1.45],[2.7,3.1,3.6]])
 table=rng.choice(len(palette),size=(3,16,2),p=[.12,.18,.25,.20,.18,.07])
 color=palette[table[ring,w,sub]]
 # Sharp thin triangular inside streaks, deliberate artist-controlled colors.
 flash=(np.abs(f-.22-.3*(r-.5))<.014)&(r>.26)&(r<.82)
 color=color+flash[...,None]*np.array([1.5,1.25,.95])
 return color
def down(t,n):
 k=N//n;return t.reshape(n,k,n,k,3).mean((1,3))
def loadmaps(t):return {n:encode(down(t,n)).astype(float)/255 for n in (64,128,256)}
def pred(q,t):return q['R']+q['W'][:,None]*sample_tex(t,projected(q['v']))
def main():
 # Ordinary presets selected independently on three nearby camera poses, never chosen per held-out view.
 tr=[sample(56,p,1,steps=64) for p in [-7,0,8]]
 keys=list(tr[0]['ordinary'])
 gloss=min((k for k in keys if k.startswith('gloss')),key=lambda k:np.mean([metric(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 refra=min((k for k in keys if k.startswith('refract')),key=lambda k:np.mean([metric(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 best=min([gloss,refra],key=lambda k:np.mean([metric(q,q['ordinary'][k])['roi_RGB_RMS'] for q in tr]))
 mean=np.maximum(0,sum(np.sum(q['W'][:,None]*(q['ref']-q['R']),axis=0) for q in tr)/sum(np.sum(q['W']**2) for q in tr))
 raw=sample(BDS,0,1,bake=True,steps=64,ordinary=False)
 bmaps=loadmaps(bake(raw));artmap=encode(authored()).astype(float)/255
 for n,t in bmaps.items():Image.fromarray(np.rint(t*255).astype(np.uint8)).save(OUT/f'bake_{n}.png')
 Image.fromarray(np.rint(artmap*255).astype(np.uint8)).save(OUT/'authored_256.png')
 rows=[];chosen={};poses={128:[0,6,18,34],256:[0,6,18],64:[0,18],32:[0,18],16:[0,18]}
 for size,ps in poses.items():
  for p in ps:
   q=sample(size,p,1 if size>=128 else 2,steps=64)
   methods={'gloss':q['ordinary'][gloss],'refraction':q['ordinary'][refra],'ordinary':q['ordinary'][best],'mean':q['R']+q['W'][:,None]*mean,'authored':pred(q,artmap)}
   methods.update({f'bake{n}':pred(q,t) for n,t in bmaps.items()});rows.append({'size':size,'angle_deg':p,'light_changed':False,'metrics':{m:metric(q,x) for m,x in methods.items()},'tail_mean':q['tail_mean'],'tail_max':q['tail_max']})
   if p==0 or (p==18 and size>=128):chosen[(size,p)]=[render(q,methods[m]) for m in ('gloss','refraction','authored','bake128','bake256')]+[render(q,q['ref'])]
   print('rendered',size,p,flush=True)
  if size in (128,256):
   q=sample(size,6,1,changed=True);methods={'ordinary':q['ordinary'][best],'authored':pred(q,artmap),'bake128':pred(q,bmaps[128]),'bake256':pred(q,bmaps[256])}
   rows.append({'size':size,'angle_deg':6,'light_changed':True,'metrics':{m:metric(q,x) for m,x in methods.items()},'tail_mean':q['tail_mean'],'tail_max':q['tail_max']})
 def sheet(sizes,path):
  n=max(x[0] for x in sizes)+28;W=n*6;H=38+sum(size+46 for size,p in sizes);im=Image.new('RGB',(W,H),(20,23,27));d=ImageDraw.Draw(im);d.text((8,7),'Actual screen pixels: fixed-view internal color texture versus normal material and trace',(235,235,235));y=30
  labs=['Glossy','Simple refr.','Authored facets','Baked 128','Baked 256','64-step ref']
  for size,p in sizes:
   for i,a in enumerate(chosen[(size,p)]):u=np.rint(np.clip(b.tone(a),0,1)*255).astype(np.uint8);im.paste(Image.fromarray(u),(i*n+(n-len(u))//2,y));d.text((i*n+5,y+size+15),labs[i],(235,235,235))
   d.text((5,y+size+29),f'{size}px | view angle {p} degrees',(190,200,210));y+=size+46
  im.save(path,quality=94,subsampling=0)
 sheet([(16,0),(32,0),(64,0),(128,0),(128,18)],OUT/'small.jpg')
 sheet([(256,0),(256,18)],OUT/'close.jpg')
 meta={'maps_RGB8_bytes':{n:n*n*3 for n in bmaps},'maps_RGBA8_bytes':{n:n*n*4 for n in bmaps},'logical_reads_each_map':2,'best':best,'gloss':gloss,'refraction':refra,'bake_tail':{'mean':raw['tail_mean'],'max':raw['tail_max']},'rows':rows}
 (OUT/'results.json').write_text(json.dumps(meta,indent=2));print('done',len(rows),best,flush=True)
if __name__=='__main__':main()
