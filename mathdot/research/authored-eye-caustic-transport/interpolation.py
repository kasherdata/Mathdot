from model import *
def spherical(a,b,t):
 d=np.deg2rad(b-a);return np.sin((1-t)*d)/np.sin(d),np.sin(t*d)/np.sin(d)
def interp2(E,A,B,a,b,theta,mode):
 t=(theta-a)/(b-a)
 if mode=='linear':return (1-t)*A+t*B
 if mode=='spherical':
  w0,w1=spherical(a,b,t);return w0*A+w1*B
 if mode=='cos':
  q=(np.cos(np.deg2rad(a))-np.cos(np.deg2rad(theta)))/(np.cos(np.deg2rad(a))-np.cos(np.deg2rad(b)));return (1-q)*A+q*B
 if mode=='normalized':
  m0,m1=A.sum(),B.sum();w0,w1=spherical(a,b,t);return ((1-t)*A/m0+t*B/m1)*(w0*m0+w1*m1)
 raise ValueError
def run():
 for kind in ['standard','steep','extreme']:
  E=eye(kind);n=80;soft=1.;angs=np.r_[np.arange(0,86,2.5)]
  D={float(a):image(E,a,n=n,pow2=19,soft=soft,seed=88)[0] for a in angs}
  # held-out midpoints on independent sequence, enough to compare interpolation not overfit.
  query=np.array([1.25,6.25,11.25,16.25,21.25,26.25,31.25,36.25,41.25,46.25,51.25,56.25,61.25,66.25,71.25,76.25,81.25,83.75])
  R={a:image(E,a,n=n,pow2=19,soft=soft,seed=127)[0] for a in query};m=mask(E,n)
  for step in [20,10,5]:
   anchors=np.r_[np.arange(0,81,step),85.];A=np.array([D[float(x)] for x in anchors]);M=A.sum((1,2));shape=A/M[:,None,None];cubic=PchipInterpolator(anchors,A,axis=0);scubic=PchipInterpolator(anchors,shape,axis=0);mcubic=PchipInterpolator(anchors,M)
   out={k:[] for k in ['linear','spherical','cos','normalized','pchip','normalized_pchip']}
   ferr={k:[] for k in out}
   for q,ref in R.items():
    a=max(x for x in anchors if x<q);b=min(x for x in anchors if x>q)
    for k in out:
     if k=='pchip':z=np.maximum(0,cubic(q))
     elif k=='normalized_pchip':
      z=np.maximum(0,scubic(q));z*=mcubic(q)/z.sum()
     else:z=interp2(E,D[a],D[b],a,b,q,k)
     out[k].append(rel(z,ref,m));ferr[k].append(abs(z[m].sum()/ref[m].sum()-1))
   print('methods',kind,step,'anchors',len(anchors),'rel mean/max',[(k,round(float(np.mean(v)),5),round(float(max(v)),5)) for k,v in out.items()],'flux mean/max',[(k,round(float(np.mean(v)),5),round(float(max(v)),5)) for k,v in ferr.items()],flush=True)
  # Choose minimum training anchors via dynamic programming over 2.5-degree grid.
  for mode in ['linear','spherical']:
   for tol in [.01,.02,.035]:
    N=len(angs);opt=[(1,[0])]+[(100000,[]) for _ in range(N-1)]
    for j in range(1,N):
     for i in range(j):
      if opt[i][0]+1>=opt[j][0]:continue
      ok=all(rel(interp2(E,D[angs[i]],D[angs[j]],angs[i],angs[j],angs[k],mode),D[angs[k]],m)<=tol for k in range(i+1,j))
      if ok:opt[j]=(opt[i][0]+1,opt[i][1]+[j])
    anchors=angs[opt[-1][1]];e=[]
    for q,ref in R.items():
     a=max(x for x in anchors if x<q);b=min(x for x in anchors if x>q);e.append(rel(interp2(E,D[a],D[b],a,b,q,mode),ref,m))
    print('adaptive',kind,mode,tol,'anchors',anchors,'mean/max',np.mean(e),max(e),'heldout exceed',sum(x>tol for x in e),flush=True)
if __name__=='__main__':run()
