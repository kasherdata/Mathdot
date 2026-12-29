import numpy as np,math,sys
from scipy.spatial import ConvexHull
rng=np.random.default_rng(62014)
def norm(a):
    a=np.asarray(a,float);l=np.linalg.norm(a);return a/l if l else a
# Independent convex point sets: random points on ellipsoid sphere, all exterior with no intended coplanarity.
# Preserve original ordered faces/edges, shuffle numbering and output order.
with open(sys.argv[1],'w') as f:
 meshes=[]
 for n in [6,8,12,16,24,32,48,64,96,128,192,256]:
  for j in range(2):
    p=rng.normal(size=(n,3));p/=np.linalg.norm(p,axis=1)[:,None];p*=rng.uniform(.5,2,(1,3))
    p=p.astype(np.float32).astype(float)
    hull=ConvexHull(p)
    perm=rng.permutation(n);inv=np.empty(n,int);inv[perm]=np.arange(n);p=p[perm]
    faces=[];ed={}
    for k,(tri,eq) in enumerate(zip(hull.simplices,hull.equations)):
      ids=list(map(int,inv[tri]));normal=norm(eq[:3]);
      # clockwise relative outward normal
      if np.dot(np.cross(p[ids[1]]-p[ids[0]],p[ids[2]]-p[ids[0]]),normal)>0:ids[1],ids[2]=ids[2],ids[1]
      faces.append((normal,ids))
      for a,b in zip(ids,ids[1:]+ids[:1]):ed.setdefault(tuple(sorted((a,b))),[]).append(k)
    assert all(len(v)==2 for v in ed.values())
    edges=list(ed);rng.shuffle(edges)
    order=rng.permutation(len(faces));faces=[faces[i] for i in order]
    qs=[]
    # 1024 each uniform, face-aligned, threshold-near face, edge support normal from adjacent planes, vertex support cone.
    for k in range(1024):qs.append((0,norm(rng.normal(size=3)),2+k%15))
    for k in range(1024):qs.append((1,faces[k%len(faces)][0],2+k%15))
    for k in range(1024):
      no=faces[k%len(faces)][0];t=norm(np.cross(no,rng.normal(size=3)));a=.9998+(k%9-4)*1e-8
      qs.append((2,norm(no*a+t*math.sqrt(1-a*a)),2+k%15))
    for k in range(1024):
      e=edges[k%len(edges)];a,b=ed[e];v=norm(hull.equations[a,:3]+hull.equations[b,:3])
      # perturb exact edge perpendicular near threshold without losing input ordering
      along=norm(p[e[1]]-p[e[0]])
      if k%2:v=norm(v+along*(math.sqrt(1-.99999998**2)+(k%9-4)*2e-8))
      qs.append((3,v,2+k%15))
    for k in range(1024):
      v=k%n;adj=[no for no,ids in faces if v in ids];d=norm(np.sum(adj,axis=0));qs.append((4,d,2+k%15))
    for q in [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1],[0,0,0]]:qs.append((5,np.array(q,float),16))
    meshes.append((p,faces,edges,qs))
 f.write(str(len(meshes))+'\n')
 def vstr(v):return ' '.join(format(float(x),'.17g') for x in v)
 for p,faces,edges,qs in meshes:
   f.write(f'{len(p)} {len(faces)} {len(edges)} {len(qs)}\n')
   for v in p:f.write(vstr(v)+'\n')
   for n,ids in faces:f.write(vstr(n)+' '+str(len(ids))+' '+' '.join(map(str,ids))+'\n')
   for a,b in edges:f.write(f'{a} {b}\n')
   for k,n,c in qs:f.write(str(k)+' '+vstr(n)+' '+str(c)+'\n')
