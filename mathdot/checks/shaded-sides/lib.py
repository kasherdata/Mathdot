import bpy,numpy as np
from PIL import Image
def exr(p):
    i=bpy.data.images.load(p,check_existing=False); i.colorspace_settings.name='Non-Color'; w,h=i.size; a=np.empty(w*h*i.channels,'f'); i.pixels.foreach_get(a); a=a.reshape(h,w,i.channels)[::-1,:,:3].copy(); bpy.data.images.remove(i); return a
def tone(x,ex=1): # ACES fit (Hill), as many games
    x=np.maximum(x*ex,0); A=np.array([[.59719,.35458,.04823],[.076,.90834,.01566],[.0284,.13383,.83777]]);B=np.array([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]])
    v=x@A.T*1.8*.6; v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081); v=np.clip(v@B.T,0,1)
    return (np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055)*255+.5).astype('u1')
def save(a,p,q=93): Image.fromarray(a).save(p,quality=q)
