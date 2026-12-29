"""Actual HG point phase FP32 numerics under represented normalized direction inputs."""
import numpy as np,json,math
from pathlib import Path
F=np.float32
rng=np.random.default_rng(604219)
K=F(.0795774715459)
def norm(v):return v/np.sqrt(np.sum(v*v,axis=-1,keepdims=True))
def dot(a,b):return np.sum(a*b,axis=-1,dtype=F)
def fma(a,b,c):return (np.asarray(a,np.float64)*np.asarray(b,np.float64)+np.asarray(c,np.float64)).astype(F)
def comp_product_diff(a,b,c,d):
    cd=c*d;return fma(a,b,-cd)+fma(-c,d,cd)
def represented_pairs(N,theta_family):
    a=norm(rng.normal(size=(N,3)))
    b=rng.normal(size=(N,3));b=norm(b-a*np.sum(a*b,axis=-1,keepdims=True))
    if theta_family=='broad':theta=np.arccos(rng.uniform(-1,1,N))
    elif theta_family=='narrow':theta=np.exp(rng.uniform(np.log(1e-10),np.log(.1),N))
    elif theta_family=='motion':theta=np.exp(rng.uniform(np.log(1e-6),np.log(.02),N))
    else:raise ValueError(theta_family)
    other=a*np.cos(theta)[:,None]+b*np.sin(theta)[:,None]
    return norm(a.astype(F)),norm(other.astype(F)),theta
def raw(s,v,g,contract=False):
    c=dot(s,v)
    den=fma(-F(2)*g,c,F(1)+g*g) if contract else F(1)+g*g-F(2)*g*c
    return K*(F(1)-g*g)/np.power(den,F(1.5))
def direction(s,g):return np.where((g>=0)[:,None],s,-s)
def eval_den(g,term):
    a=np.abs(g);d=F(1)-a
    return K*d*(F(1)+a)/np.power(d*d+a*term,F(1.5))
def stable_dot(s,v,g):
    a=direction(s,g);return eval_den(g,F(2)*(F(1)-np.clip(dot(a,v),-1,1)))
def chord(s,v,g):
    a=direction(s,g);d=a-v;return eval_den(g,dot(d,d))
def cross_stable(s,v,g,comp=False):
    a=direction(s,g);D=dot(a,v);m=np.sqrt(dot(a,a)*dot(v,v))
    if comp:
        x=comp_product_diff(a[:,1],v[:,2],a[:,2],v[:,1])
        y=comp_product_diff(a[:,2],v[:,0],a[:,0],v[:,2])
        z=comp_product_diff(a[:,0],v[:,1],a[:,1],v[:,0])
        cross=np.stack([x,y,z],axis=-1)
    else:cross=np.cross(a,v)
    term=np.where(D>=0,F(2)*dot(cross,cross)/(m*(m+D)),F(2)*(F(1)-D/m))
    return eval_den(g,term)
def hybrid(s,v,g):
    c=chord(s,v,g);use=np.abs(g)>F(.9999)
    c[use]=cross_stable(s[use],v[use],g[use],True)
    return c
def exact(s,v,g):
    s=norm(s.astype(float));v=norm(v.astype(float));g=g.astype(float);a=np.abs(g);d=1-a
    s=np.where((g>=0)[:,None],s,-s);term=np.sum((s-v)**2,axis=-1)
    return (1-a)*(1+a)/(4*np.pi*(d*d+a*term)**1.5)
def stats(ref,value):
    err=np.abs(value-ref)/ref;valid=np.isfinite(err)
    return dict(nonfinite=int((~valid).sum()),negative=int((value<0).sum()),rel_rms=float(np.sqrt(np.mean(err[valid]**2))) if np.any(valid) else None,rel_max=float(np.max(err[valid])) if np.any(valid) else None,rel_gt_1pct=int(np.sum(err>.01)),rel_gt_10pct=int(np.sum(err>.1)))
def main():
    results={}
    with np.errstate(all='ignore'):
        for g0 in [.8,.99,.999,.9999,.999999,float(np.nextafter(F(1),F(0)))]:
            for family in ['broad','narrow']:
                N=90000;s,v,t=represented_pairs(N,family)
                sign=rng.choice([-1,1],N);g=(sign*g0).astype(F);s=s*sign[:,None].astype(F)
                ref=exact(s,v,g)
                row={k:stats(ref,m(s,v,g)) for k,m in [('source',raw),('source_fma',lambda a,b,c:raw(a,b,c,True)),('stable_dot',stable_dot),('chord',chord),('cross',cross_stable),('comp_cross',lambda a,b,c:cross_stable(a,b,c,True)),('hybrid',hybrid)]}
                results[f'{g0}_{family}']=row
                print(g0,family,{k:[s['nonfinite'],s['rel_max'],s['rel_gt_1pct']] for k,s in row.items()})
    Path('point-results.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':main()
