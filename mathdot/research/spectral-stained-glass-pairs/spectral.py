# Original compact spectral transport over explicitly authored thin parallel glass palette.
import numpy as np, hashlib, sys
from pathlib import Path
M=np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])
MI=np.linalg.inv(M)
D=Path(sys.argv[1])
raw=D.read_bytes()
assert hashlib.md5(raw).hexdigest()=="17cca777db64b17170f06f67ce9d3ab7"
assert hashlib.sha256(raw).hexdigest()=="fa663e3535a7e0763a745993a1f0a192eb0275ac46ad2d1befd7626841e713c1"
T=np.loadtxt(D,delimiter=",");wl=T[:,0];CMF=T[:,1:]
assert np.array_equal(wl,np.arange(360.,831.)) and np.all(CMF>=0)
# Synthetic authored optical depths; not measured glass, not RGB-to-spectrum.
# All nonnegative, finite; zero clear, 1..6 pigments, 7..9 overlay colors.
def gauss(l,c,w):return np.exp(-.5*((l-c)/w)**2)
def logis(l,c,w):return 1/(1+np.exp(np.clip(-(l-c)/w,-80,80)))
def depths(l):
    l=np.asarray(l);out=[np.zeros_like(l)]
    out.append(.15+3.7*(1-logis(l,590,18))+.50*gauss(l,650,10)) # ruby
    out.append(.22+3.7*(1-gauss(l,455,48))+.75*gauss(l,490,12)) # cobalt
    out.append(.18+3.4*(1-gauss(l,530,52))) # emerald
    out.append(.13+3.0*(1-logis(l,520,18))+.25*gauss(l,675,22)) # amber
    out.append(.23+3.0*(1-np.maximum(gauss(l,450,40),gauss(l,650,42)))) # amethyst
    out.append(.08+.12*gauss(l,560,90)) # clear faint blue
    out.append(.12+1.7*logis(l,585,22)+.55*gauss(l,520,15)) # cool overlay
    out.append(.10+1.8*(1-logis(l,540,20))+.7*gauss(l,600,13)) # warm overlay
    out.append(.35+2.0*(1-gauss(l,475,60))) # narrow blue overlay
    return np.stack(out,axis=-1)
def sky(l):
    # 5778K Planck relative spectrum and authored simple direct atmospheric optical depth.
    l=np.asarray(l);p=(550/l)**5/np.expm1(1.438776877e7/(5778*l))
    k=.10*(550/l)**4+.04*(550/l)**1.3+.025*gauss(l,600,36)
    return p,k
TAU=depths(wl);P,K=sky(wl)
W=CMF*P[:,None];W[[0,-1]]*=.5
NORM=np.sum(W[:,1]*np.exp(-K));W/=NORM
PAIRS=[(a,b) for a in range(TAU.shape[1]) for b in range(a,TAU.shape[1])]
INDEX=np.full((TAU.shape[1],TAU.shape[1]),-1,int)
for i,(a,b) in enumerate(PAIRS):INDEX[a,b]=INDEX[b,a]=i
PT=np.stack([TAU[:,a]+TAU[:,b] for a,b in PAIRS])
def xyz_dense(pair,q,m):
    pair=np.asarray(pair,int);q=np.asarray(q,float);m=np.asarray(m,float);out=[]
    for i in range(0,len(pair),2048):
        t=PT[pair[i:i+2048]]
        e=np.exp(-q[i:i+2048,None]*t-m[i:i+2048,None]*K)
        out.append(e@W)
    return np.concatenate(out)
def one_xyz(id,q,m):
    return xyz_dense(INDEX[0,id],q,m)
def rgb(x):return x@M.T
def xyz(x):return x@MI.T
def native_rgb(a,b,q,m,oracle=False):
    inc=one_xyz(np.zeros(len(a),int),q,m);R=np.maximum(rgb(inc),0)
    if oracle:
        t1=np.clip(rgb(one_xyz(a,q,m))/np.maximum(R,1e-10),0,1)
        t2=np.clip(rgb(one_xyz(b,q,m))/np.maximum(R,1e-10),0,1)
        return xyz(R*t1*t2)
    # Generous fixed-noon RGB author color with fitted normal-incidence band transmission.
    noon=np.ones(len(a))*1.4;u=np.ones(len(a));I=np.maximum(rgb(one_xyz(np.zeros(len(a),int),u,noon)),1e-10)
    v1=np.clip(rgb(one_xyz(a,u,noon))/I,0,1)
    v2=np.clip(rgb(one_xyz(b,u,noon))/I,0,1)
    return xyz(R*(v1*v2)**q[:,None])
def xyz_product(a,b,q,m):
    inc=one_xyz(np.zeros(len(a),int),q,m);aa=one_xyz(a,q,m);bb=one_xyz(b,q,m)
    return aa*bb/np.maximum(inc,1e-15)
def bands(n,mode):
    if mode=="gauss":
        g,w=np.polynomial.legendre.leggauss(n);nodes=(wl[0]+wl[-1])/2+(wl[-1]-wl[0])/2*g
        cm=np.stack([np.interp(nodes,wl,CMF[:,i]) for i in range(3)],axis=1)
        p,k=sky(nodes);weights=w[:,None]*(wl[-1]-wl[0])/2*cm*p[:,None]/NORM
    else:
        # Positive uniform band: exact unattenuated XYZ integral weights, shared observer-weighted centroid node.
        edges=np.linspace(wl[0]-.5,wl[-1]+.5,n+1);nodes=[];weights=[]
        for lo,hi in zip(edges[:-1],edges[1:]):
            fraction=np.maximum(0,np.minimum(wl+.5,hi)-np.maximum(wl-.5,lo))
            w0=W*fraction[:,None];weights.append(w0.sum(axis=0));v=w0.sum(axis=1);nodes.append(np.sum(wl*v)/max(1e-15,v.sum()))
        nodes=np.array(nodes);weights=np.array(weights);_,k=sky(nodes)
    t=depths(nodes);tp=np.stack([t[:,a]+t[:,b] for a,b in PAIRS])
    def ev(pair,q,m):
        E=np.exp(-q[:,None]*tp[pair]-m[:,None]*k)
        return E@weights
    return ev
def table(n):
    Q=np.linspace(1,2.4,n);A=np.linspace(1,8,n)
    qq,aa=np.meshgrid(Q,A,indexing="ij");qq=qq.ravel();aa=aa.ravel()
    lut=[];Dq=[];Dm=[]
    for i,t in enumerate(PT):
        E=np.exp(-qq[:,None]*t-aa[:,None]*K)
        lut.append((E@W).reshape(n,n,3))
        Dq.append(((E*t[None,:]**2)@W).reshape(n,n,3))
        Dm.append(((E*K[None,:]**2)@W).reshape(n,n,3))
    return np.asarray(lut),np.asarray(Dq),np.asarray(Dm)
def lookup(tab,pair,q,m):
    n=tab.shape[1];u=(q-1)/1.4*(n-1);v=(m-1)/7*(n-1)
    if np.any((q<1)|(q>2.4)|(m<1)|(m>8)):raise ValueError("out of author domain")
    i=np.minimum(n-2,np.floor(u).astype(int));j=np.minimum(n-2,np.floor(v).astype(int));a=u-i;b=v-j
    return sum(tab[pair,i+di,j+dj].astype(float)*w[:,None] for di,dj,w in [(0,0,(1-a)*(1-b)),(1,0,a*(1-b)),(0,1,(1-a)*b),(1,1,a*b)])
def enclosure(tab,Dq,Dm,pair,q,m):
    n=tab.shape[1];u=(q-1)/1.4*(n-1);v=(m-1)/7*(n-1)
    i=np.minimum(n-2,np.floor(u).astype(int));j=np.minimum(n-2,np.floor(v).astype(int))
    # Jensen: exact bilinear interpolation >= true XYZ; curvature bounded at low-q, low-airmass corner.
    B=Dq[pair,i,j]*(1.4/(n-1))**2/8+Dm[pair,i,j]*(7/(n-1))**2/8
    half=tab.astype(np.float16).astype(float)
    Q=np.maximum.reduce([abs(half[pair,i+di,j+dj]-tab[pair,i+di,j+dj]) for di,dj in [(0,0),(1,0),(0,1),(1,1)]])
    return B,Q
def metamer():
    # Synthetic smooth pair with equal XYZ under m=1.4, maximum along selected post-filter color.
    # Nullspace for 7 smooth bump coefficients; choose in nullspace to change transmitted Y.
    B=np.stack([gauss(wl,c,18) for c in [420,455,485,520,555,595,650]],axis=1)
    weight=W*np.exp(-1.4*K[:,None]);G=weight.T@B
    U,S,V=np.linalg.svd(G,full_matrices=True);null=V[3:].T
    f=np.exp(-TAU[:,3]) # emerald receiver filter
    h=B.T@(weight[:,1]*f);z=null@(null.T@h);delta=B@z;delta*=.44/max(abs(delta))
    A=.5+delta;B0=.5-delta
    return {"unfiltered_XYZ_a":(A@weight).tolist(),"unfiltered_XYZ_b":(B0@weight).tolist(),"filtered_XYZ_a":((A*f)@weight).tolist(),"filtered_XYZ_b":((B0*f)@weight).tolist(),"max_unfiltered_diff":float(np.max(abs((A-B0)@weight))),"postfilter_max_diff":float(np.max(abs(((A-B0)*f)@weight))),"min_T":float(min(A.min(),B0.min())),"max_T":float(max(A.max(),B0.max()))}
