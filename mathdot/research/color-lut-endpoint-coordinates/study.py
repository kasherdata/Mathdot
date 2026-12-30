import numpy as np,json,io,base64,hashlib
from PIL import Image,ImageDraw
rng=np.random.default_rng(291229)
def q(x,kind):
    if kind=='u8': return np.floor(np.clip(x,0,1)*255+.5)/255
    if kind=='f16':return x.astype(np.float16).astype(float)
    if kind=='f32':return x.astype(np.float32).astype(float)
    return x
def decode(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def encode(x):return np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,0)**(1/2.4)-.055)
def nearest_code(x):return np.floor(np.clip(x,0,1)*255+.5).astype(int)
def coord(x,n,mode):
    if mode=='raw':return np.clip(x*n-.5,0,n-1)
    if mode=='fixed':return np.clip(x*(n-1),0,n-1)
    # normalized GPU coordinate route float32, not direct index
    n32=np.float32(n);x32=x.astype(np.float32)
    uv=(x32*(1-1/n32)+.5/n32).astype(np.float32)
    return np.clip(uv*n32-.5,0,n-1).astype(float)
def sample_1d(x,table,mode):
    n=len(table);t=coord(x,n,mode);i=np.floor(t).astype(int);f=t-i
    return table[i]*(1-f)+table[np.minimum(i+1,n-1)]*f
def stats(y,ref):
    err=y-ref; abs_e=abs(err)
    return [float(abs_e.mean()),float(np.sqrt(np.mean(err*err))),float(abs_e.max()),int(np.count_nonzero(nearest_code(y)!=nearest_code(ref))),int(np.max(abs(nearest_code(y)-nearest_code(ref))))]
def meshes3(dims):
    return np.stack(np.meshgrid(*[np.linspace(0,1,n) for n in dims],indexing='ij'),axis=-1)
def sample3(x,table,mode,tetra=False):
    dims=np.array(table.shape[:3]);t=np.stack([coord(x[:,i],dims[i],mode) for i in range(3)],axis=1)
    b=np.floor(t).astype(int);u=t-b;b=np.minimum(b,dims-1)
    if tetra:
      order=np.argsort(-u,axis=1);f=np.take_along_axis(u,order,axis=1)
      w=np.stack((1-f[:,0],f[:,0]-f[:,1],f[:,1]-f[:,2],f[:,2]),axis=1)
      result=np.zeros_like(x);v=b.copy()
      for k in range(4):
        if k>0:v[np.arange(len(x)),order[:,k-1]]+=1
        j=np.minimum(v,dims-1)
        result+=table[j[:,0],j[:,1],j[:,2]]*w[:,k,None]
      return result
    result=np.zeros_like(x)
    for dx in [0,1]:
     for dy in [0,1]:
      for dz in [0,1]:
        d=np.array([dx,dy,dz]);j=np.minimum(b+d,dims-1)
        w=np.prod(np.where(d,u,1-u),axis=1)
        result+=table[j[:,0],j[:,1],j[:,2]]*w[:,None]
    return result
def transform(x,kind):
    r,g,b=x[...,0],x[...,1],x[...,2]
    if kind=='identity':return x
    if kind=='affine':return np.stack((.05+.6*r+.2*g+.05*b,.08+.1*r+.65*g+.08*b,.1+.05*r+.2*g+.55*b),-1)
    if kind=='multiaffine':return np.stack((.1+.7*r*g,.07+.85*g*b,.1+.8*b*r),-1)
    if kind=='piecewise':return np.stack((.1+.8*np.maximum(r,g),.1+.8*np.minimum(g,b),.1+.8*np.maximum(r,b)),-1)
    if kind=='warm':return np.stack((np.clip((.85*r+.12*g+.03*b)**.87,0,1),np.clip((.08*r+.85*g+.07*b)**1.03,0,1),np.clip((.05*r+.17*g+.78*b)**1.18,0,1)),-1)
    if kind=='split':return np.stack((np.clip(r+.2*np.sin(np.pi*r)*g*(1-b),0,1),np.clip(g*.85+.15*np.sin(np.pi*b)*r,0,1),np.clip(b+.1*np.sin(2*np.pi*g)*r,0,1)),-1)
    if kind=='gamut': 
      z=np.stack((1.3*r-.2*g-.1*b,-.1*r+1.25*g-.15*b,-.08*r-.07*g+1.15*b),-1)
      return np.clip(z,0,1)
    if kind=='gamma':return np.stack((r**.3,g**1.8,b**.65),-1)
def run():
    x=np.concatenate([rng.random(100003),np.linspace(0,1,50001),np.geomspace(1e-8,.1,12000),1-np.geomspace(1e-8,.1,12000)])
    x8=np.arange(256)/255
    one=[]
    for n in [2,3,8,16,17,33,51,65,128,256,1024]:
      l=np.linspace(0,1,n)
      for fmt in ['exact','u8','f16','f32']:
        table=q(l,fmt)
        a=[stats(sample_1d(x,table,m),x) for m in ['raw','fixed','gpu32']]
        b=[stats(sample_1d(x8,table,m),x8) for m in ['raw','fixed','gpu32']]
        # hardware sRGB view: decode texels first. reference is decode original target.
        srgb=[stats(encode(sample_1d(x,decode(table),m)),x) for m in ['raw','fixed','gpu32']]
        one.append([n,fmt,a,b,srgb])
    tri=[]
    x3=np.concatenate((rng.random((50003,3)),rng.choice([0.,1.],size=(8000,3))*rng.random((8000,3)),np.stack([x8]*3,-1)))
    for dims in [(3,3,3),(9,9,9),(17,17,17),(33,33,33),(65,65,65),(3,7,17),(1,7,17)]:
      grid=meshes3(dims)
      for k in ['identity','affine','multiaffine','piecewise','warm','split','gamut','gamma']:
        truth=transform(x3,k)
        if dims[0]==1:
          # constant singleton axis must not be expected to interpolate input R.
          c=x3.copy();c[:,0]=0;truth=transform(c,k)
        for fmt in ['exact','u8','f16']:
          table=q(transform(grid,k),fmt)
          a=[sample3(x3,table,m,t) for m,t in [('raw',False),('fixed',False),('gpu32',False),('fixed',True)]]
          tri.append([dims,k,fmt,[stats(y,truth) for y in a]])
    # Endpoint vs center convention: same actual texels could mean distinct authored mappings.
    center=[]
    for n in [8,17,33,65]:
       tab=(np.arange(n)+.5)/n; ref=sample_1d(x,tab,'raw')
       center.append([n,stats(sample_1d(x,tab,'fixed'),ref)])
    print(json.dumps(dict(one_count=len(x),three_count=len(x3),one=one,three=tri,center=center)))
if __name__=='__main__':run()
