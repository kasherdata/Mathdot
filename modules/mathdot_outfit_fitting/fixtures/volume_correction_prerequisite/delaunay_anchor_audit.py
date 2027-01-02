import pathlib,json,hashlib,collections,itertools,math
import numpy as np,scipy
from scipy.spatial import Delaunay,ConvexHull
root=pathlib.Path('outfit-exact-weight-audit/modules/mathdot_outfit_fitting/fixtures')
names=['A_base','B_tall_lean','C_short_broad','D_upper_broad','E_fuller_mid']
print('VERSIONS',np.__version__,scipy.__version__)
for name in names:
  raw=(root/(name+'.json')).read_bytes();d=json.loads(raw)
  v=np.array(d['vertices'],np.float64);f=np.array(d['triangles_clockwise'],np.int64);tri=v[f]
  orig={tuple(sorted(x)) for x in f};vol=-np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6
  dela=Delaunay(v);T=dela.simplices; tet=v[T]; det=np.einsum('ij,ij->i',tet[:,1]-tet[:,0],np.cross(tet[:,2]-tet[:,0],tet[:,3]-tet[:,0]))
  faces=collections.Counter(tuple(sorted(t[j] for j in c)) for t in T for c in itertools.combinations(range(4),3))
  bound={k for k,count in faces.items() if count==1}
  interior_vertices=set(v for k in bound for v in k)
  hull=ConvexHull(v).volume
  print('MESH',name,hashlib.sha256(raw).hexdigest(),'nv',len(v),'nf',len(f),'nt',len(T),'origmatch',len(orig&bound),'missing',len(orig-bound),'extra',len(bound-orig),'boundverts',len(interior_vertices),'zero_det',int(np.sum(det==0)),'minabsdet',np.min(abs(det)),'restvol',vol,'tetvol',np.sum(abs(det))/6,'hull',hull,'ratio',hull/vol)
  # Independent winding and closest surface distance for 63 semantic centerline samples.
  def screen(p):
    a,b,c=tri[:,0]-p,tri[:,1]-p,tri[:,2]-p
    na,nb,nc=[np.linalg.norm(x,axis=1) for x in (a,b,c)]
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    winding=np.sum(2*np.arctan2(dot(a,np.cross(b,c)),na*nb*nc+dot(a,b)*nc+dot(b,c)*na+dot(c,a)*nb))/(4*np.pi)
    # min distance: plane orthogonal projection if inside; otherwise segment minima
    e,f2=b-a,c-a;normal=np.cross(e,f2);nn=dot(normal,normal)
    dp=dot(a,normal); proj=dp[:,None]*normal/nn[:,None]
    s=proj-a
    d00,d01,d11,d20,d21=dot(e,e),dot(e,f2),dot(f2,f2),dot(s,e),dot(s,f2)
    den=d00*d11-d01*d01;u=(d11*d20-d01*d21)/den;w=(d00*d21-d01*d20)/den
    inside=(u>=0)&(w>=0)&(u+w<=1)
    dist=np.where(inside,dp*dp/nn,np.inf)
    for q,r in ((a,b),(b,c),(c,a)):
      e=r-q; t=np.clip(-dot(q,e)/dot(e,e),0,1);m=q+t[:,None]*e
      dist=np.minimum(dist,dot(m,m))
    return float(winding),float(np.sqrt(dist.min()))
  samples=[]
  for b in d['bones']:
    for t in (.25,.5,.75):
      p=(1-t)*np.array(b['head'])+t*np.array(b['tail'])
      w,dist=screen(p);samples.append((dist,b['name'],t,w))
  bad=[x for x in samples if abs(x[3]+1)>1e-6 or x[0]<=1e-6]
  print('ANCHORS',name,len(samples),'strict_inside',len(samples)-len(bad),'min',min(samples),'bad',bad)
