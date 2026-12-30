import numpy as np
def rectangle(maxr,maxdeg,f0min=.04,kind='smith',N=8192):
 # Analytic conservative uniform bounds for every alpha in (0,maxr^2], view≤maxdeg.
 a=maxr**2;th=np.deg2rad(maxdeg);c=np.cos(th);s=np.sin(th)
 u=np.unique(np.r_[np.linspace(0,1,N+1),1-2.**(-np.arange(1,50))])
 U=u[1:];du=np.diff(u)
 t=2*a*a*U/(1-(1-a*a)*U);t=np.clip(t,0,2)
 angle=np.arccos(1-t)
 wglobal=np.sqrt((1+s)/(1-s));w=np.minimum(wglobal,np.sqrt(t/np.maximum(2-t,1e-300)))
 if c<=s*wglobal:return 1.
 rmin=np.maximum(1e-300,(c-s*w)/(c+s*w));rmax=(1+s*w)/(c-s*w)
 Dl=rmax**-4;Du=rmin**-4
 qlo=np.maximum(0,np.cos(np.minimum(np.pi,angle+th)))
 if kind=='smith':
  Glo=np.where(qlo>0,.5/(1+np.sqrt(1+a*a*(1/np.maximum(qlo,1e-100)**2-1))),0)
 else:
  # exact Hammon denominator 2v+a(1+v/q-2v) ≤ 2+a(1+1/q-2c), using a_max
  Glo=np.where(qlo>0,.5/(2+a*np.maximum(0,1+1/np.maximum(qlo,1e-100)-2*c)),0)
 Ghi=.25/c
 cosmin=np.maximum(-s,np.cos(np.minimum(np.pi,angle+2*th)))
 hdmin=np.sqrt(.5*(1+cosmin))
 Fhi=1+(1/f0min-1)*(1-hdmin)**5
 gl=Dl*Glo;gu=Du*Ghi*Fhi
 Zl=du@gl;Zu=du@gu
 b=.5*(du@np.maximum(abs(gl/Zu-1),abs(gu/Zl-1)))
 return min(1,b)
for kind in ['smith','hammon']:
 for r in [.02,.04,.08,.12,.15,.20,.25]:
  print(kind,r,[round(rectangle(r,d,kind=kind),6) for d in [0,.25,.5,1,2,3,4,5,10]])
