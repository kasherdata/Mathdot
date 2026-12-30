import numpy as np
from math import lgamma,log,pi,exp
g=9.81
def run(U,F,d,swell=.3):
    peak=22*(g*g/(U*F))**(1/3); al=.076*(U*U/(F*g))**.22
    L=[211,47,11]; B=[0,.67,2.86,135]
    tot=0;sl=0
    out=[]
    for t in range(3):
        n=np.fft.fftfreq(256,1/256); dk=2*pi/L[t]
        kx,kz=np.meshgrid(n*dk,n*dk); k=np.hypot(kx,kz); m=(k>B[t])&(k<=B[t+1])&(k>0)
        k=k[m]; c=np.clip(kx[m]/k,-1,1)
        kd=np.minimum(k*d,20); w=np.sqrt(g*k*np.tanh(kd)); r=w/peak
        s=np.where(r<=1,6.97*r**4.06,9.77*r**(-2.33-1.45*(U*peak/g-1.17)))+16*np.tanh(1/r)*swell**2; s=np.clip(s,.3,60)
        norm=np.exp((2*s-1)*log(2)+2*np.vectorize(lgamma)(s+1)-np.vectorize(lgamma)(2*s+1))/pi
        width=np.where(w<=peak,.07,.09)
        S=al*g*g/w**5*np.exp(-1.25*(peak/w)**4)*3.3**np.exp(-(w-peak)**2/(2*width**2*peak**2))
        wh=w*np.sqrt(d/g); S*=np.where(wh<=1,.5*wh*wh,np.where(wh<2,1-.5*(2-wh)**2,1))
        D=norm*np.sqrt(np.maximum(0,.5*(1+c)))**(2*s)
        T=np.tanh(kd); sp=g*(T+kd*(1-T*T))/(2*w)
        E=S*D*sp/k*np.exp(-(k*.012)**2)*dk*dk
        out.append((round(4*np.sqrt(E.sum()),3), round(np.sqrt((E*k*k).sum()),3))); tot+=E.sum(); sl+=(E*k*k).sum()
    # reference integral
    ww=np.linspace(.2,30,200000); width=np.where(ww<=peak,.07,.09)
    S=al*g*g/ww**5*np.exp(-1.25*(peak/ww)**4)*3.3**np.exp(-(ww-peak)**2/(2*width**2*peak**2))
    print(U,F,d,'peak wavelength',round(2*pi*g/peak**2,1),'tiles (Hs,rms slope)',out,'Hs',round(4*np.sqrt(tot),3),'deep JONSWAP Hs',round(4*np.sqrt(np.trapezoid(S,ww)),3),'slope rms',round(np.sqrt(sl),3))
run(9,30000,11); run(9,30000,60); run(8,50000,20); run(5,104,1.5); run(8,100,20)
