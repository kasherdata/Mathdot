"""Synthetic decorative tree movement only; a small-angle linear model, not a botanical solver."""
import json, math, time, statistics, platform
from pathlib import Path
import numpy as np
import scipy
from scipy.linalg import eigh, expm, solve
from scipy.spatial.transform import Rotation
from PIL import Image, ImageDraw, ImageFont

N=40; FPS=60; DURATION=8; T=np.arange(DURATION*FPS+1)/FPS
SEED=20261227
rng=np.random.default_rng(SEED)
parents=[]; dirs=[]; lengths=[]; radii=[]; leaves=[]
def add(parent,d,l,r,leaf=0):
    d=np.array(d,dtype=float);d/=np.linalg.norm(d)
    parents.append(parent);dirs.append(d);lengths.append(l);radii.append(r);leaves.append(leaf)
    return len(parents)-1
for i in range(10):
    add(i-1,[.018*np.sin(i*.9),.022*np.cos(i*.7),1],.55,.16-.0075*i,.0)
for j,base in enumerate([3,4,5,6,7,8]):
    a=j*2.399963229728653; d=np.array([np.cos(a),np.sin(a),.62]); last=base
    primary=[]
    for i in range(3):
        d[2]+=.17
        last=add(last,d,.43-.04*i,.065-.013*i,.15 if i==2 else .025);primary.append(last)
    a+=.72 if j%2 else -.72; d=[np.cos(a),np.sin(a),.94];last=primary[1]
    for i in range(2): last=add(last,d,.28-.035*i,.026-.009*i,.11 if i==1 else .025)
parents=np.array(parents);dirs=np.array(dirs);lengths=np.array(lengths);radii=np.array(radii);leaves=np.array(leaves)
assert len(parents)==N
rest_vec=dirs*lengths[:,None]
rest=np.zeros((N,3)); bases=np.zeros((N,3)); axs=np.zeros((N,2,3))
for i,p in enumerate(parents):
    bases[i]=rest[p] if p>=0 else np.zeros(3);rest[i]=bases[i]+rest_vec[i]
    # Two transverse local angular axes, expressed in undeformed global frame.
    a=np.cross(dirs[i],[0,0,1]);
    if np.linalg.norm(a)<1e-6:a=np.array([1.,0,0])
    a/=np.linalg.norm(a);axs[i,0]=a;axs[i,1]=np.cross(dirs[i],a)
J=np.zeros((3*N,2*N))
for i in range(N):
    p=i
    while p>=0:
        for j in range(2): J[3*i:3*i+3,2*p+j]=np.cross(axs[p,j],rest[i]-bases[p])
        p=parents[p]
# Lumped endpoint branch mass + small rotational inertia regularizer; arbitrary material units.
mass=np.pi*radii**2*lengths*1.0+leaves*.075
M=J.T@np.diag(np.repeat(mass,3))@J+np.diag(np.repeat(.05*mass*lengths**2,2))
K=np.diag(np.repeat(np.pi*radii**4/(4*lengths),2))
w2,phi=eigh(K,M)
scale=(2*np.pi*.45)**2/w2[0];K*=scale;w2,phi=eigh(K,M);freq=np.sqrt(w2)
assert np.all(w2>0)
# Rayleigh damping gives ~6% critical damping at first and twentieth frequencies.
target=.06; a0=2*target*freq[0]*freq[19]/(freq[0]+freq[19]);a1=2*target/(freq[0]+freq[19]);C=a0*M+a1*K
zeta_c=a0+a1*w2
# Benign directional wind basis: linear cross-sectional drag projection per segment.
Gnodes=np.zeros((3*N,3))
for i,d in enumerate(dirs):
    area=2*radii[i]*lengths[i]+leaves[i]
    Gnodes[3*i:3*i+3]=area*(np.eye(3)-np.outer(d,d))
G=J.T@Gnodes
static=solve(K,G,assume_a='pos')
wind_scale=.055/np.max(np.linalg.norm(static,axis=1));G*=wind_scale;static*=wind_scale
def ramp(t):
    t=np.asarray(t);return np.clip(t/.8,0,1)**2*(3-2*np.clip(t/.8,0,1))
def train(t):
    t=np.asarray(t); a=ramp(t)*(.68+.28*np.sin(2*np.pi*.46*t)+.10*np.sin(2*np.pi*1.1*t));return a[...,None]*np.array([1.,.12,.04])
def rotating(t):
    t=np.asarray(t); a=ramp(t)*(.70+1.95*np.exp(-((t-3.2)/.42)**2)+.22*np.sin(2*np.pi*.6*t));theta=.25+1.2*t+.45*np.sin(.8*t)
    return a[...,None]*np.stack([np.cos(theta),np.sin(theta),.22*np.sin(1.1*t)],axis=-1)
def crossgust(t):
    t=np.asarray(t); a=ramp(t)*(.62+2.5*np.exp(-((t-4.1)/.23)**2)+.55*np.exp(-((t-5.6)/.48)**2))
    return a[...,None]*np.stack([np.tanh((2.1-t)*3),.85*np.tanh((t-2.7)*2)*np.cos(.48*t),.25*np.sin(1.9*t)],axis=-1)
def state_step(h):
    # Independent, full physical-coordinate exact zero-order-hold transition.
    n=2*N; invK=solve(M,K,assume_a='pos');invC=solve(M,C,assume_a='pos');invG=solve(M,G,assume_a='pos')
    A=np.block([[np.zeros((n,n)),np.eye(n)],[-invK,-invC]])
    aug=np.zeros((2*n+3,2*n+3));aug[:2*n,:2*n]=A;aug[n:2*n,2*n:]=invG
    exp=expm(aug*h);return exp[:2*n,:2*n],exp[:2*n,2*n:]
def ref(wfun,hz):
    sub=hz//FPS;assert sub*FPS==hz;h=1/hz;A,B=state_step(h)
    V=wfun((np.arange(DURATION*hz)+.5)*h)
    x=np.zeros(4*N);q=[x[:2*N].copy()];tt=time.perf_counter()
    for i,v in enumerate(V):
        x=A@x+B@v
        if (i+1)%sub==0:q.append(x[:2*N].copy())
    return np.array(q),(time.perf_counter()-tt)/len(T)*1000
def modal_coeff(k,h):
    A=np.empty((k,2,2));b=np.empty((k,2))
    for j in range(k):
        aug=np.array([[0,1,0],[-w2[j],-zeta_c[j],1],[0,0,0]],float)
        z=expm(aug*h);A[j]=z[:2,:2];b[j]=z[:2,2]
    return A,b,phi[:,:k],phi[:,:k].T@G
def modal(wfun,k):
    hz=FPS;h=1/hz;V=wfun((np.arange(DURATION*hz)+.5)*h)
    A,b,P,F=modal_coeff(k,h);s=np.zeros((k,2));q=[P@s[:,0]]
    tt=time.perf_counter()
    for v in V:
        s=np.einsum('kij,kj->ki',A,s)+b*(F@v)[:,None]
        q.append(P@s[:,0])
    return np.array(q),(time.perf_counter()-tt)/len(T)*1000
def timed_modal(wfun,k):
    q=None;ts=[]
    for _ in range(3): q,t=modal(wfun,k);ts.append(t)
    return q,statistics.median(ts)
def fk(q):
    # Reconstruct actual 3D joints from angle DOF: hierarchy preserves every segment length.
    tt=time.perf_counter()
    u=np.einsum('tna,nad->tnd',q.reshape(-1,N,2),axs)
    local=Rotation.from_rotvec(u.reshape(-1,3)).as_matrix().reshape(len(q),N,3,3)
    R=np.empty((len(q),N,3,3));pos=np.empty((len(q),N,3))
    for i,p in enumerate(parents):
        if p<0:R[:,i]=local[:,i];base=0
        else:R[:,i]=R[:,p]@local[:,i];base=pos[:,p]
        pos[:,i]=base+np.einsum('tij,j->ti',R[:,i],rest_vec[i])
    return pos,(time.perf_counter()-tt)/len(q)*1000
def metric(p,reference):
    e=np.linalg.norm(p-reference,axis=-1);amp=np.linalg.norm(reference-rest,axis=-1);nrm=np.sqrt(np.mean(e**2))/max(1e-15,np.sqrt(np.mean(amp**2)))
    tip_ids=np.flatnonzero([not np.any(parents==i) for i in range(N)])
    pp=p.copy()
    for i,par in enumerate(parents):
        if par>=0:pp[:,i]-=p[:,par]
    lens=np.linalg.norm(pp,axis=-1)
    return {'normalized_rms_pct':round(100*nrm,3),'abs_rms_cm':round(100*np.sqrt(np.mean(e**2)),3),
       'tip_p95_cm':round(100*np.quantile(e[:,tip_ids],.95),3),'max_relative_length_error':float(np.max(np.abs(lens-lengths)/lengths))}
# Scripted baseline: direction-aware static angular wind, gain and one global delay
# fit ONLY on training against linear endpoint displacement. No held-out labels in fit.
tq,_=ref(train,1440);target=tq@J.T
best=None
for lag in range(0,61):
    w=train(np.maximum(T-lag/FPS,0));q=w@static.T;Y=q@J.T
    gain=np.clip(np.sum(Y*target)/max(np.sum(Y*Y),1e-30),0,4)
    error=np.mean((gain*Y-target)**2)
    if best is None or error<best[0]:best=(error,lag,gain)
_,lag,gain=best
def scripted(fun):
    tt=time.perf_counter();q=gain*fun(np.maximum(T-lag/FPS,0))@static.T
    return q,(time.perf_counter()-tt)/len(q)*1000

# Independent rest/Jacobian/rotation controls.
zero,_=fk(np.zeros((1,2*N)));assert np.max(abs(zero[0]-rest))<1e-12
dq=rng.normal(size=(1,2*N))*1e-7
small,_=fk(dq);assert np.max(abs((small[0]-rest).ravel()-J@dq[0]))<1e-10
assert np.linalg.norm(phi.T@M@phi-np.eye(2*N),ord=np.inf)<1e-9
assert np.linalg.norm(phi.T@K@phi-np.diag(w2),ord=np.inf)<1e-7
zeroq,_=modal(lambda t:np.zeros((len(t),3)),12);assert np.max(abs(zeroq))==0
# Simulated cost per output frame, including FK separately (same algorithm for all).
results={};visual={}
for name,wfun in [('rotating_gust',rotating),('crosswind_pulse',crossgust)]:
    r720,t720=ref(wfun,720);r1440,t1440=ref(wfun,1440);p720,_=fk(r720);p1440,tf=fk(r1440)
    result={'reference_convergence':metric(p720,p1440),'reference_720_ms_frame':round(t720,4),'reference_1440_ms_frame':round(t1440,4),'ref_fk_ms_frame':round(tf,4),
      'peak_generalized_angle_deg':round(float(np.max(np.abs(r1440))*180/np.pi),3),
      'peak_reference_displacement_cm':round(100*float(np.max(np.linalg.norm(p1440-rest,axis=-1))),3),'candidates':{}}
    for k in [4,8,12,20,40,80]:
        q,t=timed_modal(wfun,k);p,tf=fk(q);m=metric(p,p1440)
        m.update(dynamics_ms_frame=round(t,5),fk_ms_frame=round(tf,5),total_ms_frame=round(t+tf,5))
        result['candidates'][str(k)]=m
        if k in (12,20):visual[(name,k)]=p
    q,t=scripted(wfun);p,tf=fk(q);m=metric(p,p1440);m.update(dynamics_ms_frame=round(t,5),fk_ms_frame=round(tf,5),total_ms_frame=round(t+tf,5))
    result['scripted_baseline']=m
    results[name]=result;visual[(name,'ref')]=p1440;visual[(name,'script')]=p
summary=dict(seed=SEED,python=platform.python_version(),scipy=scipy.__version__,numpy=np.__version__,n_segments=N,dof=2*N,
     frequency_range_hz=[float(freq[0]/(2*np.pi)),float(freq[-1]/(2*np.pi))],frequency_20_hz=float(freq[19]/(2*np.pi)),
     baseline_training_gain=float(gain),baseline_training_delay_ms=lag/FPS*1000,heldout=results)
print(json.dumps(summary,indent=2))
Path('results.json').write_text(json.dumps(summary,indent=2)+'\n')
# Simple 3D isometric motion preview; geometry only, no real tree meshes or engine claims.
def preview():
    W,H=870,340; frames=[];name='rotating_gust';camera=np.array([.75,-.66,0]);vertical=np.array([-.20,-.23,.953]);scale=43
    labels=['Full coordinate reference','12 mode reduction','Cheap scripted response'];keys=['ref',12,'script'];colors=[(136,199,173),(123,193,239),(243,183,112)]
    def xy(v,cx):return (float(cx+scale*(v@camera)),float(285-scale*(v@vertical)))
    for j in range(0,480,4):
       im=Image.new('RGB',(W,H),(18,28,36));d=ImageDraw.Draw(im)
       d.text((13,10),'DECORATIVE TREE SWAY | synchronized 3D joint motion',fill=(222,230,231))
       d.text((13,H-19),f'Rotating gust  {j/FPS:04.1f}s  |  Same camera, same force input; synthetic joint model',fill=(155,175,186))
       for k,(label,key,color) in enumerate(zip(labels,keys,colors)):
         cx=146+290*k;d.rectangle((8+290*k,34,282+290*k,306),outline=(52,69,79),width=1)
         d.text((19+290*k,45),label,fill=color);p=visual[(name,key)][j]
         for i,pa in enumerate(parents):
           start=np.zeros(3) if pa<0 else p[pa]
           d.line([xy(start,cx),xy(p[i],cx)],fill=color,width=max(1,int(radii[i]*28)))
           if leaves[i]>.08:
               x,y=xy(p[i],cx); rr=1.8;d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=color)
         x,y=xy(np.zeros(3),cx);d.line((x-18,y,x+18,y),fill=(123,137,145),width=1)
       frames.append(im)
    frames[0].save('sway-comparison.gif',save_all=True,append_images=frames[1:],duration=[70,70,60]*(len(frames)//3),loop=0,optimize=True)
preview()
