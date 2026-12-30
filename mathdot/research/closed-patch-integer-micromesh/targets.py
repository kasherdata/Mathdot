from generate import *
from analyze import mesh_write
def octdecode(n):
 v=n/np.maximum(np.sum(np.abs(n),axis=1,keepdims=True),1e-30);xy=v[:,:2].copy();m=v[:,2]<0
 xy[m]=(1-np.abs(xy[m,::-1]))*np.where(xy[m]>=0,1,-1)
 q=np.rint(np.clip((xy*.5+.5)*65535,0,65535)).astype(np.int64)
 uv=q.astype(np.float32)/np.float32(65535)*2-1;z=1-np.abs(uv).sum(axis=1);t=np.clip(-z,0,1);uv=uv-np.where(uv>=0,1,-1)*t[:,None]
 return unit(np.column_stack([uv,z]))
def cost(t,bits=14):
 v=len(np.unique(t));return (v*3*bits+7)//8+6*len(t)+4*v+24
def custom(P,n,budget,tag):
 # closed sphere has V≈T/2+2; compute target at actual budget then enforce actual vertex/index count.
 t=min(len(F),int((budget-43)/10.625));t-=t%2
 base='target_'+tag;path=base+'.src'
 open(path,'wb').write(struct.pack('<II',len(P),F.size)+P.astype('<f4').tobytes()+n.astype('<f4').tobytes()+F.astype('<u4').tobytes())
 while True:
  o=subprocess.check_output(['./simplify',path,str(t),base+'.idx'],text=True).split()
  tri=np.fromfile(base+'.idx',dtype='<u4').reshape(-1,3)
  c=cost(tri)
  if c<=budget:break
  t-=max(2,int((c-budget)/10.625)+2);t-=t%2
 return tri,c,float(o[1]),t
def grid(budget):
 # Strong regular grid direct quantized baseline, same implicit topology and streamed normal costs;
 # same symmetric knots per face maintain global seam.
 n=min(N,int(np.sqrt((budget-43)/(6*9.25))))
 while True:
  k=np.rint(np.linspace(0,N,n+1)).astype(int)
  assert np.array_equal(k,N-k[::-1])
  faces=FACE[:,k,:][:,:,k];tri=[]
  for f in range(6):
   # choose exact same orientation as high-res face, via fine face first triangle order
   face=faces[f];orig=FACE[f,0,0];rev=F[f*2*N*N,1]==FACE[f,1,0]
   for i in range(n):
    for j in range(n):
     a,b,c,d=face[i,j],face[i+1,j],face[i,j+1],face[i+1,j+1]
     tri.extend([(a,b,d),(a,d,c)] if rev else [(a,d,b),(a,c,d)])
  tr=np.array(tri);v=len(np.unique(tr));c=(v*3*14+7)//8+4*v+24
  if c<=budget:return tr,c,n
  n-=1
for row in map(json.loads,open('normals2.jsonl')):
 k,s=row['kind'],row['seed'];P=geometry(k,s);n=smoothn(P);q,dec,lo,sc=quant(P,14);dn=octdecode(n);budget=row['total_live']
 a,ac,ae,at=custom(P,n,budget,k+str(s)+'_implicit')
 b,bc,be,bt=custom(P,n,budget+6*len(F),k+str(s)+'_explicit')
 g,gc,gn=grid(budget)
 with open(f'targetmesh_{k}_{s}.txt','w') as f:
  mesh_write(f,'ref',P,n,F);mesh_write(f,'packed_full',dec,dn,F);mesh_write(f,'meshopt_exact_implicit',dec,dn,a);mesh_write(f,'meshopt_exact_explicit',dec,dn,b);mesh_write(f,'direct_grid_implicit',dec,dn,g)
 print(json.dumps(dict(kind=k,seed=s,implicit_budget=budget,explicit_budget=budget+6*len(F),meshopt_implicit_tris=len(a),meshopt_implicit_bytes=ac,meshopt_implicit_error=ae,meshopt_implicit_target=at,meshopt_explicit_tris=len(b),meshopt_explicit_bytes=bc,meshopt_explicit_error=be,meshopt_explicit_target=bt,direct_grid_tris=len(g),direct_grid_bytes=gc,direct_grid_n=gn)),flush=True)
