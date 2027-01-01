"""True smooth Gaussian in slope cos(phase) under trapezoidal phase density.
Compare exact slope-band mass bins against ordinary split Gauss quadrature.
Not full BRDF, CPU calculations only.
"""
import ast, pathlib, numpy as np, math, json
from scipy.integrate import quad
# Load only function and constant definitions from the exact band fixture,
# without its separate experiment.
path=pathlib.Path(__file__).with_name('finite_groove.py')
tree=ast.parse(path.read_text());defs=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='T' for t in n.targets)]
exec(compile(ast.Module(body=defs,type_ignores=[]),str(path),'exec'))
GL={n:np.polynomial.legendre.leggauss(n) for n in (2,4,8)}
def density(z,a,b):
    if z<0 or z>a+b:return 0.
    if a==0:return 1./b
    if z<a:return z/(a*b)
    if z<b:return 1./b
    return (a+b-z)/(a*b)

def breaks(s,u,v,c,sd):
    a,b=sorted((u,v));w=a+b;cuts={0.,a,b,w}
    # Split at phase density corners and mapped lobe endpoints/center,
    # using ordinary analytically located support to ensure narrow lobes not missed.
    levels=[-1.,1.,c]+[c+k*sd for k in (-9,-6,-3,-1,1,3,6,9)]
    for level in levels:
        if not -1<=level<=1:continue
        phi=math.acos(level)
        for j in range(-1,int(math.ceil((s+w)/T))+1):
            for x in (phi+j*T-s,-phi+j*T-s):
                if 0<x<w:cuts.add(x)
    return sorted(cuts),a,b

def ordinary(s,u,v,c,sd,n):
    xs,a,b=breaks(s,u,v,c,sd);ans=0.;count=0
    for l,r in zip(xs[:-1],xs[1:]):
        if r<=l:continue
        if n==0:
            ans+=quad(lambda z:density(z,a,b)*math.exp(-.5*((math.cos(s+z)-c)/sd)**2),l,r,epsabs=1e-12,epsrel=1e-10,limit=30)[0]
        else:
            order=min(n,8);sub=2 if n==16 else 1;gx,gw=GL[order]
            for j in range(sub):
                left=l+(r-l)*j/sub;right=l+(r-l)*(j+1)/sub;q=(left+right)/2+(right-left)/2*gx
                ans+=(right-left)/2*np.dot(gw,[density(z,a,b)*math.exp(-.5*((math.cos(s+z)-c)/sd)**2) for z in q]);count+=order
    return ans,count

def mass_bins(s,u,v,c,sd,n):
    # Integrate Gaussian slope response over 6sigma support; use exact
    # interval masses, and rigorous sup-min lobe bounds per slope bin.
    lo=max(-1.,c-6*sd); hi=min(1.,c+6*sd)
    if lo>=hi:return 0.,math.exp(-18),0
    cuts=np.linspace(lo,hi,n+1);value=0.;bound=math.exp(-18);interval_count=0
    for l,r in zip(cuts[:-1],cuts[1:]):
        m,count=box_mass(s,u,v,l,r);interval_count+=count
        q=math.exp(-.5*((.5*(l+r)-c)/sd)**2)
        mn=math.exp(-.5*(max(abs(l-c),abs(r-c))/sd)**2)
        mx=math.exp(-.5*(max(0.,l-c,c-r)/sd)**2)
        value+=m*q;bound+=m*max(q-mn,mx-q)
    return value,bound,interval_count
rng=np.random.default_rng(281); N=240; output={k:[] for k in ('mass16','mass32','mass64','gl2','gl4','gl8','gl16')};violations=0
for i in range(N):
    s=rng.uniform(0,T);u=10**rng.uniform(-3,1.3);v=10**rng.uniform(-3,1.3);c=rng.uniform(-1.1,1.1);sd=10**rng.uniform(-3,.1)
    ref,_=ordinary(s,u,v,c,sd,0)
    for n in (16,32,64):
        value,bound,count=mass_bins(s,u,v,c,sd,n);e=abs(value-ref);violations+=int(e>bound+1e-10);output['mass'+str(n)].append((e,count,bound))
    for n in (2,4,8,16):
        val,count=ordinary(s,u,v,c,sd,n);output['gl'+str(n)].append((abs(val-ref),count,0))
res={'cases':N,'bound_violations':violations}
for k,rows in output.items():
    a=np.array(rows);res[k]={'rms':float(np.sqrt(np.mean(a[:,0]**2))),'max':float(a[:,0].max()),'mean_iterations':float(a[:,1].mean()),'max_iterations':int(a[:,1].max()),'mean_bound':float(a[:,2].mean())}
print(json.dumps(res,indent=2));Path(__file__).with_name('smooth_lobe_results.json').write_text(json.dumps(res,indent=2))
