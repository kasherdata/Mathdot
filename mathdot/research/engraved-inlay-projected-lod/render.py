"""CPU rendered matched authored relief, projected LOD score, and heldout camera/light transition audit."""
from pathlib import Path
import ctypes as C,time,json,sys,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from author import generate,macro,K,field,shape
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'tracer.so'))
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int;lib.make_top.argtypes=[C.c_int];lib.make_top.restype=C.c_int
lib.copy_top.argtypes=[C.c_void_p];lib.audit.argtypes=[C.c_int,C.c_void_p];lib.set_camera.argtypes=[C.c_double]*4
lib.render.argtypes=[C.c_int,C.c_int,C.c_double,C.c_int,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
MODES={0:'Flat PBR',1:'Baked normal PBR',2:'Strong heightfield + shadow',3:'Mid mesh + baked normal',5:'Fine actual geometry'}
def display(v):
 v=np.maximum(v,0);v=1.6*v/(1+1.6*v);return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
def image(v):return np.rint(np.clip(display(v),0,1)*255).astype(np.uint8)
def init(n):
 t=time.perf_counter();ms,meta=generate();nodes=[]
 for i,(a,ids) in enumerate(ms):nodes.append(lib.set_mesh(i,a.ctypes.data,ids.ctypes.data,len(a)));assert nodes[-1]>0
 assert lib.make_top(n)==0
 # Nested regular diagonal triangulations: PL difference affine on fine triangles, max at fine vertices.
 x=np.linspace(-1,1,513);X,Y=np.meshgrid(x,x);fine=macro(X,Y)+shape(field(X,Y))
 a=fine[::2,::2];z=fine.copy();z[1::2,::2]=(a[:-1]+a[1:])*.5;z[::2,1::2]=(a[:,:-1]+a[:,1:])*.5
 z[1::2,1::2]=(a[:-1,:-1]+a[1:,1:])*.5
 meta['mid_vs_fine_PL_max_abs_on_common_rectangular_domain']=float(np.max(abs(z-fine)))
 meta['macro_vs_fine_bound_common_domain']=.012+2*K*(2/96)**2
 meta['setup_CPU_seconds']=time.perf_counter()-t;meta['BVH_nodes']=nodes;print('SETUP',meta,flush=True);return meta
def render(mode,p,n,aa=2,steps=384):
 elev,span,phase,pan,az=p;lib.set_camera(elev,span,pan,az)
 rgb=np.empty((n,n,3),np.float32);cov=np.empty((n,n),np.float32);dep=cov.copy();lab=np.empty((n,n,5),np.float32);st=Stats()
 t=time.perf_counter();lib.render(mode,0,phase,n,n,aa,steps,rgb.ctypes.data,cov.ctypes.data,dep.ctypes.data,lab.ctypes.data,C.byref(st));dt=time.perf_counter()-t
 assert np.isfinite(rgb).all() and np.isfinite(dep).all() and np.isfinite(lab).all() and np.max(abs(lab.sum(-1)-cov))<1e-6
 return rgb,cov,dep,lab,{'seconds_CPU':dt}|{k:int(getattr(st,k)) for k,_ in st._fields_}
def metrics(a,b):
 x,c,d,l,_=a;y,C,D,L,_=b;mask=(c+C)>0;err=display(x)[mask]-display(y)[mask];cov=c[mask]-C[mask];lab=l[mask]-L[mask]
 return {'display_rgb_RMS':float(np.sqrt(np.mean(err**2))),'display_rgb_p99':float(np.quantile(abs(err),.99)),'coverage_RMS':float(np.sqrt(np.mean(cov*cov))),'material_fraction_RMS':float(np.sqrt(np.mean(lab*lab))),'false_fg':int(np.sum((c>.5)&(C<=.5))),'active_pixels':int(mask.sum())}
def score(p,n,dh,style):
 elev,span,phase,pan,az=p;e=elev*math.pi/180
 base=n/span*dh
 # Orthographic displacement screen norm exact for vertical height, ignoring actual border tessellation.
 if style=='distance':return base
 if style=='screen':return base*math.cos(e)
 # Relative projective texture displacement upper bound from vertical height, and possible shadow footprint
 # shift along actual light directions, deliberately conservative geometry bound, NOT a BRDF/radiometric bound.
 light1=np.array([-.43+.8*math.sin(phase),-.50,.28+.48*(.5+.5*math.cos(phase))])
 light2=np.array([.72,.38+.02*phase,.55])
 shadow=max(np.linalg.norm(l[:2])/l[2] for l in (light1,light2))
 return base*(1/math.sin(e)+shadow)
def accepted(m):return m['display_rgb_RMS']<=.030 and m['display_rgb_p99']<=.13 and m['coverage_RMS']<=.070
def select(p,n,meta,th,style,prev=None,hyster=.15):
 # Strongest simple tier gate plus fixed whole-patch hysteresis. Fine always valid, no mesh blending.
 heights={1:meta['macro_vs_fine_bound_common_domain'],3:meta['mid_vs_fine_PL_max_abs_on_common_rectangular_domain']}
 for k in (1,3):
  cut=th*(1+hyster if prev==k else 1-hyster if prev is not None else 1)
  if score(p,n,heights[k],style)<=cut:return k
 return 5
def compare(rows,n,meta,style,th,hyster):
 prev=None;counts={1:0,3:0,5:0};violations=0;rs=[];ps=[];war=[];last=None;switches=0
 for p,r in rows:
  k=select(p,n,meta,th,style,prev,hyster);counts[k]+=1
  ma=metrics(r[k],r[5]);violations+=int(not accepted(ma));rs.append(ma['display_rgb_RMS']);ps.append(k)
  delta=display(r[k][0])-display(r[5][0])
  if last is not None:
   war.append(float(np.sqrt(np.mean((delta-last)**2))));switches+=int(k!=prev)
  last=delta;prev=k
 return {'style':style,'threshold':th,'hysteresis':hyster,'counts':counts,'violations':violations,'mean_RMS':float(np.mean(rs)),'max_RMS':max(rs),'mean_temporal_err':float(np.mean(war)) if war else 0,'max_temporal_err':max(war,default=0),'switches':switches,'selected_modes':ps,'mean_triangle_proxy':sum(counts[k]*meta[{1:'macro_triangles',3:'mid_triangles',5:'fine_triangles'}[k]] for k in counts)/len(rows)}
def sheet(rows,labels,rowlabels,path,n,title):
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16);pad=34;head=40
 im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));d=ImageDraw.Draw(im);d.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(img),(x*n,head+y*(n+pad)));d.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);d.text((x*n+5,head+y*(n+pad)+n+18),rowlabels[y],fill=(193,202,214),font=font)
 im.save(path,quality=91,subsampling=1)
def main():
 pilot='--pilot' in sys.argv;n=128 if pilot else 256;out=ROOT/('pilot' if pilot else 'results');out.mkdir(exist_ok=True)
 meta=init(384 if pilot else 768);audit=np.zeros(6,np.float64);lib.audit(24 if pilot else 64,audit.ctypes.data);print('AUDIT',audit.tolist(),flush=True)
 views=[(70,2.18,.45,0,-.85),(16,1.02,2.45,.28,-.4),(39,.78,1.30,.10,-1.2)]
 modes=list(MODES);full=[];record={}
 for i,p in enumerate(views):
  row={k:render(k,p,n,1 if pilot else 2,384) for k in modes};full.append([image(row[k][0]) for k in modes]);record[str(i)]={str(k):{'metric':metrics(row[k],row[5]),'stats':row[k][4]} for k in modes};print('VIEW',i,record[str(i)],flush=True)
 sheet(full,list(MODES.values()),['front inlay','grazing light close','macro engraved groove'],out/'close-comparison.jpg',n,'Original gold inlay in steel | matched CPU PBR and actual geometry')
 if pilot:return
 # Train on 18 deterministic discrete states; heldout ordered paths have independently shifted angles,
 # zoom and phase; an abrupt camera/light change controls hysteresis.
 size=96
 trainp=[(e,s,ph,.03,-.8) for e in (20,45,75) for s in (2.4,5.2,10.) for ph in (.3,2.8)]
 stream=[]
 for i in range(18):
  t=i/17;stream.append((24+42*math.sin(math.pi*t),2.35+8.4*math.sin(math.pi*t)**2,.16+4.9*t,.12*math.sin(5*t),-.64+.25*t))
 for i in range(12):
  t=i/11;stream.append((17+54*(1-math.cos(2*math.pi*t))*.5,3.2+5.3*(.5+.5*math.cos(2*math.pi*t)),4.65-4.8*t,-.13+.16*t,-1.26+.32*t))
 def batch(ps,name):
  rows=[]
  for i,p in enumerate(ps):
   r={k:render(k,p,size,2) for k in (1,3,5)};rows.append((p,r));print('BATCH',name,i,[(k,round(metrics(r[k],r[5])['display_rgb_RMS'],5)) for k in (1,3)],flush=True)
  return rows
 train=batch(trainp,'train');held=batch(stream,'held')
 thresholds=np.geomspace(.002,4.,50);policies=[]
 for style in ('distance','screen','shift_shadow'):
  tr=[compare(train,size,meta,style,float(t),0) for t in thresholds]
  safe=[z for z in tr if z['violations']==0]
  chosen=min(safe,key=lambda v:(v['mean_triangle_proxy'],v['mean_RMS'])) if safe else tr[0]
  policies.extend([{'train':chosen,'heldout':compare(held,size,meta,style,chosen['threshold'],h)} for h in (0,.15,.35)])
 # Equal work matched oracle and tradeoff curves rather than unconditional confidence.
 curve={style:[compare(held,size,meta,style,float(t),0) for t in thresholds] for style in ('distance','screen','shift_shadow')}
 chosen=min(policies,key=lambda v:(v['heldout']['violations'],v['heldout']['mean_triangle_proxy'],v['heldout']['mean_temporal_err']))
 # Show selected and reference for 4 held-out representative frames enlarged only for page readability,
 # not claimed native 256 px detail. Close sheet is actual 256 native.
 sel=[0,5,10,18,23,29];small=[]
 for i in sel:
  p,r=held[i];k=chosen['heldout']['selected_modes'][i];small.append([image(r[1][0]),image(r[3][0]),image(r[k][0]),image(r[5][0])])
 sheet(small,['Normal PBR','Mid geometry','Selected','Fine reference'],[str(i)+' | '+str(chosen['heldout']['selected_modes'][i]) for i in sel],out/'lod-transition.jpg',size,'Heldout transitions: actual renders')
 result={'geometry':meta,'audit':audit.tolist(),'full_views':record,'training_states':trainp,'heldout_states':stream,'gates':{'roi_display_rgb_rms':.03,'roi_p99':.13,'coverage_rms':.07},'policies':policies,'heldout_curve':curve,'picked_for_display_only':chosen,'per_frame_metrics':{'train':[{k:metrics(r[k],r[5]) for k in (1,3)} for _,r in train],'heldout':[{k:metrics(r[k],r[5]) for k in (1,3)} for _,r in held]}}
 (out/'results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':main()
