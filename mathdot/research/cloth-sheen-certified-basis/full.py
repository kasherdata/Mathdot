from probe import *
# Direct implementation of published mathematical fit; not an external shader source.
def lambda_fit(v,m):
    alpha=1/(2*m);w=(1-alpha)**2
    a=(1-w)*21.5473+w*25.3245;b=(1-w)*3.82987+w*3.32435;c=(1-w)*.19823+w*.16801;d=(1-w)*(-1.97760)+w*(-1.27393);e=(1-w)*(-4.32054)+w*(-4.85967)
    def f(u):return a/(1+b*np.maximum(u,0)**c)+d*u+e
    return np.exp(np.where(v<.5,f(v),2*f(.5)-f(1-v)))
def gmask(v,m):return 1/(1+lambda_fit(v,m))
def full(m,g,ndfmode='exact',mask=None):
    nv,nl,x=g[3],g[4],g[-2]
    if mask is None:gv,gl=gmask(nv,m),gmask(nl,m)
    else:gv,gl=mask(nv),mask(nl)
    G=gv*gl/(gv+gl-gv*gl)
    D=ndf(m,x) if ndfmode=='exact' else poly_ndf(m,x,ndfmode)
    return D*G/(4*nv)
def gtable(m,n,warp,encode):
    t=np.linspace(0,1,n);v=t if warp=='linear' else t**(2 if warp=='sqrt' else 4)
    val=gmask(v,m);return np.float16(np.sqrt(val) if encode=='sqrt' else val)
def glookup(v,table,warp,encode):
    t=v if warp=='linear' else v**(.5 if warp=='sqrt' else .25)
    g=np.interp(t,np.linspace(0,1,len(table)),table.astype(float));return g*g if encode=='sqrt' else g
def full_suite():
    g=sample(50000,29);train=sample(25000,17);yt=np.stack([full(m,train) for m in MS],axis=-1);fit=fit_baselines(train,yt)
    rows=[]
    for m,f in zip(MS,fit):
      ref=full(m,g);cheap=sheen(m,g);amp=max(0,float(np.dot(ref,cheap)/np.dot(cheap,cheap)))
      baseline=f['ggx_amp']*ggx(g,f['rough'],f['anis'])+f['rim_amp']*rim(g,f['rim'])
      row=dict(m=m,fit=f,baseline=err(baseline,ref),cheap_fit=err(amp*cheap,ref),poly_exactmask=err(full(m,g,'ls'),ref),lut=[])
      for n in [16,32,64,128]:
       for warp in ['sqrt','quarter']:
        for enc in ['direct','sqrt']:
         tab=gtable(m,n,warp,enc)
         cand=full(m,g,'ls',lambda v:glookup(v,tab,warp,enc))
         row['lut'].append(dict(n=n,warp=warp,encode=enc,error=err(cand,ref)))
      rows.append(row)
    return rows

def E_full(m,mu,n=128,az=384,table=None,ndfmode='exact'):
    a,w=np.polynomial.legendre.leggauss(n);l=(a+1)/2;w=w/2
    c=np.cos((np.arange(az)+.5)*2*PI/az)
    v=np.atleast_1d(mu)[:,None,None];l=l[None,:,None];c=c[None,None,:]
    x=1-(v+l)**2/np.maximum(2*(1+v*l+np.sqrt(1-v*v)*np.sqrt(1-l*l)*c),1e-30);x=np.maximum(x,0)
    if table is None:gv=gmask(v,m);gl=gmask(l,m)
    else:gv=glookup(v,table,'quarter','sqrt');gl=glookup(l,table,'quarter','sqrt')
    G=gv*gl/(gv+gl-gv*gl)
    D=ndf(m,x) if ndfmode=='exact' else poly_ndf(m,x,'ls')
    return 2*PI*np.sum(w[None,:]*np.mean(D*G/(4*v),axis=-1),axis=-1)
def integrate_budget():
    a=np.unique(np.concatenate([np.linspace(1e-4,1,161),np.geomspace(1e-4,.05,64)]))
    rows=[]
    for m in [.5,1,1.5,2,3,4,6,8]:
      g=gtable(m,128,'quarter','sqrt')
      ref=E_full(m,a)
      ap=E_full(m,a,table=g,ndfmode='ls')
      rows.append(dict(m=m,ref_max=float(np.max(ref)),ap_max=float(np.max(ap)),ref_norm=float(ref[-1]),ref_min=float(np.min(ref)),ap_diff=float(np.max(np.abs(ap-ref))),ref_at_graze=float(ref[0])))
    return rows

if __name__=='__main__':
    import sys
    print(json.dumps((integrate_budget if len(sys.argv)>1 and sys.argv[1]=='energy' else full_suite)(),separators=(',',':')))
