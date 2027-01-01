from test import *
def plan(base,h,W,Q,N):
 points={}
 for w,q,n in zip(W,Q,N):
  for k,m in groups(base,h,n):
   for a,b in nodes(m,q,h[0]==0 or h[1]==0):
    v=k+a;points[v]=points.get(v,0)+.5*w*q**k*b
 return sorted(points.items())
def generate():
 out=[]
 for mu,h in [(.8,(.01,.03)),(.1,(.02,.01)),(.01,(.01,.02)),(.001,(.002,.004)),(.001,(.8,.6)),(.01,(2.,0.)),(.01,(.01,0.))]:
  for kind in ['transmit','reflect']:
   W,Q,T,mt,R=params(mu,1.5,1e-5,kind)
   N=[truncation(t,q,1e-5) for t,q in zip(T,Q)]
   if max(N)>4096:continue
   base=(.37,.19)
   direct=[(k,.5*sum(w*q**k for w,q,n in zip(W,Q,N) if k<n)) for k in range(max(N))]
   points=plan(base,h,W,Q,N)
   out.append((mu,h,kind,direct,points))
 print('struct Tap {float x,y,w;};\nstruct Plan { const char* name; const Tap* d; int dn; const Tap* g; int gn;};')
 for i,(mu,h,kind,d,g) in enumerate(out):
  for label,p in [('d',d),('g',g)]:
   print(f'static const Tap {label}{i}[] = {{'+','.join('{%.9ef,%.9ef,%.9ef}'%(.37+h[0]*k,.19+h[1]*k,w) for k,w in p)+'};')
 print('static const Plan plans[] = {')
 for i,(mu,h,kind,d,g) in enumerate(out):print('{"%g %g %g %s",d%d,%d,g%d,%d},'%(mu,*h,kind,i,len(d),i,len(g)))
 print('};')
if __name__=='__main__':generate()
