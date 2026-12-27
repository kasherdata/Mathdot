import sys;sys.path.insert(0,'/tmp/m19')
from refl import *
import pickle
from multiprocessing import Pool
R=pickle.load(open('/tmp/m19/refl.pkl','rb'));TR,TE=R[::2],R[1::2]
one=lambda P,N,X,v,t,q:get(P,nm(ref(X,N,v)*(1-t)+N*t),q)
def e(S,f,r,v):return np.mean([np.mean((tm(f(P,N,X,r,v))-tm(tr[r,v]))**2) for P,N,X,tr in S])
def bestone(a):
    r,v=a;b=(9,)
    for t in np.linspace(0,.9,19):
        for q in r*np.linspace(.5,1.1,13):
            x=e(TR,lambda P,N,X,r,v:one(P,N,X,v,t,q),r,v)
            if x<b[0]:b=(x,t,q)
    return b
two=lambda P,N,X,v,p:one(P,N,X,v,p[0],p[1])*(1-p[4])+one(P,N,X,v,p[2],p[3])*p[4]
def besttwo(a):
    r,v,t,q=a;lo=lambda p:np.r_[np.clip(p[0],-.3,.95),np.clip(p[1],.02,1),np.clip(p[2],-.3,.95),np.clip(p[3],.02,1),np.clip(p[4],0,1)];m=minimize(lambda p:1e3*e(TR,lambda P,N,X,r,v:two(P,N,X,v,lo(p)),r,v),[t*.4,q*.8,min(.9,t*1.6+.05),q*.9,.5],method='Nelder-Mead',options=dict(maxiter=160));return lo(m.x)
if __name__=='__main__':
    G=[(r,v) for r in RT for v in NV]
    with Pool(2) as p:B=p.map(bestone,G);C=p.map(besttwo,[(*g,b[1],b[2]) for g,b in zip(G,B)])
    pickle.dump((G,B,C),open('/tmp/m19/fit.pkl','wb'));db=lambda x:-10*np.log10(x);S=[]
    print('rough view | today, best single, best two reads (dB, unseen places) | mix, roughness used')
    for (r,v),b,c in zip(G,B,C):
        x=[e(TE,today,r,v),e(TE,lambda P,N,X,r,v:one(P,N,X,v,b[1],b[2]),r,v),e(TE,lambda P,N,X,r,v:two(P,N,X,v,c),r,v)];S.append(x);print(r,v,'| %.1f %.1f %.1f |'%tuple(db(np.array(x))),'%.2f %.2f'%(b[1],b[2]/r),np.round(c,2))
    S=np.array(S);print('mean',np.round(db(S).mean(0),2),'glancing (view<=.3)',np.round(db(S).reshape(6,6,3)[:,:3].mean((0,1)),2))
