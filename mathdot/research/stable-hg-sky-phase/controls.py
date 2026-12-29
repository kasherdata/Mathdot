from cap import *
from point import *
# Exact phase CDF mass, isotropic cap mean and nonlinear counterexample.
for a in [0.,.8,.99,.9999,.999999,float(np.nextafter(F(1),F(0)))]:
    assert abs(interval(a,0,PI)-1)<1e-8
for alpha in [.0001,.00465,.1,.3]:
    assert abs(aligned_mean(0,alpha)-1/(4*PI))<1e-15
    for delta in [.1,1.,PI-.00001]:
        ref=float(w(alpha))*.5
        assert abs(cap_mass(0,delta,alpha,64)/ref-1)<1e-6
# Nonlinear source stage: average p^1.5 != average p raised to1.5.
a=.9999;alpha=.00465
from scipy.integrate import quad
def p(theta):return (1-a)*(1+a)/(4*PI*((1-a)**2+4*a*math.sin(theta/2)**2)**1.5)
mean_power=quad(lambda t:p(t)**1.5*math.sin(t),0,alpha,epsrel=1e-10,points=[1-a])[0]/float(w(alpha))
wrong=aligned_mean(a,alpha)**1.5
print('nonlinear phase-power counterexample mean_power',mean_power,'power_mean',wrong,'ratio',mean_power/wrong)
# Non-unit inputs are outside source normal direction contract, but illustrate why raw chord is not exact on rounded near-singular vectors.
s=F([[1,0,0]]);v=F([[1.0000001192092896,1e-7,0]]);g=F([np.nextafter(F(1),F(0))])
ref=float(exact(s,v,g)[0]); old=float(chord(s,v,g)[0]); stable=float(cross_stable(s,v,g,True)[0]);print('radial roundoff counterexample',ref,old,stable)
assert abs(stable/ref-1)<2e-6 and abs(old/ref-1)>.1
# LUT authored cap radius and eccentricity cannot be reused after parameter change.
from lut import eval_lut
a=.999999;alpha=.00465;theta=np.array([alpha])
old_lut=float(eval_lut(a,alpha,512,'edge_log',theta)[0])
changed=float(cap_mass(a,float(theta[0]),alpha*1.02,128));changed_g=float(cap_mass(.9999,float(theta[0]),alpha,128))
print('stale LUT radius and eccentricity masses',old_lut,changed,changed_g)
