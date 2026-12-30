import json, math, sys
def angle(x,y): return abs(math.degrees(math.atan(x)-math.atan(y)))
weights=[[-11/6,3,-1.5,1/3],[-1/3,-.5,1,-1/6],[1/6,-1,.5,1/3],[-1/3,1.5,-3,11/6]]
def report(d):
 m=d['rings'];dep=d['depth'];r=d['radial'];w=r+1;a,b=d['a'],d['b'];delta=b-a;P=d['native']['V'];R=[P[j*w][2] for j in range(m+1)]
 def exact(v):
  if d['kind'] in ['linear','constant']: return a+delta*v,delta
  if d['kind']=='quadratic': return a+delta*v*v,2*delta*v
  return a+delta*(3*v*v-2*v*v*v),delta*(6*v-6*v*v)
 E=max(abs(x-exact(j/m)[0]) for j,x in enumerate(R));b=[];errs=[];within=True;best=0
 for j in range(m+1):
  start=max(0,min(m-3,j-1));k=j-start;c=weights[k];s=sum(c[i]*R[start+i] for i in range(4))*m/dep;true=exact(j/m)[1]/dep;bound=sum(abs(x) for x in c)*m*E/dep
  errs.append(angle(s,true));b.append(bound);within=within and abs(s-true)<=bound+1e-12
 return {'max_angle':max(errs),'rms_angle':math.sqrt(sum(x*x for x in errs)/len(errs)),'max_derivative_bound':max(b),'all_experimental_bound_contained':within,'radius_residual':E}
d=json.loads(next(x for x in open(sys.argv[1]) if x.startswith('{')))
print(json.dumps({k:report(v) for k,v in d.items()},separators=(',',':')))
