from probe import *
from tensor import cert
# packed height grid may not remain exactly additive after binary32 addition;
# use independent exact overlay witness for the final represented coarse vertices.
def cert_packed(h,kx,ky,Z,nref):
 maxerr=0.;maxangle=0.
 for i,(ax,bx) in enumerate(zip(kx[:-1],kx[1:])):
  for j,(ay,by) in enumerate(zip(ky[:-1],ky[1:])):
   dx=bx-ax;dy=by-ay;A=Z[i,j];B=Z[i+1,j];C=Z[i,j+1];D=Z[i+1,j+1]
   xx,yy=np.meshgrid(np.arange(ax,bx+1),np.arange(ay,by+1),indexing='ij');u=(xx-ax)/dx;v=(yy-ay)/dy
   pred=np.where(u>=v,A+(B-A)*u+(D-B)*v,A+(D-C)*u+(C-A)*v)
   maxerr=max(maxerr,float(np.max(np.abs(h[ax:bx+1,ay:by+1]-pred))))
   ts=list(np.arange(1,dx)/dx)+list(np.arange(1,dy)/dy)
   if dx!=dy:
    a=ax-ay;b=bx-by;ts.extend((np.arange(min(a,b)+1,max(a,b))-a)/(b-a))
   ts=np.array(ts)
   if len(ts):
    p=np.stack([(ax+dx*ts)/N,(ay+dy*ts)/N],1)
    maxerr=max(maxerr,float(np.max(np.abs(ref_eval(h,p)-(A+(D-A)*ts)))))
   xx=xx[:-1,:-1];yy=yy[:-1,:-1];s=(xx-ax)*dy-(yy-ay)*dx
   pos=np.stack([np.maximum.reduce([s,s+dy,s+dy-dx])>0,np.maximum.reduce([s,s+dy-dx,s-dx])>0],2)
   neg=np.stack([np.minimum.reduce([s,s+dy,s+dy-dx])<0,np.minimum.reduce([s,s+dy-dx,s-dx])<0],2)
   nr=nref.reshape(N,N,2,3)[ax:bx,ay:by]
   for mask,c in zip([pos,neg],normal(np.array([[(B-A)*N/dx,(D-B)*N/dy],[(D-C)*N/dx,(C-A)*N/dy]]))):
    m=nr[mask]
    if len(m):maxangle=max(maxangle,float(np.max(np.degrees(np.arctan2(np.linalg.norm(np.cross(m,c),axis=1),m@c)))))
 return maxerr,maxangle
def best_knots(h,budget):
 g,q=profiles(h);dx=dp(g);dy=dp(q);best=None
 for nx,(kx,_) in dx.items():
  for ny,(ky,_) in dy.items():
   if 2*nx*ny>budget:continue
   pred=np.interp(np.arange(N+1),kx,g[kx])[:,None]+np.interp(np.arange(N+1),ky,q[ky])[None,:]
   e=float(np.max(np.abs(pred-h)))
   if best is None or e<best[0]-1e-14 or abs(e-best[0])<=1e-14 and nx*ny<best[1]*best[2]:best=e,nx,ny,kx,ky
 return best[3],best[4]
if __name__=='__main__':
 for case,seed,h in cases():
  rg=grad_src(h).reshape(-1,2);nref=normal(rg);g,q=profiles(h)
  for budget in [128,512,2048]:
   kx,ky=best_knots(h,budget)
   packed_g=g[kx].astype(np.float16).astype(np.float32);packed_q=q[ky].astype(np.float16).astype(np.float32)
   Z=(packed_g[:,None]+packed_q[None,:]).astype(np.float64)
   eb,nb=cert_packed(h,kx,ky,Z,nref)
   # Height stream only: x/y knots (one byte each), height samples (half two bytes each), implicit topology. Metadata excluded equally.
   compressed=3*(len(kx)+len(ky));direct=2*len(kx)*len(ky)+len(kx)+len(ky)
   # Packed full same knots original samples comparison.
   db,dn=cert_packed(h,kx,ky,h[np.ix_(kx,ky)].astype(np.float16).astype(np.float64),nref)
   print(json.dumps(dict(case=case,seed=seed,budget=budget,tris=2*(len(kx)-1)*(len(ky)-1),knots=[len(kx),len(ky)],packed_bound=eb,packed_normal=nb,direct_packed_bound=db,direct_packed_normal=dn,stream_bytes=compressed,direct_bytes=direct,accept_px128=bool(eb*128<=.5 and nb<=3),accept_px256=bool(eb*256<=.5 and nb<=3),accept_px1024=bool(eb*1024<=.5 and nb<=3))),flush=True)
 