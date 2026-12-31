"""Independent actual-screen-footprint CPU optical witness, ordinary material baselines first.
Original virtual faceted cuts using prior public Mathdot authored convex geometry idea.
No game asset, native renderer or GPU inference."""
import os,sys,math,time,json
os.environ["OPENBLAS_NUM_THREADS"]="1"
import numpy as np
from scipy.spatial import ConvexHull
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
ROOT=Path(__file__).parent
EPS=1e-8;H=1080;FOV=55.;FOCAL=H/(2*math.tan(math.radians(FOV)/2));PATCH=72;AA=4
SIZES=[4,8,16,32]
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-15)
def planes(cut):
 pts=[]
 for rad,z,n,phase in [(cut[0],.36,8,math.pi/8),(.84,.16,8,0),(1.,0.,16,0),(cut[1],-.53,8,math.pi/8),(.025,-.83,8,0)]:
  for i in range(n):a=2*math.pi*i/n+phase;pts.append((rad*math.cos(a),rad*math.sin(a),z))
 q=ConvexHull(pts).equations;u=[]
 for x in q:
  if not any(np.max(abs(x-y))<1e-8 for y in u):u.append(x)
 return np.array(u)
CUTS=[{'cut':(.52,.37),'ior':2.42,'tint':np.array([.94,.96,1.]),'absorb':np.array([.025,.018,.012]),'name':'clear high-IOR'}, {'cut':(.65,.48),'ior':1.76,'tint':np.array([.23,.53,.90]),'absorb':np.array([.55,.20,.035]),'name':'blue sapphire-like'}]
def basis(v):r=norm(np.cross([0,0,1.],v));return r,np.cross(v,r)
def state(p):
 # Heldout orbit/light changes with subpixel phase. Original virtual generic scene.
 a=.3+p*.37;e=math.radians(63-9*math.sin(p*.65));V=np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)]);r,u=basis(V)
 return V,r,u,float(.37*math.sin(1.7*p)),float(.31*math.cos(1.3*p))
def camera(size,p,aa):
 V,r,u,px,py=state(p);dist=math.sqrt((2*FOCAL/size)**2+1) # sphere apparent diameter exactly size pixels
 grid=(np.arange(PATCH*aa)+.5)/aa-PATCH/2
 x,y=np.meshgrid(grid-px,grid[::-1]+py);d=norm(-V+x.ravel()[:,None]*r/FOCAL+y.ravel()[:,None]*u/FOCAL)
 return np.broadcast_to(V*dist,d.shape).copy(),d,(V,r,u),dist
def intersect(o,d,P,inside=False):
 n=P[:,:3];b=P[:,3];a=o@n.T+b;v=d@n.T
 with np.errstate(divide='ignore',invalid='ignore'):t=-a/v
 if inside:
  t=np.where((v>1e-10)&(t>EPS),t,np.inf);j=np.argmin(t,axis=1);return t[np.arange(len(o)),j],n[j]
 lo=np.where(v<-1e-10,t,-np.inf);hi=np.where(v>1e-10,t,np.inf);j=np.argmax(lo,axis=1);ent=lo[np.arange(len(o)),j];ext=np.min(hi,axis=1)
 ok=(ent>EPS)&(ext>=ent)&~np.any((abs(v)<=1e-10)&(a>EPS),axis=1)
 return ok,ent,n[j]
def refract(d,n,n1,n2):
 eta=n1/n2;c=np.clip(-np.sum(d*n,axis=1),0,1);k=1-eta*eta*(1-c*c);ct=np.sqrt(np.maximum(k,0))
 tr=norm(eta*d+(eta*c-ct)[:,None]*n);rr=norm(d+(2*c)[:,None]*n)
 rs=(n1*c-n2*ct)/np.maximum(n1*c+n2*ct,1e-15);rp=(n1*ct-n2*c)/np.maximum(n1*ct+n2*c,1e-15)
 R=np.where(k<=0,1,.5*(rs*rs+rp*rp));return tr,rr,R,k>0
def sky(d,p,blur=1.0):
 # Bright studio-window and darker outdoor/indoor-like original environment. Not game screenshots.
 a=norm(np.array([-.8,-.4+.13*math.sin(p),1.]));b=norm(np.array([.98,.22*math.cos(p),.48]));c=norm(np.array([-.2,1.,.18]))
 v=np.broadcast_to([.10,.12,.15],d.shape).copy()
 strength=.35+.65*(.5+.5*math.cos(p*.57))
 for axis,power,col in [(a,30,[6.8,6.5,5.9]),(b,100,[3.0,3.7,4.3]),(c,16,[.40,1.15,2.0])]:
  v+=np.maximum(0,d@axis)[:,None]**(power*blur)*np.asarray(col)*strength*(.65+.35*blur)
 return np.minimum(v,12.)
def backing(x,y,mounted):
 # Original neutral patterned cloth and an opaque gold setting at the back.
 rr=np.hypot(x,y);cloth=np.stack((.065+.016*np.sin(4*x+2*y),.052+.011*np.sin(3*y),.045+.012*np.cos(3*x-y)),-1)
 weave=.006*np.sin(19*x)*np.cos(17*y)
 cloth+=weave[...,None];ring=(rr>1.02)&(rr<1.20)
 disk=np.broadcast_to([.33,.16,.047],cloth.shape).copy()*(.75+.25*np.cos(8*np.arctan2(y,x))**2)[...,None]
 if mounted:return np.where((rr<1.21)[...,None],disk,cloth)
 return np.where(ring[...,None],disk,cloth+.050*(.5+.5*np.sin(6*x-4*y))[...,None])
def radiance(o,d,frame,p,mounted,blur=1.0):
 V,r,u=frame;den=d@V;tt=(-1.10-o@V)/np.where(abs(den)>1e-10,den,1e-10)
 hit=(den<-.025)&(tt>0)&(tt<100);P=o+tt[:,None]*d
 bg=backing(P@r,P@u,mounted);e=sky(d,p,blur)
 return np.where(hit[:,None],bg,e)
def trace(o,d,n,P,ior,absorb,frame,p,mounted,maxstep=64,cheap=False):
 tr,rr,F,_=refract(d,n,1,ior);acc=F[:,None]*radiance(o,rr,frame,p,mounted);w=(1-F)[:,None]*np.ones((len(o),3));idx=np.arange(len(o));position=o+tr*EPS*4;direc=tr;out={};work=0;reads=len(o)
 for s in range(1,maxstep+1):
  if not len(idx):break
  t,N=intersect(position,direc,P,True)
  if not np.all(np.isfinite(t)):raise RuntimeError('lost internal ray')
  position2=position+t[:,None]*direc;w[idx]*=np.exp(-absorb*t[:,None]);trans,re,R,ok=refract(direc,-N,ior,1)
  jj=idx[ok];acc[jj]+=w[jj]*(1-R[ok,None])*radiance(position2[ok],trans[ok],frame,p,mounted);reads+=int(ok.sum());w[idx]*=R[:,None];work+=len(idx)
  if cheap and s in (1,2,3):
   # Positive tail closure using current internal direction and environment/background, not ground truth.
   out[str(s)]=acc.copy()
   fill=acc.copy();fill[idx]+=w[idx]*radiance(position2,re,frame,p,mounted)
   out[str(s)+'_tail']=fill
  keep=np.max(w[idx],axis=1)>1e-6;idx=idx[keep];direc=re[keep];position=position2[keep]+direc*EPS*4
 return acc,out,{'plane_tests':int(work*len(P)),'env_queries':reads,'mean_tail_bound':float(np.mean(w)*12),'max_tail_bound':float(np.max(w)*12),'tail_over_point1':int(np.sum(np.max(w,axis=1)*12>.1)),'tail_weights':w}
def raw(size,p,cut,mounted,aa,do_cheap=False):
 P=planes(cut['cut']);o,d,frame,dist=camera(size,p,aa)
 near=np.sum(np.cross(o,d)**2,axis=1)<=1.0000001 # authored gem lies within radius-1 sphere
 local,t,n=intersect(o[near],d[near],P);hits=np.flatnonzero(near)[local];ok=np.zeros(len(o),bool);ok[hits]=True;v=o[hits]+t[local,None]*d[hits];dr=d[hits];N=n[local];eta=cut['ior']
 bg=radiance(o,d,frame,p,mounted);tr,rr,F,_=refract(dr,N,1,eta)
 # Ordinary, strong static metallic/roughness artist presets and one-bend refraction proxies.
 c=np.clip(-np.sum(dr*N,-1),0,1);tint=cut['tint'];F0=((eta-1)/(eta+1))**2
 presets={}
 for metallic in (0.,.35,.70,1.):
  for diffuse in (.07,.18,.32,.5):
   for rough in (1.,.45):
    refl=radiance(v,rr,frame,p,mounted,rough);f0=(1-metallic)*F0+metallic*tint;fr=f0+(1-f0)*(1-c[:,None])**5
    presets[f'opaque_{metallic}_{diffuse}_{rough}']=fr*refl+(1-fr)*tint*diffuse
 # Strong simple one-bend environment and screen-space ordinary transmission, same reference behind.
 E=radiance(v,rr,frame,p,mounted);z=radiance(v,tr,frame,p,mounted)
 V,r,u=frame
 for strength in (.25,.65,1.):
  for tone in (.5,1.):
   shifted=norm(dr+strength*.12*(N-V*(N@V)[:,None]))
   screen=radiance(v,shifted,frame,p,mounted)
   presets[f'simple_entry_{strength}_{tone}']=F[:,None]*E+(1-F[:,None])*(strength*z+(1-strength)*bg[ok])*tint*tone
   presets[f'simple_screen_{strength}_{tone}']=F[:,None]*E+(1-F[:,None])*screen*tint*tone
 if do_cheap:
  _,cheap,st=trace(v,dr,N,P,eta,cut['absorb'],frame,p,mounted,3,True);st.pop('tail_weights');stats={'cheap_max':st};ref=None
 else:
  ref,cheap,stats=trace(v,dr,N,P,eta,cut['absorb'],frame,p,mounted,192,False)
  tail=np.zeros_like(bg);tail[ok]=stats.pop('tail_weights')*12;pixel=tail.reshape(PATCH,aa,PATCH,aa,3).mean((1,3));stats['pixel_tail_bound_max']=float(pixel.max());stats['pixel_tail_bound_mean_covered']=float(pixel.sum()/max(1,3*ok.reshape(PATCH,aa,PATCH,aa).mean((1,3)).sum()))
 # Actual rendered image at specified screen pixel footprint, including shared cloth/backing context.
 def image(x):
  a=bg.copy();a[ok]=x;return a.reshape(PATCH,aa,PATCH,aa,3).mean((1,3))
 mask=ok.reshape(PATCH,aa,PATCH,aa).mean((1,3))
 return {k:image(v) for k,v in presets.items()},image(ref) if ref is not None else None,mask,{k:image(v) for k,v in cheap.items()},stats,dist
def tone(x):z=np.maximum(x,0);z=z/(1+z);return z**(1/2.2)
def metric(a,b,mask):
 d=tone(a)-tone(b);roi=mask>0;q=d[roi];pix=np.max(abs(d),axis=-1)
 # Largest 4-connected component with visibly appreciable display-code change, not perceptual guarantee.
 changed=(pix>10/255)&roi;todo=set(map(tuple,np.argwhere(changed)));maxc=0
 while todo:
  stack=[todo.pop()];n=0
  while stack:
   y,x=stack.pop();n+=1
   for p in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
    if p in todo:todo.remove(p);stack.append(p)
  maxc=max(n,maxc)
 return {'roi_RGB_RMS':float(np.sqrt(np.mean(q*q))),'whole_patch_RMS':float(np.sqrt(np.mean(d*d))),'roi_p99':float(np.quantile(abs(q),.99)),'changed_10codes':int(changed.sum()),'largest_connected_change':maxc,'gem_coverage_pixels':float(mask.sum()),'mean_luminance':float(np.mean(tone(a)[roi]))}
def sheet(rows,labels,rowlabels,path):
 W=PATCH+8;HH=PATCH+30;im=Image.new('RGB',(W*len(labels),45+HH*len(rows)),(22,25,29));D=ImageDraw.Draw(im)
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',11);title=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
 D.text((6,4),'1:1 screen pixels | virtual jewelry, CPU',font=title,fill=(235,235,235))
 for y,row in enumerate(rows):
  for x,a in enumerate(row):
   im.paste(Image.fromarray(np.rint(np.clip(tone(a),0,1)*255).astype(np.uint8)),(x*W+4,45+y*HH));D.text((x*W+3,45+y*HH+PATCH+1),labels[x],font=font,fill=(240,240,240));D.text((x*W+3,45+y*HH+PATCH+14),rowlabels[y],font=font,fill=(180,191,208))
 im.save(path,quality=96,subsampling=0)
def main():
 pilot='--pilot' in sys.argv;out=ROOT/('pilot' if pilot else 'results');out.mkdir(exist_ok=True);aa=2 if pilot else AA
 train=[.2,1.7,3.8];held=[.73,2.31,4.59,5.47];sizes=[4,8,16,32] if pilot else SIZES
 # Train strongest ordinary choices first, before any cheap transport candidate.
 result={'projection':{'height':H,'vertical_fov':FOV,'focal_px':FOCAL,'diameters_table':[{str(cm)+'cm':FOCAL*(cm/100)/d for cm in (1,2,3,5,10)}|{'distance_m':d} for d in (2,3,4,6,8)]},'aa':aa*aa,'ordinary_training':[],'heldout':[]};prefs={}
 for ci,cut in enumerate(CUTS):
  for mount in (False,True):
   scores={}
   for p in train:
    A,B,M,C,st,d=raw(24,p,cut,mount,aa,False)
    for key,x in A.items():scores.setdefault(key,[]).append(metric(x,B,M)['roi_RGB_RMS'])
   op=min((k for k in scores if k.startswith('opaque')),key=lambda k:np.mean(scores[k]));ref=min((k for k in scores if k.startswith('simple')),key=lambda k:np.mean(scores[k]))
   best=min((op,ref),key=lambda k:np.mean(scores[k]));prefs[(ci,mount)]=(op,ref,best)
   result['ordinary_training'].append({'cut':ci,'mounted':mount,'best_opaque':op,'best_simple':ref,'best':best,'scores':{k:float(np.mean(v)) for k,v in scores.items()}})
 # First evaluate ordinary only at actual heldout screen size. Gate opportunities based on >=4 connected
 # differing pixels >10 codes in at least 2 heldout states at 8px or larger. No psychophysical claim.
 cache={};opp={}
 for ci,cut in enumerate(CUTS):
  for mount in (False,True):
   op,ref,best=prefs[(ci,mount)]
   for size in sizes:
    n=0
    for p in held:
     A,B,M,C,st,d=raw(size,p,cut,mount,aa,False);O=A[op];R=A[ref];B0=A[best];m=metric(B0,B,M);n+=int(m['largest_connected_change']>=4)
     cache[(ci,mount,size,p)]=(O,R,B0,B,M,st,d)
     result['heldout'].append({'cut':ci,'mounted':mount,'size':size,'phase':p,'ordinary_opaque':metric(O,B,M),'ordinary_simple':metric(R,B,M),'ordinary_best':m,'ref_tail':st})
    opp[(ci,mount,size)]=bool(size>=8 and n>=2)
    print('ordinary',ci,mount,size,n,'opportunity',opp[(ci,mount,size)],flush=True)
 # Evaluate cheap only where ordinary baseline difference is materially present at actual size.
 pics={};candidate_records=[];motion=[]
 for ci,cut in enumerate(CUTS):
  for mount in (False,True):
   for size in sizes:
    prev_base=None;prev_q=None
    for p in held:
     O,R,B0,B,M,st,d=cache[(ci,mount,size,p)];pred={}
     if opp[(ci,mount,size)]:
      A,B2,M2,C,st2,d2=raw(size,p,cut,mount,aa,True);assert np.array_equal(M,M2)
      pred={k:metric(v,B,M) for k,v in C.items()}
      candidate_records.append({'cut':ci,'mounted':mount,'size':size,'phase':p,'methods':pred,'cheap_max':st2['cheap_max']})
      # Fixed 3-bounce tail shown; do not pick per-view oracle.
      q=C['3_tail']
     else:q=B0
     db=tone(B0)-tone(B);dq=tone(q)-tone(B)
     if prev_base is not None:motion.append({'cut':ci,'mounted':mount,'size':size,'phase':p,'ordinary_best_motion_RMS':float(np.sqrt(np.mean((db-prev_base)**2))),'candidate_motion_RMS':float(np.sqrt(np.mean((dq-prev_q)**2)))})
     prev_base=db;prev_q=dq
     if p==held[1]:pics[(ci,mount,size)]=(O,R,q,B)
 result['opportunity']=[{'cut':c,'mounted':m,'size':s,'eligible':v} for (c,m,s),v in opp.items()];result['candidate']=candidate_records;result['motion']=motion
 for ci in range(2):
  for mount in (False,True):
   rows=[pics[(ci,mount,s)] for s in sizes];sheet(rows,['Glossy PBR','Simple refr.','3 paths/keep','Optical ref.'],[str(s)+'px'+('' if opp[(ci,mount,s)] else ' keep') for s in sizes],out/f'cut{ci}_mounted{int(mount)}.jpg')
 (out/'results.json').write_text(json.dumps(result,indent=2));print('done',len(result['heldout']),len(candidate_records))
if __name__=='__main__':main()
