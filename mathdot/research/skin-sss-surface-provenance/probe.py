import numpy as np, json
N=64
Y,X=np.mgrid[:N,:N]; X=X-31.5; Y=Y-31.5
W=np.array([[.530605,.613514,.739601,0],[.0211412,.0459286,.0378196,.0208333],[.0402784,.0657244,.04631,.0833333],[.0493588,.0367726,.0219485,.1875],[.0410172,.0199899,.0118481,.333333],[.0263642,.0119715,.00684598,.520833],[.017924,.00711691,.00347194,.75],[.0128496,.00356329,.00132016,1.02083],[.0094389,.00139119,.000416598,1.33333],[.00700976,.00049366,.000151938,1.6875],[.00500364,.00020094,5.28848e-5,2.08333],[.00333804,7.85443e-5,1.2945e-5,2.52083],[.000973794,1.11862e-5,9.43437e-7,3]])
def make(kind,gap,slope,phase):
    side=X+phase>0
    if kind=='fold': side=X+2*np.sin(Y/7)+phase>0
    if kind=='oval': side=(X+phase)**2/100+Y**2/250<1
    if kind=='hole': side=np.abs(X+phase)<1.2
    if kind in ['flat','slope','curve','constant']: side=np.zeros_like(side)
    bend=.012 if kind in ['curve','fold','oval'] else 0.
    z=1000+slope*X+.3*Y+bend*(X**2+Y**2)+gap*side
    dx=slope+2*bend*X;dy=.3+2*bend*Y
    sid=1+side.astype(int)
    obj=sid if kind in ['separate','coplanar'] else np.ones_like(sid)
    alpha=np.where(side,0.,-1.) if kind=='hole' else -np.ones_like(X)
    L=.20+.60*(Y+.22*X>phase)+.05*np.sin(.41*X+phase)*np.sin(.25*Y)
    L=np.where(side,.95-.1*np.cos(Y/5)+.015*np.sin(X),L)
    if kind=='constant': L=np.ones_like(L)*.4
    rgb=L[...,None]*np.array([1,.76,.62])
    return z,dx,dy,sid,obj,alpha,rgb
def blur(f,mode,scale,depth_cutoff=1.25):
    z,dx,dy,sid,obj,alpha,input=f
    normal=np.stack([-dx,-dy,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    # Depth threshold and normal compatibility are deliberately generous enough to retain useful energy on slanted skin.
    for axis in [1,0]:
        i=np.arange(N)
        acc=input*W[0,:3];div=np.broadcast_to(W[0,:3],input.shape).copy()
        for sign in [-1,1]:
            active=alpha!=0
            for weights in W[1:]:
                u=np.clip(i+sign*scale*weights[3],0,N-1);lo=u.astype(int);hi=np.minimum(N-1,lo+1)
                frac=u-lo
                def take(arr,index): return np.take(arr,index,axis=axis)
                frac=frac[None,:] if axis==1 else frac[:,None]
                aa=take(alpha,lo)*(1-frac)+take(alpha,hi)*frac
                if mode=='baseline': active=active&(np.abs(aa)>=.001)
                for idx,w in [(lo,1-frac),(hi,frac)]:
                    fz=take(z,idx); fa=take(alpha,idx)
                    offset=(idx-i)
                    offset=offset[None,:] if axis==1 else offset[:,None]
                    normal_dot=np.sum(normal*take(normal,idx),axis=-1)
                    valid=active.copy()
                    if mode!='baseline': valid=valid&(fa!=0)
                    if mode=='oracle': valid=valid&(take(sid,idx)==sid)
                    if mode in ['plain','normal-depth']: valid=valid&(np.abs(fz-z)<=depth_cutoff)
                    if mode=='normal-depth': valid=valid&(normal_dot>=.9)
                    if mode in ['id','plane-id']: valid=valid&(take(obj,idx)==obj)
                    if mode in ['plane','plane-id']:
                        resid=np.abs(fz-z-(dx if axis else dy)*offset)
                        valid=valid&(resid<=.35+.018*offset**2)&(normal_dot>=.9)
                    ww=(w*valid)[...,None]*weights[:3]
                    acc+=take(input,idx)*ww;div+=ww
        input=np.where((alpha!=0)[...,None],acc/div,input)
    return input
def stats(a,b,f):
    z,dx,dy,sid,obj,alpha,rgb=f
    edge=np.zeros_like(sid,dtype=bool)
    for k in range(-5,6):
        edge|=(sid!=np.roll(sid,k,axis=0))|(sid!=np.roll(sid,k,axis=1))
    valid=(np.abs(X)<26)&(np.abs(Y)<26)&(alpha!=0)
    e=np.abs(a-b); ee=e[valid&edge]
    return [float(np.sqrt(np.mean(e[valid]**2))),float(np.max(e[valid])),float(np.sqrt(np.mean(ee**2))) if len(ee) else None]
if __name__=='__main__':
    cases=[('flat',0,0),('slope',0,1.4),('curve',0,.5),('separate',8,.25),('fold',8,.7),('oval',5,.4),('near',.1,.25),('coplanar',0,.25),('hole',8,.25),('constant',0,1.4)]
    modes=['baseline','plain','normal-depth','id','plane','plane-id']
    rows=[]
    for kind,gap,slope in cases:
      for phase in [.25,1.75,-2.25]:
       for scale in [1.5,3,4.5]:
        f=make(kind,gap,slope,phase);ref=blur(f,'oracle',scale)
        row=dict(kind=kind,gap=gap,slope=slope,phase=phase,scale=scale)
        for mode in modes:row[mode]=stats(blur(f,mode,scale),ref,f)
        rows.append(row)
    print(json.dumps(rows,separators=(',',':')))
