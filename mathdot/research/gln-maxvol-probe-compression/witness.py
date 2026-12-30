import numpy as np, json, math
rng=np.random.default_rng(381721)
positions=np.array([(x/2,y/2,z/2) for z in range(3) for y in range(3) for x in range(3)])
N=len(positions)
def octdir(x,y):
 x=(min(5,max(0,x-1))+.5)/6*2-1;y=(min(5,max(0,y-1))+.5)/6*2-1;z=1-abs(x)-abs(y)
 if z<0:x,y=(1-abs(y))*np.sign(x),(1-abs(x))*np.sign(y)
 v=np.array([x,y,z]);return v/np.linalg.norm(v)
directions=np.array([octdir(x,y) for y in range(8) for x in range(8)])
D=2*len(directions)*3
def rgb9(v):
 x=np.clip(v.reshape(-1,3),0,65408)
 mx=x.max(1)
 e=np.maximum(0,np.minimum(31,np.floor(np.log2(np.maximum(mx,2**-24))).astype(int)+16))
 scale=np.exp2(e-24)
 q=np.floor(mx/scale+.5)
 e=np.minimum(31,e+(q>=512));scale=np.exp2(e-24)
 return (np.minimum(511,np.floor(x/scale[:,None]+.5))*scale[:,None]).reshape(v.shape)
def half(v):return np.asarray(v,dtype=np.float16).astype(np.float64)
def lobe(d,col,pd=1.3,ps=14):
 d=np.array(d);d=d/np.linalg.norm(d);v=np.maximum(0,directions@d)
 return np.stack([v[:,None]**pd*col[None,:],v[:,None]**ps*col[None,:]]).reshape(-1)
def generate(family,seed,update=0):
 r=np.random.default_rng(seed);ar=[]
 amb=np.tile(np.array([.28,.33,.41]),2*len(directions))
 dirs=r.normal(size=(4,3));cols=r.uniform(.1,1,(4,3))
 bases=[amb,lobe(dirs[0],cols[0]),lobe(dirs[1],cols[1]),lobe(dirs[2],cols[2])]
 for i,p in enumerate(positions):
  x,y,z=p;sc=.35+1.4*(.3*x+.3*y+.4*z)
  if family=='rank1':v=(1+.3*x+.2*y)*bases[0]+(.4+.12*x+.08*y)*bases[1]
  elif family in ('shared','extremeHDR'):v=bases[0]*(.4+.6*x)+bases[1]*(.2+y)+bases[2]*(.15+z);sc*=10**r.uniform(-2.5,2.5) if family=='extremeHDR' else 1
  elif family=='wall':v=bases[0]*(.25+.3*z)+bases[1]*(ifloor:=float(x<.5))*(1+.4*y)+bases[2]*(1-ifloor)*(.45+.8*y)+bases[3]*(.2+.3*z)
  elif family=='smoothRotate':v=.45*bases[0]+lobe(dirs[0]+.35*np.array([x-.5,y-.5,z-.5]),cols[0])*(.5+.5*y)+.3*bases[2]
  elif family=='wideRotate':v=.25*bases[0]+lobe(dirs[0]+2.5*np.array([x-.5,y-.5,z-.5]),cols[0])+.2*bases[2]
  elif family=='clutter':v=.15*bases[0]+lobe(r.normal(size=3),r.uniform(.1,1,3),1.1,24)*r.uniform(.5,1.5)+.2*bases[2]
  elif family=='darkZero':v=(.3+x)*lobe(dirs[0],np.array([1,0,0]),1.1,20)+(.1+y)*lobe(dirs[1],np.array([0,1,0]),1.1,20)+(z*.8)*lobe(dirs[2],np.array([0,0,1]),1.1,20)
  elif family=='outlier':v=.5*bases[0]+(.3+y)*bases[1]+(.1+z)*bases[2];v=v+(lobe(dirs[3],np.array([1,.05,.8]),1.2,30)*4 if i==13 else 0)
  if update==1:sc*=.5+1.5*(.3*x+.3*y+.4*z) # amplitude-only change
  if update==2:v=v+.65*lobe(dirs[3]+.5*np.array([x,y,z]),r.uniform(.2,1,3),1.4,20)
  ar.append(np.clip(sc*v,0,65408))
 return rgb9(np.array(ar))
def normalise(A):
 s=A.max(1);s=np.maximum(s,1e-12);return A/s[:,None],s
def piv(C,r):
 R=C.copy();inds=[]
 for k in range(r):
  i=int(np.argmax(np.sum(R*R,axis=1)))
  if i in inds or np.linalg.norm(R[i])<1e-12:return None
  inds.append(i);v=R[i]/np.linalg.norm(R[i]);R-=np.outer(R@v,v)
 return inds
def maxvol(C,inds):
 ids=list(inds)
 for it in range(60):
  Q=np.linalg.solve(C[ids].T,C.T).T;j,k=np.unravel_index(np.argmax(np.abs(Q)),Q.shape)
  if abs(Q[j,k])<=1+1e-9:return ids,Q,it
  if j in ids:return None
  ids[k]=j
 return None
def quant8(C,fixed=None,signed=True):
 sc=np.max(np.abs(C),axis=0) if fixed is None else np.full(C.shape[1],fixed)
 sc=np.maximum(sc,1e-10);sc=half(sc);sc=np.maximum(sc,1e-8)
 lim=127 if signed else 255
 q=np.rint(C/sc[None,:]*lim);q=np.clip(q,-lim if signed else 0,lim)
 return q/lim*sc[None,:]
def nmf(B,r,sseed):
 rr=np.random.default_rng(sseed)
 W=rr.uniform(.1,1,(B.shape[0],r));H=rr.uniform(.1,1,(r,B.shape[1]));tiny=1e-10
 for it in range(200):
  H*=((W.T@B)/(W.T@W@H+tiny));W*=((B@H.T)/(W@(H@H.T)+tiny))
 scale=np.maximum(H.max(1),tiny);return W*scale[None,:],H/scale[:,None]
def encode(A,r,sseed):
 B,s=normalise(A);U,S,V=np.linalg.svd(B,full_matrices=False);out={}
 if S[r-1]<=1e-10*S[0]:return out
 C=U[:,:r]*S[:r];V=V[:r];sh=half(s)
 # signed conventional low-rank PCA baseline, both coefficient pack modes.
 out['PCA8']=(quant8(C),half(V),sh)
 out['PCA16']=(half(C),half(V),sh)
 ids=piv(C,r)
 if ids is not None:
  Q=np.linalg.solve(C[ids].T,C.T).T
  out['QR8']=(quant8(Q),rgb9(B[ids]),sh)
  out['QRRaw8']=(quant8(Q),B[ids],sh)
  mv=maxvol(C,ids)
  if mv is not None:
   ids,Q,it=mv
   if np.max(np.abs(Q))<=1+1e-8:
    out['MaxVol8']=(quant8(Q,fixed=1.00001),rgb9(B[ids]),sh)
    out['MaxVol16']=(half(Q),rgb9(B[ids]),sh)
    out['MaxVolRaw8']=(quant8(Q,fixed=1.00001),B[ids],sh)
    out['MaxVolRaw16']=(half(Q),B[ids],sh)
 # unsigned NMF stronger compression competitor, one deterministic restart.
 tries=[nmf(B,r,sseed+q*12345) for q in range(3)];W,H=min(tries,key=lambda wh: np.linalg.norm(wh[0]@wh[1]-B));out['NMF8']=(quant8(W,signed=False),rgb9(H),sh)
 return out
def metrics(A,dec,amp=None):
 diff=np.abs(dec-A)
 reserve=(64*2**-24/(1-64*2**-24))*(np.abs(A)+(amp if amp is not None else np.abs(dec)))
 guarded=diff+reserve
 return dict(mean=float(np.mean(diff)),rms=float(np.sqrt(np.mean(diff**2))),max=float(diff.max()),relative_l2=float(np.linalg.norm(diff)/max(np.linalg.norm(A),1e-12)),
 strict=bool(np.all(guarded<=.002+.01*A)),loose=bool(np.all(guarded<=.005+.02*A)),plainLoose=bool(np.all(diff<=.005+.02*A)),neg=int(np.count_nonzero(dec<0)),minValue=float(dec.min()))
def fusion(C,B,s,rr,A):
 # select one real grid cell, eight corner probes; random positive weights (incl zero),
 # arbitrary common 2D bilinear directional texel mixture and same diffuse/spec layer.
 fused_error=0.;guard_viol=0;float32_error=0.;float32_viol=0
 for it in range(40):
  bx,by,bz=rr.integers(0,2,3);idx=np.array([(bz+z)*9+(by+y)*3+bx+x for z in range(2) for y in range(2) for x in range(2)])
  w=rr.uniform(0,1,8);w[rr.random(8)<.3]=0
  if not w.sum():continue
  w/=w.sum()
  layer=int(rr.integers(0,2));x,y=rr.integers(0,7,2);u,v=rr.random(2)
  ti=np.array([layer*64+y*8+x,layer*64+y*8+x+1,layer*64+(y+1)*8+x,layer*64+(y+1)*8+x+1]);ww=np.array([(1-u)*(1-v),u*(1-v),(1-u)*v,u*v])
  vals=B.reshape(B.shape[0],128,3)[:,ti,:];bydir=np.einsum('k,rkc->rc',ww,vals)
  before=np.einsum('n,nr,rc->c',w*s[idx],C[idx],bydir)
  fused=(w*s[idx])@C[idx]@bydir
  fused_error=max(fused_error,float(np.max(np.abs(before-fused))))
  actual=np.einsum('n,k,nkc->c',w,ww,A.reshape(N,128,3)[idx][:,ti,:])
  if np.any(np.abs(fused-actual)>.005+.02*actual+1e-8):guard_viol+=1
  w32=w.astype(np.float32);s32=s[idx].astype(np.float32);C32=C[idx].astype(np.float32);bd32=bydir.astype(np.float32)
  f32=(w32*s32)@C32@bd32
  float32_error=max(float32_error,float(np.max(np.abs(f32-fused))))
  if np.any(np.abs(f32-actual)>.005+.02*actual+1e-8):float32_viol+=1
 return fused_error,guard_viol,float32_error,float32_viol
def frozen_update(A,Basis,r,mode):
 # reproject updated normalized probes onto immutable decoded basis with stable least squares.
 X,s=normalise(A);coef=np.linalg.lstsq(Basis.T,X.T,rcond=1e-10)[0].T
 if mode in ('MaxVol8','MaxVolRaw8'):
  scale=np.maximum(1,np.max(np.abs(coef),axis=1));coef=coef/scale[:,None];s=s*scale
  if np.max(s)>65000:return None
  coef=quant8(coef,fixed=1.00001)
 else:coef=half(coef)
 sh=half(s);return metrics(A,(coef@Basis)*sh[:,None],(np.abs(coef)@np.abs(Basis))*sh[:,None])
families=['rank1','shared','extremeHDR','wall','smoothRotate','wideRotate','clutter','outlier','darkZero']
records=[]
for ti,fam in enumerate(families):
 for trial in range(12):
  sd=5000+ti*1000+trial;A=generate(fam,sd);rec={'family':fam,'trial':trial,'ranks':[]}
  for r in [1,2,3,4,6]:
   enc=encode(A,r,sd+997);row={'r':r,'methods':{}}
   for mode,(C,B,s) in enc.items():
    dec=(C@B)*s[:,None];amp=(np.abs(C)@np.abs(B))*s[:,None];m=metrics(A,dec,amp)
    if m['loose']:
     ee,v,f32,fv=fusion(C,B,s,np.random.default_rng(sd+r),A);m['fusionError']=ee;m['fusionViolations']=v;m['f32Error']=f32;m['f32Violations']=fv
    if mode in ('MaxVol8','MaxVolRaw8','MaxVolRaw16','PCA16') and m['loose']:
     ud=[]
     for up in [1,2]:ud.append(frozen_update(generate(fam,sd,up),B,r,mode))
     m['updates']=ud
    row['methods'][mode]=m
   rec['ranks'].append(row)
  records.append(rec)
summary={}
for fam in families:
 for r in [1,2,3,4,6]:
  rows=[next(x for x in rec['ranks'] if x['r']==r)['methods'] for rec in records if rec['family']==fam]
  for mode in ['PCA8','PCA16','QR8','QRRaw8','MaxVol8','MaxVol16','MaxVolRaw8','MaxVolRaw16','NMF8']:
   a=[row[mode] for row in rows if mode in row];n=len(a)
   updates=[u for x in a for u in [x.get('updates')] if u is not None]
   summary[f'{fam}-r{r}-{mode}']=dict(n=n,strict=sum(x['strict'] for x in a),loose=sum(x['loose'] for x in a),negative=sum(x['neg'] for x in a),acceptedNegative=sum(x['neg'] for x in a if x['loose']),acceptedMin=min([x['minValue'] for x in a if x['loose']]+[0]),plainLoose=sum(x['plainLoose'] for x in a),maxError=max([x['max'] for x in a]+[0]),meanRelL2=sum(x['relative_l2'] for x in a)/max(n,1),fusionMax=max([x.get('fusionError',0) for x in a]+[0]),fusionViolations=sum(x.get('fusionViolations',0) for x in a),f32Error=max([x.get('f32Error',0) for x in a]+[0]),f32Violations=sum(x.get('f32Violations',0) for x in a),updates=len(updates),amplitudeUpdatePass=sum(u[0] is not None and u[0]['loose'] for u in updates),newLightUpdatePass=sum(u[1] is not None and u[1]['loose'] for u in updates))
minimum={}
for fam in families:
 for mode in ['PCA8','PCA16','QR8','QRRaw8','MaxVol8','MaxVol16','MaxVolRaw8','MaxVolRaw16','NMF8']:
  minimum[f'{fam}-{mode}']={str(r):sum(next((q['r'] for q in rec['ranks'] if q['r']<=4 and mode in q['methods'] and q['methods'][mode]['loose']),99)==r for rec in records if rec['family']==fam) for r in [1,2,3,4,99]}
print(json.dumps({'summary':summary,'minimum':minimum},separators=(',',':')))
