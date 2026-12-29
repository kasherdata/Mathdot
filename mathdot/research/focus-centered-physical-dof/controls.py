"""Independent exact rational spot checks and depth-format limits."""
from fractions import Fraction as R
import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):
    import witness as w
import numpy as np
F=np.float32
rng=np.random.default_rng(429732)
with np.errstate(all='ignore'):
    a=w.cases('macro_physical',16000); ref=w.oracle(*a); c=w.centered_split(*a)
    exact_bad=0;maxdiff=0.;maxerror=0.
    for i in rng.choice(len(ref),500,replace=False):
        r,n,f,focus,s=[R(float(v[i])) for v in a[:5]]
        v=(1-focus*((1-r)/f+r/n))*s
        if (v<0 and not a[5][i]) or (v>0 and not a[6][i]):v=R(0)
        ex=float(v); exact_bad+=abs(ex-ref[i])>1e-8*max(1,abs(ex));maxdiff=max(maxdiff,abs(ex-ref[i]))
        if abs(ex)<=32:maxerror=max(maxerror,abs(ex-float(c[i])))
    print('exact rational checks 500 mismatch',exact_bad,'oracle_max_abs',maxdiff,'visible_candidate_max_abs',maxerror)
    assert exact_bad==0 and maxerror<1e-4
    # D24 quantization near a macro focal plane, vs represented D32 shader sample.
    # Physical true focus exactly known; different world depths may map to same D24 code.
    for n,far,focus,scale in [(0.001,1000.,.081,1e5),(.001,1e6,2000.,.01),(.05,1000.,2.,20.)]:
        n,far,focus,scale=[float(F(v)) for v in [n,far,focus,scale]]
        z=focus*(1+np.linspace(-.00005,.00005,2001))
        r=(1/z-1/far)/(1/n-1/far)
        true=(1-focus/z)*scale
        for name,stored in [('D32',r.astype(F)),('D24',np.round(r*(2**24-1))/(2**24-1))]:
            stored=stored.astype(F)
            args=tuple([stored]+[np.full(len(z),p,F) for p in [n,far,focus,scale]]+[np.ones(len(z),bool)]*2)
            represented=w.oracle(*args);cand=w.centered_split(*args)
            print('depth_format',n,far,focus,scale,name,'unique',len(np.unique(stored)),'loss_RMS',np.sqrt(np.mean((represented-true)**2)),'arith_RMS',np.sqrt(np.mean((cand-represented)**2)))
    # Policy is physical both active/same focus, or one side disabled. No arbitrary depth conversion.
    def gate(orthogonal,n,f,focus,scale,near_on,far_on,near_physical,far_physical,same_focus):
        valid=not orthogonal and all(np.isfinite([n,f,focus,scale])) and 0<n<f and focus>0 and scale>=0
        return valid and (near_on or far_on) and (not near_on or near_physical) and (not far_on or far_physical) and (not (near_on and far_on) or same_focus)
    assert gate(False,.05,100,2,10,True,True,True,True,True)
    assert gate(False,.05,100,2,10,True,False,True,False,False)
    assert not gate(True,.05,100,2,10,True,True,True,True,True)
    assert not gate(False,.05,100,2,10,True,True,True,False,True)
    assert not gate(False,.05,100,2,10,True,True,True,True,False)
    assert not gate(False,.05,float('inf'),2,10,True,True,True,True,True)
    assert not gate(False,0,100,2,10,True,True,True,True,True)
    print('seven mode/parameter admission controls passed')
