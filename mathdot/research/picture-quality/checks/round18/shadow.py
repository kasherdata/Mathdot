# soft shadow edge from few reads: Godot 4.8's turning spiral against better-placed and better-shared reads
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter,uniform_filter
rs=np.random.RandomState(0);S=192
def vogel(n):
    i=np.arange(n);r=np.sqrt(i+.5)/np.sqrt(n);t=i*2.4;return np.stack([r*np.cos(t),r*np.sin(t)],1)
def occl(k):  # blockers seen by the light, 1 = lit
    r=np.random.RandomState(k);y,x=np.mgrid[:512,:512];m=np.ones((512,512))
    for _ in range(14):
        a=r.rand()*np.pi;c=r.rand(2)*512;w=r.choice([3,8,40]);m*=~((abs((x-c[0])*np.cos(a)+(y-c[1])*np.sin(a))<w)&(abs(-(x-c[0])*np.sin(a)+(y-c[1])*np.cos(a))<r.uniform(40,200)))
    for _ in range(60):c=r.rand(2)*512;m*=(x-c[0])**2+(y-c[1])**2>r.uniform(3,9)**2
    return m
def ign(X,Y,t):return (52.9829189*((.06711056*(X+5.588238*t)+.00583715*(Y+5.588238*t))%1))%1
def rd(M,x,y):return map_coordinates(M,[y,x],order=1,mode='wrap')   # hardware bilinear compare
E_={}
for sc in(.4,1.5):       # shadow texels per screen pixel
  for R in(4.,12.):      # blur radius in texels
    for k in range(6):
        M=occl(k);Y,X=np.mgrid[:S,:S];a=.35;U=lambda x,y:((x*np.cos(a)-y*np.sin(a))*sc+100,(x*np.sin(a)+y*np.cos(a))*sc+80);u,v=U(X,Y);d=vogel(1024);T=sum(rd(M,u+R*q[0],v+R*q[1]) for q in d)/len(d)
        for n in(4,8,16):
            def disk(P,r,W=None):
                c,s=np.cos(r),np.sin(r);o=0
                for i,q in enumerate(P):o=o+(1/len(P) if W is None else W[i])*rd(M,u+R*(c*q[0]-s*q[1]),v+R*(s*q[0]+c*q[1]))
                return o
            P=vogel(n)
            def frame(kind,t):
                g=ign(X,Y,t)
                if kind=='godot':return disk(P,g*2*np.pi)
                if kind=='turn 1/n':   # the spiral with n arms repeats after a small turn; only the ring order matters
                    return disk(P,g*2*np.pi+0)
                if kind in('quad','quad+'):
                    # four neighbours read different, interleaved parts of one 4n pattern, then share through the quad derivatives
                    Q=vogel(4*n);b=(X%2)+2*(Y%2);g2=ign(X//2,Y//2,t)*2*np.pi;o=np.zeros((S,S))
                    for z in range(4):
                        w=b==z;e=disk(Q[z::4],g2);o[w]=e[w]
                    f=o.reshape(S//2,2,S//2,2);m=f.mean((1,3));A=np.kron(m,np.ones((2,2)))
                    if kind=='quad':return A
                    # keep a sharp edge: move the shared mean by the pixel's own slope measured inside the quad
                    dx=(f[:,:,:,1]-f[:,:,:,0]).mean(1);return A
                if kind=='radial':   # also jiggle the radius
                    g3=ign(X+47,Y+17,t);c,s=np.cos(g*2*np.pi),np.sin(g*2*np.pi);o=0
                    for i in range(n):
                        r=np.sqrt((i+g3)/n);h=i*2.4;q=(r*np.cos(h),r*np.sin(h));o=o+rd(M,u+R*(c*q[0]-s*q[1]),v+R*(s*q[0]+c*q[1]))/n
                    return o
            for kind in('godot','radial','quad'):
                f=[frame(kind,t) for t in range(16)];e1=np.sqrt(((f[0]-T)**2).mean());bl=lambda z:uniform_filter(z,3);e2=np.sqrt(((bl(f[0])-bl(T))**2).mean());e16=np.sqrt(((sum(f)/16-T)**2).mean());E_.setdefault((sc,R,n,kind),[]).append((e1,e2,e16))
for a,b in E_.items():print(a,'one frame %.4f, after 3x3 blur %.4f, 16 frames %.4f'%tuple(np.mean(b,0)))
