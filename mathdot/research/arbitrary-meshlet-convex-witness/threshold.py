from scene import *
def threshold(cam,method,budget):
 tree=method.startswith('tree');vis={};err={};vals={0.}
 for i,(k,*_)in enumerate(INST):
  for j,n in enumerate(O[k].nodes if tree else O[k].lods):
   vis[i,j]=visibility(n,i,cam,True)
   if vis[i,j]=='visible':
    e=project_error(n,i,cam,method);err[i,j]=e
    if np.isfinite(e):vals.add(e)
 def cut(t):
  active=[];todo=[(i,O[k].root if tree else len(O[k].lods)-1)for i,(k,*_)in enumerate(INST)]
  while todo:
   i,j=todo.pop()
   if vis[i,j]!='visible':continue
   ch=children(i,j,tree)
   if ch and err[i,j]>t:todo.extend((i,k)for k in ch)
   else:active.append((i,j))
  return active
 # Evaluate all finite thresholds until first feasible; memory needn't be monotone under shared reuse/culling.
 checked=0
 for t in sorted(vals):
  a=cut(t);mem,reps,verts=residency(a,tree);checked+=1
  if mem<=budget:
   return a,dict(bytes=mem,tris=sum(len(rep(i,j,tree)['tri'])for i,j in a),threshold=t,maxerr=max([err[i,j]for i,j in a],default=0),above=sum(err[i,j]>PIX for i,j in a),checked=checked),reps,verts
 return [],dict(bytes=None,tris=None,threshold=None,maxerr=None,above=None,checked=checked),set(),{}
if __name__=='__main__':
 prev={}
 for frame,cam in enumerate(cams):
  with open(f'frame{frame}.txt','a')as f:
   for method in ['tree_cert','lod_cert']:
    for budget in [160*1024,320*1024]:
     a,r,reps,verts=threshold(cam,method,budget);tree=method.startswith('tree');key=method+str(budget)
     if r['bytes'] is not None:write(f,'threshold_'+method+str(budget//1024),*mesh(a,tree))
     pr,pv=prev.get(key,(set(),{}));r['new_vertex_bytes']=12*sum(len(v-pv.get(k,set()))for k,v in verts.items());r['new_geometry_bytes']=sum(O[k].geombytes(O[k].nodes[j]if tree else O[k].lods[j])for k,j in reps-pr);prev[key]=(reps,verts)
     print(json.dumps(dict(frame=frame,method=method,budget=budget,**r)),flush=True)
   # Independent conservative geometry check for heuristic frontier.
   for method in ['tree_heuristic','lod_heuristic']:
    for budget in [160*1024,320*1024]:
     a,r,_,_=select(cam,method,budget);tree=method.startswith('tree');q='tree_cert'if tree else 'lod_cert';e=[project_error(rep(i,j,tree),i,cam,q)for i,j in a]
     print(json.dumps(dict(frame=frame,heuristic=method,budget=budget,claimed_max=r['maxerr'],actual_bound=max(e,default=0),actual_above=sum(x>PIX for x in e))),flush=True)
