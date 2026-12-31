from pathlib import Path
import ctypes as C,time,json,hashlib,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).parent
lib=C.CDLL(str(ROOT/'weave.so'))
class Stats(C.Structure):_fields_=[(x,C.c_uint64) for x in ('rays','shadow_rays','hits','shadow_hits','ellipse_tests','height_samples')]
lib.setup.argtypes=[C.c_int];lib.setup.restype=C.c_int;lib.copy_top.argtypes=[C.c_void_p];lib.geomstats.argtypes=[C.c_void_p];lib.audit.argtypes=[C.c_int,C.c_void_p]
lib.render.argtypes=[C.c_int,C.c_int,C.c_double,C.c_int,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
MODE=['flat pattern','native normal map','strong heightfield + shadow','smooth yarn, no shadow','smooth yarn + shadow','3-fiber physical bundle','7-fiber geometric reference']
def srgb(x):
 x=np.clip(x,0,1);return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def display(x):return np.rint(srgb(x/(1+x))*255).astype(np.uint8)
def render(mode,view,phase,n=256,aa=2,steps=512):
 rgb=np.zeros((n,n,3),np.float32);cov=np.zeros((n,n),np.float32);depth=cov.copy();st=Stats();t=time.perf_counter();lib.render(mode,view,phase,n,n,aa,steps,rgb.ctypes.data,cov.ctypes.data,depth.ctypes.data,C.byref(st));dt=time.perf_counter()-t
 assert np.isfinite(rgb).all() and np.isfinite(depth).all() and np.min(cov)>=0 and np.max(cov)<=1
 stats={k:int(getattr(st,k)) for k,_ in st._fields_}|{'seconds_CPU':dt,'coverage_mean':float(cov.mean())}
 print('RENDER',MODE[mode],view,phase,'s',round(dt,3),'shadow%',round(100*st.shadow_hits/max(1,st.shadow_rays),2),flush=True)
 return rgb,cov,depth,stats
def fonts():
 try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14),ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',17)
 except OSError:return ImageFont.load_default(),ImageFont.load_default()
def sheet(rows,labels,rowlabels,path,n,title):
 font,bold=fonts();pad=32;head=39;im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));d=ImageDraw.Draw(im);d.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(img),(x*n,head+y*(n+pad)));d.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);d.text((x*n+5,head+y*(n+pad)+n+17),rowlabels[y],fill=(195,207,219),font=font)
 im.save(path,quality=89,subsampling=1)
def stats(x):return {'rms':float(np.sqrt(np.mean(x*x))),'p99':float(np.percentile(np.abs(x),99)),'max':float(np.max(np.abs(x)))}
def metric(a,b):
 x,cv,d,st=a;y,rv,rd,rt=b;ok=(cv>.5)&(rv>.5);l=x@np.array([.2126,.7152,.0722]);r=y@np.array([.2126,.7152,.0722])
 return {'RGB_linear':stats(x-y),'coverage':stats(cv-rv),'false_front':int(np.sum((cv>.5)&(rv<=.5))),'miss_front':int(np.sum((cv<=.5)&(rv>.5))),'shared_depth':stats((d-rd)[ok]) if np.any(ok)else None,'edge_rms':float(np.sqrt((np.mean(np.diff(l,axis=0)**2)+np.mean(np.diff(l,axis=1)**2))*.5)),'reference_edge_rms':float(np.sqrt((np.mean(np.diff(r,axis=0)**2)+np.mean(np.diff(r,axis=1)**2))*.5))}
def maps(m,out):
 a=np.empty((m,m,12),np.float32);lib.copy_top(a.ctypes.data);mask=a[:,:,10]>.5
 rgb=np.rint(srgb(np.maximum(a[:,:,7:10],0))*255).astype(np.uint8);alpha=np.where(mask,255,0).astype(np.uint8)
 Image.fromarray(np.concatenate((rgb,alpha[...,None]),-1)).save(out/'top-albedo-rgba.png')
 nr=np.rint(np.clip((a[:,:,1:4]+1)*.5,0,1)*255).astype(np.uint8);nr[~mask]=[128,128,255]
 Image.fromarray(nr).save(out/'top-normal.png')
 h=np.rint(np.clip((a[:,:,0]+.24)/.54,0,1)*65535).astype(np.uint16);h[~mask]=0;Image.fromarray(h).save(out/'top-height-r16.png')
 Image.fromarray(alpha).save(out/'top-mask.png')
 return {'map_n':m,'occupied_fraction':float(mask.mean()),'height_range':[float(a[:,:,0][mask].min()),float(a[:,:,0][mask].max())],'height_export_min':-.24,'height_export_max':.30,'native_maps':'source projected from actual geometric reference, height and mask both required; no source artist asset'}
def pilot():
 t=time.perf_counter();assert lib.setup(512)==0;print('SETUP',time.perf_counter()-t,flush=True)
 for mode in [0,1,2,6]:render(mode,3,0,n=96,aa=1,steps=384)
 audit=np.zeros(7,np.float64);lib.audit(96,audit.ctypes.data);print('AUDIT',audit.tolist(),flush=True)
def run():
 n=256;aa=2;m=768;steps=512;out=ROOT/'results';out.mkdir(exist_ok=True)
 t=time.perf_counter();assert lib.setup(m)==0;setup_seconds=time.perf_counter()-t;print('SETUP',setup_seconds,flush=True)
 topinfo=maps(m,out);g=np.zeros(9,np.uint64);lib.geomstats(g.ctypes.data);audit=np.zeros(7,np.float64);lib.audit(256,audit.ctypes.data);print('AUDIT',audit.tolist(),flush=True)
 # Same rendering in all modes; top raycast unusually strong baseline and explicit CPU hit shadows.
 rows={};measure={}
 for view in [0,1,3]:
  for mode in range(7):
   r=render(mode,view,0,n,aa,steps);rows[(mode,view,0)]=r
   Image.fromarray(display(r[0])).save(out/f'view{view}-mode{mode}.jpg',quality=94,subsampling=1)
  ref=rows[(6,view,0)]
  measure[str(view)]={MODE[k]:{'stats':rows[(k,view,0)][3],'metrics':metric(rows[(k,view,0)],ref)} for k in range(7)}
 for mode in range(7):rows[(mode,1,1)]=render(mode,1,1,n,aa,steps)
 refdelta=rows[(6,1,1)][0]-rows[(6,1,0)][0]
 temporal={MODE[k]:{'motion_error_to_geometric_reference':stats((rows[(k,1,1)][0]-rows[(k,1,0)][0])-refdelta),'motion_rms':stats(rows[(k,1,1)][0]-rows[(k,1,0)][0]),'phase1_CPU':rows[(k,1,1)][3]} for k in range(7)}
 sheet([[display(rows[(k,v,0)][0]) for k in range(7)] for v in [0,1,3]],MODE,['close swatch','grazing edge','macro yarn close-up'],out/'full-comparison.jpg',n,'Original damask-inspired weave | actual CPU geometric ray intersections vs surface maps')
 sel=[0,1,2,4,6];labels=[MODE[k] for k in sel]
 sheet([[display(rows[(k,v,0)][0]) for k in sel] for v in [3,1]],labels,['macro crossings','grazing edge'],out/'compact-comparison.jpg',n,'CPU interlaced silk-like yarns | same authored motif, light, view')
 sheet([[display(rows[(k,1,p)][0]) for k in sel] for p in [0,1]],labels,['phase 0','moving camera + light'],out/'motion-comparison.jpg',n,'Matched grazing motion | CPU only')
 rec={'render_n':n,'supersamples_per_pixel':aa*aa,'topmap':topinfo,'setup_seconds_CPU':setup_seconds,'heightfield_steps':steps,'geometry':[{'tier':k,'segments':int(g[3*k]),'fiber_lobes':int(g[3*k+1]),'calculated_mesh_triangles_12ring_no_caps':int(g[3*k+2])} for k in range(3)],'analytic_audit':{'random_rays':256,'compared_brute_and_analytic':int(audit[0]),'worst_depth_discrepancy':float(audit[1]),'analytic_only_brute_missed':int(audit[2]),'discrepancy_gt_1e-4_or_brute_only':int(audit[3]),'top384_768_both_hit':int(audit[4]),'top384_768_hit_disagreement':int(audit[5]),'top384_768_max_depth_delta':float(audit[6])},'views':measure,'temporal':temporal}
 (out/'results.json').write_text(json.dumps(rec,indent=2));print('RESULTS',out,flush=True)
if __name__=='__main__':pilot() if '--pilot' in sys.argv else run()
