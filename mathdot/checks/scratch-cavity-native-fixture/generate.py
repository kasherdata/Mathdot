"""Reproduce fixed direction finite-light scratch fixture and F32 claim.
Copy model.py/benchmark.py from review/authored-scratch-cavity-footprint f59a93c into temporary script dir before running.
"""
from model import *
from benchmark import get_angles,coverage_only,ggx_oracle,norm
import json, base64,sys
f=np.float32
def h(t,l,r):
 t=f(t-np.floor(t));d=f(r-l)
 x=f(max(t-l,0));y=f(max(t-r,0));u=f(1-l);v=f(1-r)
 return f(.5)*f(x*x-y*y-d*t*t-t*f(u*u-v*v-d))
def p(t,l,r):
 t=f(t-np.floor(t));return f(max(t-l,0)-max(t-r,0)-f(r-l)*t)
def cdf(x,a,b):
 if b<1e-8:return f(np.clip(f(x/a+.5),0,1))
 t=f(x+f(.5)*f(a+b))
 if t<=0:return f(0)
 if t>=f(a+b):return f(1)
 if t<b:return f(t*t/f(2*a*b))
 if t<a:return f((t-f(.5)*b)/a)
 z=f(a+b-t);return f(1)-f(z*z/f(2*a*b))
def weight(l,r,c,a,b,k):
 if k==0:return f(c>=l and c<r)
 if k==1:
  v=f(0)
  for j in range(-2,3):v+=f(cdf(f(r+j-c),a,b)-cdf(f(l+j-c),a,b))
 elif k==2:v=f(r-l)+f((p(f(c+f(.5)*a),l,r)-p(f(c-f(.5)*a),l,r))/a)
 else:
  x=f(.5)*a;y=f(.5)*b
  v=f(r-l)+f((h(f(c+x+y),l,r)-h(f(c+x-y),l,r)-h(f(c-x+y),l,r)+h(f(c-x-y),l,r))/f(a*b))
 return f(np.clip(v,0,1))
def model32(q):
 c,a,b,w=q[0];c=f(c-np.floor(c));a,b=max(abs(a),abs(b)),min(abs(a),abs(b))
 base=q[1,:3];avg=q[2,:3]
 gate=f(min(w/(2*max(a,1e-20)),w*w/(2*max(a*b,1e-20))))
 k=0 if a<1e-8 else 3 if a*b>=.02 else 1 if a+b<=3 else 2
 if q[2,3]<.5:return np.array([np.r_[base,-1]]*3,dtype=f)
 if k==2 and b/(4*a)>.0006:return np.array([np.r_[base,-2]]*3,dtype=f)
 cv=weight(f(.5-.5*w),f(.5+.5*w),c,a,b,k);whole=f(1-cv)*base+cv*avg
 total=np.zeros(3,dtype=f);sw=f(0);l=f(0)
 for row in q[3:3+int(q[1,3])]:
  wt=weight(l,row[0],c,a,b,k);total+=row[1:]*wt;sw+=wt;l=row[0]
 exact=total/max(sw,f(1e-20))
 return np.array([np.r_[exact,k],np.r_[whole,gate],np.r_[whole if gate<=.001 else exact,gate<=.001]],dtype=f)
def run():
 rows=[];expects=[];records={};rng=np.random.default_rng(342)
 uv=qmc.Sobol(2,scramble=True,seed=410).random_base2(11)
 for g in catalog():
  for scene in ['retro','spec','ambient']:
   for width in [.025,.12,.5,2.,8.,25.]:
    R=[];P=[];G=[];W=[]
    for i in range(48):
     V,L,sig,amb=get_angles(scene,i);c=f((.44+i*.017+.1*np.sin(i*.16))%1)
     theta=.2+.95*np.sin(i*.067+.15);a=f(width*abs(np.cos(theta)));b=f(width*.68*abs(np.sin(theta)))
     B,C,Q=intervals(g,V,L,sig,False,amb)
     ref=filter_cdf(B,C,c,a,b);whole=coverage_only(B,C,g,ref)
     q=np.zeros((11,4),dtype=f);q[0]=[c,a,b,g.width];q[1]=[*C[0,:3],len(C)]
     avg=(np.diff(B)@C[:,:3]-(1-g.width)*C[0,:3])/g.width;q[2]=[*avg,1]
     assert len(C)<=8
     q[3:3+len(C)]=np.column_stack([B[1:],C[:,:3]])
     out=model32(q);gate=out[1,3]
     rows.append(q);expects.append([np.r_[ref[:3],out[0,3]],np.r_[whole,gate],np.r_[whole if gate<=.001 else ref[:3],float(gate<=.001)]])
     R.append(ref[:3]);P.append(out[2,:3]);W.append(whole);G.append(ggx_oracle(g,V,L,sig,amb,ref,uv))
    R,P,W,G=map(np.array,(R,P,W,G));pick=np.argmin(np.sum((G[::2]-R[::2,None,:])**2,axis=(0,2)));n=lambda v:norm(v[1::2],R[1::2]);t=lambda v:norm(np.diff(v,axis=0),np.diff(R,axis=0))
    records[(g.name,scene,width)]=[n(P),n(W),n(G[:,pick]),t(P),t(W),t(G[:,pick])]
    print('MOTION',g.name,scene,width,records[(g.name,scene,width)],flush=True)
 # Arbitrary geometry provenance invalid rows; extreme near-degenerate and periodic widths.
 for i in range(1500):
  g=catalog()[i%5];V,L,sig,amb=get_angles(['retro','spec','ambient'][i%3],i%48);B,C,Q=intervals(g,V,L,sig,False,amb)
  c=f(rng.uniform(0,1));a=f(10**rng.uniform(-7,2));b=f(10**rng.uniform(-7,2))
  ref=filter_cdf(B,C,c,a,b);whole=coverage_only(B,C,g,ref);q=np.zeros((11,4),dtype=f)
  q[0]=[c,a,b,g.width];q[1]=[*C[0,:3],len(C)];avg=(np.diff(B)@C[:,:3]-(1-g.width)*C[0,:3])/g.width
  q[2]=[*avg,0 if i%13==0 else 1];q[3:3+len(C)]=np.column_stack([B[1:],C[:,:3]])
  out=model32(q);gate=out[1,3]
  rows.append(q)
  expects.append(out if out[0,3]<0 else [np.r_[ref[:3],out[0,3]],np.r_[whole,gate],np.r_[whole if gate<=.001 else ref[:3],float(gate<=.001)]])
 Q=np.array(rows,dtype=f);E=np.array(expects,dtype=f);M=np.array([model32(q) for q in Q])
 ok=M[:,0,3]>=0;print('rows',len(Q),'valid',ok.sum(),'kind counts',np.unique(M[:,0,3],return_counts=True),'cheap',np.sum(M[:,2,3]==1),flush=True)
 for k in range(4):
  yes=M[:,0,3]==k
  if yes.sum():
   err=np.max(abs(M[yes,:,:3]-E[yes,:,:3]),axis=(1,2));print('KIND',k,yes.sum(),'max',err.max(),'p99',np.percentile(err,99),'over .0006',np.sum(err>.0006),flush=True)
 for scene in ['retro','spec','ambient']:
  for width in [.025,.12,.5,2.,8.,25.]:
   print('MEDIAN',scene,width,np.median([records[(g.name,scene,width)] for g in catalog()],axis=0),flush=True)
 for name,A in [('input',Q),('expected',E)]:
  s=base64.b64encode(A.astype('<f4').tobytes()).decode()
  for j in range(0,len(s),80000):print('BLOB',name,j//80000,s[j:j+80000],flush=True)
if __name__=='__main__':run()
