"""Original virtual machined brushed bronze, spatially varying directional surface tracks."""
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
def height(x,y):
 # Broad curved polishing paths with small directional ridges and fine discontinuous shallow marks.
 t=y+.13*np.sin(2.6*x)+.035*np.sin(9*x+.5*np.sin(5*y))
 z=.0026*np.sin(2*np.pi*(26*t+.55*np.sin(4*x)))+.00085*np.sin(2*np.pi*(63*t+.35*np.sin(10*x)))
 z+=.0015*np.sin(18*x+2*np.sin(9*y))*np.cos(12*y)
 z+=.0006*np.sin(2*np.pi*(43*x+9*y))*np.sin(2*np.pi*22*y)
 # Sparse authored scratches, different direction and varying length, soft support.
 g=np.exp(-((y-.23*x+.17)/.018)**2)*np.exp(-((x+.12)/.52)**6)
 g+=.65*np.exp(-((y+.41*x-.25)/.011)**2)*np.exp(-((x-.08)/.6)**6)
 z-=.0039*g
 return z
def mesh(n=384):
 v=np.linspace(-1,1,n+1);X,Y=np.meshgrid(v,v);Z=height(X,Y);dy,dx=np.gradient(Z,2/n,2/n);normal=np.stack((-dx,-dy,np.ones_like(Z)),-1);normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
 vs=np.concatenate((np.stack((X,Y,Z),-1),normal),-1).reshape(-1,6);a=np.arange((n+1)**2).reshape(n+1,n+1)
 tr=np.stack((np.stack((a[:-1,:-1],a[:-1,1:],a[1:,1:]),-1),np.stack((a[:-1,:-1],a[1:,1:],a[1:,:-1]),-1)),-2).reshape(-1,3)
 return vs[tr].astype(np.float32),np.zeros(len(tr),np.int32)
