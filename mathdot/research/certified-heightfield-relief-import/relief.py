"""Authored height image -> conforming adaptive relief (research only).
All input fixtures are original 16-bit quantized planar heightfields, no holes/overhang.
prepare produces source XYZ/UV/normal arrays for actual Godot ImporterMesh test.
Evaluate consumes native.json if present. Geometry units: panel side 1m; h<=~0.1m.
"""
import sys,json,math,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(sys.argv[2] if len(sys.argv)>2 else '.');P.mkdir(exist_ok=True)
N=32
def fixture(k):
 y,x=np.mgrid[:N+1,:N+1]/N
 rng=np.random.default_rng(718)
 if k=='flat': z=.02+.02*x+.013*y
 elif k=='wave':z=.03+.014*np.sin(2*np.pi*x)+.009*np.sin(2*np.pi*y*2)
 elif k=='pit':
  z=.035-.026*np.exp(-((x-.67)**2+(y-.54)**2)/.006)+.017*np.exp(-((x-.24)**2+(y-.22)**2)/.004)
 elif k=='brick':
  row=np.floor(y*5);u=(x*4+.5*(row%2))%1;v=(y*5)%1;edge=np.minimum(np.minimum(u,1-u),np.minimum(v,1-v));z=.018+.032*np.clip(edge/.13,0,1)+.003*np.sin(50*x)*np.sin(42*y)
 elif k=='stone':
  z=.045
  for i in range(18):
   cx,cy=rng.random(2);sg=rng.uniform(.025,.10);z=z+rng.uniform(-.023,.023)*np.exp(-((x-cx)**2+(y-cy)**2)/sg**2)
  z=z+.002*np.sin(91*x+47*y)+.0018*np.cos(63*x-99*y)
 elif k=='rough':z=.045+.015*rng.uniform(-1,1,(N+1,N+1))
 return np.rint(np.clip(z,0,.125)*65535/.125)/65535*.125
KINDS=['flat','wave','pit','brick','stone','rough']
def height(H,x,y):
 i=min(N-1,max(0,int(math.floor(x))));j=min(N-1,max(0,int(math.floor(y))));u=x-i;v=y-j
 a=H[j,i];b=H[j,i+1]-a;c=H[j+1,i]-a;d=H[j+1,i+1]-a-b-c
 return a+b*u+c*v+d*u*v
def clip(poly,axis,bound,sign):
 if not poly:return []
 out=[];a=poly[-1];av=sign*(a[axis]-bound)
 for b in poly:
  bv=sign*(b[axis]-bound)
  if (av>=0)!=(bv>=0):
   t=av/(av-bv);out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
  if bv>=0:out.append(b)
  a,av=b,bv
 return out
def plane(tri):
 a,b,c=tri;dx=b[0]-a[0];dy=b[1]-a[1];ex=c[0]-a[0];ey=c[1]-a[1];det=dx*ey-dy*ex
 if abs(det)<1e-14:return None
 u=((b[2]-a[2])*ey-(c[2]-a[2])*dy)/det
 v=(dx*(c[2]-a[2])-ex*(b[2]-a[2]))/det
 return (a[2]-u*a[0]-v*a[1],u,v)
def err(H,tri):
 pp=plane(tri)
 if pp is None:return float('inf')
 a,b,c=pp;poly=[tuple(z[:2]) for z in tri];xs=[z[0] for z in poly];ys=[z[1] for z in poly];worst=0.
 # Clamp the candidate triangle to source domain; all admitted vertices are in domain.
 for j in range(max(0,int(math.floor(min(ys)))),min(N,int(math.ceil(max(ys))))):
  for i in range(max(0,int(math.floor(min(xs)))),min(N,int(math.ceil(max(xs))))):
   p=clip(clip(clip(clip(poly,0,i,1),0,i+1,-1),1,j,1),1,j+1,-1)
   if len(p)<2:continue
   h=H[j,i];du=H[j,i+1]-h;dv=H[j+1,i]-h;mix=H[j+1,i+1]-h-du-dv
   q0=h-a-b*i-c*j;qx=du-b;qy=dv-c
   def q(x,y):u=x-i;v=y-j;return q0+qx*u+qy*v+mix*u*v
   for l,r in zip(p,p[1:]+p[:1]):
    v0=q(*l);v1=q(*r);worst=max(worst,abs(v0),abs(v1));dx=r[0]-l[0];dy=r[1]-l[1];A=mix*dx*dy
    B=qx*dx+qy*dy+mix*((l[0]-i)*dy+(l[1]-j)*dx)
    if abs(A)>1e-30:
     t=-B/(2*A)
     if 0<t<1:worst=max(worst,abs(v0+t*(B+t*A)))
 return worst
def z(H,x,y):return (float(x),float(y),float(height(H,x,y)))
def pair(H,l):
 x,y,s=l;a=z(H,x,y);b=z(H,x+s,y);c=z(H,x+s,y+s);d=z(H,x,y+s)
 # Two diagonals; choose lower certified max.
 t0=[(a,b,c),(a,c,d)];t1=[(a,b,d),(b,c,d)]
 e0=max(err(H,t) for t in t0);e1=max(err(H,t) for t in t1)
 return (t0,e0) if e0<=e1 else (t1,e1)
def split(l):
 x,y,s=l;m=s//2
 return [(x+dx,y+dy,m) for dy in (0,m) for dx in (0,m)]
def mesh_from_tris(tris):
 V=[];I=[];index={}
 for t in tris:
  q=[]
  for v in t:
   if v not in index:index[v]=len(V);V.append(v)
   q.append(index[v])
  I.append(q)
 return np.array(V),np.array(I)
def adaptive(H,tol,locked=True):
 leaves=[];todo=[(0,0,N)];refusals=0
 while todo:
  l=todo.pop();_,e=pair(H,l)
  if e+1e-10<=tol:leaves.append(l)
  elif l[2]>1:todo.extend(split(l))
  else:refusals+=1;leaves.append(l)
 # Stitch all edge points from leaf corners and optionally full source perimeter.
 # Iterate because fan plane can exceed original diagonal bound.
 rounds=0
 while True:
  rounds+=1;X={};Y={}
  def add(x,y):X.setdefault(y,set()).add(x);Y.setdefault(x,set()).add(y)
  for x,y,s in leaves:
   for dx in (0,s):
    for dy in (0,s):add(x+dx,y+dy)
  if locked:
   for i in range(N+1):add(i,0);add(i,N);add(0,i);add(N,i)
  out=[];bad=[];finalbad=0
  for l in leaves:
   x,y,s=l;top=sorted(p for p in X[y] if x<=p<x+s);right=sorted(p for p in Y[x+s] if y<=p<y+s);bottom=sorted((p for p in X[y+s] if x<p<=x+s),reverse=True);left=sorted((p for p in Y[x] if y<p<=y+s),reverse=True)
   border=[z(H,p,y) for p in top]+[z(H,x+s,p) for p in right]+[z(H,p,y+s) for p in bottom]+[z(H,x,p) for p in left]
   if len(border)==4:t,e=pair(H,l)
   else:
    mid=z(H,x+s/2,y+s/2);t=[(mid,a,b) for a,b in zip(border,border[1:]+border[:1])];e=max(err(H,q) for q in t)
   if e+1e-10>tol and s>1:bad.append(l)
   elif e+1e-10>tol:finalbad+=1
   out.extend(t)
  if not bad:break
  B=set(bad);leaves=[l for l in leaves if l not in B]+[k for l in bad for k in split(l)]
 v,i=mesh_from_tris(out);return v,i,dict(leaves=len(leaves),rounds=rounds,refused_cells=finalbad,initial_refused=refusals)
def uniform(H,step=1,adaptive_diagonal=False):
 ts=[]
 for y in np.arange(0,N,step):
  for x in np.arange(0,N,step):
   if adaptive_diagonal and step>=1:ts+=pair(H,(x,y,step))[0]
   else:
    a=z(H,x,y);b=z(H,x+step,y);c=z(H,x+step,y+step);d=z(H,x,y+step);ts.extend([(a,b,c),(a,c,d)])
 return mesh_from_tris(ts)
def topology(V,I,locked):
 # Count edge incidence, open boundary only if actually on panel perimeter; no overlaps expected.
 E={};area=0.;bad=0
 for t in I:
  a,b,c=V[t];ar=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]);area+=ar/2;bad+=ar<=0
  for a,b in zip(t,np.roll(t,-1)):
   k=(min(a,b),max(a,b));E[k]=E.get(k,0)+1
 interior_open=0;outer=0;long=0
 for k,n in E.items():
  if n!=1:continue
  a,b=V[list(k)];isouter=any(a[j]==b[j] and a[j] in (0,N) for j in (0,1))
  if not isouter:interior_open+=1
  else:outer+=1;long+=np.max(abs(a[:2]-b[:2]))>1.000001
 return dict(signed_area=area,nonpositive=int(bad),open_interior=interior_open,outer_edges=outer,outer_segments_over_texel=int(long),nonmanifold=sum(n>2 for n in E.values()),locked_ok=(not locked or long==0) and interior_open==0)
def normal_at(H,x,y):
 # Analytic original bilinear slope: x/y in pixel units, world width=1.
 i=np.clip(np.floor(x).astype(int),0,N-1);j=np.clip(np.floor(y).astype(int),0,N-1);u=x-i;v=y-j
 h=H[j,i];a=H[j,i+1]-h;b=H[j+1,i]-h;d=H[j+1,i+1]-h-a-b
 p=np.stack((-N*(a+d*v),-N*(b+d*u),np.ones_like(u)),axis=-1)
 return p/np.linalg.norm(p,axis=-1,keepdims=True)
def normals(H,V):return normal_at(H,V[:,0],V[:,1])
def raster(H,V,I,angle,sz=128,normalmap=False):
 # Orthographic top/elevated views; camera rotated around Y, +d closer to viewer.
 a=math.radians(angle);ca=math.cos(a);sa=math.sin(a);v=V.copy();v[:,:2]/=N
 xx=(v[:,0]-.5)*ca-v[:,2]*sa;yy=v[:,1]-.5;depth=(v[:,0]-.5)*sa+v[:,2]*ca
 scale=sz/1.18;xy=np.stack((xx*scale+sz/2,yy*scale+sz/2),1)
 D=np.full((sz,sz),-np.inf);S=np.zeros((sz,sz));light=np.array([.41,-.37,.835]);light/=np.linalg.norm(light)
 for k in I:
  p,q,r=xy[k];d=q-p;e=r-p;det=d[0]*e[1]-d[1]*e[0]
  if abs(det)<1e-14:continue
  x0=max(0,int(np.floor(min(p[0],q[0],r[0]))));x1=min(sz-1,int(np.ceil(max(p[0],q[0],r[0]))));y0=max(0,int(np.floor(min(p[1],q[1],r[1]))));y1=min(sz-1,int(np.ceil(max(p[1],q[1],r[1]))))
  if x0>x1 or y0>y1:continue
  Y,X=np.mgrid[y0:y1+1,x0:x1+1];X=X+.5-p[0];Y=Y+.5-p[1];u=(X*e[1]-Y*e[0])/det;w=(d[0]*Y-d[1]*X)/det;zz=depth[k[0]]+u*(depth[k[1]]-depth[k[0]])+w*(depth[k[2]]-depth[k[0]])
  sub=D[y0:y1+1,x0:x1+1];m=(u>=-1e-10)&(w>=-1e-10)&(u+w<=1+1e-10)&(zz>sub)
  if not m.any():continue
  sub[m]=zz[m]
  A,B,C=v[k];n=np.cross(B-A,C-A);n/=np.linalg.norm(n)
  if normalmap:
   g=V[k[0],:2]+u[m,None]*(V[k[1],:2]-V[k[0],:2])+w[m,None]*(V[k[2],:2]-V[k[0],:2]);n=normal_at(H,g[:,0],g[:,1])
  S[y0:y1+1,x0:x1+1][m]=.13+.87*np.maximum(0,n@light)
 return D,S
def scores(ref,q):
 d,s=ref;D,S=q;m=np.isfinite(d);n=np.isfinite(D);k=m&n
 return dict(ref_pixels=int(m.sum()),miss=int((m&~n).sum()),extra=int((n&~m).sum()),depth_mm=float(1000*np.sqrt(np.mean((d[k]-D[k])**2))) if k.any() else None,shade_mae=float(np.mean(abs(s[k]-S[k]))) if k.any() else None)
def metrics(H,V,I,ref,locked=False):
 e=max(err(H,V[t]) for t in I);top=topology(V,I,locked)
 # Dense-sampling witness in each triangle using barycentric tuples; independent analytic H evaluation.
 rng=np.random.default_rng(862);q=rng.dirichlet(np.ones(3),size=8);p=np.einsum('ka,tad->tkd',q,V[I]);observed=0.
 for x,y,h in p.reshape(-1,3):observed=max(observed,abs(h-height(H,x,y)))
 used=np.unique(I).size
 return dict(vertices=len(V),used_vertices=int(used),triangles=len(I),bytes32v12tri=int(32*used+12*len(I)),native_retained_bytes32v12tri=int(32*len(V)+12*len(I)),height_error_mm=float(1000*e) if math.isfinite(e) else None,certificate_status='bounded' if math.isfinite(e) else 'refused_zero_projected_area',sample_error_mm=1000*observed,certificate_violation=bool(math.isfinite(e) and observed>e+1e-10),topology=top,views={str(a):scores(ref[a],raster(H,V,I,a,normalmap=True)) for a in ref})
if sys.argv[1]=='prepare':
 out={}
 for k in KINDS:
  H=fixture(k);V,I=uniform(H,1);nor=normals(H,V)
  # Godot positions in world units x,y,z. UV original exact (source domain).
  out[k]={'vertices':(V/np.array([N,N,1])).tolist(),'normals':nor.tolist(),'uv':(V[:,:2]/N).tolist(),'indices':I.ravel().tolist()}
 (P/'source.json').write_text(json.dumps(out))
elif sys.argv[1]=='eval':
 native=json.loads((P/'native.json').read_text()) if (P/'native.json').exists() else {}
 result={'N':N,'input_quantization':'uint16 0..0.125m','tolerances_mm':[1,2,4],'native_present':bool(native),'assets':{}}
 for k in KINDS:
  H=fixture(k);RV,RI=uniform(H,.5);ref={a:raster(H,RV,RI,a,normalmap=True) for a in (0,65,80)}
  d={};V,I=uniform(H,1);d['full']=metrics(H,V,I,ref)
  # Native simplifier output compared at every emitted LOD (no assumption its own error is vertical).
  for j,v in enumerate(native.get(k,{}).get('lods',[])):
   Q=np.array(native[k]['vertices'])*np.array([N,N,1]);ii=np.array(v['indices']).reshape(-1,3)
   # Godot may return reversed winding; normalize ONLY for topology/pointwise geometry comparison.
   ps=Q[ii];ca=(ps[:,1,0]-ps[:,0,0])*(ps[:,2,1]-ps[:,0,1])-(ps[:,1,1]-ps[:,0,1])*(ps[:,2,0]-ps[:,0,0]);ii[ca<0]=ii[ca<0][:,[0,2,1]]
   r=metrics(H,Q,ii,ref);r['native_lod_size']=v.get('size');d['native-'+str(j)]=r
  for mm in (1,2,4):
   for lock in (True,False):
    V,I,extra=adaptive(H,mm/1000,lock);r=metrics(H,V,I,ref,lock);r.update(extra);r['qualified']=extra['refused_cells']==0 and r['height_error_mm'] is not None and r['height_error_mm']<=mm and not r['certificate_violation'] and not r['topology']['open_interior'] and not r['topology']['nonmanifold'] and not r['topology']['nonpositive'] and abs(r['topology']['signed_area']-N*N)<1e-6 and r['topology']['locked_ok'];d['adapt-'+str(mm)+'-'+str(int(lock))]=r
  for a in (0,65,80):
   # Normal-mapped top-plane and ideal POM upper bound (perfect interior hits on plane proxy).
   F=np.zeros_like(H)+.03;V,I=uniform(F,N);q=raster(H,V,I,a,normalmap=True);rd,rs=ref[a];mask=np.isfinite(q[0])&np.isfinite(rd);pom=(np.where(mask,rd,-np.inf),np.where(mask,rs,0))
   d.setdefault('normal_only',{})[str(a)]=scores(ref[a],q);d.setdefault('ideal_proxy_pom',{})[str(a)]=scores(ref[a],pom)
  result['assets'][k]=d
  # per-asset preview actual CPU raster, not Godot picture: source, adaptive qualified at 2mm or full, normal-only.
  V,I,ex=adaptive(H,.002,True);arr=[]
  for a in (0,65,80):
   F=np.zeros_like(H)+.03;FV,FI=uniform(F,N)
   ims=[ref[a],raster(H,V,I,a,normalmap=True),raster(H,FV,FI,a,normalmap=True)]
   arr.append(np.concatenate([np.where(np.isfinite(dd),ss,0.035) for dd,ss in ims],axis=1))
  im=np.concatenate(arr,axis=0);Image.fromarray(np.uint8(np.rint(np.clip(im,0,1)*255))).save(P/(k+'-relief.png'))
  (P/(k+'-result.json')).write_text(json.dumps(d,allow_nan=False,indent=2))
  print(k,[(n,v.get('triangles'),v.get('height_error_mm'),v.get('qualified')) for n,v in d.items() if 'triangles' in v],flush=True)
 (P/'results.json').write_text(json.dumps(result,allow_nan=False,indent=2))
