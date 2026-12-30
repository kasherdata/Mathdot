from study import *

def mapjac(x,y,waves,time,depth):
    h,p,q=hfun(x,y,waves,time)
    Hxx=np.zeros_like(x);Hxy=np.zeros_like(x);Hyy=np.zeros_like(x)
    for a,kx,ky,om,ph in waves:
      kx=kx*2*np.pi/L;ky=ky*2*np.pi/L; z=kx*x+ky*y+om*time+ph;u=-a*np.sin(z)
      Hxx+=u*kx*kx;Hxy+=u*kx*ky;Hyy+=u*ky*ky
    s=p*p+q*q;A=np.sqrt(1+(1-ETA*ETA)*s);g=(1-ETA*ETA)/(1+ETA*A)
    gp=-(1-ETA*ETA)**2*ETA/(2*A*(1+ETA*A)**2)
    v1=Hxx*p+Hxy*q;v2=Hxy*p+Hyy*q
    b=h+depth
    xx=1+g*p*p+b*(g*Hxx+2*gp*p*v1)
    xy=g*p*q+b*(g*Hxy+2*gp*p*v2)
    yx=g*q*p+b*(g*Hxy+2*gp*q*v1)
    yy=1+g*q*q+b*(g*Hyy+2*gp*q*v2)
    return x+b*g*p,y+b*g*q,xx*yy-xy*yx
def bounds(waves,dep):
    B0=sum(abs(a) for a,*_ in waves)
    P=sum(abs(a)*np.hypot(kx,ky)*2*np.pi/L for a,kx,ky,_,_ in waves)
    H=sum(abs(a)*(np.hypot(kx,ky)*2*np.pi/L)**2 for a,kx,ky,_,_ in waves)
    T=sum(abs(a)*(np.hypot(kx,ky)*2*np.pi/L)**3 for a,kx,ky,_,_ in waves)
    k=1-ETA*ETA;g=k/(1+ETA);gp=k*k*ETA/(2*(1+ETA)**2)
    gpp=k**3*ETA/(4*(1+ETA)**2)+k**3*ETA**2/(2*(1+ETA)**3)
    dr=g*H+2*gp*P*P*H
    ddr=g*T+4*gp*P*H*H+P*(gpp*(2*P*H)**2+gp*(2*H*H+2*P*T))
    contraction=g*P*P+(dep+B0)*dr
    curvature=(dep+B0)*ddr+2*P*dr+H*g*P
    # Conservative no-resurface test central only: maximum slope of all waves.
    maxr=g*P
    return P,contraction,curvature,1-P*maxr
def guarded_inverse(waves,t,d,K=4,iters=60):
    P,c,B,margin=bounds(waves,d)
    if c>=1 or margin<=0 or d<=sum(abs(a) for a,*_ in waves):return None,[P,c,B,margin]
    x,y=grid(N*K);a=x.copy();b=y.copy()
    for i in range(iters):
      fx,fy=central_fast(a,b,waves,t,d);aa=x-(fx-a);bb=y-(fy-b)
      step=max(np.max(abs(aa-a)),np.max(abs(bb-b)));a=aa;b=bb
      if step*c/(1-c)<1e-9:break
    fx,fy,det=mapjac(a,b,waves,t,d)
    _,_,energy=mapping(a,b,waves,t,d)
    out=(energy/det).reshape(N,K,N,K).mean(axis=(1,3))
    return out,[P,c,B,margin,i+1,float(step*c/(1-c)),float(np.min(det)),float(np.max(np.hypot(fx-x,fy-y)))]
def checks():
  data=[]
  for case,W in enumerate(WAVES):
    for dep in [.25,.4,.8,1.3]:
      for t in [0,.29]:
        P,c,B,margin=bounds(W,dep)
        x,y=grid(256);a,b,w=mapping(x,y,W,t,dep);af,bf=central_fast(x,y,W,t,dep);ap,bp=central_paraxial(x,y,W,t,dep)
        _,_,det=mapjac(x,y,W,t,dep)
        out,stats=guarded_inverse(W,t,dep)
        ref=filtered(reference(W,t,dep))
        # exact central formula and actual measured midpoint interpolation error
        K=32;ux,uy=grid(K);ax,ay=central_fast(ux,uy,W,t,dep)
        nx,ny=central_fast(ux-L/(2*K),uy-L/(2*K),W,t,dep);mx,my=central_fast(ux+L/(2*K),uy+L/(2*K),W,t,dep)
        mid_err=float(np.max(np.hypot(ax-(nx+mx)/2,ay-(ny+my)/2)))
        data.append([case,dep,t,float(np.max(np.hypot(a-af,b-bf))),float(np.max(np.hypot(a-ap,b-bp))),float(det.min()),float(det.max()),float(np.mean(det<=0)),P,c,B,margin,mid_err,B*(L/K)**2,stats,metric(filtered(out),ref) if out is not None else None])
  print(json.dumps(dict(rows=data)))
checks()
