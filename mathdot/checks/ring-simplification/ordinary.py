import re,sys
exec(open('rings.py').read().split("put(2,fine)")[0])
import json
def load(f,n):
 s=open(f).read()
 def arr(k):
  i=re.search(k,s).end();i=s.index('[',i);d=0
  for j in range(i,len(s)):
   d+=(s[j]=='[')-(s[j]==']')
   if d==0:break
  return json.loads(re.sub(r',\s*]',']',s[i:j+1]))
 return np.array(arr('positions'),np.float32).reshape(-1,3),np.array(arr('cells'),np.uint32).reshape(-1,3)
def norms(q,f):
 g=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]]);N=np.zeros_like(q)
 for k in range(3):np.add.at(N,f[:,k],g)
 return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def knot():
 # column: turned (round) balusters profile, 96 x 160
 z=np.linspace(-1,1,161);rad=.28+.09*np.cos(7*z)+.05*np.cos(19*z);a=np.arange(96)*2*np.pi/96
 q=np.stack([rad[:,None]*np.cos(a),rad[:,None]*np.sin(a),np.repeat(z[:,None],96,1)],-1).reshape(-1,3).astype(np.float32)
 i=np.arange(161*96).reshape(161,96);u=i[:-1];w=i[1:];ur=np.roll(u,-1,1);wr=np.roll(w,-1,1)
 return q,np.concatenate([np.stack([u,ur,wr],-1).reshape(-1,3),np.stack([u,wr,w],-1).reshape(-1,3)]).astype(np.uint32)
objs={'bunny scan':load('npm/bunny/package/index.js',0),'teapot':load('npm/teapot/package/teapot.js',0),'turned column':knot()}
views=[(az,el,d,az+40,30) for d in(4.4,10.) for az,el in((15,18),(80,-10),(140,40),(230,5))];N=192
for nm,(q,f) in objs.items():
 q,inv=np.unique(q,axis=0,return_inverse=True);f=inv.ravel()[f].astype(np.uint32);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
 q=(q-(q.min(0)+q.max(0))/2)/np.linalg.norm(q.max(0)-q.min(0))*2
 if nm!='turned column':q=q[:,[2,0,1]]
 q=np.ascontiguousarray(q,np.float32);nn=norms(q,f)
 if nm!='turned column' :
  pass
 V=np.concatenate([q,nn],1).astype(np.float32);p=np.ascontiguousarray(V[:,:3]);n=np.ascontiguousarray(V[:,3:]);F=np.ascontiguousarray(f.ravel());put_=lambda k,x:None
 def put(k,x):
  x=np.ascontiguousarray(x,np.float32);z=np.zeros(len(x),np.int32);assert r.lib.set_mesh(k,x.ctypes.data,z.ctypes.data,len(x))>0
 put(2,V[f]);ref=[r.down(r.render(2,v,N,3,True),N,3) for v in views]
 for dv in(4,16):
  g=godot(len(f)//dv);u=moved(len(g))
  for lab,m in(('godot',g),('moving',u)):
   put(0,m);o=[r.metric(r.down(r.render(0,v,N,3,True),N,3),x) for v,x in zip(views,ref)]
   print(nm,len(f),'->',len(m),lab,'rms',[round(float(np.mean([z['rgb_RMS'] for z in o[j:j+4]])),4) for j in(0,4)],'outline',[round(float(np.mean([z['coverage_IoU'] for z in o[j:j+4]])),4) for j in(0,4)],flush=True)
