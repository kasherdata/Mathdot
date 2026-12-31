"""CPU perspective comparison for authored openwork ornament, standard oct impostor and layered depth splats."""
from pathlib import Path
import ctypes as C, math, time,json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from author import shape
ROOT=Path(__file__).parent;lib=C.CDLL(str(ROOT/'tracer.so'))
class Stats(C.Structure):_fields_=[(k,C.c_uint64) for k in ('primary','shadow_rays','primary_hits','shadow_hits','node_tests','tri_tests','height_samples')]
lib.set_mesh.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_int];lib.set_mesh.restype=C.c_int
lib.ornament_capture.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_void_p]
lib.ornament_render.argtypes=[C.c_int,C.c_void_p,C.c_void_p,C.c_double,C.c_double,C.c_int,C.c_int,C.c_int,C.c_void_p,C.c_void_p,C.c_void_p,C.POINTER(Stats)]
R=1.10;SPAN=2.3;GRID=5;FOV=35.
BG=np.array([.026,.031,.041])
def norm(v):return v/np.maximum(1e-15,np.linalg.norm(v,axis=-1,keepdims=True))
def frame(V):
 ref=np.array([0.,1,0]) if abs(V[2])>.97 else np.array([0.,0,1]);r=norm(np.cross(ref,V));u=norm(np.cross(V,r));return r,u
def oct_decode(x,y):
 z=1-abs(x)-abs(y)
 if z<0:x,y=(1-abs(y))*(1 if x>=0 else -1),(1-abs(x))*(1 if y>=0 else -1)
 return norm(np.array([x,y,z],float))
def oct_encode(V):
 q=V/np.sum(abs(V));x,y,z=q
 return np.array([x,y]) if z>=0 else np.array([(1-abs(y))*(1 if x>=0 else -1),(1-abs(x))*(1 if y>=0 else -1)])
def nodes(V):
 u=np.clip((oct_encode(V)+1)*(GRID-1)/2,0,GRID-1);i=np.minimum(GRID-2,np.floor(u).astype(int));d=u-i;x,y=i;fx,fy=d
 if fx+fy<=1:return [(y*GRID+x,1-fx-fy),(y*GRID+x+1,fx),((y+1)*GRID+x,fy)]
 return [((y+1)*GRID+x+1,fx+fy-1),((y+1)*GRID+x,1-fx),(y*GRID+x+1,1-fy)]
def pack(a):
 # Actual 12 bytes/texel: R16 depth, RG16 oct normal, RGB8 color, R8 rough, R16 component/valid.
 N=a[...,1:4];q=N/np.maximum(1e-15,np.sum(abs(N),axis=-1,keepdims=True));x,y,z=q[...,0],q[...,1],q[...,2]
 o=np.stack((np.where(z<0,(1-abs(y))*np.where(x>=0,1,-1),x),np.where(z<0,(1-abs(x))*np.where(y>=0,1,-1),y)),-1)
 dt=np.dtype([('depth','<u2'),('normal','<u2',(2,)),('color','u1',(3,)),('rough','u1'),('id','<u2')]);p=np.empty(a.shape[:-1],dt)
 p['depth']=np.rint(np.clip((a[...,0]+R)/(2*R),0,1)*65535).astype(np.uint16);p['normal']=np.rint(np.clip(o*.5+.5,0,1)*65535).astype(np.uint16);p['color']=np.rint(np.clip(a[...,4:7],0,1)*255).astype(np.uint8);p['rough']=np.rint(np.clip(a[...,7],0,1)*255).astype(np.uint8);p['id']=np.where(a[...,8]>=0,a[...,8],65535).astype(np.uint16)
 d=p['depth'].astype(float)*2*R/65535-R;o=p['normal'].astype(float)*2/65535-1;x=o[...,0];y=o[...,1];z=1-abs(x)-abs(y);xx=np.where(z<0,(1-abs(y))*np.where(x>=0,1,-1),x);yy=np.where(z<0,(1-abs(x))*np.where(y>=0,1,-1),y);N=norm(np.stack((xx,yy,z),-1))
 c=p['color'].astype(float)/255;rough=p['rough'].astype(float)/255;ids=p['id'].astype(int)
 out=np.concatenate((d[...,None],N,c,rough[...,None],ids[...,None]),-1)
 valid=a[...,8]>=0;err=float(np.max(abs(out[...,0][valid]-a[...,0][valid]))) if np.any(valid) else 0
 return p,out,err
def atlas(N,layers):
 dirs=[oct_decode(x,y) for y in np.linspace(-1,1,GRID) for x in np.linspace(-1,1,GRID)]
 source=[];packed=[];errors=[];t=time.perf_counter()
 for V in dirs:
  a=np.empty((N,N,layers,9),np.float32);lib.ornament_capture(np.ascontiguousarray(V).ctypes.data,N,layers,a.ctypes.data)
  assert np.isfinite(a).all();p,q,e=pack(a);packed.append(p);source.append(q);errors.append(e)
 source=np.array(source);packed=np.array(packed)
 print('atlas',N,layers,'bytes',packed.nbytes,'maxdeptherr',max(errors),'s',time.perf_counter()-t,flush=True)
 return {'n':N,'layers':layers,'dirs':dirs,'a':source,'bytes':packed.nbytes,'depth_error':max(errors),'occupied':[int(np.sum(packed['id'][...,l]!=65535)) for l in range(layers)]}
def pcam(V,d,n):
 r,u=frame(V);f=n/(2*math.tan(math.radians(FOV)/2));y,x=np.mgrid[:n,:n];dv=norm(-V+r*(x[...,None]+.5-n/2)/f-u*(y[...,None]+.5-n/2)/f)
 return V*d,dv.reshape(-1,3),r,u,f
def capture_mesh(k,V,L,d,n,aa,shadow):
 a=np.empty((n,n,3),np.float32);c=np.empty((n,n),np.float32);depth=c.copy();st=Stats();t=time.perf_counter()
 lib.ornament_render(k,np.ascontiguousarray(V).ctypes.data,np.ascontiguousarray(L).ctypes.data,d,FOV,n,aa,int(shadow),a.ctypes.data,c.ctypes.data,depth.ctypes.data,C.byref(st))
 assert np.isfinite(a).all();return a,c,depth,{'seconds_CPU':time.perf_counter()-t}|{key:int(getattr(st,key)) for key,_ in st._fields_}
def sample(A,k,p,l=0):
 r,u=frame(A['dirs'][k]);N=A['n'];x=(p@r/SPAN+.5)*N;y=(.5-p@u/SPAN)*N
 ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);ok=(ix>=0)&(ix<N)&(iy>=0)&(iy<N);q=A['a'][k,np.clip(iy,0,N-1),np.clip(ix,0,N-1),l]
 return q,ok&(q[...,8]!=65535)
def visibility(A,p,L):
 k=int(np.argmax(np.array(A['dirs'])@L));q,ok=sample(A,k,p);vl=A['dirs'][k];bias=.009+SPAN/A['n']*.55
 return ~(ok&(q[...,0]>p@vl+bias))
def shade(p,m,V,L,shadow,A):
 N=norm(m[...,1:4]);N=np.where((np.sum(N*V,-1)<0)[...,None],-N,N);nv=np.maximum(1e-5,np.sum(N*V,-1));rough=np.clip(m[...,7],.09,1);a2=rough**4;metal=np.array([.98,.94,.65,.68])[m[...,8].astype(int)%4];c=m[...,4:7];F0=.04*(1-metal[...,None])+c*metal[...,None]
 Fenv=F0+(1-F0)*(1-nv[...,None])**5;Rr=N*2*np.sum(N*V,-1,keepdims=True)-V;k=norm(np.array([-.43,-.50,.78]));f=norm(np.array([.71,.38,.55]));aa=.13+.48*rough;bb=.24+.38*rough
 x=np.exp((Rr@k-1)/np.maximum(.01,aa*aa))*.16/(aa*aa);y=np.exp((Rr@f-1)/np.maximum(.01,bb*bb))*.13/(bb*bb)
 env=np.array([.12,.145,.17])+x[...,None]*np.array([1.1,.88,.68])+y[...,None]*np.array([.45,.62,.94]);col=c*.115*(1-metal[...,None])+Fenv*env*.4
 nl=np.maximum(0,np.sum(N*L,-1));H=norm(V+L);nh=np.maximum(0,np.sum(N*H,-1));vh=np.clip(np.sum(V*H,-1),0,1);D=a2/(np.pi*np.maximum(1e-6,nh*nh*(a2-1)+1)**2)
 vis=.5/np.maximum(1e-6,nl*np.sqrt(nv*nv*(1-a2)+a2)+nv*np.sqrt(nl*nl*(1-a2)+a2));F=F0+(1-F0)*(1-vh[...,None])**5;kd=(1-F)*c*(1-metal[...,None])/np.pi
 oc=visibility(A,p,L) if shadow else np.ones(len(p),bool)
 return col+(kd+F*(D*vis)[...,None])*np.array([2.9,2.6,2.25])*(nl*oc)[...,None]
def finish(rgb,cov,dep,n,aa,stats):
 return (rgb.reshape(n,aa,n,aa,3).mean((1,3)).astype(np.float32),cov.reshape(n,aa,n,aa).mean((1,3)).astype(np.float32),dep.reshape(n,aa,n,aa).mean((1,3)).astype(np.float32),stats)
def ordinary(A,V,L,d,n,aa,parallax,shadow):
 N=n*aa;eye,ray,r,u,f=pcam(V,d,N);t0=-d/(ray@V);allq=[];P=[];T=[];w=[];hits=[];work=0;t=time.perf_counter()
 for k,wk in nodes(V):
  source=A['dirs'][k];den=ray@source;tt=t0.copy();p=eye+tt[:,None]*ray;q,ok=sample(A,k,p);work+=len(ray)
  if parallax:
   # Stronger ordinary depth impostor: fixed 32 interval search from front of capture depth support.
   # A hit requires direct same source texel/ID at its solved depth; no depth averaging across discontinuities.
   tA=(R-eye@source)/den;tB=(-R-eye@source)/den;lo=np.minimum(tA,tB);hi=np.maximum(tA,tB)
   best=np.full(len(ray),np.inf);winner=q.copy();valid=np.zeros(len(ray),bool)
   for j in range(33):
    idx=np.flatnonzero(~valid);z=lo[idx]+(hi[idx]-lo[idx])*j/32
    if not len(idx):break
    Q,O=sample(A,k,eye+z[:,None]*ray[idx]);work+=len(idx);candidate=(Q[:,0]-eye@source)/den[idx]
    qq,check=sample(A,k,eye+candidate[:,None]*ray[idx]);work+=len(idx)
    good=O&check&(qq[:,8]==Q[:,8])&(abs(qq[:,0]-Q[:,0])<1e-7)&(candidate>=lo[idx])&(candidate<=hi[idx])
    order=idx[good];valid[order]=True;best[order]=candidate[good];winner[order]=qq[good]
   ok=valid;tt=np.where(valid,best,t0);q=winner
  p=eye+tt[:,None]*ray
  p2=p+source*(q[...,0]-p@source)[:,None];allq.append(q);P.append(p2);T.append(tt);w.append(wk);hits.append(ok)
 q=np.stack(allq);p=np.stack(P);tt=np.stack(T);valid=np.stack(hits);weights=np.asarray(w)[:,None]*valid
 coverage=np.clip(weights.sum(0),0,1)
 if parallax:
  nearest=np.min(np.where(valid,tt,np.inf),axis=0);weights*=abs(tt-nearest)<=.045
  # Depth-select without erroneous alpha attenuation due removing inconsistent farther views.
  # Use opaque subpixel when any depth-verified positive exists, conventional hard visibility.
  coverage=np.any(weights>0,axis=0).astype(float)
  weights/=np.maximum(1e-10,weights.sum(0))
 rgb=np.zeros((len(ray),3))
 for j in range(3):
  ok=weights[j]>0
  if np.any(ok):rgb[ok]+=shade(p[j][ok],q[j][ok],-ray[ok],L,shadow,A)*weights[j][ok,None]
 z=np.sum(weights*tt,axis=0)/np.maximum(1e-10,weights.sum(0));rgb+=BG*(1-coverage[:,None])
 return finish(rgb,coverage,z*coverage,n,aa,{'seconds_CPU':time.perf_counter()-t,'lookup_proxy':work})
def splat(A,V,L,d,n,aa,layer_count,shadow):
 N=n*aa;eye,ray,r,u,f=pcam(V,d,N);hits=np.full(len(ray),np.inf);mat=np.zeros((len(ray),9));point=np.zeros((len(ray),3));support=[];work=0;clipped=0;t=time.perf_counter()
 for k,w in nodes(V):
  if w<1e-8:continue
  s=A['dirs'][k];sx,sy=frame(s);Q=A['a'][k,:,:,:layer_count];y,x,l=np.indices(Q.shape[:-1]);valid=(Q[...,8]!=65535)
  m=Q[valid];px=(x[valid]+.5)/A['n']*SPAN-SPAN/2;py=SPAN/2-(y[valid]+.5)/A['n']*SPAN
  p=px[:,None]*sx+py[:,None]*sy+m[...,0,None]*s;normal=m[:,1:4];den=normal@s;facing=np.sum(normal*norm(eye-p),-1)>.035
  ok=facing&(abs(den)>.15);p=p[ok];normal=normal[ok];m=m[ok];px=px[ok];py=py[ok];den=den[ok]
  z=d-p@V;cx=f*(p@r)/z+N/2-.5;cy=-f*(p@u)/z+N/2-.5
  # Actual tangent plane square footprint in capture chart. Refuse near-tangent/huge splat.
  half=SPAN/(2*A['n']);corn=[]
  for da,db in ((-1,-1),(1,-1),(1,1),(-1,1)):
   v=(sx*da+sy*db)*half;P=p+v-(normal@v/den)[:,None]*s;D=d-P@V
   corn.append(np.stack((f*(P@r)/D+N/2-.5,-f*(P@u)/D+N/2-.5),-1))
  corn=np.stack(corn);rad=np.ceil(np.max(np.abs(corn-np.stack((cx,cy),-1)),axis=(0,2))).astype(int)+1;clipped+=int(np.sum(rad>7))
  valid=rad<=7;p=p[valid];normal=normal[valid];m=m[valid];px=px[valid];py=py[valid];cx=cx[valid];cy=cy[valid];rad=rad[valid]
  bx=np.rint(cx).astype(int);by=np.rint(cy).astype(int);seen=np.zeros(len(ray),bool)
  if not len(rad):support.append(seen);continue
  maxrad=int(np.max(rad))
  for dy in range(-maxrad,maxrad+1):
   for dx in range(-maxrad,maxrad+1):
    ix=bx+dx;iy=by+dy;ok=(rad>=max(abs(dx),abs(dy)))&(ix>=0)&(ix<N)&(iy>=0)&(iy<N)
    ids=np.flatnonzero(ok)
    if not len(ids):continue
    i=iy[ids]*N+ix[ids];vr=ray[i];dn=np.sum(vr*normal[ids],-1);ss=np.sum((p[ids]-eye)*normal[ids],-1)/np.where(abs(dn)>1e-9,dn,1e-9)
    P=eye+vr*ss[:,None];good=(dn<-.035)&(ss>0)&(abs(P@sx-px[ids])<=half*1.025)&(abs(P@sy-py[ids])<=half*1.025)
    i=i[good];ss=ss[good];P=P[good];ids=ids[good];work+=len(good);seen[i]=True
    if not len(i):continue
    # Resolve duplicate sample owners deterministically using nearest target-ray plane intersection.
    order=np.lexsort((ss,i));ii=i[order];first=np.r_[True,ii[1:]!=ii[:-1]];pick=order[first];i=i[pick];ss=ss[pick];ids=ids[pick];P=P[pick];good=ss<hits[i];i=i[good];hits[i]=ss[good];point[i]=P[good];mat[i]=m[ids[good]]
  support.append(seen)
 ok=np.isfinite(hits);rgb=np.tile(BG,(len(ray),1));rgb[ok]=shade(point[ok],mat[ok],-ray[ok],L,shadow,A)
 dep=np.where(ok,hits,0);union=np.any(support,axis=0) if support else np.zeros(len(ray),bool);inter=np.all(support,axis=0) if support else union
 iou=float(inter.sum()/max(1,union.sum()))
 return finish(rgb,ok.astype(float),dep,n,aa,{'seconds_CPU':time.perf_counter()-t,'sample_candidate_proxy':work,'clipped_tangent_splats':clipped,'coverage_consensus':iou})
def tone(x):
 z=np.maximum(0,x)*1.5;z=z/(1+z);return np.where(z<=.0031308,12.92*z,1.055*z**(1/2.4)-.055)
def metric(a,b):
 x,c,d,_=a;y,C,D,_=b;mask=(c+C)>0;err=tone(x)[mask]-tone(y)[mask];co=c[mask]-C[mask]
 return {'rgb_RMS':float(np.sqrt(np.mean(err*err))),'rgb_p99':float(np.quantile(abs(err),.99)),'coverage_RMS':float(np.sqrt(np.mean(co*co))),'false_fg':int(np.sum((c>.5)&(C<=.5))),'missing_fg':int(np.sum((C>.5)&(c<=.5))),'coverage_IoU':float(np.minimum(c,C).sum()/max(1e-9,np.maximum(c,C).sum()))}
def direction(a,e):a,e=np.radians([a,e]);return np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)])
def bound(A,V,d,n):
 r,u=frame(V);B=np.stack((r,u));f=n/(2*np.tan(np.radians(FOV)/2));bs=[]
 for k,w in nodes(V):
  if w<1e-8:continue
  Br=np.stack(frame(A['dirs'][k]));gap=np.linalg.norm(B-Br,2);b=f*(R*gap/(d-R)+R*R/(d*(d-R)));bs.append(b)
 return max(bs,default=np.inf)
def sheet(rows,labels,rowlabels,path,n,title):
 font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13);bold=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',15);pad=34;head=40
 im=Image.new('RGB',(len(labels)*n,head+len(rows)*(n+pad)),(22,25,29));D=ImageDraw.Draw(im);D.text((8,8),title,fill=(244,244,244),font=bold)
 for y,row in enumerate(rows):
  for x,img in enumerate(row):
   im.paste(Image.fromarray(np.rint(np.clip(tone(img),0,1)*255).astype(np.uint8)),(x*n,head+y*(n+pad)));D.text((x*n+5,head+y*(n+pad)+n+2),labels[x],fill=(242,242,242),font=font);D.text((x*n+5,head+y*(n+pad)+n+18),rowlabels[y],fill=(193,202,214),font=font)
 im.save(path,quality=91,subsampling=1)
def main():
 pilot='--pilot' in sys.argv;N=112 if pilot else 256;aa=1 if pilot else 2;out=ROOT/('pilot' if pilot else 'results');out.mkdir(exist_ok=True)
 metas=[]
 for k in range(3):
  a,ids,m=shape(k);m['BVH_nodes']=lib.set_mesh(k,a.ctypes.data,ids.ctypes.data,len(a));assert m['BVH_nodes']>0
  # Indexed native-shaped: FP32 position12, oct normal4, component attribute2, 32-bit indices12/triangle.
  m['indexed_payload_bytes']=18*m['vertices_indexed']+12*m['triangles'];m['radius_measured']=float(np.linalg.norm(a[...,:3],axis=-1).max());metas.append(m)
 print('meshes',metas,flush=True);assert max(x['radius_measured'] for x in metas)<=R
 hi=48 if pilot else 96;A=atlas(hi,1);B=atlas(hi//2,4);C=atlas(hi,4);D=atlas(hi*2,1)
 cases=[(23,18,3.8,37,34),(67,-8,5.7,110,25),(119,32,9.2,183,42)]
 def compare(p,n,aa,shadow=True,allm=True):
  a,e,d,la,le=p;V=direction(a,e);L=direction(la,le)
  r={};r['fine']=capture_mesh(2,V,L,d,n,aa,shadow);r['lowmesh']=capture_mesh(0,V,L,d,n,aa,shadow);r['midmesh']=capture_mesh(1,V,L,d,n,aa,shadow)
  r['billboard']=ordinary(A,V,L,d,n,aa,False,shadow);r['parallax']=ordinary(A,V,L,d,n,aa,True,shadow)
  r['single_splat']=splat(A,V,L,d,n,aa,1,shadow);r['layer_equal']=splat(B,V,L,d,n,aa,4,shadow);r['layer_high']=splat(C,V,L,d,n,aa,4,shadow);r['premium_single']=splat(D,V,L,d,n,aa,1,shadow)
  mo={k:{'metric':metric(v,r['fine']),'stats':v[3]} for k,v in r.items()}
  mo['bound_pixels']=bound(A,V,d,n);mo['texel_projected_px']=n/(2*np.tan(np.radians(FOV)/2))*SPAN/(A['n']*(d-R))
  print('case',p,'N',n,[(k,round(x['metric']['rgb_RMS'],3),round(x['metric']['coverage_IoU'],3)) for k,x in mo.items() if isinstance(x,dict)],flush=True)
  return r,mo
 rows=[];full=[]
 for p in cases:
  r,m=compare(p,N,aa);rows.append([r[k][0] for k in ('lowmesh','billboard','parallax','single_splat','layer_equal','layer_high','premium_single','fine')]);full.append(m)
 sheet(rows,['Low curve mesh','3-view billboard','Depth parallax','First-layer splat','4 layers equal bytes','4 layers high bytes','Premium single equal bytes','Fine geometry'],['close / dynamic light','mid / adverse angle','far / dynamic light'],out/'comparison.jpg',N,'Original openwork ornament | actual perspective CPU captures and LOD')
 if pilot:return
 # Matched smaller ordered view/zoom/light path, actual shadow and no-shadow controls.
 seq=[(11+145*i/15,10+22*np.sin(i*.34),4.0+11*(i/15),28+234*i/15,20+25*np.sin(i*.3)**2) for i in range(16)]
 res=[];prev={};rows0=[];selected=[]
 for i,p in enumerate(seq):
  r,m=compare(p,96,2);V=direction(p[0],p[1]);geo=m['bound_pixels'];fp=m['texel_projected_px']
  # Geometric certificate only to centered plane projection displacement; no occlusion cert.
  # Layer selection empirical multi-source support/texel heuristic, explicitly not a guaranteed surface reconstruction.
  gate='billboard' if geo<=.5 else 'layer_equal' if fp*2<=.9 and r['layer_equal'][3]['coverage_consensus']>=.85 and r['layer_equal'][3]['clipped_tangent_splats']==0 else 'lowmesh'
  r['hybrid']=r[gate];m['hybrid']={'metric':metric(r[gate],r['fine']),'stats':r[gate][3]};selected.append(gate)
  for k,v in r.items():
   delta=tone(v[0])-tone(r['fine'][0]);m[k]['motion_error_RMS']=float(np.sqrt(np.mean((delta-prev[k])**2))) if k in prev else None;prev[k]=delta
  res.append(m)
  if i in (0,5,10,15):rows0.append([r[k][0] for k in ('lowmesh','layer_equal','hybrid','fine')])
 sheet(rows0,['Low mesh','Equal-byte layers','Guarded hybrid','Fine geometry'],['frame '+str(i) for i in (0,5,10,15)],out/'motion.jpg',96,'Heldout perspective path')
 controls=[]
 for p in cases:
  _,m=compare(p,96,2,False);controls.append(m)
 data={'mesh':metas,'atlas':[{k:v for k,v in q.items() if k not in ('a','dirs')} for q in (A,B,C,D)],'full_views':full,'cases':cases,'sequence':seq,'motion':res,'hybrid_selected':selected,'no_shadow':controls}
 (out/'results.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':main()
