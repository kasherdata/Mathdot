import json,math,struct,random
import mpmath as mp
mp.mp.dps=60
def f32(x):return struct.unpack('<f',struct.pack('<f',x))[0]
def bits(x):return struct.unpack('<I',struct.pack('<f',x))[0]
def frombits(x):return struct.unpack('<f',struct.pack('<I',x))[0]
def M(x):return mp.mpf(float(x))
def critical(e):e=M(e);return mp.sqrt((e-1)*(e+1))/e
def prep(e):
 c=critical(e) if e>1 else mp.mpf(0)
 hi=f32(float(c));lo=f32(float(c-M(hi)));return c,hi,lo
def angular_ref(e,l,h):
 e,l,h=M(e),M(l),M(h);c=mp.sqrt((e-1)*(e+1))/e;a=max(l,c)
 if h<=a:return [0.,0.,0.,0.]
 lo=e*mp.sqrt((a-c)*(a+c));hi=e*mp.sqrt((h-c)*(h+c))
 def integrand(v,p,flux):
  u=mp.sqrt(c*c+(v/e)**2)
  x,y=(e*u,v) if p==0 else (u,e*v)
  R=((x-y)/(x+y))**2
  j=v/(e*e*u)
  return (1-R)*j/(h-l)*(2*u/(l+h) if flux else 1)
 return [float(mp.quad(lambda v: integrand(v,p,f),[lo,hi])) for f in [False,True] for p in [0,1]]
rows=[]
def angular(e,l,h,flags=15,corrupt=False):
 e,l,h=map(f32,(e,l,h));c,ch,cl=prep(e)
 if corrupt:ch=f32(ch+.02)
 ok=flags==15 and not corrupt and 1<e<=4 and 0<=l<h<=1
 pure=ok and M(h)<=c
 gate=ok and e>=frombits(bits(f32(1.02))+1) and h-l>=2**-20
 status=2 if pure else 1 if gate else 0
 rows.append(dict(input=[e,l,h,1.,ch,cl,0.,float(flags)],status=status,expected=angular_ref(e,l,h) if status else [-1.]*4))
def point(e,u,flags=15,corrupt=False):
 e,u=map(f32,(e,u));c,ch,cl=prep(e)
 if corrupt:ch=f32(ch+.02)
 ok=flags==15 and not corrupt and 1<e<=4 and 0<=u<=1
 k=1-M(e)**2*(1-M(u)**2) if ok else mp.mpf(0)
 rows.append(dict(input=[e,0.,1.,2.,ch,cl,u,float(flags)],status=3 if ok else 0,expected=[float(mp.sqrt(max(0,k))),float(k>0),0.,0.] if ok else [-1.]*4))
for e in [1.021,1.1,1.33,1.5,2.4,4.0,1.000001,1.001,1.01]:
 c=float(critical(f32(e)))
 for w in [2**-19,1e-4,.001,.01,.1]:
  for offset in [-1.25,-.5,0,.5,1.5]:
   l=max(0.,c+offset*w);h=min(1.,l+w)
   angular(e,l,h)
 angular(e,0,1)
 angular(e,max(0,c-.1),1)
 angular(e,c,c+2**-23)
for e in [1.000001,1.001,1.01,1.021,1.1,1.33,1.5,2.4,4.0]:
 c=f32(float(critical(f32(e))))
 for d in range(-12,13):point(e,frombits(bits(c)+d))
 for u in [0.,1.,.5]:point(e,u)
for flags in [0,1,2,7,14,31]:angular(1.5,.7,.8,flags);point(1.5,.8,flags)
for e,l,h in [(1,.1,.2),(.9,.1,.2),(5,.9,1),(1.5,.8,.7),(1.5,-.1,.7),(1.5,.8,1.1),(1.5,.8,.8)]:
 angular(e,l,h)
angular(1.5,.7,.8,corrupt=True);point(1.5,.8,corrupt=True)
out={"rows":rows,"counts":{str(s):sum(r['status']==s for r in rows) for s in range(4)}}
open('fixture.json','w').write(json.dumps(out,separators=(',',':')))
print(out['counts'],len(rows))
