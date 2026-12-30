from angles import *
def layer_coords(u,e,mode):
    edge=2*e
    if mode=='cube':return TMAX*u**3
    if mode=='fourth':return TMAX*u**4
    r=np.maximum(0,(u-.25)/.75)
    return np.where(u<=.25,edge*u/.25,edge+(TMAX-edge)*r**2)
def layer_inv(t,e,mode):
    edge=2*e
    if mode=='cube':return (t/TMAX)**(1/3)
    if mode=='fourth':return np.sqrt(np.sqrt(t/TMAX))
    return np.where(t<=edge,.25*t/edge,.25+.75*np.sqrt(np.maximum(0,(t-edge)/(TMAX-edge))))
def warped_suite():
    rows=[]
    for i,p in enumerate(PROFILES):
        ref=rgb(solve_profile(p,TEST,12)[0])
        for n in [17,33,65]:
          for mode in ['cube','fourth','layer']:
            grid=layer_coords(np.linspace(0,1,n),p[3],mode)
            table=rgb(solve_profile(p,grid,8)[0]).astype(np.float16)
            q=layer_inv(TEST,p[3],mode)
            out=np.stack([np.interp(q,np.linspace(0,1,n),table[:,j].astype(float)) for j in range(3)],axis=-1)
            rows.append(dict(profile=i,size=n,warp=mode,metric=metric(out,ref)))
    return rows

def interp_general(tab,x,y):
    x=x*(tab.shape[0]-1);y=y*(tab.shape[1]-1)
    lo=np.floor(x).astype(int);hi=np.minimum(lo+1,tab.shape[0]-1);a=x-lo
    ji=np.floor(y).astype(int);jj=np.minimum(ji+1,tab.shape[1]-1);b=y-ji
    return ((tab[lo[:,None],ji[None,:]].astype(float)*(1-b[None,:,None])+tab[lo[:,None],jj[None,:]].astype(float)*b[None,:,None])*(1-a[:,None,None])+(tab[hi[:,None],ji[None,:]].astype(float)*(1-b[None,:,None])+tab[hi[:,None],jj[None,:]].astype(float)*b[None,:,None])*a[:,None,None])
def directional_warp():
    rows=[];angles=np.array([.097,.19,.35,.57,.76,.93,.977])
    for i in [0,2,3,5]:
        p=PROFILES[i];u,ref=solve_angles(p,TEST,24);r=rgb(direction_sample(u,ref,angles))
        for n,m in [(33,17),(65,25)]:
          for tw in ['layer','cube','fourth']:
           ts=layer_coords(np.linspace(0,1,n),p[3],tw);nodes,values=solve_angles(p,ts,12);x=layer_inv(TEST,p[3],tw)
           for aw in ['linear','square']:
            z=np.linspace(0,1,m);aa=.08+.9*(z if aw=='linear' else z*z)
            tab=rgb(direction_sample(nodes,values,aa)).astype(np.float16)
            y=(angles-.08)/.90;y=np.sqrt(y) if aw=='square' else y
            pred=interp_general(tab,x,y);rows.append(dict(profile=i,size=[n,m],thick_warp=tw,angle_warp=aw,metric=metric(pred,r)))
    return rows

if __name__=='__main__':
    import sys
    print(json.dumps((directional_warp if len(sys.argv)>1 and sys.argv[1]=='directional' else warped_suite)(),separators=(',',':')))
