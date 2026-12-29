from probe import *
def fixed_interp(tab,mu,bits):
    nr,nc,_=tab.shape;z=mu/np.sqrt(1-mu*mu)/(.95/np.sqrt(1-.95**2))*(nr-1)
    i=int(np.floor(z));j=min(nr-1,i+1);t=np.rint((z-i)*(2**bits))/(2**bits)
    tmp=tab[i].astype(float)*(1-t)+tab[j].astype(float)*t
    u=np.sqrt(np.maximum(0,(1-np.cos(PHI))*.5))*(nc-1)
    ix=np.minimum(np.floor(u).astype(int),nc-1);jx=np.minimum(ix+1,nc-1);w=np.rint((u-ix)*(2**bits))/(2**bits)
    return tmp[ix]*(1-w[:,None])+tmp[jx]*w[:,None]
def check_weights():
    held=[.017,.137,.31,.59,.72,.87,.925,.949]
    geom={mu:geometric_reference(mu) for mu in held};rows=[]
    for jj,tau in enumerate(TAUS):
      for sig in ROUGH:
        for nr,nc in [(16,129),(24,193)]:
          tab=build_table_fast(tau,sig,nr,nc,'slope')
          for mu in held:
            ref=periodic_blur(histogram(mu,tau,geom[mu]),sig)
            for bits in [6,8,10]:
                rows.append(dict(mu=mu,tau=jj,sigma=sig,size=[nr,nc],bits=bits,metric=metric(fixed_interp(tab,mu,bits),ref)))
    return rows
if __name__=='__main__':print(json.dumps(check_weights(),separators=(',',':')))
