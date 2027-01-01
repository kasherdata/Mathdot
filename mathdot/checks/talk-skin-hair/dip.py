import numpy as np
at=[-20,-10,-6,-4,-2,-1,-.4,.4,1,2,4,6,10,20]
def dip(r,sp,sa,eta=1.4):
    st=sp+sa; a=sp/st; str_=np.sqrt(3*sa*st); F=-1.440/eta**2+.710/eta+.668+.0636*eta; A=(1+F)/(1-F); zr=1/st; zv=zr*(1+4/3*A); dr=np.hypot(r,zr); dv=np.hypot(r,zv)
    return a/(4*np.pi)*(zr*(str_+1/dr)*np.exp(-str_*dr)/dr**2+zv*(str_+1/dv)*np.exp(-str_*dv)/dv**2)
def step(prof):
    # line spread, then step
    y=np.linspace(-80,80,4001)+1e-3; x=np.concatenate([-np.geomspace(1e-3,80,900)[::-1],np.geomspace(1e-3,80,900)])
    L=np.array([np.trapezoid(prof(np.hypot(q,np.sign(y)*np.abs(y)**1)),y) for q in x]) ; C=np.concatenate([[0],np.cumsum((L[1:]+L[:-1])/2*np.diff(x))]); T=C[-1]; return lambda p:1-np.interp(p,x,C/T),T
for n,S in(('skin1',((.74,.032),(.88,.17),(1.01,.48))),('skin2',((1.09,.013),(1.59,.07),(1.79,.145)))):
    for (sp,sa),c in zip(S,'RGB'):
        f,T=step(lambda r:dip(r,sp,sa)); print('%-14s %s'%(n,c),' '.join('%.3f'%f(p) for p in at),'albedo %.2f'%T)
for d in(3.12,1.9,1.4,1.0,.8,.6,.45,.33):
    f,T=step(lambda r:(np.exp(-r/d)+np.exp(-r/3/d))/(8*np.pi*d*np.maximum(r,1e-3))); print('burley d=%.2f    '%d,' '.join('%.3f'%f(p) for p in at),'%.2f'%T)
