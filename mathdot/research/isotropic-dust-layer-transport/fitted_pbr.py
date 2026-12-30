"""Optimistic fitted single-GGX material baseline with roughness change."""
import numpy as np
from scipy.optimize import nnls
from model import nodes,layered,symmetric_table,substrate,rel,PI

def run():
    mu,w=nodes(64);rng=np.random.default_rng(4426)
    th=rng.uniform(.04,.99,(8192,2));p=rng.uniform(0,2*PI,8192)
    catalog=[(.04,.36,.2,.55,.07),(.18,.65,.3,.55,.07),(.6,.8,.4,.55,.07),(.04,.7,.15,0,.85),
          (.18,.85,.25,0,.85),(.6,.9,.45,0,.85),(1.8,.7,.7,.4,.1),(3.2,.97,.3,.1,.65),(.3,.2,.5,.5,.3)]
    for t,o,a,kd,ks in catalog:
        K,_,_=layered(mu,w,t,o,a,kd,ks,m=320,nphi=512)
        Y=substrate(th[:,1],th[:,0],p,a,kd,ks)*np.exp(-t*np.sum(1/th,axis=1))+symmetric_table(mu,K,th)
        tr=Y[:4096];te=Y[4096:];best=(np.inf,None)
        for rough in np.geomspace(.04,1,128):
            X=np.stack([np.full(8192,1/PI),substrate(th[:,1],th[:,0],p,rough,0,1)],1)
            coeff=nnls(X[:4096],tr)[0]
            if coeff.sum()>1:coeff/=coeff.sum()
            e=rel(X[:4096]@coeff,tr)
            if e<best[0]:best=(e,(rough,coeff,rel(X[4096:]@coeff,te)))
        print('fit',t,o,a,kd,ks,'train',best[0],'roughness coefficients and test',best[1],flush=True)
if __name__=='__main__':run()
