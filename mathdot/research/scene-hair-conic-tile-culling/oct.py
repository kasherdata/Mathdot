import numpy as np,json,subprocess,time
from study import *
def diag_camera(mid,lo,hi):
 m=mid.copy();a=lo.copy();b=hi.copy()
 m[...,0]=mid[...,0]+mid[...,1];m[...,1]=mid[...,0]-mid[...,1]
 a[...,0]=down(lo[...,0]+lo[...,1]);b[...,0]=up(hi[...,0]+hi[...,1])
 a[...,1]=down(lo[...,0]-hi[...,1]);b[...,1]=up(hi[...,0]-lo[...,1])
 return m,a,b
def count_rect(b,S):
 z=np.stack([np.maximum(b[:,0],0),np.minimum(b[:,1],[W,H])],1);valid=(z[:,1]>z[:,0]).all(1)
 L=np.floor_divide(z[:,0],S);U=np.floor_divide(z[:,1]+S-1,S)-1
 L[~valid]=1;U[~valid]=0
 return L,U,valid,np.prod(np.maximum(U-L+1,0),axis=1)
def masks(b,d=None,S=16,sel=None):
 nx=W//S;ny=H//S;xx=np.tile(np.arange(nx),ny);yy=np.repeat(np.arange(ny),nx)
 L,U,valid,c=count_rect(b,S)
 m=valid[:,None]&(xx>=L[:,0,None])&(xx<=U[:,0,None])&(yy>=L[:,1,None])&(yy<=U[:,1,None])
 if d is not None:
  # fake diagonal coordinate uses standard center offsets from calc_bounds.
  xmin=xx*S;ymin=yy*S;xmax=xmin+S;ymax=ymin+S
  dn0=xmin+ymin-H/2;dx0=xmax+ymax-H/2;dn1=xmin-ymax-W/2+H;dx1=xmax-ymin-W/2+H
  ok=(dx0>=d[:,0,0,None])&(dn0<=d[:,1,0,None])&(dx1>=d[:,0,1,None])&(dn1<=d[:,1,1,None])
  if sel is not None:ok |= ~sel[:,None]
  m &= ok
 return m
def hybrid(mid,lo,hi,axis,S):
 # Conditional expensive exact support only for spans spanning more than one tile.
 L,U,v,c=count_rect(axis,S);ix=np.flatnonzero(c>1)
 b=axis.copy();t0=time.perf_counter()
 if len(ix):
  mm,aa,bb=mid[ix],lo[ix],hi[ix];mn,mx=axis_intervals(aa,bb);front=mn[:,:,2].min(1)>NEAR
  candidate,guard=conservative(exact_ellipse(mm),aa,bb,mn,mx,front,axis[ix]);b[ix]=candidate
 return b,len(ix),time.perf_counter()-t0
def ref_vertices(mid):
 # actual sampled reference (discrete only) ideal exact camera-space projected support all vertices
 t=np.linspace(0,1,7);B=np.stack([(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3],1);Q=np.einsum('rn,snkl->srkl',B,mid);ang=np.arange(12)*2*np.pi/12
 V=Q[:,:,0,None,:]+Q[:,:,1,None,:]*np.cos(ang)[None,None,:,None]+Q[:,:,2,None,:]*np.sin(ang)[None,None,:,None]
 return V.reshape(len(mid),-1,3)
def verts_bounds(mid,axis):
 V=ref_vertices(mid);front=V[:,:,2].min(1)>NEAR;behind=V[:,:,2].max(1)<=NEAR
 with np.errstate(all='ignore'):
  p=V[:,:,:2]/V[:,:,2,None]*F+[W/2,H/2]
  exact=roundbox(np.stack([p.min(1)-1e-6,p.max(1)+1e-6],1))
 exact[~front]=axis[~front];exact[behind,0]=1;exact[behind,1]=0
 return exact
def run():
 for fr,t in enumerate(np.linspace(0,1,25)):
  P=scene(t);B,T=camera(t);mid,lo,hi=transform(P,B,T);methods,timing,guards,fallback=calc_bounds(mid,lo,hi)
  dm,dl,dh=diag_camera(mid,lo,hi);D,dtiming,dguards,dfallback=calc_bounds(dm,dl,dh)
  with open('octframe.bin','wb')as f:np.array([len(mid)],np.uint32).tofile(f);mid.astype(np.float64).tofile(f)
  subprocess.run(['./raster','octframe.bin','octframe.out'],check=True)
  touch=np.fromfile('octframe.out.touch',np.uint8).reshape(len(mid),NTX*NTY).astype(bool);vis=np.fromfile('octframe.out.vis',np.uint8).reshape(len(mid),NTX*NTY).astype(bool)
  b=methods['best_all_standard'];d=D['best_all_standard'];con=methods['conic'];con_diag=D['conic'];axis=methods['axis_interval']
  # Source continuous baseline and optimistic discrete-only ideal projected refit.
  vb=verts_bounds(mid,axis);vd=verts_bounds(dm,D['axis_interval'])
  h,n,sec=hybrid(mid,lo,hi,axis,16);select=count_rect(h,16)[3]>4
  # Conditional diagonal exact support only on selected spans (source no per-span reductions elsewhere).
  ds=np.flatnonzero(select);Hdiag=D['axis_interval'].copy();dsec=0.
  if len(ds):
   t0=time.perf_counter();mm,aa,bb=dm[ds],dl[ds],dh[ds];mn,mx=axis_intervals(aa,bb);front=mn[:,:,2].min(1)>NEAR
   candidate,_=conservative(exact_ellipse(mm),aa,bb,mn,mx,front,Hdiag[ds]);Hdiag[ds]=candidate;dsec=time.perf_counter()-t0
  variants=[('best_rect',b,None,None),('conic_rect',con,None,None),('best_oct',b,d,None),('conic_oct',con,con_diag,None),('meshlet_rect',vb,None,None),('meshlet_oct',vb,vd,None),('hybrid_rect',h,None,None),('hybrid_oct',h,Hdiag,select)]
  for label,r,g,sel in variants:
   a=masks(r,g,16,sel);tf=int(np.count_nonzero(touch&~a));vf=int(np.count_nonzero(vis&~a));assert tf==0 and vf==0
   p8=int(masks(r,g,8,sel).sum()) if fr%5==0 else -1;p32=int(masks(r,g,32,sel).sum()) if fr%5==0 else -1
   print(json.dumps(dict(frame=fr,method=label,links=int(a.sum()),coverage_fail=tf,visible_fail=vf,actual_touch=int(touch.sum()),actual_visible=int(vis.sum()),links8=p8,links32=p32,hybrid_rect_evals=n if label.startswith('hybrid')else 0,hybrid_diag_evals=len(ds)if label=='hybrid_oct'else 0,hybrid_extra_seconds=sec+(dsec if label=='hybrid_oct'else 0)if label.startswith('hybrid')else 0)),flush=True)
if __name__=='__main__':run()
