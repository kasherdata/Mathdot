from study import *

def water_mesh(Z,H,width=2.,height=2.):
  # Author visual mesh coordinates and topology. Output x,z vertices on water plane;
  # share exact intersection IDs across adjacent edges, including vertex-at-level cases.
  n,m=Z.shape;xx,yy=np.meshgrid(np.linspace(-width/2,width/2,m),np.linspace(-height/2,height/2,n))
  xy=np.stack((xx,yy),-1).reshape(-1,2);z=Z.ravel()
  verts=[];keymap={};ind=[];cut=0
  def vertex(key,p):
    if key not in keymap:keymap[key]=len(verts);verts.append(tuple(p))
    return keymap[key]
  def vtx(i):return vertex(('v',i),xy[i])
  def edge(i,j):
    nonlocal cut
    i,j=min(i,j),max(i,j)
    if H==z[i]:return vtx(i)
    if H==z[j]:return vtx(j)
    key=('e',i,j)
    if key not in keymap:
      if not((z[i]<H)!=(z[j]<H)):raise ValueError('not crossing')
      r=(H-z[i])/(z[j]-z[i]);cut+=1
      return vertex(key,xy[i]+r*(xy[j]-xy[i]))
    return keymap[key]
  for y in range(n-1):
    for x in range(m-1):
      a=y*m+x;b=a+1;c=a+m+1;d=a+m
      for t in [(a,b,c),(a,c,d)]:
        p=[];old=t[-1]
        for cur in t:
          if (z[old]<H)!=(z[cur]<H):p.append(edge(old,cur))
          if z[cur]<H:p.append(vtx(cur))
          old=cur
        p=list(dict.fromkeys(p))
        if len(p)>=3:
          for i in range(1,len(p)-1):
            u,v,w=[np.asarray(verts[j]) for j in [p[0],p[i],p[i+1]]]
            cross=(v[0]-u[0])*(w[1]-u[1])-(v[1]-u[1])*(w[0]-u[0])
            if cross>0:ind.append([p[0],p[i],p[i+1]])
            elif cross<0:raise ValueError('orientation flipped')
  v=np.asarray(verts,dtype=float).reshape(-1,2);idx=np.asarray(ind,dtype=int).reshape(-1,3)
  if len(idx):
    a,b,c=np.moveaxis(v[idx],1,0)
    area=np.sum((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))/2
  else:area=0.
  edges={}
  for t in idx:
    for a,b in zip(t,np.roll(t,-1)):
       k=tuple(sorted((int(a),int(b))));edges[k]=edges.get(k,0)+1
  return v,idx,float(area),cut,sum(x==1 for x in edges.values()),sum(x>2 for x in edges.values())
def mesh_test():
  out=[]
  for k in range(8):
    z=basin(k);R=Reservoir(z)
    Hs=np.r_[R.low,R.spill,np.linspace(R.low,R.spill,12),np.unique(z)[::max(1,z.size//18)]]
    Hs=Hs[(Hs>=R.low)&(Hs<=R.spill)]
    stats=[]
    for H in Hs:
      v,idx,A,cut,bad,over=water_mesh(z,H);ref=R.fun(H)[1]
      stats.append([float(H),len(v),len(idx),float(A-ref),cut,bad,over])
    out.append([k,stats])
  z=np.array([[0.,1.],[1.,0.]])
  diag=[]
  for H in [.1,.25,.5,.75]:
    a,b=tri(tris(z),H);c,d=tri(np.array([[[[0.,1.,1.],[1.,0.,1.]]]]),H)
    diag.append([H,float(a.mean()),float(b.mean()),float(c.mean()),float(d.mean())])
  print(json.dumps(dict(rows=out,diagonal_negative=diag)))
mesh_test()
