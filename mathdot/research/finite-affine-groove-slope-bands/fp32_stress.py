"""Float32 CPU stress for direct interval-CDF evaluation; not shader precision proof."""
import math,json,numpy as np
from pathlib import Path
T=2*math.pi;F=np.float32;Tf=F(T)
def cdf(z,a,b,F=float):
    z,a,b=F(z),F(a),F(b)
    if z<=0:return F(0)
    if z>=a+b:return F(1)
    if a==0:return z/b if b else F(1)
    if z<a:return z*z/(F(2)*a*b)
    if z<b:return (z-F(.5)*a)/b
    return F(1)-(a+b-z)*(a+b-z)/(F(2)*a*b)
def calc(s,u,v,l,h,fp=False):
    f=F if fp else float;t=f(T)
    s,u,v,l,h=map(f,(s,u,v,l,h))
    if u<0:s+=u;u=-u
    if v<0:s+=v;v=-v
    s=f(s%t);a,b=sorted((u,v));w=a+b
    if l>=1 or h<=-1 or l>=h:return 0.
    if w==0:return float(l<=math.cos(float(s))<=h)
    acos=np.arccos if fp else math.acos
    p=f(acos(min(f(1),max(f(-1),h))));q=f(acos(min(f(1),max(f(-1),l))))
    result=f(0)
    for k in range(-1,math.floor(float((s+w)/t))+1):
        for x,y in ((p,q),(t-q,t-p)):
            x=f(x+f(k)*t-s);y=f(y+f(k)*t-s)
            if y>0 and x<w:result+=cdf(y,a,b,f)-cdf(x,a,b,f)
    return float(result)
rng=np.random.default_rng(1964); N=6000; rows=[]
for i in range(N):
    u=10**rng.uniform(-8,1.4);v=10**rng.uniform(-8,1.4)
    if i%3==0:v=0
    if i%2==0:u=-u
    s=rng.uniform(-3*T,3*T)
    if i%2==0:
        # Near a sharp boundary by construction, not prevalence in content.
        s=(rng.choice([0.,math.pi,T]) if i%4==0 else rng.uniform(-3*T,3*T))+rng.uniform(-1,1)*max(abs(u),abs(v))
        mid=math.cos(s+(u+v)*rng.uniform(0,1));l=mid-10**rng.uniform(-9,-1);h=mid+10**rng.uniform(-9,-1)
    else:
        mid=rng.uniform(-1,1);l=mid-.035;h=mid+.035
    s,u,v,l,h=map(F,(s,u,v,l,h))
    exact=calc(s,u,v,l,h);f=calc(s,u,v,l,h,True)
    b=max(abs(u),abs(v)); rows.append((b,abs(f-exact),abs(l),abs(h)))
a=np.array(rows); out={}
for cut in (0.,1e-5,1e-4,1e-3,1e-2,.1):
    z=a[a[:,0]>=cut,1];out[str(cut)]={'admit':len(z),'max_abs':float(z.max()),'rms':float(np.sqrt(np.mean(z*z))),'over_1e-3':int((z>1e-3).sum()),'over_1e-2':int((z>1e-2).sum())}
print(json.dumps(out,indent=2));Path(__file__).with_name('fp32_results.json').write_text(json.dumps(out,indent=2))
