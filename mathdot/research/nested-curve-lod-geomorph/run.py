"""Actual CPU near/far perspective render: abrupt, dither, ideal crossfade, nested geometry transition."""
from pathlib import Path
import ctypes as C,math,time,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from morph import build,merge
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'tracer.so'))
class Stats(C.Structure):_fields_=[(k,C.c_uint64) for k in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int
lib.ornament_render.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_double,C.c_double,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
def setmesh(which,data,mode,s=0):
 t=time.perf_counter();a,i=merge(data,mode,s);nodes=lib.set_mesh(which,a.ctypes.data,i.ctypes.data,len(a));assert nodes>0
 return {'triangles':len(a),'nodes':nodes,'build_CPU_seconds':time.perf_counter()-t}
def dir(a,e):
 a,e=np.radians([a,e]);return np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
def render(k,p,n,aa,shadow):
 az,el,d,laz,lel=p;V=dir(az,el);L=dir(laz,lel);N=n*aa
 a=np.empty((N,N,3),np.float32);c=np.empty((N,N),np.float32);dep=c.copy();st=Stats();t=time.perf_counter()
 lib.ornament_render(k,np.ascontiguousarray(V).ctypes.data,np.ascontiguousarray(L).ctypes.data,d,35.,N,1,int(shadow),a.ctypes.data,c.ctypes.data,dep.ctypes.data,C.byref(st));assert np.isfinite(a).all()
 return a,c,dep,{'seconds_CPU':time.perf_counter()-t}|{key:int(getattr(st,key)) for key,_ in st._fields_}
def down(x,n,aa):
 a,c,d,s=x;return a.reshape(n,aa,n,aa,3).mean((1,3)),c.reshape(n,aa,n,aa).mean((1,3)),d.reshape(n,aa,n,aa).mean((1,3)),s
def tone(x):
 z=np.maximum(0,x)*1.5;z=z/(1+z);return np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
def metric(a,b):
 x,c,d,_=a;y,C,D,_=b;mask=(c+C)>0;err=tone(x)[mask]-tone(y)[mask];co=c[mask]-C[mask];lin=x[mask]-y[mask]
 return {'rgb_RMS':float(np.sqrt(np.mean(err*err))),'rgb_p99':float(np.quantile(abs(err),.99)),'linear_RGB_RMS':float(np.sqrt(np.mean(lin*lin))),'coverage_RMS':float(np.sqrt(np.mean(co*co))),'coverage_IoU':float(np.minimum(c,C).sum()/max(1e-9,np.maximum(c,C).sum())),'false_fg':int(np.sum((c>.5)&(C<=.5))),'missing_fg':int(np.sum((C>.5)&(c<=.5)))}
def fade(a,b,s,n,aa,style,idx):
 if s<=0:return a
 if s>=1:return b
 N=n*aa
 if style=='linear':w=np.full((N,N),s,np.float32)
 else:
  y,x=np.mgrid[:N,:N]
  # Fixed screen-space hash dither, plus independently time-scrambled stress control.
  v=x.astype(np.uint32)*np.uint32(0x9e3779b1)^y.astype(np.uint32)*np.uint32(0x85ebca77)
  if style=='temporal_dither':v^=np.uint32((idx*0x7feb352d)&0xffffffff)
  v^=v>>16;v*=np.uint32(0x7feb352d);v^=v>>15;v*=np.uint32(0x846ca68b);v^=v>>16
  w=((v&0xffffff).astype(float)/16777216.<s).astype(np.float32)
 return a[0]*(1-w[...,None])+b[0]*w[...,None],a[1]*(1-w)+b[1]*w,a[2]*(1-w)+b[2]*w,{'compositing':style}
def alpha(d):
 q=np.clip((9.0-d)/3.6,0,1);return float(q*q*(3-2*q))
def sheet(rows,labels,rowlabels,path,n,title):
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15);pad=34;head=40
 im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));D=ImageDraw.Draw(im);D.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(np.rint(np.clip(tone(img),0,1)*255).astype(np.uint8)),(x*n,head+y*(n+pad)));D.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);D.text((x*n+5,head+y*(n+pad)+n+18),rowlabels[y],fill=(193,202,214),font=font)
 im.save(path,quality=91,subsampling=1)
def main():
 pilot='--pilot' in sys.argv;out=ROOT/('pilot' if pilot else 'results');out.mkdir(exist_ok=True)
 t=time.perf_counter();data,meta=build();meta['setup_CPU_seconds']=time.perf_counter()-t
 fine=setmesh(2,data,'fine');low=setmesh(0,data,'coarse');qem=setmesh(3,data,'qem')
 print('mesh',fine,low,qem,'eligible',sum(x['eligible'] for x in meta['component_records']),'/',len(data),flush=True)
 meta['mesh']={'fine':fine,'coarse':low,'qem':qem};meta['qem_triangle_delta']=qem['triangles']-low['triangles']
 # True endpoint tests against actual independent coarse/fine mesh with same camera rays and self-shadow.
 audit=[]
 for p in [(23,18,5.7,37,34),(67,-8,7.3,110,25),(119,32,9.2,183,42)]:
  for s,k in [(0,0),(1,2)]:
   setmesh(1,data,'morph',s);a=down(render(1,p,64,2,True),64,2);b=down(render(k,p,64,2,True),64,2);audit.append({'alpha':s,'p':p,'metric':metric(a,b),'max_rgb':float(np.max(abs(a[0]-b[0]))),'coverage_exact':bool(np.array_equal(a[1],b[1]))})
 print('ENDPOINTS',audit,flush=True)
 n=64 if pilot else 112;aa=1 if pilot else 2;num=9 if pilot else 29
 path=[]
 for i in range(num):
  t=i/(num-1);d=4.4+6.6*np.sin(np.pi*t)**2;path.append((11+154*t,10+25*np.sin(2*np.pi*t+.1),float(d),28+215*t,21+25*np.sin(np.pi*t*1.9)**2))
 def frame(p,n,aa,shadow,i):
  s=alpha(p[2]);F=render(2,p,n,aa,shadow);G=render(0,p,n,aa,shadow);Q=render(3,p,n,aa,shadow)
  if s<=0:M=G;st={'triangles':low['triangles'],'build_CPU_seconds':0}
  elif s>=1:M=F;st={'triangles':fine['triangles'],'build_CPU_seconds':0}
  else:st=setmesh(1,data,'morph',s);M=render(1,p,n,aa,shadow)
  rows={'fine':F,'coarse':G,'qem_coarse':Q,'abrupt':F if s>=.5 else G,'qem_abrupt':F if s>=.5 else Q,'dither':fade(G,F,s,n,aa,'dither',i),'temporal_dither':fade(G,F,s,n,aa,'temporal_dither',i),'crossfade':fade(G,F,s,n,aa,'linear',i),'morph':M}
  f=fine['triangles'];g=low['triangles'];q=qem['triangles'];between=0<s<1
  work={'fine':f,'coarse':g,'qem_coarse':q,'abrupt':f if s>=.5 else g,'qem_abrupt':f if s>=.5 else q,'dither':f+g if between else f if s>=1 else g,'temporal_dither':f+g if between else f if s>=1 else g,'crossfade':f+g if between else f if s>=1 else g,'morph':f if s>0 else g}
  rr={k:down(v,n,aa) for k,v in rows.items()};return rr,{'alpha':s,'work_triangles':work,'morph_build':st,'metrics':{k:metric(v,rr['fine']) for k,v in rr.items()},'render_stats':{k:v[3] for k,v in rr.items()}}
 seq=[];prev={}
 for i,p in enumerate(path):
  r,m=frame(p,n,aa,True,i)
  for k,v in r.items():
   delta=tone(v[0])-tone(r['fine'][0]);m['metrics'][k]['motion_error_RMS']=float(np.sqrt(np.mean((delta-prev[k])**2))) if k in prev else None;prev[k]=delta
  seq.append(m);print('FRAME',i,round(m['alpha'],3),[(k,round(v['rgb_RMS'],5)) for k,v in m['metrics'].items() if k in ('abrupt','crossfade','dither','morph','qem_abrupt')],flush=True)
 # Three actual high resolution observations across the two switching events.
 choices=sorted(range(num),key=lambda i:abs(seq[i]['alpha']-.5));sel=sorted(set([choices[0],choices[1],min(range(num),key=lambda i:abs(seq[i]['alpha']-.18))]));panels=[];hi=[]
 size=128 if pilot else 256
 for i in sel:
  r,m=frame(path[i],size,1 if pilot else 2,True,i);panels.append([r[k][0] for k in ('abrupt','qem_abrupt','dither','crossfade','morph','fine')]);hi.append({'i':i,'m':m})
 sheet(panels,['Abrupt curve LOD','Abrupt conventional QEM','Complementary dither','Ideal crossfade','Nested geomorph','Always fine geometry'],['frame '+str(i)+' | alpha '+str(round(seq[i]['alpha'],2)) for i in sel],out/'comparison.jpg',size,'Original openwork ornament | matched CPU near/far LOD transitions')
 if pilot:return
 # Independent no-shadow control over the actual transition sequence.
 controls=[];prev={}
 for i,p in enumerate(path):
  if not 0<seq[i]['alpha']<1:continue
  r,m=frame(p,n,aa,False,i);controls.append({'i':i,'m':m})
 stat={}
 for k in seq[0]['metrics']:
  rows=[a['metrics'][k] for a in seq];tr=[i for i,a in enumerate(seq) if 0<a['alpha']<1];mot=[i for i in range(1,num) if seq[i]['alpha']!=seq[i-1]['alpha'] and (i in tr or i-1 in tr)]
  stat[k]={'mean_RGB_RMS':float(np.mean([x['rgb_RMS'] for x in rows])),'mean_coverage_IoU':float(np.mean([x['coverage_IoU'] for x in rows])),'transition_mean_RGB_RMS':float(np.mean([rows[i]['rgb_RMS'] for i in tr])),'transition_p99_RMS':float(np.mean([rows[i]['rgb_p99'] for i in tr])),'transition_motion_RMS':float(np.mean([rows[i]['motion_error_RMS'] for i in mot])),'transition_motion_max':float(np.max([rows[i]['motion_error_RMS'] for i in mot])),'all_motion_RMS':float(np.mean([x['motion_error_RMS'] for x in rows if x['motion_error_RMS'] is not None])),'triangle_mean':float(np.mean([a['work_triangles'][k] for a in seq]))}
 result={'meta':meta,'endpoints':audit,'path':path,'sequence':seq,'hi':hi,'no_shadow_controls':controls,'summary':stat,'sample_size':n,'AA':aa*aa,'fine_endpoint_only_note':'actual fine with coherent parallel-transport frames, same known authored centerlines as prior openwork, not byte-identical previous frame topology'}
 (out/'results.json').write_text(json.dumps(result,indent=2));print('SUMMARY',json.dumps(stat),flush=True)
if __name__=='__main__':main()
