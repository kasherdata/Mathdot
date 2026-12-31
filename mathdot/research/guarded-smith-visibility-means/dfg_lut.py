import numpy as np,json
# CPU mirror of current integrate_dfg.glsl B channel and sampler only.
N=128;S=1024
i=np.arange(S,dtype=np.uint32);x=i.copy();x=(x<<16)|(x>>16);x=((x&0x55555555)<<1)|((x&0xAAAAAAAA)>>1);x=((x&0x33333333)<<2)|((x&0xCCCCCCCC)>>2);x=((x&0x0F0F0F0F)<<4)|((x&0xF0F0F0F0)>>4);x=((x&0x00FF00FF)<<8)|((x&0xFF00FF00)>>8)
u=i.astype(np.float32)/np.float32(S);v=x.astype(np.float32)*np.float32(2**-32);phi=np.float32(2*np.pi)*u
nv=(np.arange(N,dtype=np.float32)+.5)/N;nv=nv[:,None];vx=np.sqrt(1-nv*nv)
B=np.empty((N,N),np.float16)
for row in range(N):
 rough=np.float32((N-row+.5)/N) # actual source uses +0.5
 a=rough*rough;hz=np.sqrt((1-v)/(1+(a*a-1)*v));hx=np.cos(phi)*np.sqrt(1-hz*hz);hy=np.sin(phi)*np.sqrt(1-hz*hz)
 # GLSL normalizes H, L
 hl=np.sqrt(hx*hx+hy*hy+hz*hz);hx/=hl;hy/=hl;hz/=hl
 lh=vx*hx+nv*hz;lx=2*lh*hx-vx;ly=2*lh*hy;lz=2*lh*hz-nv;ll=np.sqrt(lx*lx+ly*ly+lz*lz);nl=np.clip(lz/ll,0,1);nh=np.clip(hz,0,1);vh=np.clip(lh,0,1)
 k=rough*rough/2;gl=nl/(nl*(1-k)+k);gv=nv/(nv*(1-k)+k)
 with np.errstate(all='ignore'):
  vis=np.where(nl>0,gl*gv*vh/(nh*nv),0)
 B[row]=np.mean(vis,axis=1,dtype=np.float32).astype(np.float16)
def sample(r,n):
 x=np.clip(n*N-.5,0,N-1);y=np.clip((1-r)*N-.5,0,N-1);i=int(x);j=int(y);k=min(i+1,N-1);l=min(j+1,N-1)
 return (1-(y-j))*((1-(x-i))*float(B[j,i])+(x-i)*float(B[j,k]))+(y-j)*((1-(x-i))*float(B[l,i])+(x-i)*float(B[l,k]))
e=json.load(open('results.json'))['energy']
out={}
for k,z in e.items():
 r,n,f=map(float,k.split('/'));b=sample(r,n);mult=1+f*(1/b-1);out[k]={'B_half_bilinear':b,'energy':{m:z[m]*mult for m in ['chord','rmsmin','newton','mixed','exact2']}}
print(json.dumps(out,indent=2))

