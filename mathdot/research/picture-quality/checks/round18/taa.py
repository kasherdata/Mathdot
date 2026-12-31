# Godot 4.8's own anti-aliasing, copied step by step, against small same-cost changes
from tex import *
S=128;sc=2.
def halton(n,b):
    r=0;f=1
    while n:f/=b;r+=f*(n%b);n//=b
    return r
HJ=np.array([[halton(k,2),halton(k,3)] for k in range(1,17)])-.5
R2=np.array([[(.5+k*.7548776662)%1,(.5+k*.5698402910)%1] for k in range(1,17)])-.5
LT=np.array([[(k+.5)/16,((k*7)%16+.5)/16] for k in range(16)]);LT=LT[[int('{:04b}'.format(k)[::-1],2) for k in range(16)]]-.5
def bi(T,x,y):
    n,m=T.shape[:2];i=np.floor(x).astype(int);j=np.floor(y).astype(int);a=x-i;b=y-j;g=lambda p,q:T[(j+q)%n,(i+p)%m];return (1-a)*(1-b)*g(0,0)+a*(1-b)*g(1,0)+(1-a)*b*g(0,1)+a*b*g(1,1)
def bc(B,C):  # Mitchell and Netravali's family; Catmull-Rom is (0,.5)
    def w(f):
        k=lambda x:np.where(x<1,((12-9*B-6*C)*x**3+(-18+12*B+6*C)*x*x+6-2*B)/6,((-B-6*C)*x**3+(6*B+30*C)*x*x+(-12*B-48*C)*x+8*B+24*C)/6);return [k(1+f),k(f),k(1-f),k(2-f)]
    return w
def hist(T,d,w):  # read the last picture at a steady offset
    ix,iy=int(np.floor(d[0])),int(np.floor(d[1]));wx=w(np.float64(d[0]-ix));wy=w(np.float64(d[1]-iy));o=0
    for q in range(4):
        r=sum(wx[p]*np.roll(T,-(ix+p-1),1) for p in range(4));o=o+wy[q]*np.roll(r,-(iy+q-1),0)
    return np.maximum(o,0)
rh=lambda x:x/(1+x)
def run(T,v,J=HJ,w=bc(0,.5),N=48,wt=None,count=False,flick=True,clip=1.25,amin=1/16):
    X,Y=np.meshgrid(np.arange(S)+.5,np.arange(S)+.5);h=None;ln=np.hypot(*v)/1080
    bx=clip*(lambda t:t*t*(3-2*t))(np.clip(1-ln/.02,0,1))
    for k in range(N):
        j=J[k%len(J)];o=np.array(v)*k;c=bi(T,(X+j[0]+o[0])*sc,(Y+j[1]+o[1])*sc)
        if h is None:h=c;continue
        p=hist(h,v,w);nb=[np.roll(c,(a,b),(0,1)) for a in(-1,0,1) for b in(-1,0,1)];m=sum(nb)/9;s=np.sqrt(abs(sum(x*x for x in nb)/9-m*m))*bx;p=np.maximum(np.clip(p,m-s,m+s),1e-9)
        a=np.full(c.shape,max(amin,1/(k+1)) if count else amin)
        if wt:a=a*wt(j)
        pr,cr=rh(p),rh(c)
        if flick:
            l0,l1=np.maximum(cr,1e-4),np.maximum(pr,1e-4);df=(1-abs(l0-l1)/np.maximum(l0,np.maximum(l1,1.001)))**2;a=a*df
        r=pr+(cr-pr)*np.clip(a,0,1);h=r/(1-r)
    return h,o
def truth(T,o):
    X,Y=np.meshgrid(np.arange(S)+.5,np.arange(S)+.5);g=(np.arange(8)+.5)/8-.5;return sum(bi(T,(X+a+o[0])*sc,(Y+b+o[1])*sc) for a in g for b in g)/64
def imgs():
    o=[]
    for p in sorted(glob.glob('/tmp/m18/tex/*')):
        if 'detailed6' in p:continue
        G=load(p)[:512,:512].mean(2);G=G if G.shape[0]==512 else np.tile(G,(2,2));o.append(G)
    # thin wires and hard edges, the usual trouble
    y,x=np.mgrid[:512,:512];o.append(np.where((abs((x*.97+y*.24)%37-18)<.8)|(abs((x*-.3+y*.95)%53-20)<1.2),.9,.05));o.append(np.where(((x*.9+y*.43)%80<40)^((y*.9-x*.43)%80<40),.8,.08));return o
if __name__=='__main__':
    I=imgs();V=[(0,0),(.5,.5),(.3,.1),(1.37,.62),(3.21,-.4),(8.43,2.77)];rs=np.random.RandomState(0)
    TR={}
    def score(nm,**k):
        r=[]
        for v in V:
            q=[]
            for a,T in enumerate(I):
                h,o=run(T,v,**k)
                if (a,v,k.get('N')) not in TR:TR[a,v,k.get('N')]=truth(T,o)
                q.append(psnr(h,TR[a,v,k.get('N')]))
            r.append(np.mean(q))
        print(nm.ljust(34),np.round(r,2).tolist(),'mean %.2f'%np.mean(r),flush=True)
    print('speeds, pixels a frame',V);score('Godot 4.8')
    for nm,J in(('R2',R2),('lattice',LT)):score('jitter '+nm,J=J)
    score('Halton centred',J=HJ-HJ.mean(0));G=lambda s:(lambda j:np.exp(-(j@j)/(2*s*s))/np.mean([np.exp(-(i@i)/(2*s*s)) for i in HJ]))
    for s in(.3,.45):score('weigh by distance %.2f'%s,wt=G(s))
    for B,C in((0,.6),(0,.75),(0,.9),(-.1,.6),(-.2,.6),(-.1,.5),(1/3,1/3)):score('kernel %.2f %.2f'%(B,C),w=bc(B,C))
    score('no flicker rule',flick=False);score('no clip',clip=1e9);score('no clip no flicker rule',clip=1e9,flick=False)
    for N in(4,8):score('%d frames after a cut, Godot'%N,N=N);score('%d frames after a cut, counted'%N,N=N,count=True)
