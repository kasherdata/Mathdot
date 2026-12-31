"""CPU bounded authored exterior-room mapping; no native renderer or hidden-geometry reconstruction.
Known world front plane y=0; 3 room centers -3,0,3; room local bounds x[-1.15,1.15],y[0,2.6],z[.7,3.4].
Face array order back,left,right,floor,ceiling; texture row index grows with v, actual authored linear RGB.
"""
import numpy as np
ROOM_CENTERS=np.array([-3.,0.,3.])
LO=np.array([-1.15,0.,.7]);HI=np.array([1.15,2.6,3.4])
# axes x,y,z; exit if d positive then right/back/ceiling, if negative left/front-invalid/floor
POS=np.array([2,0,4]);NEG=np.array([1,-1,3])
def exit_box(o,d,eps=1e-12):
    o=np.asarray(o,float);d=np.asarray(d,float)
    good=np.isfinite(o).all(-1)&np.isfinite(d).all(-1)&(d[...,1]>eps)&np.all((o>=LO-eps)&(o<=HI+eps),axis=-1)&(np.abs(o[...,1])<=eps)
    t=np.full(o.shape,np.inf,dtype=float)
    np.divide(np.where(d>0,HI,LO)-o,d,out=t,where=np.abs(d)>eps)
    t=np.where((t>=-eps)&(np.isfinite(t)),np.maximum(0,t),np.inf)
    a=t.argmin(-1);selected=np.take_along_axis(t,a[...,None],axis=-1)[...,0]
    f=np.where(np.take_along_axis(d,a[...,None],axis=-1)[...,0]>0,POS[a],NEG[a])
    valid=good&np.isfinite(selected)&(f>=0)
    q=o+np.where(valid,selected,0.)[...,None]*d
    # Closed box tolerance, finite no face if undefined.
    valid &= np.all((q>=LO-eps)&(q<=HI+eps),axis=-1)
    f=np.where(valid,f,-1)
    u=np.where((f==1)|(f==2),q[...,1]/2.6,(q[...,0]+1.15)/2.3)
    v=np.where((f==3)|(f==4),q[...,1]/2.6,(q[...,2]-.7)/2.7)
    return f,np.clip(np.stack([u,v],-1),0,1),q,valid
def sample_tex(tex,uv):
    """Actual author texture tex rows increasing v, pixel centers, clamp-edge bilinear."""
    h,w=tex.shape[:2];u=uv[...,0]*w-.5;v=uv[...,1]*h-.5
    i=np.floor(u).astype(np.int64);j=np.floor(v).astype(np.int64);du=u-i;dv=v-j
    i0=np.clip(i,0,w-1);i1=np.clip(i+1,0,w-1);j0=np.clip(j,0,h-1);j1=np.clip(j+1,0,h-1)
    return ((1-du)[...,None]*((1-dv)[...,None]*tex[j0,i0]+dv[...,None]*tex[j1,i0])
            +du[...,None]*((1-dv)[...,None]*tex[j0,i1]+dv[...,None]*tex[j1,i1]))
def sample_rooms(textures,rooms,front,d):
    """room IDs integer 0..2 supplied by actual valid aperture; no room outside."""
    room=np.asarray(rooms);p=np.asarray(front,float).copy()
    p[...,0]-=ROOM_CENTERS[np.clip(room,0,2)]
    f,uv,hit,good=exit_box(p,d);good&=(room>=0)&(room<3)
    out=np.zeros(room.shape+(3,),float)
    for r in range(3):
        for k in range(5):
            m=good&(room==r)&(f==k)
            if m.any():out[m]=sample_tex(textures[r,k],uv[m])
    return out,good,f,uv
def aperture_from_world(camera,dirs):
    d=np.asarray(dirs,float);c=np.asarray(camera,float)
    t=np.full(d.shape[:-1],np.inf,dtype=float)
    np.divide(-c[...,1],d[...,1],out=t,where=d[...,1]>1e-12)
    hit=(d[...,1]>1e-12)&(t>=0)&np.isfinite(t);p=c+np.where(hit,t,0)[...,None]*d
    room=np.full(hit.shape,-1,dtype=int)
    for r,cx in enumerate(ROOM_CENTERS):
        M=hit&(np.abs(p[...,0]-cx)<.78)&(p[...,2]>1.12)&(p[...,2]<2.82)
        room[M]=r
    return p,room,(room>=0)
def ordinary_flat_from_faces(textures,training_camera,n=256):
    # Optimistic HIGH-RES train-only flat aperture photo of wall-only exact authored reference.
    # Do not use for furniture case (actual front photo must contain visible furniture).
    x=(np.arange(n)+.5)/n*1.56-.78;z=1.12+(np.arange(n)+.5)/n*1.7
    X,Z=np.meshgrid(x,z);res=[]
    for r,c in enumerate(ROOM_CENTERS):
        p=np.stack([X+c,np.zeros_like(X),Z],-1)
        dirs=p-np.asarray(training_camera)
        y,good,_,_=sample_rooms(textures,np.full(X.shape,r,dtype=int),p,dirs)
        assert good.all();res.append(y)
    return np.asarray(res)
def sample_flat(photo,room,front):
    out=np.zeros(np.shape(room)+(3,),float)
    for r,c in enumerate(ROOM_CENTERS):
        m=room==r
        if m.any():
            uv=np.stack([(front[...,0][m]-c+.78)/1.56,(front[...,2][m]-1.12)/1.7],-1)
            out[m]=sample_tex(photo[r],uv)
    return out
def independent_plane_exit(p,d):
    # Enumerate five bounded rectangle planes, with separate validity tests.
    # Face order back,left,right,floor,ceiling. No front exit because ray enters.
    candidates=[(1,2.6,0),(0,-1.15,1),(0,1.15,2),(2,.7,3),(2,3.4,4)]
    best=np.inf;face=-1;point=p.copy()
    for k,b,ff in candidates:
        if abs(d[k])<1e-12:continue
        t=(b-p[k])/d[k]
        if t<-1e-12:continue
        q=p+t*d
        if np.any(q<LO-1e-11) or np.any(q>HI+1e-11):continue
        if t<best:best=t;face=ff;point=q
    return face,point
def numeric_checks():
    rng=np.random.default_rng(823);n=20000
    p=np.column_stack([rng.uniform(-.78,.78,n),np.zeros(n),rng.uniform(1.12,2.82,n)])
    d=np.column_stack([rng.uniform(-2,2,n),rng.uniform(.05,2,n),rng.uniform(-2,2,n)])
    f,uv,q,g=exit_box(p,d);assert g.all()
    mismatch=0;maxq=0
    for i in range(n):
        ff,qq=independent_plane_exit(p[i],d[i]);mismatch+=int(ff!=f[i]);maxq=max(maxq,np.max(abs(qq-q[i])))
    # Axis parallel, exactly zero components, tangency to side and out-of-domain checks.
    bad_p=np.array([[0,0,2],[0,0,2],[3,0,2],[0,.1,2],[0,0,2]],float)
    bad_d=np.array([[0,1,0],[0,-1,0],[0,1,0],[0,1,0],[1,0,0]],float)
    ff,_,_,gg=exit_box(bad_p,bad_d)
    assert gg.tolist()==[True,False,False,False,False] and ff[0]==0
    return dict(random=n,mismatch=mismatch,maximum_hit_delta=float(maxq),invalid_controls=5)
if __name__=="__main__":
    import json;print(json.dumps(numeric_checks(),indent=2))
