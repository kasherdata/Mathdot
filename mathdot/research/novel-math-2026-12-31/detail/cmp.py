import sys,glob
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
def load(f,ss):
    a=np.asarray(Image.open(f).convert('RGB')).astype(np.float32)/255;a=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
    h,w,_=a.shape;a=a.reshape(h//ss,ss,w//ss,ss,3).mean((1,3));return 255*np.where(a<.0031308,a*12.92,1.055*a**(1/2.4)-.055)
def lum(a):return a@np.array([.299,.587,.114],np.float32)
def diff(a,b,m=None):
    d=np.abs(a-b).max(-1);m=np.ones(d.shape,bool) if m is None else m
    return d[m].mean(),100*(d[m]>8).mean()
