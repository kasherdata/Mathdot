import numpy as np,json,math
from generate import unit
from chart import simple
for k in ['carved','torus','lobes']:
 q=np.load(k+'.32.charts.npz',allow_pickle=True);P=q['P'];C=q['charts'];F=q['F']
 out=[]
 for j in range(12):
  a=j*2*np.pi/12;dist=2.8 if j%4==3 else 1.65;eye=np.array([dist*np.cos(a),dist*np.sin(a),.2+.3*np.sin(2*a)]);checks=exact=cheap=lost=viol=tris=0;ec=cc=0;en=cn=0;simplefail=0
  for c in C:
   if 'tex'not in c:continue
   T=np.concatenate([c['s'],c['t']]);V=P[np.unique(T)];A=P[T];n=unit(np.cross(A[:,2]-A[:,0],A[:,1]-A[:,0]));axis=c['B'][:,2];axis_cos=min(n@axis);axis_sin=np.sqrt(max(0,1-axis_cos**2))
   center=(V.min(0)+V.max(0))/2;r=max(np.linalg.norm(V-center,axis=1))+1e-10;d=eye-center;D=np.linalg.norm(d);dot=abs(d@axis)/D
   lower=axis_cos*dot-axis_sin*np.sqrt(max(0,1-dot**2))
   accept=lower*D>r+1e-8
   signs=np.sum(n*(eye-A[:,0]),axis=1);e=np.min(signs)>1e-9 or np.max(signs)<-1e-9
   if e:
    di=unit(-eye);xx=unit(np.cross(di,[0,0,1]));yy=np.cross(xx,di);pb=(P[c['b']]-eye)@np.array([xx,yy,di]).T;si=simple(pb[:,:2]/pb[:,2:3]);simplefail+=not si
   checks+=1;exact+=e;cheap+=accept;viol+=accept and not e;lost+=e and not accept;ec+=(len(c['s'])-len(c['t'])) if e else 0;cc+=(len(c['s'])-len(c['t'])) if accept else 0
  out.append(dict(frame=j,checks=checks,exact=exact,cheap=cheap,violation=viol,lost=lost,simplefail=simplefail,exact_draw=len(F)-ec,cheap_draw=len(F)-cc))
 print(k,json.dumps(out,default=int))

