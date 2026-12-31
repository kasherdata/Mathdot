import math,json,numpy as np
from collections import Counter
from pathlib import Path
# Independent double reference: circle intersection, factored Heron height.
def geometry(a,b,v,w):
 v=np.asarray(v,dtype=float);w=np.asarray(w,dtype=float);d=np.linalg.norm(v)
 if d==0 or not np.isfinite(d):return None
 u=v/d;perp=w-u*np.dot(w,u);n=np.linalg.norm(perp)
 if n<=1e-12*np.linalg.norm(w):return None # no uniquely authored pole side
 c=np.clip(d,abs(a-b),a+b)
 if c<=0:return None
 h=math.sqrt(max(0.,(a+b-c)*(a+b+c)*(c-abs(a-b))*(c+abs(a-b))))/(2*c)
 x=(c*c+(a-b)*(a+b))/(2*c);m=u*x+(perp/n)*h;e=u*c
 assert abs(np.linalg.norm(m)-a)<1e-11 and abs(np.linalg.norm(e-m)-b)<1e-11
 return np.stack([m,e]),d
stat=json.load(open('native.json'));assert len(stat)==225;cats=Counter();bad=Counter();refused=Counter();max_ref=0.;max_end=0.;max_mid=0.;max_direct_end=0.;max_direct_mid=0.;max_ordinary=0.;report=[]
for r in stat:
 a,b,d,p=r['a'],r['b'],r['d'],r['pole_y'];assert len(r['captures'])==1
 N=np.asarray(r['captures'][0])[:,3];assert np.isfinite(N).all()
 g=geometry(a,b,[d,0,0],[0,p,0]);if_refused=g is None
 if if_refused:
  assert not r['reference'];refused['zero_target' if d==0 else 'collinear_or_zero_pole']+=1;continue
 z,d=g;z0=np.asarray(r['reference']);max_ref=max(max_ref,float(np.max(abs(z-z0))));assert np.max(abs(z-z0))<1e-7
 C=np.asarray(r['direct'])[:,3];de=float(np.linalg.norm(C[2]-z[1]));dm=float(np.linalg.norm(C[1]-z[0]));assert de<2e-7 and dm<1e-4
 en=float(np.linalg.norm(N[2]-z[1]));em=float(np.linalg.norm(N[1]-z[0]));max_direct_end=max(max_direct_end,de);max_direct_mid=max(max_direct_mid,dm);max_end=max(max_end,en);max_mid=max(max_mid,em)
 cat='inner_unreachable' if d<abs(a-b) else ('outer_unreachable' if d>a+b else 'feasible');cats[cat]+=1;bad[cat]+=en>1e-4
 if en<=1e-4:max_ordinary=max(max_ordinary,en)
 report.append({'a':a,'b':b,'d':d,'pole_y':p,'category':cat,'native_end_error_m':en,'native_elbow_error_m':em,'native_direct_end_error_m':de,'direct_elbow_error_m':dm})
assert dict(cats)=={'feasible':124,'inner_unreachable':40,'outer_unreachable':46}
assert dict(bad)=={'feasible':52,'inner_unreachable':4,'outer_unreachable':0}
assert dict(refused)=={'zero_target':10,'collinear_or_zero_pole':5}
print('static native conditions',dict(cats),'end error >0.1mm',dict(bad),'unresolved',dict(refused),'max native end/elbow',max_end,max_mid,'strong direct end/elbow',max_direct_end,max_direct_mid,'other native end max',max_ordinary,'reference residual',max_ref)
live=json.load(open('native-live.json'));assert len(live)==24;below=above=0;max_d=0.;max_below=0.;max_above=0.;maxjump=0.;crossdirect=0.;crossnative=0.;crossdes=0.;repeat=0.;lr=[]
for r in live:
 a,b=r['a'],r['b'];NN=[];CC=[];TT=[];errors=[]
 for s in r['samples']:
  assert s['captures_delta']==1;z,d=geometry(a,b,s['target'],s['pole']);assert np.max(abs(z-np.array(s['ref'])))<1e-7
  N=np.asarray(s['native'])[:,3];C=np.asarray(s['direct'])[:,3];de=float(max(np.linalg.norm(C[1]-z[0]),np.linalg.norm(C[2]-z[1])));en=float(np.linalg.norm(N[2]-z[1]));max_d=max(max_d,de);assert de<2e-7
  if d*d<1e-5:
   below+=1;max_below=max(max_below,en);assert en>1e-4
  else:
   above+=1;max_above=max(max_above,en);assert en<1e-4
  NN.append(N);CC.append(C);TT.append(s['target']);errors.append(en)
 A=np.array(NN);C=np.array(CC);T=np.array(TT);jump=float(np.max(np.linalg.norm(np.diff(A[:,2],axis=0),axis=1)));maxjump=max(maxjump,jump);rp=float(np.max(abs(A-A[::-1])));repeat=max(repeat,rp);assert rp<1e-7
 D=float(np.linalg.norm(T[4]-T[3]));J=float(np.linalg.norm(A[4,2]-A[3,2]));K=float(np.linalg.norm(C[4,2]-C[3,2]))
 if a>.29 and abs(a-b)<1e-6:
  crossdes=max(crossdes,D);crossnative=max(crossnative,J);crossdirect=max(crossdirect,K);assert D<1.01e-5 and J>.59 and K<1.1e-5
 lr.append({'a':a,'b':b,'axis_mode':r['axis_mode'],'side':r['side'],'max_native_end_error_m':max(errors),'max_end_jump_m':jump,'threshold_target_jump_m':D,'threshold_native_jump_m':J,'threshold_direct_jump_m':K,'forward_reverse_max':rp})
assert (below,above)==(192,120)
print('live sequences',len(live),'snapshots',below+above,'below failures',below,'above controls',above,'max below/above',max_below,max_above,'max direct joint',max_d,'max native jump',maxjump,'threshold target/native/direct',crossdes,crossnative,crossdirect,'forward-reverse repeat',repeat)
print('PASS expected defect witness and independent controls; no actual engine fix')
Path('results.json').write_text(json.dumps({'static':report,'live':lr},separators=(',',':')))
