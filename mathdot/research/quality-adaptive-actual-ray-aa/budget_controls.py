#!/usr/bin/env python3
"""Strong near-matched-budget uniform 48-ray controls, independent reference convergence."""
from experiment import *
from high_quality import full16_moments
def ranked48(t):
    # 48 centered Latin points ranked from Halton; deterministic 1D strata.
    q=np.array([[halton(i,2),halton(i,3)] for i in range(48)])
    p=(np.argsort(np.argsort(q,axis=0),axis=0)+.5)/48-.5
    out=np.zeros((H,W,3),np.float32)
    for x,y in p:out+=ray_cast(X+np.float32(x),Y+np.float32(y),t)
    return out/48
def run():
    last={}
    for t in [10,11,12,13]:
        ref=sample_grid(t,12,12);g=sample_grid(t,6,8);g2=sample_grid(t,8,6);latin=ranked48(t)
        s16,sd=full16_moments(t);hi,_=authored_guide(t);risk=np.any(hood((sd>.018)|hi),axis=0);ad=s16.copy()
        ad[risk]=(16*s16[risk]+64*sample_grid(t,8,8,risk))/80
        res={}
        for k,a in [('grid6x8',g),('grid8x6',g2),('ranked48',latin),('adaptive80',ad)]:
            res[k],last[k]=metrics(a,ref,last.get(k),risk)
            er=tm(a)-tm(ref);res[k]['outside_risk_rms']=float(np.sqrt(np.mean(er[~risk]**2)))
        row={'frame':t,'scores':res,'rays':float(16+64*risk.mean())}
        if t==11:
            ref256=sample_grid(t,16,16)
            row['reference144_vs256']=metrics(ref,ref256,region=risk)[0]
            row['adaptive_vs256']=metrics(ad,ref256,region=risk)[0]
            row['grid6x8_vs256']=metrics(g,ref256,region=risk)[0]
        print(json.dumps(row),flush=True)
if __name__=='__main__':run()
