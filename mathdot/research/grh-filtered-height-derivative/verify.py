"""Calculated closed-form example and ordinary finite differences; no engine claim."""
import math,json
# normalized circular convolution on [-pi,pi]; f(t)=abs(t), K(t)=1+cos(t).
# ∫f /(2pi)=pi/2; ∫f cos(t)/(2pi)=-2/pi.
a=2/math.pi
out=[]
for d in (.1,.5,1.):
    analytic_error=a*abs(1-math.sin(d)/d)
    # x=pi/2 attains maximum; check subtraction against analytic factor.
    h=lambda x: math.pi/2-a*math.cos(x)
    cd=(h(math.pi/2+d)-h(math.pi/2-d))/(2*d)
    assert abs(abs(a-cd)-analytic_error)<1e-14
    out.append({'spacing_radians':d,'max_error':analytic_error,'attained_error':abs(a-cd)})
print(json.dumps({'scope':'calculated scalar periodic crease, no native or visual result','finite_difference':out,'ordinary_analytic_or_derivative_kernel_error_in_exact_arithmetic':0.},indent=2))
