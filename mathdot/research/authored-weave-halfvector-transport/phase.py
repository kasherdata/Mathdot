from model import *
def rel(a,b):return np.linalg.norm(a-b)/max(1e-20,np.linalg.norm(a))
def phasecheck():
 for kind in ['silk','linen','velvet','narrow']:
  E=fabric(kind);S=grid(E,128);N=S['n'];pairs=[(dvec(20,10),dvec(25,180)),(dvec(55,0),dvec(55,180)),(dvec(78,30),dvec(72,230))]
  for j,(v,l) in enumerate(pairs):
   val=render_pair(E,S,v,l).reshape(N,N,3);mu=val.mean((0,1));A=val.mean(0)-mu;B=val.mean(1)-mu;C=val-mu-A[None,:,:]-B[:,None,:]
   ma=np.max(np.linalg.norm(A,axis=1));mb=np.max(np.linalg.norm(B,axis=1));mc=np.max(np.linalg.norm(C,axis=2));sc=np.linalg.norm(mu)
   for W,H in [(.5,.5),(1,1),(1,4),(4,1),(2.25,2.25),(3,5),(5,5),(8.2,8.2),(1.3,5.8),(15.7,15.7)]:
    kw=round(W*N/2);kh=round(H*N/2);w=kw*2/N;h=kh*2/N;true=uniform_filter(val,size=(kh,kw,1),mode='wrap')
    aw=uniform_filter(A,size=(kw,1),mode='wrap');bh=uniform_filter(B,size=(kh,1),mode='wrap');app=mu+aw[None,:,:]+bh[:,None,:]
    ex=min(w%2,2-w%2)/w;ey=min(h%2,2-h%2)/h;bd=(ex*ma+ey*mb+ex*ey*mc)/sc;bc=ex*ey*mc/sc
    peak=np.max(np.linalg.norm(true-mu,axis=2))/sc;pc=np.max(np.linalg.norm(true-app,axis=2))/sc
    print('phase decomposition',kind,j,W,H,'constant RMS',rel(true,np.broadcast_to(mu,true.shape)),'marginal RMS',rel(true,app),'max const/marg',peak,pc,'bound const/marg',bd,bc,'violation',int(peak>bd+1e-8 or pc>bc+1e-8),'negative approximation',np.count_nonzero(app<0),flush=True)
if __name__=='__main__':phasecheck()
