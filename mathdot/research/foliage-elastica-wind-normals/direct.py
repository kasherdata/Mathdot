from study import *

# Direct Taylor centerline: no trig or texture lookups; derivative of same
# polynomial used as normal frame. Perturbation variable tip angle a.
sx=[f1, f3-f1**3/6, f5-f1*f1*f3/2+f1**5/120]
cy=[P([1]),-f1*f1/2,-f1*f3+f1**4/24,-f1*f5-f3*f3/2+f1**3*f3/6-f1**6/720]
def anti(poly):
    F=poly.integ()
    # stable polynomial for (F(1)-F(z))/(1-z)
    return P(np.array([sum(F.coef[k+1:]) for k in range(len(F.coef)-1)]))
SX=[anti(p) for p in sx];CY=[anti(p) for p in cy]
def direct(a,u,order):
    z=1-u
    xx=np.zeros_like(u); yy=np.zeros_like(u);dx=xx.copy();dy=yy.copy();ddx=xx.copy();ddy=yy.copy()
    for j in range((order+1)//2):
      power=a**(2*j+1);xx+=power*u*SX[j](z);dx+=power*sx[j](z);ddx-=power*sx[j].deriv()(z)
    for j in range((order+1)//2+1):
      power=a**(2*j);yy+=power*u*CY[j](z);dy+=power*cy[j](z);ddy-=power*cy[j].deriv()(z)
    speed=np.sqrt(dx*dx+dy*dy);theta=np.arctan2(dx,dy);kp=(dy*ddx-dx*ddy)/(speed*speed)
    return np.stack((xx,yy,theta,kp),-1),speed
def direct_test():
    u=np.linspace(0,1,1025);rows=[]
    for a in np.linspace(.025,1.5,60):
      r,_=ref(float(a),u);data=[]
      for k in [1,3,5]:
        v,s=direct(a,u,k);data.append([k,metrics(v,r),float(np.max(abs(s-1)))])
      rows.append([float(a),data])
    print(json.dumps(dict(rows=rows,integral_x=[p.coef.tolist() for p in SX],integral_y=[p.coef.tolist() for p in CY])))
direct_test()
