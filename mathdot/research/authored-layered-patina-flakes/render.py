from pathlib import Path
import ctypes as C,time,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from author import generate,macro,K
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'tracer.so'))
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int;lib.make_top.argtypes=[C.c_int];lib.make_top.restype=C.c_int
lib.copy_top.argtypes=[C.c_void_p];lib.audit.argtypes=[C.c_int,C.c_void_p]
lib.render.argtypes=[C.c_int,C.c_int,C.c_double,C.c_int,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
MODE=['Flat painted PBR','Normal-mapped PBR','Strong heightfield + shadow','Raised flat flakes + shadow','Curled flakes, no shadow','Actual curled-layer reference']
def srgb(v):v=np.clip(v,0,1);return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)
def display(v):v=1.42*v;return np.rint(srgb(v/(1+v))*255).astype(np.uint8)
def init(n):
 t=time.perf_counter();ms,meta=generate();times={'author_seconds':time.perf_counter()-t};nodes=[]
 for i,(a,ids) in enumerate(ms):
  t=time.perf_counter();r=lib.set_mesh(i,a.ctypes.data,ids.ctypes.data,len(a));assert r>0;nodes.append(r);times['BVH'+str(i)+'_seconds']=time.perf_counter()-t
 t=time.perf_counter();assert lib.make_top(n)==0;times['top_seconds']=time.perf_counter()-t
 print('SETUP',times,'meshes',[len(x[0]) for x in ms],'flakes',meta['paint_flakes'],flush=True)
 return meta,times,nodes
def render(mode,view,phase,n=256,aa=2,steps=512):
 rgb=np.empty((n,n,3),np.float32);cov=np.empty((n,n),np.float32);dep=cov.copy();lab=np.empty((n,n,5),np.float32);st=Stats()
 t=time.perf_counter();lib.render(mode,view,phase,n,n,aa,steps,rgb.ctypes.data,cov.ctypes.data,dep.ctypes.data,lab.ctypes.data,C.byref(st));dt=time.perf_counter()-t
 assert np.isfinite(rgb).all() and np.isfinite(dep).all() and np.isfinite(lab).all()
 assert np.max(np.abs(lab.sum(-1)-cov))<1e-6
 stats={k:int(getattr(st,k)) for k,_ in st._fields_}|{'seconds_CPU':dt,'coverage':float(cov.mean()),'material_visibility':[float(z) for z in lab.mean((0,1))]}
 print('RENDER',MODE[mode],view,phase,'s',round(dt,3),'shadow%',round(100*st.shadow_hits/max(1,st.shadow_rays),2),flush=True)
 return rgb,cov,dep,lab,stats
def stats(x):return {'rms':float(np.sqrt(np.mean(x*x))),'p99':float(np.percentile(np.abs(x),99)),'max':float(np.max(np.abs(x)))}
def metric(x,y):
 a,c,d,l,st=x;b,v,e,m,r=y;ok=(c>.5)&(v>.5);com=(l.sum(-1)>.5)&(m.sum(-1)>.5)
 li=a@np.array([.2126,.7152,.0722]);lr=b@np.array([.2126,.7152,.0722])
 return {'linear_RGB':stats(a-b),'coverage':stats(c-v),'false_foreground':int(np.sum((c>.5)&(v<=.5))),'missing_foreground':int(np.sum((v>.5)&(c<=.5))),'common_depth':stats((d-e)[ok]) if np.any(ok) else None,'material_fraction':stats(l-m),'dominant_visible_material_disagreement':int(np.count_nonzero((l.argmax(-1)!=m.argmax(-1))&com)),'edge_RMS':float(np.sqrt((np.mean(np.diff(li,axis=0)**2)+np.mean(np.diff(li,axis=1)**2))*.5)),'reference_edge_RMS':float(np.sqrt((np.mean(np.diff(lr,axis=0)**2)+np.mean(np.diff(lr,axis=1)**2))*.5))}
def fonts():
 try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14),ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
 except OSError:return ImageFont.load_default(),ImageFont.load_default()
def sheet(rows,labels,rowlabels,path,n,title):
 font,bold=fonts();pad=34;head=40;im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));d=ImageDraw.Draw(im);d.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(img),(x*n,head+y*(n+pad)));d.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);d.text((x*n+5,head+y*(n+pad)+n+18),rowlabels[y],fill=(193,202,214),font=font)
 im.save(path,quality=90,subsampling=1)
def map_export(n,out):
 a=np.empty((n,n,11),np.float32);lib.copy_top(a.ctypes.data);mask=a[:,:,9]>.5;alpha=np.where(mask,255,0).astype(np.uint8)
 rgb=np.rint(srgb(a[:,:,4:7])*255).astype(np.uint8);Image.fromarray(np.concatenate((rgb,alpha[...,None]),-1)).save(out/'top-albedo-rgba.png')
 # World normal baked into local analytic macro-frame tangent normal for native PBR.
 y,x=np.mgrid[:n,:n];x=-1+(x+.5)*2/n;y=-1+(y+.5)*2/n;z=macro(x,y);N=np.stack((2*K*x,2*K*y,np.ones_like(x)),-1);N/=np.linalg.norm(N,axis=-1,keepdims=True)
 T=np.stack((np.ones_like(x),np.zeros_like(x),-2*K*x),-1);T/=np.linalg.norm(T,axis=-1,keepdims=True);B=np.cross(N,T)
 v=a[:,:,1:4];nr=np.stack((np.sum(v*T,axis=-1),np.sum(v*B,axis=-1),np.sum(v*N,axis=-1)),-1);nr=np.rint(np.clip(nr*.5+.5,0,1)*255).astype(np.uint8);nr[~mask]=[128,128,255];Image.fromarray(nr).save(out/'top-normal-tangent.png')
 mr=np.rint(np.clip(a[:,:,8],0,1)*255).astype(np.uint8);ro=np.rint(np.clip(a[:,:,7],0,1)*255).astype(np.uint8);Image.fromarray(mr).save(out/'top-metallic.png');Image.fromarray(ro).save(out/'top-roughness.png')
 h=a[:,:,0]-z;mn=-.012;mx=.060;assert h[mask].min()>=mn and h[mask].max()<=mx
 hv=np.rint(np.clip((h-mn)/(mx-mn),0,1)*65535).astype(np.uint16);hv[~mask]=0;Image.fromarray(hv).save(out/'top-height-relative-r16.png');Image.fromarray(alpha).save(out/'top-mask.png')
 return {'map_size':n,'occupied_fraction':float(mask.mean()),'top_relative_height_min':float(h[mask].min()),'top_relative_height_max':float(h[mask].max()),'height_r16_range':[mn,mx],'baked_top_material_fractions':[float(np.mean((a[:,:,10]==k)&mask)) for k in range(5)],'normal_map':'analytic macro tangent relative; CPU renderer world normals'}
def pilot():
 m,t,b=init(384);audit=np.zeros(6,np.float64);lib.audit(48,audit.ctypes.data);print('AUDIT',audit.tolist(),flush=True)
 out=ROOT/'pilot';out.mkdir(exist_ok=True)
 for mode in [0,1,2,5]:
  for view in [0,2]:
   q=render(mode,view,0,128,1,384);Image.fromarray(display(q[0])).save(out/f'{mode}-{view}.jpg',quality=94)
def run():
 n=256;aa=2;res=768;steps=512;out=ROOT/'results';out.mkdir(exist_ok=True)
 m,t,b=init(res);top=map_export(res,out);audit=np.zeros(6,np.float64);lib.audit(128,audit.ctypes.data);print('AUDIT',audit.tolist(),flush=True)
 rows={};measure={}
 for view in [0,1,2]:
  for k in range(6):
   z=render(k,view,0,n,aa,steps);rows[(k,view,0)]=z
   Image.fromarray(display(z[0])).save(out/f'view{view}-mode{k}.jpg',quality=93,subsampling=1)
  measure[str(view)]={MODE[k]:{'stats':rows[(k,view,0)][4],'metrics':metric(rows[(k,view,0)],rows[(5,view,0)])} for k in range(6)}
 for k in range(6):rows[(k,1,1)]=render(k,1,1,n,aa,steps)
 d=rows[(5,1,1)][0]-rows[(5,1,0)][0]
 temporal={MODE[k]:{'motion_rgb_error_to_ref':stats((rows[(k,1,1)][0]-rows[(k,1,0)][0])-d),'motion_rgb_RMS':stats(rows[(k,1,1)][0]-rows[(k,1,0)][0]),'phase1_CPU':rows[(k,1,1)][4]} for k in range(6)}
 sheet([[display(rows[(k,v,0)][0]) for k in range(6)] for v in [0,1,2]],MODE,['plate / close','grazing','macro chipped edges'],out/'full-comparison.jpg',n,'Original curved weathered bronze armor | CPU PBR with actual virtual paint layers')
 sel=[0,1,2,3,5];sheet([[display(rows[(k,v,0)][0]) for k in sel] for v in [2,1]],[MODE[k] for k in sel],['macro chipped edges','grazing plate'],out/'compact-comparison.jpg',n,'Actual curled paint flakes vs baked maps | original virtual bronze material, matched CPU lighting')
 sheet([[display(rows[(k,1,p)][0]) for k in sel] for p in [0,1]],[MODE[k] for k in sel],['phase 0','moving light + camera'],out/'motion-comparison.jpg',n,'Weathered bronze | same moving CPU material light')
 rec={'render_n':n,'AA_rays_per_pixel':aa*aa,'top_steps':steps,'geometry':m,'BVH_nodes':b,'setup_CPU_seconds':t,'topmap':top,'audit':{'rays':128,'BVH_brute_shared_hits':int(audit[0]),'BVH_disagreement':int(audit[1]),'BVH_max_t_delta':float(audit[2]),'top384_768_shared':int(audit[3]),'top_hit_disagreement':int(audit[4]),'top_max_t_delta':float(audit[5])},'views':measure,'temporal':temporal,'material_label_order':['exposed bronze','oxide','paint top','paint underside','paint edge']}
 (out/'results.json').write_text(json.dumps(rec,indent=2));print('RESULTS',out)
if __name__=='__main__':pilot() if '--pilot' in sys.argv else run()
