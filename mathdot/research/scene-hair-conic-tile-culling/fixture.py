import numpy as np,json,subprocess,os
from scipy.interpolate import CubicHermiteSpline
PI=np.pi; FOCAL=300.; KNOT=np.linspace(0,1,9)
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-30)
def raw_center(k,j,s,t):
 # Several original locks, authored movement grows from fixed roots; no real person/asset.
 x=(j-2)*.032;z=.22-.04*(j%2)
 if k=='curl':
  p=np.stack([x+.045*np.sin(2*PI*1.8*s+.2*j)*s,.04*np.cos(2*PI*1.8*s+.2*j)*s,z-.47*s],-1)
 elif k=='cross':
  p=np.stack([x*(1-1.75*s)+.027*np.sin(PI*s+j*.3)*s,.018*np.sin(2*PI*s+j*.5)+.011*j,z-.48*s],-1)
 else:
  p=np.stack([x+.07*np.sin(PI*s)*np.sin(.8+j*.6),.06*np.sin(2*PI*s+.5*j)*s,z-.5*s],-1)
 # root stable: optional yaw + lateral sway, fixed tip semantics are author key path
 p+=t*np.stack([.056*s*s*np.sin(2*PI*s+j*.45),.052*s*s*np.cos(PI*s+j*.31),.033*s*s*np.sin(PI*s)],-1)
 return p
def raw(k,j,s,t):
 h=1e-5;C=raw_center(k,j,s,t);T=unit(raw_center(k,j,s+h,t)-raw_center(k,j,s-h,t));U=unit(np.cross(T,[0,1,0]));V=unit(np.cross(T,U))
 r=(.015+.002*(j%2))*(.18+.82*(1-s)*(1-.25*s));r*=1+.13*np.sin(7*PI*s+.3*j)*np.sin(PI*s)
 angle=.7*s+.25*np.sin(3*PI*s)
 X=(U*np.cos(angle)[...,None]+V*np.sin(angle)[...,None])*r[...,None];Y=(-U*np.sin(angle)[...,None]+V*np.cos(angle)[...,None])*(r*(.55+.17*np.cos(2*PI*s+j)))[...,None]
 return np.stack([C,X,Y],-2)
def make(k,j,t):
 # Exact represented source: linear interpolation of two authored Hermite control sets.
 ss=np.clip(KNOT,0,1-1e-7);h=1e-6
 def q(p):
  Z=raw(k,j,ss,p);D=(raw(k,j,np.minimum(ss+h,1-1e-7),p)-raw(k,j,np.maximum(ss-h,0),p))/(np.minimum(ss+h,1-1e-7)-np.maximum(ss-h,0))[:,None,None];return Z,D
 A,B=q(0);C,D=q(1)
 return CubicHermiteSpline(KNOT,A*(1-t)+C*t,B*(1-t)+D*t,axis=0)
