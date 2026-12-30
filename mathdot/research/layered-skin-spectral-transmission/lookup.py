from probe import *
def bell(c,s):return np.exp(-.5*((WL-c)/s)**2)
# Three invented, broad nonnegative basis illuminants with a white pedestal; no claim to reconstruct arbitrary scene SPD.
BASIS=np.stack([.28+.72*bell(635,38),.28+.72*bell(545,33),.28+.72*bell(445,30)],axis=1)
CN=C/WHITE_RGB[:,None];INPUT_MATRIX=CN@BASIS
def output_matrix(T):return np.einsum("ij,tj,jk->tik",CN,T,BASIS)
def build(p,n,warp,kind):
    u=np.linspace(0,1,n);d=TMAX*(u if warp=='linear' else u*u if warp=='sqrt' else np.expm1(u*np.log1p(TMAX)) / TMAX)
    s,_=solve_profile(p,d,8)
    value=rgb(s) if kind=='white' else output_matrix(s).reshape(n,9)
    return np.float16(value),d
def lookup(tab,t,warp):
    u=t/TMAX if warp=='linear' else np.sqrt(t/TMAX) if warp=='sqrt' else np.log1p(t)/np.log1p(TMAX)
    return np.stack([np.interp(u,np.linspace(0,1,len(tab)),tab[:,k].astype(float)) for k in range(tab.shape[1])],axis=-1)
def basis_cases():
    rng=np.random.default_rng(8);a=rng.random((40,3));a=a/np.max(a,axis=-1,keepdims=True)
    return np.vstack([np.eye(3),np.ones((1,3)),a])
def lut_suite(saved=None):
    rows=[];weights=basis_cases();spds=weights@BASIS.T;lights=spds@CN.T
    for i,p in enumerate(PROFILES):
        ref,_=solve_profile(p,TEST,12) if saved is None else (np.array(saved[i]['test_spectral']),None)
        white=rgb(ref);actual=np.einsum('tq,kq,cq->tkc',ref,spds,CN)
        diag=white[:,None,:]*lights[None,:,:]
        ks,amp=fit_stock(TRAIN,rgb(solve_profile(p,TRAIN,8)[0]));stock_col=stock(TEST,ks)[:,None,:]*amp*lights[None,:,:]
        for k in [16,32,64,128]:
          for warp in ['linear','sqrt','log']:
            tab,d=build(p,k,warp,'white');rgb0=lookup(tab,TEST,warp)
            mat,_=build(p,k,warp,'matrix');vv=lookup(mat,TEST,warp).reshape(len(TEST),3,3)
            from_rgb=vv@np.linalg.inv(INPUT_MATRIX)
            spec=np.einsum('tij,kj->tki',from_rgb,lights)
            rows.append(dict(profile=i,size=k,warp=warp,white=metric(rgb0,white),diag_colored=metric(diag,actual),stock_colored=metric(stock_col,actual),matrix=metric(spec,actual),matrix_rgb_neg=int(np.sum(spec<0)),input_condition=float(np.linalg.cond(INPUT_MATRIX))))
    return dict(rows=rows,weights=weights.tolist(),input_matrix=INPUT_MATRIX.tolist())
def metamer_control():
    # Nullspace perturbation of equal RGB positive spectrum, demonstrating impossibility from RGB alone.
    # Same RGB pair but different transmitted spectral output. Choose maximally different row in a known thickness.
    p=PROFILES[3];T,_=solve_profile(p,[.55,2.],12)
    Q=np.eye(len(WL))-CN.T@np.linalg.solve(CN@CN.T,CN)
    high=[]
    for k in range(2):
        for c in range(3):
            v=Q@(CN[c]*T[k]);v=v/max(np.max(np.abs(v)),1e-30)
            a=np.ones(len(WL))+.8*v;b=np.ones(len(WL))-.8*v
            ar,br=a@CN.T,b@CN.T;ao=(a*T[k])@CN.T;bo=(b*T[k])@CN.T
            high.append(dict(d=[.55,2.][k],channel=c,input_diff=float(np.max(np.abs(ar-br))),output_diff=float(np.linalg.norm(ao-bo)),a=ao.tolist(),b=bo.tolist(),rgb=ar.tolist()))
    return high
if __name__=='__main__':print(json.dumps(dict(lut=lut_suite(),metamers=metamer_control()),separators=(',',':')))
