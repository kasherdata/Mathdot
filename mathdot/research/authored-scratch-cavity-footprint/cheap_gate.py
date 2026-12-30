"""Static geometry-only certificate for whole-groove approximation, no angular path solve in gate."""
from model import *
from benchmark import get_angles,coverage_only
def cheap(w,a,b,M=1.):
    # d=f-mean_on_groove, zero outside, zero integral, |d|<=M.
    # range of F <= M*w/2; int|F|<=M*w²/4, periodic H range <= int|F|.
    # A long-axis average or mixed second primitive gives these simple bounds.
    return min(M*w/(2*max(abs(a),abs(b),1e-30)),M*w*w/(2*max(abs(a*b),1e-30)))
def run():
    violations=0
    for width in [.025,.12,.5,2.,8.,25.,64.]:
        for scene in ['retro','spec','ambient']:
            admitted=0;maxerr=0.;worst=0.
            for g in catalog():
                for i in range(0,48,2):
                    V,L,sig,amb=get_angles(scene,i);c=.44+i*.017+.1*np.sin(i*.16);a=width*.8;b=width*.35
                    B,C,Q=intervals(g,V,L,sig,False,amb);R=filter_cdf(B,C,c,a,b)
                    err=np.max(abs(R[:3]-coverage_only(B,C,g,R)))
                    bd=cheap(g.width,a,b)
                    violations+=int(err>bd+1e-10);worst=max(worst,err)
                    if bd<=.001:admitted+=1;maxerr=max(maxerr,err)
            print('static gate',scene,width,admitted,'/120 max admitted error',maxerr,'all max',worst,flush=True)
    rng=np.random.default_rng(1904);bad=0;worst=0.;count=3000
    for _ in range(count):
        w=rng.uniform(.001,.9);l=rng.uniform(0,1-w);r=l+w
        B=np.r_[0.,l,np.sort(rng.uniform(l,r,12)),r,1.]
        Y=rng.uniform(0,1,(len(B)-1,3));dt=np.diff(B);mean=dt[1:-1]@Y[1:-1]/w
        T=Y.copy();T[1:-1]=mean
        a=10**rng.uniform(-2,1.6);b=10**rng.uniform(-2,1.6);c=rng.uniform(-2,2)
        err=np.max(abs(filter_cdf(B,Y-T,c,a,b)));bd=cheap(w,a,b)
        bad+=int(err>bd+1e-11);worst=max(worst,err/max(bd,1e-20))
    print('actual violations',violations,'adversarial bounded arbitrary single groove profiles',count,'violations',bad,'max ratio',worst,flush=True)
if __name__=='__main__':run()
