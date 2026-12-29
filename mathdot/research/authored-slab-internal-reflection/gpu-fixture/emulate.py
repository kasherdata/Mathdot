import json,numpy as np,math
f=json.load(open('fixture.json'))
n=f['size'];textures=[np.array(f['tex8'],dtype=np.float32).reshape(n,n,4)/255,np.array(f['tex16'],dtype=np.uint16).view(np.float16).astype(np.float32).reshape(n,n,4)]
F=np.float32
def interp(tex,xy,bits):
 p=np.asarray(xy,dtype=F);i=np.floor(p).astype(int);w=p-i.astype(F)
 if bits is not None:w=np.rint(w*(2**bits)).astype(F)/(2**bits)
 x,y=i;u,v=w
 return F(F(tex[y%n,x%n]*(F(1)-u)+tex[y%n,(x+1)%n]*u)*(F(1)-v)+F(tex[(y+1)%n,x%n]*(F(1)-u)+tex[(y+1)%n,(x+1)%n]*u)*v)
for fmt,tex in enumerate(textures):
 for bits in [None,8,4]:
  maxe=0.;maxg=0.;maxnorm=0.;maxgnorm=0.;fails=0
  for q in f['queries']:
   p=f['plans'][q['plan']];a,b,c,d=p['desc'];mass=p['mass'];v=[]
   for start,count in [(a,b),(c,d)]:
    accum=np.zeros(4,dtype=F)
    for tx,ty,w,_ in f['taps'][start:start+count]:
     xy=F(np.array(q['xy'],dtype=F)+np.array([tx,ty],dtype=F))
     if bits is not None:xy=F(F((xy+F(.5))/F(n))*F(n)-F(.5))
     accum=F(accum+F(w)*interp(tex,xy,bits))
    v.append(accum)
   e=max(np.max(np.abs(v[0]-q['expected'][fmt][0])),np.max(np.abs(v[1]-q['expected'][fmt][1])))
   g=np.max(np.abs(v[0]-v[1]));maxe=max(maxe,e);maxg=max(maxg,g);maxnorm=max(maxnorm,e/mass);maxgnorm=max(maxgnorm,g/mass)
   tol=max(2e-6,5e-6*mass) if bits is None else .005*mass+2e-6
   if max(e,g)>tol:fails+=1
  print('format',fmt,'subtexel bits',bits,'max absolute',maxe,'group-direct',maxg,'norm',maxnorm,'group-norm',maxgnorm,'failing queries',fails)
