"""Conditional phase error bound, finite-end/perspective refusal and visible scratch chart."""
from model import *
from benchmark import get_angles,coverage_only
from PIL import Image
import io,base64
def sup_primitives(bounds,values):
    m,g,F,H=primitives(bounds,values)
    # Periodic first primitive F-H(P); periodic second H(t)-tH(P).
    Fp=F-H[-1]
    Hp=H-bounds[:,None]*H[-1]
    fmax=np.max(abs(Fp),axis=0);hmax=np.max(abs(Hp),axis=0)
    for i in range(len(g)):
        # Each H' is linear; any interior extremum H'=0, componentwise.
        x=np.divide(-Fp[i],g[i],out=np.zeros_like(g[i]),where=np.abs(g[i])>1e-20)
        inside=(x>0)&(x<bounds[i+1]-bounds[i])
        z=Hp[i]+Fp[i]*x+.5*g[i]*x*x
        hmax=np.maximum(hmax,np.where(inside,abs(z),0))
    return fmax,hmax
def phase_bound(bounds,values,a,b):
    a,b=abs(a),abs(b);F,H=sup_primitives(bounds,values)
    return np.minimum(2*F/max(a,b,1e-30),4*H/max(a*b,1e-30))
def whole_profile(bounds,vals,g):
    mean=np.diff(bounds)@vals[:,:3];base=vals[0,:3];inner=(mean-(1-g.width)*base)/g.width
    return np.where((vals[:,13]>0)[:,None],inner[None,:],base[None,:])

def bounds_test():
    errors={};viol=0;ep=0.
    for width in [.025,.12,.5,2.,8.,25.,64.]:
        for scene in ['retro','spec','ambient']:
            accepted=0;total=0;obs=0.;worst=0.;maxbound=0.
            for g in catalog():
                for i in range(0,48,2):
                    V,L,sig,ambient=get_angles(scene,i);c=.44+i*.017+.1*np.sin(i*.16);a=width*.8;b=width*.35
                    B,C,Q=intervals(g,V,L,sig,False,ambient);R=filter_cdf(B,C,c,a,b)
                    diff=C[:,:3]-whole_profile(B,C,g);bound=phase_bound(B,diff,a,b)
                    v=abs(R[:3]-coverage_only(B,C,g,R))
                    viol+=int(np.any(v>bound+1e-10));total+=1
                    if np.max(bound)<=.001:
                        accepted+=1;obs=max(obs,np.max(v))
                    worst=max(worst,np.max(v));maxbound=max(maxbound,np.max(bound))
                    ep=max(ep,np.max(R[:3])-1.)
            print('wholegroove certificate',scene,width,accepted,total,'max accepted error',obs,'max all error/bound',worst,maxbound,flush=True)
    print('phase bound violations',viol,'energy above unit max',ep,flush=True)
    # Synthetic arbitrary interval values and extreme footprint ratios within a feasible CDF scan.
    rng=np.random.default_rng(2128);worst=0.
    for i in range(3000):
        B=np.r_[0,np.sort(rng.uniform(0,1,8)),1];Y=rng.random((len(B)-1,3))
        c=rng.uniform(-1e3,1e3);a=10**rng.uniform(-7,np.log10(64));b=10**rng.uniform(-7,np.log10(64))
        R=filter_cdf(B,Y,c,a,b);P=filter_prefix(B,Y,c,a,b)
        worst=max(worst,float(np.max(abs(R-P))))
    print('prefix footprint extreme ratio finite max abs',worst,flush=True)
    bad=0.
    for V in [unit(np.array([x,y,.2])) for x in [-.9,-.1,.1,.9] for y in [.01,.1,.5]]:
        Q,b,c,n=partition(Groove('extreme',.10,1.8,0,0,(.9,.9,.9)),V,cap=32)
        bad=max(bad,b/.10)
    print('extreme depth cap unresolved entry fraction max',bad,flush=True)

def trace_planes(g,V,X,Z,end=None,cap=48):
    # Independent actual 3D prism with end planes as synthetic finite scratch control.
    v,e,n,c=walls(g);normal=np.column_stack([n,np.zeros(len(n))]);top=len(n)-1
    if end is not None:
        normal=np.r_[normal,np.array([[0,0,-1.],[0,0,1.]])]
        c=np.r_[c,end/2,end/2]
    p=np.column_stack([X,np.zeros(len(X)),Z]);d=-V.copy()
    w=np.ones((len(X),3));ok=np.zeros(len(X),bool);a=np.arange(len(X))
    for k in range(cap):
        if not len(a):break
        D=d[a];P=p[a];q=D@normal.T
        t=np.divide(c[None,:]-P@normal.T,q,out=np.full_like(q,np.inf),where=q>1e-12)
        t=np.where(t>1e-10,t,np.inf);j=np.argmin(t,axis=1);tt=t[np.arange(len(a)),j];good=np.isfinite(tt)
        p[a[good]]+=tt[good,None]*D[good]
        done=good&(j==top);ok[a[done]]=True
        b=good&~done;a=a[b];jj=j[b];d[a]-=2*np.sum(d[a]*normal[jj],axis=1)[:,None]*normal[jj];w[a]*=np.array(g.rho)
    return d,w,ok

def var_view(g,uv,V,L,center,a,b,sigma,ambient,angle):
    X=(center+a*uv[:,0]+b*uv[:,1])%1-.5;inside=abs(X)<g.width/2
    s=np.tan(np.deg2rad(angle))
    VV=unit(V+np.column_stack([s*uv[:,0],np.zeros(len(uv)),s*uv[:,1]]))
    LL=unit(L+np.column_stack([-s*uv[:,1],np.zeros(len(uv)),s*.5*uv[:,0]]))
    D=VV.copy();D[:,[0,2]]*=-1
    value=light(D,LL,sigma,False,ambient)[:,None]*np.array(g.rho)
    if np.any(inside):
        d,w,ok=trace_planes(g,VV[inside],X[inside],np.zeros(inside.sum()))
        value[inside]=w*light(d,LL[inside],sigma,False,ambient)[:,None]*ok[:,None]
    return value.mean(0)

def geometry_controls():
    uv=qmc.Sobol(2,scramble=True,seed=9071).random_base2(15)-.5
    g=catalog()[2]
    for scene in ['retro','spec','ambient']:
        V,L,sig,amb=get_angles(scene,11);B,C,Q=intervals(g,V,L,sig,False,amb)
        for a,b in [(.12,.045),(.5,.2)]:
            R=filter_prefix(B,C,.5,a,b)[:3]
            for deg in [0,.5,2,8,15]:
                p=var_view(g,uv,V,L,.5,a,b,sig,amb,deg)
                print('perspective',scene,a,deg,'abs max',np.max(abs(p-R)),'floor-relative',np.linalg.norm(p-R)/max(np.linalg.norm(R),.001*np.sqrt(3)),flush=True)
    for length in [.12,.3,.8]:
        # Actual finite rectangular-ended groove cavity; compare independent infinite extrusion.
        V=unit(np.array([.26,.52,.82]));L=unit(np.array([V[0],V[1],-V[2]]));sig=.06
        for z0 in [0.,length/2-.015,length/2+.015]:
            X=.1*uv[:,0];Z=z0+.10*uv[:,1];inside=(abs(X)<g.width/2)
            Vv=np.repeat(V[None,:],len(X),axis=0)
            full=np.repeat((np.array(g.rho)*light(flat(V),L,sig))[None,:],len(X),axis=0)
            finite=full.copy()
            d,w,ok=trace_planes(g,Vv[inside],X[inside],Z[inside])
            full[inside]=w*light(d,L,sig)[:,None]*ok[:,None]
            fin=inside&(abs(Z)<length/2)
            if np.any(fin):
                d,w,ok=trace_planes(g,Vv[fin],X[fin],Z[fin],length)
                finite[fin]=w*light(d,L,sig)[:,None]*ok[:,None]
            F=finite.mean(0);P=full.mean(0)
            print('endcap',length,z0,'infinite/finite',P,F,'abs max',np.max(abs(P-F)),
                  'relative floor',np.linalg.norm(P-F)/max(np.linalg.norm(F),.001*np.sqrt(3)),flush=True)

def visual():
    g=catalog()[2];N=132;M=76
    img=[np.zeros((M,N,3)) for _ in range(3)]
    for i in range(M):
        theta=np.linspace(-50,50,M)[i]*PI/180;V=np.array([np.sin(theta),np.cos(theta),0.])
        L=unit(np.array([V[0]+.015,V[1],0.]));B,C,Q=intervals(g,V,L,.045,False,.018)
        for j,c in enumerate(np.linspace(.24,.76,N)):
            R=filter_prefix(B,C,c,.035,.012)
            for k,p in enumerate([R[:3],coverage_only(B,C,g,R),R[6:9]]):img[k][i,j]=p
    A=np.concatenate(img,axis=1);im=Image.fromarray(np.uint8(np.clip(A**.42,0,1)*255))
    buf=io.BytesIO();im.save(buf,format='PNG');b64=base64.b64encode(buf.getvalue()).decode()
    print('SVG_BEGIN')
    print('<svg xmlns="http://www.w3.org/2000/svg" width="792" height="190"><rect width="792" height="190" fill="#20242b"/><image href="data:image/png;base64,'+b64+'" x="0" y="22" width="792" height="152"/>'+''.join('<text x="'+str(i*264+132)+'" y="16" text-anchor="middle" fill="white" font-size="13">'+l+'</text>' for i,l in enumerate(['phase-resolved multibounce','whole-groove exact average','first-wall normal only']))+'<text x="8" y="186" fill="#ccc" font-size="10">X: scratch phase 0.24–0.76 period; Y: view cross tilt −50° to +50°. Directional retro light, same display mapping.</text></svg>')
    print('SVG_END')
if __name__=='__main__':bounds_test();geometry_controls();visual()
