"""CPU reconstruction of stock DFG B rows and reference anisotropic energy ratios.
Not actual native GPU texture readback; gates must compare actual images.
"""
import numpy as np,json
from pathlib import Path
N=128
xx=(np.arange(N)+.5)/N
i=np.arange(1024)
rv=np.array([int(f'{j:010b}'[::-1],2)/1024 for j in i])
phi=2*np.pi*i/1024
def row(y):
    rough=(128-y+.5)/128.;a=rough*rough
    ch=np.sqrt((1-rv)/(1+(a*a-1)*rv));sh=np.sqrt(np.maximum(0,1-ch*ch))
    # Native sample N=(0,0,1): tangent (0,-1,0), bitangent (1,0,0).
    H=np.stack([np.sin(phi)*sh,-np.cos(phi)*sh,ch],-1)
    V=np.stack([np.sqrt(1-xx*xx),np.zeros(N),xx],-1)
    vh=V@H.T;L=2*vh[:,:,None]*H[None,:,:]-V[:,None,:];L/=np.linalg.norm(L,axis=-1,keepdims=True)
    nl=np.maximum(0,L[:,:,2]);nh=ch;vc=np.maximum(0,vh)
    k=rough*rough/2.;gv=xx/(xx*(1-k)+k);gl=nl/(nl*(1-k)+k)
    B=np.mean(np.where(nl>0,gv[:,None]*gl*vc/(nh[None,:]*xx[:,None]),0),axis=1)
    # Half-format round-to-nearest model; actual GPU rounding/FMA still tested by parity image.
    return B.astype(np.float16).astype(float)
def stock(rough):
    y=(1-rough)*128-.5;j=int(np.floor(y));a=y-j
    return (1-a)*row(j)+a*row(j+1)
def energy(ax,ay,axis,nr,na):
    z=(np.arange(nr)+.5)/nr;ph=2*np.pi*(np.arange(na)+.5)/na
    L=np.stack([np.sqrt(1-z[:,None]**2)*np.cos(ph)[None,:],np.sqrt(1-z[:,None]**2)*np.sin(ph)[None,:],np.broadcast_to(z[:,None],(nr,na))],-1).reshape(-1,3)
    lam=lambda d:.5*(np.sqrt(d[...,2]**2+(ax*d[...,0])**2+(ay*d[...,1])**2)/np.maximum(d[...,2],1e-15)-1)
    ll=lam(L);out=[]
    for v in xx:
        d=np.array([np.sqrt(1-v*v),0,v]) if axis==0 else np.array([0,np.sqrt(1-v*v),v])
        h=L+d;h/=np.linalg.norm(h,axis=-1,keepdims=True)
        D=1/(np.pi*ax*ay*((h[:,0]/ax)**2+(h[:,1]/ay)**2+h[:,2]**2)**2)
        out.append(np.mean(D/(1+lam(d)+ll))*2*np.pi/(4*v))
    return np.array(out)
rows=[];controls=[]
for rough,aniso in [(.72,0),(.72,.8),(.8,.8)]:
    a=rough*rough;aspect=np.sqrt(1-.9*aniso)
    native=stock(rough);iso=energy(a,a,0,96,192);ex=energy(a/aspect,a*aspect,0,96,192);ey=energy(a/aspect,a*aspect,1,96,192)
    lo=xx>=.2
    ex2=energy(a/aspect,a*aspect,0,128,256);ey2=energy(a/aspect,a*aspect,1,128,256)
    iso2=energy(a,a,0,128,256)
    controls.append(dict(rough=rough,anis=aniso,native_range=[float(native.min()),float(native.max())],max_stock_minus_ideal=float(np.max(abs(native[lo]-iso2[lo]))),axis_convergence=float(max(np.max(abs(ex[lo]-ex2[lo])),np.max(abs(ey[lo]-ey2[lo])))),iso_convergence=float(np.max(abs(iso[lo]-iso2[lo])))))
    rows.append(np.stack([native,iso2,ex2,ey2],-1).tolist())
Path('table.json').write_text(json.dumps(dict(rows=rows,controls=controls),separators=(',',':'))+'\n')
print(json.dumps(controls,indent=2))
