# Original acceptance wrapper for prior authored synthetic radial-pore data.
# Requires pinned prior ring.py, lut.py, baseline.py (do not change their models).
import sys, json, numpy as np
from pathlib import Path
from scipy.optimize import least_squares
def run_one(name, source=None):
    if source is not None: sys.path.insert(0,str(source))
    import ring as R
    import baseline as B
    E=R.preset(name); N,A,_=R.sample_normals(E.rho,96,512)
    s,w=R.slope_nodes(E.rho,96)
    # Original angular nodes (last interval irregular), and matched-size uniform chord nodes.
    maxth=np.rad2deg(np.arctan2(1,R.maxslope(E.rho)))-1e-5
    th=np.r_[np.arange(0,maxth,.5),maxth]; Cmax=2*np.sin(np.deg2rad(maxth)/2)
    chord=np.linspace(0,Cmax,len(th));tc=np.rad2deg(2*np.arcsin(chord/2))
    def bake(theta):
        return np.array([[np.sum(w*np.sqrt(1+s*s)*R.ring_D(np.cos(np.deg2rad(t)),s,a)) for a in E.alpha] for t in theta])
    Y=bake(th);Z=bake(tc)
    def pack(x): return np.asarray(x,dtype='<f2').view('<u2').astype(int).tolist()
    # Actual native source approximate visibility V; convert to G for projected-area cancellation.
    def gn(cv,cl,a): return 2*cv*cl/np.maximum(1e-30,(1-a)*2*cv*cl+a*(cv+cl))
    def ref(v,l,approx):
        if not R.admitted(E,v,l): return None
        h=R.unit(v+l);scale=R.fres(E,v,h)/(4*v[2]);cv=N@v;cl=N@l
        z=0.
        for a,q in zip(E.alpha,E.weights):
            g=gn(v[2],l[2],a) if approx else 2/(R.smith(v[2],a)+R.smith(l[2],a))
            gl=gn(cv,cl,a) if approx else R.gmix(N,v,l,a)
            z+=q*((1-E.fraction)*R.Dggx(h[2],a)*g+E.fraction*np.sum(A*R.Dggx(N@h,a)*gl))
        return float(scale*z)
    train=R.slab_pairs(5,128)
    for tv in [0,15,30,45,60,75]:
        for th0 in [0,1,3,6,12,20,35,50]: train.append((R.vec(tv,0),R.vec(np.clip(tv+2*th0,0,85),180)))
    train=[(v,l) for v,l in train if R.admitted(E,v,l)]
    true=np.array([ref(v,l,False) for v,l in train]);native=np.array([ref(v,l,True) for v,l in train])
    original=B.multi
    def native_multi(D,aa,ww):
        v,l,h,c=D;aa=np.asarray(aa)[None,:];ww=np.asarray(ww)[None,:]
        return c*np.sum(R.Dggx(h[:,None],aa)*gn(v[:,None],l[:,None],aa)*ww,axis=1)
    fits={}
    for target,goal,model in [('exactFitExact',true,original),('nativeFitExact',true,native_multi),('nativeFitNative',native,native_multi)]:
        B.multi=model;fits[target]={}
        for k in [2,3,4]:
            score,a,q=B.optimize(E,train,goal,k)
            fits[target][str(k)]={'score':float(score),'alpha':a.tolist(),'weights':q.tolist()}
    B.multi=original
    held=R.slab_pairs(11,256);cases=[]
    for v,l in held:
        cases.append({'kind':'heldout','V':v.tolist(),'L':l.tolist(),'admitted':bool(R.admitted(E,v,l)),'exact':ref(v,l,False),'native':ref(v,l,True)})
    for vphi in [0,45]:
        for phi in range(0,360,2):
            v,l=R.vec(50,vphi),R.vec(50,phi)
            cases.append({'kind':'motion'+str(vphi),'V':v.tolist(),'L':l.tolist(),'admitted':bool(R.admitted(E,v,l)),'exact':ref(v,l,False),'native':ref(v,l,True)})
    lim=np.rad2deg(np.arctan2(1,R.maxslope(E.rho)))
    for angle in [0,.01,.1,1,5,15,35,max(0,lim-.5),max(0,lim-.01),min(89.999,lim+.01),min(89.999,lim+.5)]:
        for phi in [0,180]:
            v,l=R.vec(angle,0),R.vec(angle,phi)
            cases.append({'kind':'boundary','V':v.tolist(),'L':l.tolist(),'admitted':bool(R.admitted(E,v,l)),'exact':ref(v,l,False),'native':ref(v,l,True)})
    return {'name':name,'rho':E.rho,'fraction':E.fraction,'alpha':list(E.alpha),'weights':list(E.weights),'f0':E.f0,'minZ':float(R.maxslope(E.rho)/np.sqrt(1+R.maxslope(E.rho)**2)),'angles':th.tolist(),'chordMax':float(Cmax),'angleF64':Y.tolist(),'chordF64':Z.tolist(),'angleRG16Words':pack(Y),'chordRG16Words':pack(Z),'fits':fits,'cases':cases}
if __name__=='__main__':
    # python prepare_fixture.py /path/to/prior/research medium [or oily/deep/flat/fine/needle]
    print(json.dumps(run_one(sys.argv[2],Path(sys.argv[1])),separators=(',',':'),allow_nan=False))
