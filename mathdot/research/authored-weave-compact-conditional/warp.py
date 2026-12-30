import compact as base
from compact import *
NU=.12
orig_axes=base.grid_axes
orig_coords=base.coords
def grid_axes_warp(h=5,p=10,d=15,q=15):
 ht,hp,dt,dp=orig_axes(h,p,d,q);maxth=np.rad2deg(np.arccos(NU))
 return np.r_[ht[ht<maxth],maxth],hp,dt,dp
def dmax(h,p):
 a=np.cos(h);b=np.sin(h)*np.abs(np.cos(p));r=np.hypot(a,b)
 return np.maximum(0,np.arccos(np.clip(NU/np.maximum(1e-20,r),0,1))-np.arctan2(b,a))
def angle_table_warp(E,S,th,ph,A,axes,guard=.015):
 ht,hp,dt,dp=axes;Dtheta,Dphi=np.meshgrid(np.deg2rad(dt),np.deg2rad(dp),indexing='ij');u=Dtheta.ravel()/(np.pi/2);p=Dphi.ravel();cp=np.cos(p);sp=np.sin(p);d=u
 V=(A>0).reshape(len(th),len(ph),len(S['A'])).astype(np.float32)
 area=S['A']/len(S['A']);R=np.zeros((len(ht)*len(hp),len(d)));Rest=np.zeros(R.shape+(3,));valid=np.zeros_like(R,bool);mass=np.zeros(R.shape[0]);fresnel=np.zeros(R.shape)
 n=S['N'];T0=S['T'];B0=S['B'];C=S['C']
 for i,hh in enumerate(ht):
  for j,pp in enumerate(hp):
   row=i*len(hp)+j;h=dvec(hh,pp);T,B=half_frame(h)
   vmax=dmax(np.deg2rad(hh),p);Dangle=u*vmax;ct=np.cos(Dangle);st=np.sin(Dangle)
   v=ct[:,None]*h+st[:,None]*(cp[:,None]*T+sp[:,None]*B)
   l=ct[:,None]*h-st[:,None]*(cp[:,None]*T+sp[:,None]*B);ids=np.flatnonzero(np.minimum(v[:,2],l[:,2])>=guard)
   W=ndf(E,S,h)*area;mass[row]=W.sum()
   if not len(ids) or mass[row]<=0:continue
   v=v[ids];l=l[ids];vv=batch_lookup(V,th,ph,v);ll=batch_lookup(V,th,ph,l)
   nv=v@n.T;nl=l@n.T;vt=v@T0.T;vb=v@B0.T;lt=l@T0.T;lb=l@B0.T
   a=np.sqrt(1+((E.rough_t*vt)**2+(E.rough_b*vb)**2)/np.maximum(nv*nv,1e-20))
   b=np.sqrt(1+((E.rough_t*lt)**2+(E.rough_b*lb)**2)/np.maximum(nl*nl,1e-20))
   vis=vv*ll*(nv>0)*(nl>0);Bres=vis*2/(a+b)
   R[row,ids]=Bres@W/mass[row];valid[row,ids]=True
   # Match the archived spec comparator, which interpolated visibility without exact local N.v/N.l signs.
   # The strong physically positive new table adds signs, while old comparison below uses the archived implementation.
   nh=n@h;f=E.spec+(1-E.spec)*(1-ct[ids])**5;fresnel[row,ids]=f
   parea=vis*np.maximum(nv,0)*np.maximum(nl,0)*area[None,:]/(v[:,2]*l[:,2])[:,None]*(nh>0)
   m=1.3;Dc=(m+1)*np.maximum(0,1-nh*nh)**m/np.pi
   Sh=E.sheen*Dc[None,:]/(4*np.maximum(1e-6,nv+nl-nv*nl))
   Rest[row,ids]=parea@(C*(1-E.spec-E.sheen)/np.pi)+(parea*Sh)@np.sqrt(C)
 return R,Rest,valid,mass,fresnel


def coords_warp(v,l):
 h,a,b,d,p=orig_coords(v,l);dm=float(dmax(np.deg2rad(a),np.deg2rad(p)))
 u=90*np.deg2rad(d)/max(1e-15,dm)
 return h,a,b,u,p
def corner_guard_warp(c,axes,threshold=.015):
 _,a,b,u,p=c
 return a<=axes[0][-1]+1e-10 and u<=90+1e-9
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('kind',nargs='*',default=['silk','linen','velvet','narrow','flat']);a=p.parse_args()
 base.grid_axes=grid_axes_warp;base.angle_table=angle_table_warp;base.coords=coords_warp;base.corner_guard=corner_guard_warp
 for k in a.kind:base.compare(k)
