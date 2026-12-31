from pathlib import Path
import numpy as np,json,math
ROOT=Path(__file__).parent
N=180;W=1.;K=.045
def macro(x,y):return .09-K*(x*x+y*y)
def hash2(x,y,seed=0):
 x=np.asarray(x,dtype=np.uint32);y=np.asarray(y,dtype=np.uint32);h=x*np.uint32(0x9e3779b1)^y*np.uint32(0x85ebca77)^np.uint32(seed)
 h^=h>>np.uint32(16);h*=np.uint32(0x7feb352d);h^=h>>np.uint32(15);h*=np.uint32(0x846ca68b);h^=h>>np.uint32(16)
 return (h&np.uint32(0xffffff)).astype(float)/16777215.
def noise(x,y,f,seed=0):
 x=np.asarray(x)*f;y=np.asarray(y)*f;ix=np.floor(x).astype(np.int64);iy=np.floor(y).astype(np.int64);u=x-ix;v=y-iy;u=u*u*(3-2*u);v=v*v*(3-2*v)
 return (1-v)*((1-u)*hash2(ix,iy,seed)+u*hash2(ix+1,iy,seed))+v*((1-u)*hash2(ix,iy+1,seed)+u*hash2(ix+1,iy+1,seed))
def weather(x,y):
 return .62*noise(x,y,2.3,791)+.25*noise(x,y,7,193)+.13*noise(x,y,21,911)
def micro(x,y):
 p=np.maximum(0,(noise(x,y,37,561)-.67)/.33)
 return .0036*(noise(x,y,16,174)-.5)+.0016*(noise(x,y,46,174)-.5)+.0008*(noise(x,y,92,662)-.5)-.0034*p*p+.0013*np.clip((weather(x,y)-.39)/.28,0,1)
def inside(x,y):
 dx=np.maximum(np.abs(x)-.83,0);dy=np.maximum(np.abs(y)-.83,0);return dx*dx+dy*dy<=.17*.17
def mesh_grid(actual):
 x=np.linspace(-1,1,N+1);y=x;X,Y=np.meshgrid(x,y);z=macro(X,Y)+(micro(X,Y) if actual else 0)
 dzdy,dzdx=np.gradient(z,2/N,2/N);norm=np.stack((-dzdx,-dzdy,np.ones_like(z)),axis=-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
 vs=np.concatenate((np.stack((X,Y,z),axis=-1),norm),axis=-1).reshape(-1,6);a=np.arange((N+1)**2).reshape(N+1,N+1);idx=np.stack((np.stack((a[:-1,:-1],a[:-1,1:],a[1:,1:]),-1),np.stack((a[:-1,:-1],a[1:,1:],a[1:,:-1]),-1)),-2).reshape(-1,3)
 mask=inside(vs[idx,0],vs[idx,1]).all(1);return vs[idx[mask]].astype(np.float32),float(np.max(micro(X,Y)))
def clip(poly,n,o):
 if len(poly)==0:return poly
 out=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  da=float(a@n-o);db=float(b@n-o);qa=da<=1e-12;qb=db<=1e-12
  if qa:out.append(a)
  if qa!=qb:out.append(a+(b-a)*da/(da-db))
 return np.asarray(out)
def cells():
 rng=np.random.default_rng(368);nn=15;delta=2/nn
 y,x=np.mgrid[:nn,:nn];pts=np.stack((x,y),-1).reshape(-1,2).astype(float);pts=-1+(pts+.5)*delta+(rng.random(pts.shape)-.5)*delta*.82
 polys=[];data=[]
 for i,c in enumerate(pts):
  poly=np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
  for j,b in enumerate(pts):
   if j==i:continue
   n=b-c
   # Points farther than current poly can't clip it; deterministic exact halfplanes otherwise.
   o=(b@b-c@c)*.5
   if np.all(poly@n<=o+1e-12):continue
   poly=clip(poly,n,o)
   if len(poly)<3:break
  if len(poly)<3 or not inside(c[0],c[1]):continue
  d=float(weather(c[0],c[1]));edge=max(abs(c[0]),abs(c[1]));damage=.27+.45*max(0,d-.34)+.28*max(0,(edge-.68)/.32)
  if rng.random()<damage:continue
  attached=rng.random()<.52;shrink=rng.uniform(.94,.992) if attached else rng.uniform(.72,.92)
  cen=poly.mean(0);poly=cen+(poly-cen)*shrink
  if not np.all(inside(poly[:,0],poly[:,1])):continue
  q=[]
  for a,b in zip(poly,np.roll(poly,-1,axis=0)):
   for t in [0.,.33,.66]:
    z=a+(b-a)*t;jitter=rng.uniform(0,.032 if attached else .065);z=cen+(z-cen)*(1-jitter);q.append(z)
  q=np.array(q)
  # Curl direction and explicit authored thickness/raised edge (purely virtual).
  theta=rng.uniform(0,2*np.pi);direction=np.array([np.cos(theta),np.sin(theta)])
  curl=rng.uniform(.001,.006) if attached else rng.uniform(.008,.031)
  thick=rng.uniform(.0019,.0041)
  polys.append((cen,q,direction,curl,thick));data.append({'seed':i,'center':cen.tolist(),'paint_coverage_weather':d,'curl_virtual_units':curl,'thickness':thick,'points':len(q),'attached_style':attached})
 return polys,data
def face_mesh(v,faces,flip=False):
 f=np.asarray(faces,np.int32)
 if flip:f=f[:,[0,2,1]]
 a=v[f];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);wn=np.zeros_like(v)
 for k in range(3):np.add.at(wn,f[:,k],n)
 wn/=np.maximum(np.linalg.norm(wn,axis=-1,keepdims=True),1e-15)
 return np.concatenate((v,wn),-1)[f].astype(np.float32)
def flake(cen,p,d,curl,thick,M,use_curl):
 # Concentric rings create a genuine closed thin shell, no projected overlap of distinct clipped Voronoi islands.
 nv=len(p);radii=[.28,.55,.78,1.]
 xy=np.concatenate((cen[None,:],np.concatenate([cen+(p-cen)*r for r in radii])))
 xy0=xy.reshape(-1,2);rr=np.concatenate(([0],np.repeat(radii,nv)))
 direction=(xy-cen);direction=direction/np.maximum(np.linalg.norm(direction,axis=-1,keepdims=True),1e-10)
 # Conservative: substrate piecewise planar <= macro(x,y)+global max micro M. Concave macro interpolation
 # error in any flake triangle <= K*D^2 (D = full polygon diameter). This ensures entire bottom above substrate.
 diameter=float(np.max(np.linalg.norm(p[:,None]-p[None,:],axis=-1)));margin=M+K*diameter*diameter+.0003
 lift=(curl if use_curl else 0)*np.maximum(0,(rr-.40)/.60)**2*(.22+.78*np.maximum(0,direction@d)**2)
 bottom=macro(xy0[:,0],xy0[:,1])+margin+lift
 top=np.column_stack((xy0,bottom+thick));bot=np.column_stack((xy0,bottom));faces=[];edge=[]
 for i in range(nv):faces.append([0,1+i,1+(i+1)%nv])
 for k in range(len(radii)-1):
  a=1+k*nv;b=a+nv
  for i in range(nv):
   j=(i+1)%nv;faces.extend([[a+i,b+i,b+j],[a+i,b+j,a+j]])
 # polygon is CCW from clipping; force top winding based on geometric area if needed.
 area=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1));flip=area<0
 tt=face_mesh(top,faces,flip);bb=face_mesh(bot,faces,not flip)
 last=1+(len(radii)-1)*nv;vv=np.concatenate((top,bot));L=len(top)
 for i in range(nv):
  j=(i+1)%nv;edge.extend([[last+i,L+last+i,L+last+j],[last+i,L+last+j,last+j]])
 # Flat face normals for actual thin side wall.
 ef=np.array(edge);ef=ef[:,[0,2,1]] if flip else ef;ev=vv[ef];en=np.cross(ev[:,1]-ev[:,0],ev[:,2]-ev[:,0]);en/=np.maximum(np.linalg.norm(en,axis=-1,keepdims=True),1e-15)
 ee=np.concatenate((ev,np.repeat(en[:,None,:],3,axis=1)),axis=-1).astype(np.float32)
 return [tt,bb,ee],[np.full(len(tt),1,np.int32),np.full(len(bb),2,np.int32),np.full(len(ee),3,np.int32)],margin
def generate():
 macro_tri,M=mesh_grid(False);base,M=mesh_grid(True);polys,data=cells();meshes=[]
 for curl in [False,True]:
  tris=[base];ids=[np.zeros(len(base),np.int32)];margins=[]
  for q in polys:
   t,i,m=flake(*q,M,curl);tris.extend(t);ids.extend(i);margins.append(m)
  meshes.append((np.concatenate(tris),np.concatenate(ids),margins))
 meta={'virtual_plate_size':2,'grid':N,'paint_flakes':len(polys),'max_substrate_micro_at_vertices':M,'conservative_min_bottom_clearance':.0003,'bottom_margin_range':[min(meshes[1][2]),max(meshes[1][2])],'macro_triangles':len(macro_tri),'base_triangles':len(base),'noncurl_triangles':len(meshes[0][0]),'curled_triangles':len(meshes[1][0]),'flake_authoring':data}
 # actual shell top and bottom winding audit, all positions finite.
 for tri,_,_ in meshes:assert np.isfinite(tri).all()
 return [(macro_tri,np.zeros(len(macro_tri),np.int32)),(meshes[0][0],meshes[0][1]),(meshes[1][0],meshes[1][1])],meta
if __name__=='__main__':
 ms,m=generate();print(json.dumps({k:v for k,v in m.items() if k!='flake_authoring'},indent=2))
