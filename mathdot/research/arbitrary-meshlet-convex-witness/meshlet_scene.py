from scene import *
MM={}
for k,o in enumerate(O):
 d=json.load(open(K[k]+'.meshlets.json'))
 for tree,section in [(True,'nodes'),(False,'lods')]:
  for j,(old,new)in enumerate(zip(o.nodes if tree else o.lods,d[section])):
   assert old['tri'].ravel().tolist()==new['tri'] and old['refs']==new['refs'] and old['tri_bytes']==new['tri_bytes']
   ls=[]
   for m in new['meshlet_data']:
    t=np.array(m['tri']).reshape(-1,3);ids=np.unique(t);p=o.P[ids];m['tri']=t;m['vid']=set(ids);m['corners']=corners(p.min(0),p.max(0))
    c=np.array(m['sphere'][:3]);r=m['sphere'][3];m['sphere_error']=max(0,float(np.max(np.linalg.norm(p-c,axis=1))-r))
    ls.append(m)
   assert sum(len(m['tri'])for m in ls)==len(old['tri']) and sum(m['tri_bytes']for m in ls)==old['tri_bytes'] and sum(m['refs']for m in ls)==old['refs']
   MM[k,tree,j]=ls
def cached(cam,tree):
 vis={};views={};err={}
 for i,(k,*_)in enumerate(INST):
  for j,n in enumerate(O[k].nodes if tree else O[k].lods):
   vis[i,j]=visibility(n,i,cam,True)
   # Coarse meshlet culling is exact for the actual selected representation; original source bounds still drive LOD.
   views[i,j]=[a for a,m in enumerate(MM[k,tree,j])if visibility(m,i,cam,True)=='visible']
 return vis,views
def resident_m(active,tree,views):
 reps={(INST[i][0],j)for i,j in active};chunks={(INST[i][0],j,k)for i,j in active for k in views[i,j]}
 vertices=defaultdict(set);data=0
 for k,j,l in chunks:
  m=MM[k,tree,j][l];vertices[k]|=m['vid'];data+=m['tri_bytes']+4*m['refs']
 desc=sum(64*len(MM[k,tree,j])for k,j in reps)
 meta=sum(o.meta_tree if tree else o.meta_lod for o in O)
 return meta+desc+data+12*sum(map(len,vertices.values())),chunks,vertices,reps
def select_m(cam,method,budget,vis,views):
 tree=method.startswith('tree');active=[];err={}
 for i,(k,*_)in enumerate(INST):
  j=O[k].root if tree else len(O[k].lods)-1
  if vis[i,j]=='visible':active.append((i,j))
  for q,n in enumerate(O[k].nodes if tree else O[k].lods):
   err[i,q]=project_error(n,i,cam,method)
 while True:
  choices=[(err[i,j],i,j,children(i,j,tree))for i,j in active if err[i,j]>PIX and children(i,j,tree)]
  if not choices:break
  choices.sort(reverse=True,key=lambda x:x[0]);done=False
  for e,i,j,ch in choices:
   nxt=[(u,v)for u,v in active if (u,v)!=(i,j)]+[(i,v)for v in ch if vis[i,v]=='visible']
   if resident_m(nxt,tree,views)[0]<=budget:active=nxt;done=True;break
  if not done:break
 mem,ch,v,reps=resident_m(active,tree,views)
 q=[err[i,j]for i,j in active];actual=[project_error(rep(i,j,tree),i,cam,'tree_cert'if tree else 'lod_cert')for i,j in active]
 count=sum(len(MM[INST[i][0],tree,j][k]['tri'])for i,j in active for k in views[i,j])
 logical=sum(len(rep(i,j,tree)['tri'])for i,j in active)
 return active,dict(bytes=mem,tris=count,logical_tris=logical,active=len(active),maxerr=max(q,default=0),actual_bound=max(actual,default=0),above=sum(x>PIX for x in actual),meshlet_culled=logical-count),ch,v,reps
def mesh_m(active,tree,views):
 P=[];N=[];T=[];off=0
 for i,j in active:
  k,t,s,R=INST[i];o=O[k]
  ix=views[i,j]
  if not ix:continue
  tri=np.concatenate([MM[k,tree,j][m]['tri']for m in ix]);ids=np.unique(tri);remap=np.full(len(o.P),-1,int);remap[ids]=np.arange(len(ids))+off
  P.append(trans(o.P[ids],i));N.append(o.N[ids]@R.T);T.append(remap[tri]);off+=len(ids)
 for p,n,t,_ in walls:P.append(p);N.append(n);T.append(t+off);off+=len(p)
 return np.concatenate(P),np.concatenate(N),np.concatenate(T)
if __name__=='__main__':
 prev={}
 print(json.dumps(dict(bounds_max=max(m['sphere_error']for ls in MM.values()for m in ls),meshlets=sum(len(ls)for ls in MM.values()))),flush=True)
 for frame,cam in enumerate(cams):
  vc={t:cached(cam,t)for t in [True,False]}
  with open(f'frame{frame}.txt','a')as f:
   for method in ['tree_heuristic','tree_cert','lod_heuristic','lod_cert']:
    tree=method.startswith('tree');vis,views=vc[tree]
    for budget in [160*1024,320*1024]:
     a,r,ch,v,reps=select_m(cam,method,budget,vis,views);key=method+str(budget)
     pc,pv,pr=prev.get(key,(set(),{},set()))
     r['new_vertex_bytes']=12*sum(len(ids-pv.get(k,set()))for k,ids in v.items())
     r['new_geometry_bytes']=sum(MM[k,tree,j][l]['tri_bytes']+4*MM[k,tree,j][l]['refs']for k,j,l in ch-pc)+sum(64*len(MM[k,tree,j])for k,j in reps-pr)
     prev[key]=(ch,v,reps)
     write(f,'meshlet_'+method+str(budget//1024),*mesh_m(a,tree,views))
     print(json.dumps(dict(frame=frame,method=method,budget=budget,**r)),flush=True)
