import json,struct,numpy as np
f=np.float32
X=np.array([-0.9602898565,-0.7966664774,-0.5255324099,-0.1834346425,0.1834346425,0.5255324099,0.7966664774,0.9602898565],dtype=np.float32)
W=np.array([0.1012285363,0.2223810345,0.3137066459,0.3626837834,0.3626837834,0.3137066459,0.2223810345,0.1012285363],dtype=np.float32)
gate=struct.unpack('<f',struct.pack('<I',0x3f828f5d))[0]
def delta(mu,ch,cl):return f(f(mu-ch)-cl)
def T(e,u,v):
 a,b,c,d=f(e*u),v,u,f(e*v)
 return np.array([f(f(f(4)*a)*b)/f(f(a+b)*f(a+b)),f(f(f(4)*c)*d)/f(f(c+d)*f(c+d))],dtype=np.float32)
def emu(row):
 e,l,h,mode,ch,cl,u,flag=map(f,row['input'])
 cand=np.full(4,-1,dtype=np.float32);base=cand.copy();status=0
 legal=flag==15 and 1<e<=4 and 0<ch<1 and abs(cl)<=1e-7
 legal=legal and abs(f(ch-f(np.sqrt(f(f(e-1)*f(e+1)))/e)))<=1e-6
 if legal and mode==2 and 0<=u<=1:
  d=delta(u,ch,cl);rad=f(f(f(e*e)*d)*f(f(u+ch)+cl));naive=f(1-f(f(e*e)*f(1-f(u*u))))
  cand=np.array([np.sqrt(max(rad,f(0))),rad>0,0,0],dtype=np.float32);base=np.array([np.sqrt(max(naive,f(0))),naive>0,0,0],dtype=np.float32);status=3
 elif legal and mode==1 and 0<=l<h<=1:
  dl,dh,width=delta(l,ch,cl),delta(h,ch,cl),f(h-l)
  if dh<=0:cand=np.zeros(4,dtype=np.float32);base=cand.copy();status=2
  elif e>=gate and width>=2**-20:
   zl,zh=f(np.sqrt(max(f(0),dl))),f(np.sqrt(dh));span=zh if dl<=0 else f(width/f(zh+zl));half=f(span*f(.5))
   a=np.zeros(4,dtype=np.float32);b=a.copy();d0=max(f(0),dl);dspan=dh if dl<=0 else width
   for x,w in zip(X,W):
    z=f(zl+f(half*f(1+x)));mu=f(ch+f(cl+f(z*z)));mt=f(f(e*z)*np.sqrt(f(f(f(2)*ch+f(2)*cl)+f(z*z))));t=T(e,mu,mt)
    k=f(f(f(f(2)*z)*half)/width*w);kf=f(k*f(f(2)*mu/f(l+h)));a+=np.r_[t*k,t*kf]
    d=f(d0+f(f(dspan*f(.5))*f(1+x)));m=f(ch+f(cl+d));n=f(e*np.sqrt(f(d*f(f(2)*ch+f(2)*cl+d))));tt=T(e,m,n);ww=f(f(f(dspan*f(.5))/width)*w);wf=f(ww*f(2)*m/f(l+h));b+=np.r_[tt*ww,tt*wf]
   if np.isfinite(a).all() and np.isfinite(b).all():cand,base,status=a,b,1
 return status,cand,base
rows=json.load(open('fixture.json'))['rows'];counts=[0]*4;wrong=0;maxa=maxb=maxp=maxpn=0.;pointwrong=naivewrong=directbad=bad=0
for row in rows:
 s,a,b=emu(row);counts[s]+=1;wrong+=s!=row['status']
 if s==1:
  e=float(max(abs(a.astype(float)-row['expected'])));d=float(max(abs(b.astype(float)-row['expected'])));maxa=max(maxa,e);maxb=max(maxb,d);directbad+=d>1e-5;bad+=e>1e-5 or min(a)<-5e-7 or max(a)>1.0000005
 elif s==3:
  maxp=max(maxp,abs(float(a[0])-row['expected'][0]));maxpn=max(maxpn,abs(float(b[0])-row['expected'][0]));pointwrong+=a[1]!=row['expected'][1];naivewrong+=b[1]!=row['expected'][1]
print('counts',counts,'status_wrong',wrong,'angular_max',maxa,'direct_max',maxb,'direct_bad',directbad,'angular_bad',bad,'point_max',maxp,'point_wrong',pointwrong,'naive_max',maxpn,'naive_wrong',naivewrong)
assert not (wrong or bad or pointwrong or maxp>2e-6)
