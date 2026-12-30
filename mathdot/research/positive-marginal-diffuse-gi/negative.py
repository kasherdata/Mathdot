from compression import *

def shift(sc,label,delta):
 delta=np.array(delta);P=sc['P'].copy()
 for k,r in enumerate(sc['rects']):
  if r.label!=label:continue
  r.level+=delta[r.axis];r.a0+=delta[r.a];r.a1+=delta[r.a];r.b0+=delta[r.b];r.b1+=delta[r.b];P[r.ids.ravel()]+=delta
 sc['P']=P;return sc
sc=scene('furnished');K=build(sc,13,197)
for shift_x in [.12,.45,1.0]:
 ss=shift(scene('furnished'),'bench',[shift_x,.0,.0]);Kr=build(ss,13,197);e=direct(ss,[([1.2,2.,2.4],[5.,3.5,2.4])],8);true=exact(ss,Kr,e);stale=exact(ss,K,e)
 C=true-e;err=np.abs(stale-true);dark=np.mean(C,1)<=np.quantile(np.mean(C,1),.2)
 print('bench shift m',shift_x,'true indirect relative L2',np.linalg.norm(stale-true)/np.linalg.norm(C),'max normalized B',err.max()/true.max(),'dark mean error/indirect',np.mean(err[dark])/max(1e-12,np.mean(C[dark])),'max absolute F change',np.max(abs(Kr/ss['A'][:,None]-K/ss['A'][:,None])))
# support unsafe rank comparison same static scene
E=sources(sc,'furnished');true=[exact(sc,K,e) for e in E]
for support in [True,False]:
 Kc,sv,sv2,blocks,stored,visits,*_=compress(sc,K,.04,support=support)
 print('support guarded',support,'new observed-zero edges',np.count_nonzero((K==0)&(Kc>0)),'sum mass',Kc[(K==0)].sum(),'values ratio',stored/np.count_nonzero(np.triu(K)),'visits ratio',visits/np.count_nonzero(K),'relative indirect mean',np.mean([np.linalg.norm(exact(sc,Kc,e)-y)/np.linalg.norm(y-e) for e,y in zip(E,true)]))
