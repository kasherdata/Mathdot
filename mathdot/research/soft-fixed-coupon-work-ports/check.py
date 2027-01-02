"""Two kinematically prescribed neutral N4 calibration ports.
Not a free-equilibrium FEM simulation or physical calibration.
Uniform translation isolates cap; simple shear isolates bulk dev(C).
Use archived N4 volume/mass, cap uniform stiffness and material parameters.
"""
import math,json
R=.065;V=.000564953982993309;mu=700.;eta=mu*.012
kw=.2;ks=8.;kWeak=28.383732859031234
A=R/10.;G=A/R
cases=[]
for hz in [20,30,60,120]:
 h=1/hz
 for f in [.5,1.,2.]:
  w=2*math.pi*f;n=round(hz/f)
  assert n*h==1/f
  g=[G*math.sin(2*math.pi*i/n) for i in range(n+1)]
  a=[A*math.sin(2*math.pi*i/n) for i in range(n+1)]
  # Exact represented closed cycle, trigonometric endpoint residue removed
  # only because prescribed analytic boundary has exact periodicity.
  g[0]=g[-1]=a[0]=a[-1]=0.
  da=[v-u for u,v in zip(a,a[1:])]
  dg=[v-u for u,v in zip(g,g[1:])]
  ds=[v*v-u*u for u,v in zip(g,g[1:])]
  for anchor,k in [(kw,kWeak),(ks,kWeak*ks/kw)]:
   for tau in [0.,.012]:
    c=tau*k
    exact=math.pi*c*A*A*w
    work_s=sum(k*v*d for v,d in zip(a[1:],da))
    work_d=c/h*sum(d*d for d in da)
    endpoint_n=.5*k*sum(d*d for d in da)
    mid_s=sum(k*.5*(u+v)*d for u,v,d in zip(a,a[1:],da))
    assert abs(work_s-endpoint_n)<1e-12 and abs(mid_s)<1e-12
    assert abs(work_d-c/h*sum(d*d for d in da))<1e-12
    cases.append(dict(port="rigid tangential",hz=hz,frequency_hz=f,anchor=anchor,tau=tau,
       exact_material_dissipation_J=exact,BE_dashpot_discrete_J=work_d,
       BE_endpoint_elastic_artificial_J=work_s,midpoint_elastic_work_J=mid_s,
       peak_static_cap_force_N=k*A,max_deformed_gradient_error=0.,peak_J_error=0.))
  # Simple shear gamma: cap displacements zero; exact NH elastic work,
  # exact nonlinear material viscosity derivative and split.
  spring=mu*V*sum(v*d for v,d in zip(g[1:],dg))
  spring_mid=mu*V*sum(.5*(u+v)*d for u,v,d in zip(g,g[1:],dg))
  direct=eta*V/h*sum((d+2/3*v*s)*d for v,d,s in zip(g[1:],dg,ds))
  nominal=eta*V/(2*h)*sum(2*d*d+2/3*s*s for d,s in zip(dg,ds))
  remainder=eta*V/(2*h)*sum(2/3*s*d*d for d,s in zip(dg,ds))
  exact=eta*V*math.pi*w*G*G*(1+G*G/3)
  assert abs(spring-.5*mu*V*sum(d*d for d in dg))<1e-12
  assert abs(spring_mid)<1e-12 and abs(direct-nominal-remainder)<1e-12
  # Also independent direct 3x3 F*dB contraction for each frame.
  maxdelta=0.
  for v,d,s in zip(g[1:],dg,ds):
   F=[[1,0,v],[0,1,0],[0,0,1]]
   B=[[-s/3,0,d],[0,-s/3,0],[d,0,2*s/3]]
   D=[[0,0,d],[0,0,0],[0,0,0]]
   product=[[sum(F[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
   contract=sum(product[i][j]*D[i][j] for i in range(3) for j in range(3))
   maxdelta=max(maxdelta,abs(contract-(d+2/3*v*s)*d))
  assert maxdelta<1e-15
  cases.append(dict(port="simple shear",hz=hz,frequency_hz=f,exact_material_dissipation_J=exact,
    BE_material_nominal_J=nominal,BE_material_signed_remainder_J=remainder,
    BE_material_force_work_J=direct,BE_endpoint_elastic_artificial_J=spring,
    midpoint_elastic_work_J=spring_mid,max_contraction_error=maxdelta,peak_J_error=0.,
    theoretical_max_principal_stretch=math.sqrt(1.+G*G/4)+G/2,
    peak_cap_displacement_m=0.,peak_cap_interface_force_N=0.))
print(json.dumps(dict(scope=__doc__,rest_radius_m=R,volume_m3=V,mu_Pa=mu,eta_Pa_s=eta,
 peak_translation_m=A,peak_shear=G,controls=cases),indent=2,allow_nan=False))
