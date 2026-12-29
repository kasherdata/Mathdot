import json,math,collections,itertools
D=json.load(open("native.json"))
def dist2(a,b):return sum((x-y)**2 for x,y in zip(a,b))
def feasible(x,edges,forced):
 return all(not x[i] for i in forced) and all(not (f & (1<<((x[u]<<1)|x[v]))) for u,v,f in edges)
def brute(cost,edges,forced):
 best=-1;bx=None;n=len(cost)
 for mask in range(1<<n):
  x=[(mask>>i)&1 for i in range(n)]
  if feasible(x,edges,forced):
   w=sum(c*t for c,t in zip(cost,x))
   if w>best:best=w;bx=x
 return best,bx
def solve(cost,edges,forced):
 n=len(cost); forced=set(forced);old=None
 # Since raw/raw valid, only x=0 unit consequences are needed.
 while forced!=old:
  old=set(forced)
  for u,v,f in edges:
   if (f&12)==12 or v in forced and f&4:forced.add(u)
   if (f&10)==10 or u in forced and f&2:forced.add(v)
 remain=[(u,v,f) for u,v,f in edges if f and u not in forced and v not in forced]
 adj=[[] for _ in cost]
 for u,v,f in remain:
  if f not in (2,4,6,8):raise ValueError(f)
  parity=int(f==8)
  adj[u].append((v,parity));adj[v].append((u,parity))
 flip=[None]*n;consistent=True
 for i in range(n):
  if i in forced or flip[i] is not None:continue
  flip[i]=0;stack=[i]
  while stack:
   u=stack.pop()
   for v,p in adj[u]:
    z=flip[u]^p
    if flip[v] is None:flip[v]=z;stack.append(v)
    elif flip[v]!=z:consistent=False
 if not consistent:
  # Deliberate finite small fallback; large production would choose all raw.
  if n<=16:
   value,x=brute(cost,edges,forced)
   return value,x,"small_exact_fallback",len(forced)
  return 0,[0]*n,"raw_fallback",len(forced)
 source=n;sink=n+1;inf=sum(cost)+1
 cap=[[0]*(n+2) for _ in range(n+2)]
 for i,c in enumerate(cost):
  if i in forced:continue
  # y=x XOR flip; source side y=1
  if flip[i]==0:cap[source][i]+=c
  else:cap[i][sink]+=c
 for u,v,f in remain:
  for a,b in itertools.product((0,1),repeat=2):
   if not f&(1<<((a<<1)|b)):continue
   y,z=a^flip[u],b^flip[v]
   if y==z:raise ValueError("noncut")
   if y==1:cap[u][v]+=inf
   else:cap[v][u]+=inf
 while True:
  parent=[-1]*(n+2);parent[source]=source;q=collections.deque([source])
  while q and parent[sink]<0:
   u=q.popleft()
   for v,c in enumerate(cap[u]):
    if c>0 and parent[v]<0:parent[v]=u;q.append(v)
  if parent[sink]<0:break
  flow=inf;v=sink
  while v!=source:u=parent[v];flow=min(flow,cap[u][v]);v=u
  v=sink
  while v!=source:u=parent[v];cap[u][v]-=flow;cap[v][u]+=flow;v=u
 reach={source};q=[source]
 while q:
  u=q.pop()
  for v,c in enumerate(cap[u]):
   if c>0 and v not in reach:reach.add(v);q.append(v)
 x=[0 if i in forced else int(i in reach)^flip[i] for i in range(n)]
 assert feasible(x,edges,forced)
 return sum(c*t for c,t in zip(cost,x)),x,"signed_mincut",len(forced)
def relation(row,tol,poscap):
 surfaces=row["surfaces"]; cost=[x["cost"] for x in surfaces]
 forced=set();maxerr=[]
 for i,s in enumerate(surfaces):
  e=max(dist2(a,b) for a,b in zip(s["raw"],s["compressed"]));maxerr.append(e)
  if e>poscap**2:forced.add(i)
 edges=[];all_gap=0;seam_err=[0.]*len(cost)
 for e in row["edges"]:
  u,v=e["u"],e["v"];f=0
  for j in e["li"]:seam_err[u]=max(seam_err[u],dist2(surfaces[u]["raw"][j],surfaces[u]["compressed"][j]))
  for j in e["ri"]:seam_err[v]=max(seam_err[v],dist2(surfaces[v]["raw"][j],surfaces[v]["compressed"][j]))
  for a,b in itertools.product((0,1),repeat=2):
   A=surfaces[u]["compressed" if a else "raw"];B=surfaces[v]["compressed" if b else "raw"]
   g=max(dist2(A[i],B[j]) for i,j in zip(e["li"],e["ri"]))
   if a==b==0 and g!=0:raise ValueError("raw seam mismatch")
   if a==b==1:all_gap=max(all_gap,g)
   if g>tol**2:f|=1<<((a<<1)|b)
  edges.append((u,v,f))
 # Strong simple local-safe baseline: only compress whose max displacement <= seam_tol/2 and poscap.
 simple=[int(i not in forced and e<=(tol/2)**2) for i,e in enumerate(seam_err)]
 assert feasible(simple,edges,forced)
 return cost,forced,edges,simple,all_gap
out={"cases":0,"mismatches":0,"invalid":0,"native_changed_vertices":D["changed_vertices"],"rows":[],"artificial_cases":0,"artificial_mismatches":0,"artificial_modes":{}}
for row in D["sets"]:
 for tol in [0.,1e-5,2e-5,3e-5,4e-5,6e-5,8e-5,1e-4]:
  cost,forced,edges,simple,all_gap=relation(row,tol,2e-4)
  v,x,mode,f=solve(cost,edges,forced)
  oracle,_=brute(cost,edges,forced)
  if v!=oracle:out["mismatches"]+=1
  if not feasible(x,edges,forced):out["invalid"]+=1
  greedy=[0]*len(cost)
  for i in sorted(range(len(cost)),key=lambda i:-cost[i]):
   greedy[i]=1
   if not feasible(greedy,edges,forced):greedy[i]=0
  assert feasible(greedy,edges,forced)
  out["rows"].append({"greedy_saved_bytes":sum(c*t for c,t in zip(cost,greedy)),"seed":row["seed"],"tolerance":tol,"mode":mode,"best_saved_bytes":v,"local_safe_saved_bytes":sum(c*t for c,t in zip(cost,simple)),"total_possible_bytes":sum(cost),"all_compressed_invalid":not feasible([1]*len(cost),edges,forced),"all_compressed_gap":math.sqrt(all_gap),"forced":f,"selection":x,"forbidden_masks":dict(collections.Counter(e[2] for e in edges))})
  out["cases"]+=1
# Independent artificial signed networks, including impossible parity and forced propagation.
import random
rng=random.Random(91823)
for k in range(400):
 n=rng.randrange(2,10);cost=[rng.randrange(1,100) for _ in range(n)]
 edges=[(i,j,rng.choice([0,2,4,6,8,10,12,14])) for i in range(n) for j in range(i+1,n) if rng.random()<.4]
 forced={i for i in range(n) if rng.random()<.1}
 v,x,mode,_=solve(cost,edges,forced);b,_=brute(cost,edges,forced)
 out["artificial_cases"]+=1
 out["artificial_modes"][mode]=out["artificial_modes"].get(mode,0)+1
 if v!=b or not feasible(x,edges,forced):out["artificial_mismatches"]+=1
print(json.dumps(out,indent=2))

