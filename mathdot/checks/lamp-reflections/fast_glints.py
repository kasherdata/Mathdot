"""Checks the slope formula of glinting_floor (mathdot_glint_four) on bumpy surfaces: numpy only, a few seconds."""
import numpy as np
rng = np.random.default_rng(1)
def unit(v): return v / np.linalg.norm(v, axis=-1, keepdims=True)
def ggx(c, a): return a * a / np.pi / (c * c * (a * a - 1) + 1)**2
def fast(s,L,V,a,disc):
    h3=L+V; h=h3[:2]/h3[2]; g=1/(1+h@h); vh2=.5+.5*(L@V); vh=np.sqrt(vh2); a2=max(a*a,1e-8); s2=1/(1-disc)**2-1
    w=L-V; e=w[:2]-h*w[2]; e=e/max(np.linalg.norm(e),1e-6); d=s-h; t=d@d*g; al=(d@e)**2*g
    c2=4*(vh2*t+(1-vh2)*al); b=4*vh*a2+c2; q=b-s2; lobe=b/(t+a2)*a2; r=np.sqrt(q*q+4*lobe*s2)
    sh=2*lobe/(r*max(r+q,1e-12)); return sh*(4*vh*s2+lobe*lobe/a2)/(lobe+s2)/np.pi
for down in (40,65):
  p=np.radians(down); V=np.array([np.cos(p),0,np.sin(p)])
  for bump in (.05,.3):
    for rough in (.12,.25,.5):
      for ang in (.02,.1,.3):
        size=1-np.cos(ang); T=[];F=[]
        for _ in range(150):
          sl=rng.uniform(-bump,bump,2); n=unit(np.array([*sl,1.])); R=2*(n@V)*n-V
          L=unit(R+rng.normal(size=3)*(ang+2*rough**2)*.7)
          if L[2]<.1: continue
          b1=unit(np.cross(L,[0,1.,0])); b2=np.cross(L,b1); z=1-rng.random(8000)*size; f=2*np.pi*rng.random(8000); s=np.sqrt(1-z*z)
          Ls=z[:,None]*L+s[:,None]*(np.cos(f)[:,None]*b1+np.sin(f)[:,None]*b2)
          T.append(ggx(np.clip(unit(Ls+V)@n,0,1),rough**2).mean()); F.append(fast(-(-sl),L,V,rough**2,size))
        T,F=map(np.array,(T,F)); print(down,bump,rough,ang,'light %.2f  mean error %.2f'%(F.sum()/T.sum(),abs(F-T).sum()/T.sum()))
