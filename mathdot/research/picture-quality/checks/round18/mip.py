# same mip chain size, same trilinear read: smaller levels fitted to what the pixel should see
from tex import *
def blur(N,w):  # moving average of width w fine texels (even w: half weights at the ends)
    d=np.arange(N);d=np.minimum(d,N-d);k=np.where(d<w/2,1.,np.where(d==w/2,.5,0));k/=k.sum();return np.stack([np.roll(k,i) for i in range(N)])
def chain(G,kind):
    N=G.shape[0];o=[G]
    for l in range(1,5):
        f=2**l;n=N//f
        if kind=='box':t=sep(box(n,f),G)
        elif kind=='lanczos':t=np.clip(sep(lanc(n,f),G),0,1)
        else:
            U=up(n,f);t=fit(U,sep(blur(N,kind*f),G),sep(box(n,f),G))
        o.append(q8(t))
    return o
def tri(M,x,y,lam):
    lam=np.clip(lam,0,len(M)-1.001);l=int(lam);t=lam-l;o=0
    for k,w in((l,1-t),(l+1,t)):
        T=M[k];n=T.shape[0];u=x/2**k-.5;v=y/2**k-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=(u-i)[...,None];b=(v-j)[...,None];g=lambda p,q:T[(j+q)%n,(i+p)%n];o=o+w*((1-a)*(1-b)*g(0,0)+a*(1-b)*g(1,0)+(1-a)*b*g(0,1)+a*b*g(1,1))
    return o
H=np.array([[sum((k//b**j%b)/b**(j+1) for j in range(6)) for b in(2,3)] for k in range(1,17)])-.5
def shot(M,s,jit,lam,S=160,a=.3):
    c,d=np.cos(a),np.sin(a);X,Y=np.meshgrid(np.arange(S)+.5+jit[0],np.arange(S)+.5+jit[1]);return tri(M,(c*X-d*Y)*s+3.3,(d*X+c*Y)*s+7.1,lam)
if __name__=='__main__':
  kinds=['box','lanczos',0.5,.75,1.,1.25];Q={}
  for p in sorted(glob.glob('/tmp/m18/tex/*')):
      if 'detailed6' in p:continue
      G=load(p)[:512,:512];C={k:chain(G,k) for k in kinds}
      for lam in(.5,1,1.5,2,2.5,3):
          s=2**lam;m=int(np.ceil(s*2.5));g=(np.arange(m)+.5)/m-.5;tr=sum(shot([G,G],s,(u,v),0) for u in g for v in g)/m/m
          for k in kinds:
              one=shot(C[k],s,(0,0),lam);Q.setdefault((k,'one'),[]).append((lam,psnr(one,tr)))
              for b in(-.5,-1):Q.setdefault((k,'taa bias %g'%b),[]).append((lam,psnr(sum(shot(C[k],s,j,lam+b) for j in H)/16,tr)))
  for md in('one','taa bias -0.5','taa bias -1'):
      for k in kinds:
          a=np.array(Q[k,md]);print(md.ljust(14),str(k).ljust(8),'at each zoom .5 1 1.5 2 2.5 3:',[round(a[a[:,0]==l,1].mean(),2) for l in(.5,1,1.5,2,2.5,3)],'mean %.2f'%a[:,1].mean())
