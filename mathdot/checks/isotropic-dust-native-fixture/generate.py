"""Generate independent CPU targets, packed RG16F atlas and deterministic hardware queries."""
import numpy as np
from scipy.linalg import solve
from scipy.optimize import nnls,least_squares
from scipy.interpolate import RegularGridInterpolator
from transport import nodes,substrate,slab,symmetric_table,rel,PI
import json,base64,io
from PIL import Image

N=16
X=.035+.96*(1-np.cos(np.linspace(0,PI,N)))/2
def b64(x):return base64.b64encode(np.ascontiguousarray(x).tobytes()).decode()
def native_proxy(mi,mo,phi,a,kd,ks):
    # Native-shaped float64 direct GGX: perceptual roughness sqrt(a), D, fast visibility,
    # Schlick F0. No area/IBL/multiscatter energy compensation/Burley; scalar Lambert intended.
    dot=mi*mo+np.sqrt(np.maximum(0,1-mi*mi))*np.sqrt(np.maximum(0,1-mo*mo))*np.cos(phi)
    nh2=(mi+mo)**2/np.maximum(2*(1+dot),1e-30)
    D=a*a/(PI*(1+(a*a-1)*nh2)**2)
    V=.5/((1-a)*2*mi*mo+a*(mi+mo))
    vh=np.sqrt(np.maximum(0,(1+dot)/2))
    F=ks+(np.clip(16.5*ks,0,1)-ks)*(1-vh)**5
    return kd/PI+D*V*F

def bare(kind,mi,mo,phi,a,kd,ks):
    return (substrate if kind==0 else native_proxy)(mi,mo,phi,a,kd,ks)

def table(mu,w,t,omega,a,kd,ks,kind):
    if t==0:return np.zeros((len(mu),len(mu))),0.
    nphi=768;phi=(np.arange(nphi)+.5)*2*PI/nphi
    S=bare(kind,mu[None,:,None],mu[:,None,None],phi,a,kd,ks).mean(axis=2)*(2*PI*mu*w)[None,:]
    R,T,_,_=slab(mu,w,t,omega,320)
    D=np.diag(np.exp(-t/mu))
    F=R+T@solve(np.eye(len(mu))-S@R,S@T)
    return (F-D@S@D)/(2*PI*mu*w)[None,:],float(np.max((mu*w)@F/(mu*w)))

def profile(name,kind,classes):
    return {'name':name,'kind':kind,'classes':classes}
def get_profiles():
    single=[(.04,.36,.2,.55,.07),(.18,.65,.3,.55,.07),(.6,.8,.4,.55,.07),
            (.04,.7,.15,0,.85),(.18,.85,.25,0,.85),(.6,.9,.45,0,.85),(3.2,.97,.3,.1,.65)]
    P=[profile(('physical' if k==0 else 'native-proxy')+'-%d'%j,k,[(1.,*c)]) for k in [0,1] for j,c in enumerate(single)]
    for correlated in [False,True]:
        weights=[.2,.35,.3,.15];taus=[0.,.06,.35,1.1];alphas=[.13,.23,.4,.6] if correlated else [.22]*4
        for ch,(omega,kd,ks) in enumerate(zip([.72,.82,.92],[.04,.05,.06],[.75,.49,.25])):
            P.append(profile('physical-patch-'+('joint' if correlated else 'same')+'-'+str(ch),0,
                    [(w,t,omega,a,kd,ks) for w,t,a in zip(weights,taus,alphas)]))
    return P

def ballistic(P,mi,mo,phi):
    return sum(w*bare(P['kind'],mi,mo,phi,a,kd,ks)*np.exp(-t*(1/mi+1/mo)) for w,t,o,a,kd,ks in P['classes'])

def fit(P,mi,mo,phi,Y):
    # independent heldout fit optimizer; baseline unlayered roughness + diffuse/spec.
    if P['kind']==0:
        best=(1e10,None)
        for a in np.geomspace(.04,1,128):
            S=np.stack([np.full(len(mi),1/PI),substrate(mi,mo,phi,a,0,1)],1)
            d=nnls(S,Y)[0]
            if d.sum()>1:d/=d.sum()
            e=rel(S@d,Y)
            if e<best[0]:best=(e,(a,*d))
        return best[1]
    best=(1e10,None)
    for a in [.1,.3,.6,.9]:
        # kd=(1-f0)*diffuse fraction to restrict comparable fit, no arbitrary compensation.
        def fun(q):return native_proxy(mi,mo,phi,q[0],(1-q[2])*q[1],q[2])-Y
        r=least_squares(fun,[a,.4,.4],bounds=([.04,0,0],[1,1,1]),max_nfev=300)
        q=r.x;e=rel(fun(q),np.zeros_like(Y)) if False else np.linalg.norm(fun(q))
        if e<best[0]:best=(e,(q[0],(1-q[2])*q[1],q[2]))
    return best[1]

def interp(tab,mo,mi,quant=False):
    # Equivalent to shader's inverse-cosine interval selection followed by actual cosine interpolation.
    z=np.stack([mo,mi],-1)
    if not quant:return RegularGridInterpolator((X,X),tab)(z)
    i=np.clip(np.searchsorted(X,mi,side='right')-1,0,N-2);j=np.clip(np.searchsorted(X,mo,side='right')-1,0,N-2)
    s=(mi-X[i])/(X[i+1]-X[i]);t=(mo-X[j])/(X[j+1]-X[j])
    s=np.round(s*256)/256;t=np.round(t*256)/256
    return (1-t)*((1-s)*tab[j,i]+s*tab[j,i+1])+t*((1-s)*tab[j+1,i]+s*tab[j+1,i+1])

def run():
    rng=np.random.default_rng(78102);mu,w=nodes(64)
    P=get_profiles();atlas=[];params=[];Q=[];E=[];allK=[];fits=[];logs=[]
    grid=np.stack(np.meshgrid(X,X,indexing='ij'),-1)
    for i,p in enumerate(P):
        A=[];energy=[]
        for q,t,o,a,kd,ks in p['classes']:
            K,em=table(mu,w,t,o,a,kd,ks,p['kind']);A.append(q*K);energy.append(em)
        K=sum(A);allK.append(K)
        Kt=symmetric_table(mu,K,grid);H=np.stack([np.log(Kt),Kt],-1).astype('<f2')
        atlas.append(H)
        # fit baseline on independent angles; subsequent queries additional and boundary probes.
        mi=rng.uniform(.04,.99,4096);mo=rng.uniform(.04,.99,4096);ph=rng.uniform(0,2*PI,4096)
        Y=ballistic(p,mi,mo,ph)+symmetric_table(mu,K,np.stack([mo,mi],-1))
        a,kd,ks=fit(p,mi,mo,ph,Y)
        fits.append((a,kd,ks))
        for j in range(4):
            if j<len(p['classes']):
                q,t,o,ar,d,s=p['classes'][j];params.extend([[t,ar,d,s],[q,p['kind'],0,0]])
            else:params.extend([[0,.5,0,0],[0,p['kind'],0,0]])
        params.append([a,kd,ks,p['kind']])
        mi=np.r_[rng.uniform(.04,.99,96),[.04,.99,.04,.99],X[1:-1]]
        mo=np.r_[rng.uniform(.04,.99,96),[.04,.99,.99,.04],X[-2:0:-1]]
        ph=np.r_[rng.uniform(0,2*PI,96),[PI,PI,0,0],np.linspace(0,PI,N-2)]
        # represented inputs, then targets
        q=np.stack([mi,mo,ph,np.full_like(mi,i)],1).astype('<f4');mi,mo,ph=q[:,:3].astype(float).T
        # float32 .04 forwards slightly below exact .04; shader compares against float32 constants.
        B=ballistic(p,mi,mo,ph)
        gt=B+symmetric_table(mu,K,np.stack([mo,mi],-1))
        logH=H[:,:,0].astype(float);logK=np.log(H[:,:,1].astype(float))
        old=np.exp(interp(logK,mo,mi));manual=np.exp(interp(logH,mo,mi));hw=np.exp(interp(logH,mo,mi,True))
        fitted=bare(p['kind'],mi,mo,ph,a,kd,ks)
        # Allow one full fractional grid step (not just nearest half) per axis conservatively.
        ii=np.clip(np.searchsorted(X,mi,side='right')-1,0,N-2);jj=np.clip(np.searchsorted(X,mo,side='right')-1,0,N-2)
        ax=np.maximum(abs(logH[jj,ii+1]-logH[jj,ii]),abs(logH[jj+1,ii+1]-logH[jj+1,ii]))
        ay=np.maximum(abs(logH[jj+1,ii]-logH[jj,ii]),abs(logH[jj+1,ii+1]-logH[jj,ii+1]))
        tol=manual*np.expm1((ax+ay)/256)+2e-5
        for j in range(len(q)):
            Q.append([q[j],[0.,1.,1.,0.]])
            E.append([B[j]+old[j],B[j]+manual[j],fitted[j],B[j]+manual[j],old[j],manual[j],manual[j],1.,gt[j],tol[j]])
        print('PROFILE',i,p['name'],'fit',tuple(np.round([a,kd,ks],6)),'max albedo',max(energy),
            'Khalf/loghalf/hw8/fitted rel',*[rel(z,gt) for z in [B+old,B+manual,B+hw,fitted]],
            'hw8 max/allow',np.max(abs(hw-manual)/np.maximum(tol,1e-30)),flush=True)
        logs.append([p['name'],max(energy),*[rel(z,gt) for z in [B+old,B+manual,B+hw,fitted]]])
    # Explicit negative provenance, directional scattering, grazing, index and roughness/depth pairing.
    for q,e in [([.5,.8,0.,0.],[.6,1,1,0]),([.5,.8,0.,0.],[0.,0,1,0]),([.5,.8,0.,0.],[0.,1,0,0]),
                ([.039,.8,0.,0.],[0.,1,1,0]),([.5,.991,0.,0.],[0.,1,1,0]),([.5,.5,0.,-1.],[0.,1,1,0]),
                ([.5,.5,0.,float(len(P))],[0.,1,1,0]),([float('nan'),.5,0.,0.],[0.,1,1,0]),
                ([.5,.5,float('inf'),0.],[0.,1,1,0]),([.5,.5,0.,.4],[0.,1,1,0])]:
        Q.append([q,e]);E.append([-1.]*7+[0.,-1.,0.])
    print('DATA_BEGIN')
    print(json.dumps({'profile_count':len(P),'query_count':len(Q),'profiles':P,'atlas_rg16f':b64(np.concatenate(atlas,0)),
          'params_f32':b64(np.array(params,dtype='<f4')),'queries_f32':b64(np.array(Q,dtype='<f4')),
          'expected_f32':b64(np.array(E,dtype='<f4'))},separators=(',',':')))
    print('DATA_END')
    # CPU visual chart using actual physical joint material RGB and compact half log texture.
    Npix=96;x=(np.arange(Npix)+.5)/Npix*2-1;xx,yy=np.meshgrid(x,-x);zz=np.sqrt(np.maximum(0,1-xx*xx-yy*yy))
    normal=np.stack([xx,yy,zz],-1);light=np.array([.7,.2,.68]);light/=np.linalg.norm(light)
    mi0=normal@light;mo0=zz;mask=(mi0>=.04)&(mi0<=.99)&(mo0>=.04)&(mo0<=.99)&(xx*xx+yy*yy<1)
    mi=mi0[mask];mo=mo0[mask];cp=(light[2]-mi*mo)/np.maximum(np.sqrt(1-mi*mi)*np.sqrt(1-mo*mo),1e-12)
    phi=np.arccos(np.clip(cp,-1,1))
    panels=[np.full((Npix,Npix,3),.015) for _ in range(3)]
    for ch in range(3):
        i=len(P)-3+ch;p=P[i];K=allK[i];B=ballistic(p,mi,mo,phi)
        z=B+symmetric_table(mu,K,np.stack([mo,mi],-1))
        h=B+np.exp(interp(atlas[i][:,:,0].astype(float),mo,mi,True))
        a,d,s=fits[i];f=bare(p['kind'],mi,mo,phi,a,d,s)
        for im,v in zip(panels,[f,z,h]):im[:,:,ch][mask]=v*mi
    plate=np.concatenate(panels,axis=1);im=Image.fromarray(np.uint8(np.clip((plate/(.8+plate))**(1/2.2)*255,0,255)))
    buf=io.BytesIO();im.save(buf,format='PNG')
    print('SVG_BEGIN')
    print('<svg xmlns="http://www.w3.org/2000/svg" width="576" height="220"><rect width="576" height="220" fill="#202020"/><image href="data:image/png;base64,'+b64(np.frombuffer(buf.getvalue(),dtype=np.uint8))+'" x="0" y="24" width="576" height="192"/>'+''.join('<text x="'+str(i*192+96)+'" y="16" text-anchor="middle" fill="white" font-size="12">'+l+'</text>' for i,l in enumerate(['fitted roughness/diffuse','physical joint slab ref','RG16F log + 8bit weights']))+'</svg>')
    print('SVG_END')
if __name__=='__main__':run()
