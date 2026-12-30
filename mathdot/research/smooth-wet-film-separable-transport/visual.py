from study import *

# A purely synthetic environment sphere view. Top specular is identical exact
# smooth-interface reflection for both wet alternatives: isolates diffuse error.
def visual():
    Q=112; y,x=np.mgrid[0:Q,0:Q]; xx=(x-(Q-1)/2)/(Q*.46); yy=((Q-1)/2-y)/(Q*.46)
    z=np.sqrt(np.maximum(0,1-xx*xx-yy*yy)); mask=xx*xx+yy*yy<=1
    normal=np.stack((xx,yy,z),axis=-1)
    # cosine-uniform quadrature over incident environment directions
    i=np.arange(1536); zz=(i+.5)/len(i)*2-1; phi=i*PI*(3-np.sqrt(5)); rr=np.sqrt(1-zz*zz)
    dirs=np.stack((rr*np.cos(phi),rr*np.sin(phi),zz),axis=-1)
    def env(d):
        a=np.array([-.47,.65,.58]); a/=np.linalg.norm(a)
        b=np.array([.62,.1,.78]); b/=np.linalg.norm(b)
        return .12+4*np.exp(28*(d@a-1))+1.5*np.exp(9*(d@b-1))
    ei=env(dirs); nvec=normal[mask]; vv=z[mask]; reflected=2*nvec*vv[:,None]-[0,0,1]; er=env(reflected)
    ll=np.maximum(0,nvec@dirs.T); lh=np.sqrt(np.maximum(0,(1+dirs[:,2])/2))
    # integrate as (f*pi) * E*cos / pi ; sphere sampling 4pi/N
    irr=4*(ll@ei)/len(i)
    n=1.333; out=Image.new('RGB',(Q*4,Q*3+35),(19,24,30)); dr=ImageDraw.Draw(out)
    for j,(name,rho,taus) in enumerate([('brick',np.array([.68,.26,.13]),[.04,.035,.03]),('fabric-like',np.array([.18,.50,.71]),[.13,.08,.03]),('light mineral',np.array([.91,.82,.62]),[0,0,0])]):
      arr=[rho[None,:]*irr[:,None]]
      exact=[]; native=[]; packed=[]
      dl,dv,dh=directions(8192)
      for rho1,tau in zip(rho,taus):
        q=ref(n,tau,rho1,dl,dv)
        coeff=fit_scale(1-schlick(dh,.04),q)
        diffuse=4*((ll*t(ll,n,tau))@ei)/len(i)
        g=rho1/(n*n*(1-rho1*return_fraction(n,tau)))
        e=g*t(vv,n,tau)*diffuse
        spec=er*fres(vv,1,n)
        exact.append(e+spec)
        native.append(4*coeff*((ll*(1-schlick(lh,.04))[None,:])@ei)/len(i)+spec)
        p=t(np.linspace(0,1,65),n,tau).astype(np.float16).astype(float)
        qv=np.interp(vv,np.linspace(0,1,65),p); ql=np.interp(ll,np.linspace(0,1,65),p)
        packed.append(4*g*qv*((ll*ql)@ei)/len(i)+spec)
      arr+= [np.array(native).T,np.array(exact).T,np.array(packed).T]
      for k,c in enumerate(arr):
        rgb=np.full((Q,Q,3),.025); rgb[mask]=np.maximum(c,0)
        rgb=rgb/(1+rgb); rgb=np.clip(rgb,0,1)**(1/2.2)
        out.paste(Image.fromarray((rgb*255+.5).astype('uint8')),(k*Q,j*Q+30))
    for k,s in enumerate(['Dry diffuse','Fit clearcoat*','Layered exact','LUT65 FP16']): dr.text((k*Q+5,8),s,fill=(240,240,240))
    buf=io.BytesIO();out.save(buf,format='PNG'); print(base64.b64encode(buf.getvalue()).decode())
visual()
