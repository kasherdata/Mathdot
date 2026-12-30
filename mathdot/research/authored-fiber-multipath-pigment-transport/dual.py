from lut import *
PALETTES={'silver':[.015,.018,.023],'blond':[.035,.065,.15],'auburn':[.11,.32,.75],'brown':[.32,.65,1.12],'black':[1.2,1.45,1.7]}
def angular(R,sig,A=72):
 L=R[1];o=R[2];esc=R[-1];ab=np.floor(R[0]/(2*PI)*A+.5).astype(int)%A
 hist=np.zeros((len(sig),A))
 for j,s in enumerate(sig):hist[j]=np.bincount(ab[esc&(o>0)],np.exp(-s*L[esc&(o>0)]),minlength=A)/len(L)
 return hist,ab
def run_dual(mode='lut',quick=False):
 A=72;sig=np.array(sum(PALETTES.values(),[]))
 for kind in (['medium'] if quick else ['sparse','medium','dense','elliptic','gaps']):
  B=bundle(kind)
  for az,t in ([(35,0)] if quick else ([(35,0),(0,65)] if mode=='lut' else [(0,0),(35,0),(90,0),(0,65)])):
   R=trace(B,az,t,100000,seed=143);Q=trace(B,az,t,100000,seed=871)
   E,ab=angular(R,sig,A);Y,ab2=angular(Q,sig,A)
   O=Q[2];L=Q[1];ok=Q[-1];N=len(O)
   def order_hist(k):
    out=np.zeros_like(Y);sel=ok&(O==k)
    for j,s in enumerate(sig):out[j]=np.bincount(ab2[sel],np.exp(-s*L[sel]),minlength=A)/N
    return out
   single=order_hist(1);dual=single+order_hist(2);iso=single+(Y-single).sum(1)[:,None]/A
   S=Bundle('one',np.zeros((1,2)),np.ones(1),np.array([1.25 if kind=='elliptic' else 1]),np.array([.72 if kind=='elliptic' else 1]))
   F=trace(S,0,t,160000,seed=335);K,_=angular(F,sig,A);K/=np.mean(F[2]>0)
   kp=np.fft.rfft(K,axis=1);multi=np.zeros_like(kp)
   for m in np.unique(O[ok&(O>=2)]):multi+=np.mean(ok&(O==m))*kp**m
   m=np.fft.irfft(multi,n=A,axis=1);delta=az/360*A;d=int(np.floor(delta));f=delta-d
   m=(1-f)*np.roll(m,d,axis=1)+f*np.roll(m,d+1,axis=1);conv=single+np.maximum(m,0)
   groups=[L[ok&(O>0)&(ab2==i)] for i in range(A)];ss=np.expm1(np.linspace(0,np.log1p(40),8))/10
   C=np.stack([(interval_lut(x,ss,sig,True,True)[2] if mode=='lut' else bounds(compress(x,4),sig)[0])/N for x in groups],axis=1)
   def rel(x,y):return np.linalg.norm(x-y)/max(1e-20,np.linalg.norm(y))
   vals=[]
   for i,name in enumerate(PALETTES):
    j=slice(3*i,3*i+3);v=[rel(x[j],E[j]) for x in (single,dual,iso,conv,C,Y)];tot=E[j].sum(1);mfrac=(Y[j]-single[j]).sum(1)/np.maximum(1e-30,Y[j].sum(1));vals.extend(v)
    print('phys',kind,az,t,name,'L2 single/two/iso-oracle/conv-oracle/'+mode+'/MC',np.round(v,5),'RGB energy',np.round(tot,5),'multiscatter RGB frac',np.round(mfrac,4),flush=True)
   print('phys summary',kind,az,t,'mean per pigment',np.array(vals).reshape(-1,6).mean(0),'independent ref truncated',R[6],Q[6],flush=True)
if __name__=='__main__':run_dual('lut');run_dual('quad')
