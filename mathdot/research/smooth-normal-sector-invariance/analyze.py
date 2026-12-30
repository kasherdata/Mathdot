import json,math,sys,struct
def pos(p):return tuple(struct.unpack('f',struct.pack('f',x))[0] for x in p)
def add(a,b):return [x+y for x,y in zip(a,b)]
def mul(a,s):return [x*s for x in a]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def norm(a):return math.hypot(*a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def unit(a):
 n=norm(a)
 return mul(a,1/n) if n>1e-40 else [0,0,0]
def angle(a,b):
 A=unit(a);B=unit(b)
 return math.degrees(math.atan2(norm(cross(A,B)),dot(A,B))) if norm(A)>0 and norm(B)>0 else 180
def models(d):
 M={}
 for P,g in zip(d['triangles'],d['groups']):
  for i,p in enumerate(P):
   a=sub(P[(i+1)%3],p);b=sub(P[(i+2)%3],p);cr=cross(b,a);L=norm(cr);na=norm(a);nb=norm(b)
   if L<=1e-40 or min(na,nb)<=0:continue
   N=unit(cr);weights={'max':L/(na*na*nb*nb),'angle':math.atan2(L,dot(a,b)),'equal':1,'area':L}
   key=(pos(p),g);R=M.setdefault(key,{})
   for k,w in weights.items():R[k]=add(R.get(k,[0,0,0]),mul(N,w))
 return {k:{m:unit(v) for m,v in x.items()} for k,x in M.items()}
def report(d):
 M=models(d)
 native={}
 for p,n in zip(d['V'],d['N']):native.setdefault(tuple(p),[]).append(n)
 modes=['max','angle','equal','area']
 o={k:d[k] for k in ['kind','indexed']}
 if d['kind']=='wedge':
  o.update({k:d[k] for k in ['angle','scale','t','hard']})
  o['origin_native']=native[(0.0,0.0,0.0)]
  o['origin_models']={str(k[1]):v for k,v in M.items() if k[0]==(0.0,0.0,0.0)}
  o['native_model_max_error']=max(min(angle(n,M[(p,g)]['max']) for (q,g) in M if q==p) for p,L in native.items() for n in L)
  o['area']=sum(norm(cross(sub(P[1],P[0]),sub(P[2],P[0])))/2 for P in d['triangles'])
 else:
  o['variant']=d['variant'];R={k:[] for k in modes+['native','native_vs_max']}
  for (p,g),v in M.items():
   for k in modes:R[k].append(angle(v[k],p))
   for n in native[p]:R['native'].append(angle(n,p));R['native_vs_max'].append(angle(n,v['max']))
  o['errors']={k:{'max':max(v),'rms':math.sqrt(sum(t*t for t in v)/len(v)),'mean':sum(v)/len(v),'n':len(v)} for k,v in R.items()}
 return o
if False:
 d=json.loads(next(x for x in open(sys.argv[1]) if x.startswith('{')))
 out={k:report(v) for k,v in d.items()};print(json.dumps(out,separators=(',',':')))

def read(p):return json.loads(next(x for x in open(p) if x.startswith('{')))
raw=read(sys.argv[1]);out={}
for k,d in raw.items():
 R=d['native_math_model'];M=models(d);P={}
 for v in R:P.setdefault(pos(v['p']),[]).append(v)
 eq=max(min(angle(n,q['equal_model']) for q in P[pos(p)]) for p,n in zip(d['V'],d['N']))
 maxerr=max(angle(q['max_model'],M[(pos(q['p']),q['g'])]['max']) for q in R)
 aerr=max(angle(q['angle_model'],M[(pos(q['p']),q['g'])]['angle']) for q in R)
 r={'kind':d['kind'],'indexed':d['indexed'],'native_equal_model_match':eq,'max_f32_vs_double_error':maxerr,'angle_f32_vs_double_error':aerr}
 if d['kind']=='sphere':
  r['variant']=d['variant'];r['errors']={}
  for name in ['max_model','angle_model','equal_model']:
   E=[angle(q[name],q['p']) for q in R];r['errors'][name]={'max':max(E),'rms':math.sqrt(sum(x*x for x in E)/len(E)),'mean':sum(E)/len(E)}
 else:
  r.update({key:d[key] for key in ['angle','scale','t','hard']});r['origin']=[q for q in R if q['p']==[0,0,0]]
  if d['hard']:
   r['hard_error']=max(angle(q['max_model'],M[(pos(q['p']),q['g'])]['angle']) for q in R)
 out[k]=r
print(json.dumps(out,separators=(',',':')))
