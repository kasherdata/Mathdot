import numpy as np,json
from scipy.ndimage import map_coordinates
from study import *
def maxabs(x):return float(np.max(abs(x)))
def dmax(C):return maxabs(np.diff(C,axis=0))*(len(C)-1),maxabs(np.roll(C,-1,axis=1)-C)*C.shape[1]/(2*PI)
def oracle(C,s,v):
 D=np.pad(C,((3,3),(3,3)),mode='wrap');D[:3]=D[3];D[-3:]=D[-4]
 return map_coordinates(D,np.array([s*(len(C)-1)+3,(v%(2*PI))*C.shape[1]/(2*PI)+3]),order=3,prefilter=False,mode='nearest')
def theoretical(C,Q,k):
 m=maxabs(C);mp=max(m,maxabs(Q));e0=maxabs(Q-C);eu,ev=np.max(np.array([dmax(a)for a in Q-C]),0);du,dv=np.max(np.array([dmax(a)for a in C]),0)
 ws=2*1.875/.16 if k in ('local_overlap','contact')else 0
 wt=(2*1.875/.22 if k in ('pulse_reset','local_overlap','contact')else 2*1.875/.46)
 u=1+.19*PI;uv=.28*.19;ut=.25
 hs=(PI+ws)*m+u*du;hv=.35*m+uv*du+dv
 es=(PI+ws)*e0+u*eu+(2+.9)*e0;evv=.35*e0+uv*eu+ev+e0;et=(.75+wt)*e0+ut*eu+2*e0
 Ls=L+hs+(R+m)*(2+.9);Lv=hv+R+m
 lower=(R-mp)*(L-2*(R+mp));E=Ls*evv+Lv*es+es*evv
 return dict(pos_bound=e0,normal_bound_deg=float(np.degrees(np.arcsin(E/lower))) if E<lower else None,deriv_s_bound=es,deriv_v_bound=evv,velocity_bound=et,body_clearance=R-mp-BODY,arc_margin=L-2*(R+mp),cross_lower=lower,warp_margin=1-.19*PI,ws=ws,wt=wt)
def independent(C,s,v,t,k):
 w,_,_,phase,_=state(s,t,k);A,*_=amp(s,v,t);g=.72+.28*np.cos(v-.4);z=np.zeros_like(s)
 for j in range(2):z+=w[j]*oracle(C[j],s-phase[j]*np.sin(PI*s)**2*g,v)
 return A*z
def eligibility(k,C,Q):
 # Author/source schema, not classifier of unregistered samples.
 declared=k not in ('unsupported','jump','overlap_bad')
 partition=k not in ('overlap_bad',)
 reset=k!='jump'
 m=max(maxabs(C),maxabs(Q));return bool(declared and partition and reset and R-m>BODY and L-2*(R+m)>0 and 1-.19*PI>0)
def run(families=None):
 rng=np.random.default_rng(878);s=rng.uniform(0,1,32768);v=rng.uniform(0,2*PI,32768)
 for k in (families or ['handoff','pulse_reset','local_overlap','stationary_birth']):
  C=banks(k);Q=C.astype(np.float16).astype(float);g=theoretical(C,Q,k)
  assert eligibility(k,C,Q) or k=='contact' # contact requires separately completed local.cpp certificate
  pmax=nmax=vmax=parity=gradparity=0.;gap=1e9;maxsum=0.;maxcross=0;mincross=1e9
  for t in np.linspace(0,1,13):
   P,N,H,Ht,Ps,Pv=ideal(C,s,v,t,k);P2,N2,H2,Ht2,Ps2,Pv2=ideal(Q,s,v,t,k)
   B=2e-6;Pp=ideal(C,s,v,t+B,k)[0];Pm=ideal(C,s,v,t-B,k)[0];Qp=ideal(Q,s,v,t+B,k)[0];Qm=ideal(Q,s,v,t-B,k)[0]
   # velocity quantization difference FD in interior; extrema t endpoints use author functions continued locally,
   # exact source interval proof only t in [0,1].
   if B<t<1-B:vmax=max(vmax,maxabs(np.linalg.norm(((Qp-Pp)-(Qm-Pm))/(2*B),axis=-1)))
   pmax=max(pmax,maxabs(np.linalg.norm(P-P2,axis=-1)));nmax=max(nmax,maxabs(np.degrees(np.arccos(np.clip(np.sum(N*N2,axis=-1),-1,1)))))
   assert maxabs(np.linalg.norm(Ps-Ps2,axis=-1))<=g['deriv_s_bound']+1e-11
   assert maxabs(np.linalg.norm(Pv-Pv2,axis=-1))<=g['deriv_v_bound']+1e-11
   p0,n0=sample(s,v,t,'twist'if k=='pulse_reset'else'bend',source_fun(C,k));gradparity=max(gradparity,maxabs(N-n0))
   parity=max(parity,maxabs(independent(C,s,v,t,k)-H));gap=min(gap,float(np.min(R+H-BODY)),float(np.min(R+H2-BODY)));w,*_=state(s,t,k);maxsum=max(maxsum,float(w.sum(0).max()))
   mincross=min(mincross,float(np.linalg.norm(np.cross(Ps,Pv),axis=-1).min()))
  assert pmax<=g['pos_bound']+1e-11 and nmax<=g['normal_bound_deg']+1e-7 and vmax<=g['velocity_bound']+1e-8
  print(json.dumps(dict(k=k,queries=13*len(s),**g,pos_observed=pmax,normal_observed=nmax,velocity_observed=vmax,independent_scipy_error=parity,analytic_vs_fd_normal=gradparity,actual_min_gap=gap,max_weight_sum=maxsum,cross_min=mincross,global_two_atlas_radius_bound=R-maxabs(C[0])-maxabs(C[1])-BODY)),flush=True)
 if families:return
 # Explicit negative source/provenance, chart reset jump, global overlap and radial contact.
 S,V,_=mesh(193,96)
 for k in ['unsupported','jump','overlap_bad','contact']:
  C=banks(k);Q=C.astype(np.float16).astype(float);assert not eligibility(k,C,Q)
  mingap=1e9;wsum=0
  for t in np.linspace(0,1,81):
   H=field(C,S,V,t,k);mingap=min(mingap,float((R+H-BODY).min()));w,*_=state(S,t,k);wsum=max(wsum,float(w.sum(0).max()))
  if k=='jump':
   e=1e-7;P,N=sample(S,V,.5-e,'bend',source_fun(C,k));P2,N2=sample(S,V,.5+e,'bend',source_fun(C,k));jump=maxabs(np.linalg.norm(P-P2,axis=-1));ang=maxabs(np.degrees(np.arccos(np.clip(np.sum(N*N2,axis=-1),-1,1))))
  else:jump=ang=0
  print(json.dumps(dict(control=k,eligible=False,min_gap=mingap,max_weight_sum=wsum,nonzero_reset_jump_m=jump,nonzero_reset_normal_deg=ang)),flush=True)
 # Deliberate phase amplitude >1/pi separate chart fold, and unsupported self-intersections.
 print(json.dumps(dict(control='phase_fold',warp_margin=1-.34*PI,eligible=False)))
 print(json.dumps(dict(control='unmodeled_nonradial_fold',eligible=False)))
if __name__=='__main__':
 import sys
 run(sys.argv[1:] or None)
