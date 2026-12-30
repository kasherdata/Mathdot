import json,math,sys,struct
from fractions import Fraction
def pos(p):return tuple(struct.unpack('f',struct.pack('f',x))[0] for x in p)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.hypot(*a)
def unit(a):return mul(a,1/norm(a)) if norm(a)>1e-40 else (0,0,0)
def angle(a,b):return math.degrees(math.atan2(norm(cross(unit(a),unit(b))),dot(unit(a),unit(b))))
def exact(p):return tuple(Fraction(x) for x in p)
def weighted(a,b):
 n=cross(b,a);d=dot(a,a)*dot(b,b)
 return mul(n,1/d) if d>0 else (0,0,0)
def one_vertex(p,F):
 edges=[]
 for a,b in F:
  u=sub(a,p);v=sub(b,p);A=sub(exact(a),exact(p));B=sub(exact(b),exact(p));cr=cross(B,A)
  if norm(cross(v,u))>1e-40:edges.append((a,b,u,v,A,B,cr))
 N=(0,0,0);merged=0;refused=0
 graph=[set() for _ in edges]
 for i,e in enumerate(edges):
  for j,f in enumerate(edges[:i]):
   if len(set(e[:2])&set(f[:2]))!=1:continue
   if dot(e[6],f[6])<=0:continue
   if dot(e[6],f[4])!=0 or dot(e[6],f[5])!=0:continue
   graph[i].add(j);graph[j].add(i)
 visited=set()
 for i in range(len(edges)):
  if i in visited:continue
  todo=[i];C=[]
  while todo:
   j=todo.pop()
   if j in visited:continue
   visited.add(j);C.append(j);todo.extend(graph[j]-visited)
  if len(C)==1:
   e=edges[C[0]];N=add(N,weighted(e[2],e[3]));continue
  cnt={}
  for j in C:
   for q in edges[j][:2]:cnt[q]=cnt.get(q,0)+1
  boundary=[q for q,v in cnt.items() if v==1]
  theta=sum(math.atan2(norm(cross(edges[j][2],edges[j][3])),dot(edges[j][2],edges[j][3])) for j in C)
  valid=len(boundary)==2 and max(cnt.values())<=2 and len(C)==len(cnt)-1 and 1e-9<theta<math.pi-1e-9
  if valid:
   u,v=sub(boundary[0],p),sub(boundary[1],p);w=weighted(u,v)
   if dot(w,edges[C[0]][6])<0:w=mul(w,-1)
   N=add(N,w);merged+=len(C)-1
  else:
   refused+=1
   for j in C:N=add(N,weighted(edges[j][2],edges[j][3]))
 return unit(N),merged,refused
def report(d):
 fans={}
 for P,g in zip(d['triangles'],d['groups']):
  P=list(map(pos,P))
  for i,p in enumerate(P):fans.setdefault((p,g),[]).append((P[(i+1)%3],P[(i+2)%3]))
 out={k:one_vertex(k[0],f) for k,f in fans.items()}
 merged=sum(q[1] for q in out.values());refused=sum(q[2] for q in out.values())
 if d['kind']=='sphere':
  E=[angle(n,k[0]) for k,(n,_,__) in out.items()]
  return {'kind':'sphere','variant':d['variant'],'indexed':d['indexed'],'merged':merged,'refused':refused,'max_error':max(E),'rms':math.sqrt(sum(x*x for x in E)/len(E))}
 return {'kind':'wedge','angle':d['angle'],'scale':d['scale'],'t':d['t'],'indexed':d['indexed'],'hard':d['hard'],'merged':merged,'refused':refused,'origin':{str(g):q[0] for (p,g),q in out.items() if p==(0,0,0)}}
if __name__=='__main__':
 d=json.loads(next(x for x in open(sys.argv[1]) if x.startswith('{')))
 print(json.dumps({k:report(v) for k,v in d.items()},separators=(',',':')))
