from study import *

def hermite(tab,a,u):
    # tab is Cx, Cy-u, Tx, Ty; sign symmetry in x/Tx
    N=tab.shape[1]; h=1/(N-1)
    x=abs(a)/1.5*(tab.shape[0]-1)
    i=np.minimum(int(x),tab.shape[0]-2);f=x-i
    y=u*(N-1);j=np.minimum(y.astype(int),N-2);v=y-j
    s0=(1-f)*tab[i,j]+f*tab[i+1,j]
    s1=(1-f)*tab[i,j+1]+f*tab[i+1,j+1]
    C0=s0[:,:2].copy(); C1=s1[:,:2].copy()
    C0[:,1]+=j*h; C1[:,1]+=(j+1)*h
    T0=s0[:,2:];T1=s1[:,2:]
    # difference form limits cancellation in derivative
    D=C1-C0
    v=v[:,None]
    C=C0+(3*v*v-2*v*v*v)*D + h*((v*v*v-2*v*v+v)*T0+(v*v*v-v*v)*T1)
    Cp=(6*v-6*v*v)*D/h+(3*v*v-4*v+1)*T0+(3*v*v-2*v)*T1
    Cpp=(6-12*v)*D/(h*h)+(6*v-4)*T0/h+(6*v-2)*T1/h
    speed=np.linalg.norm(Cp,axis=1)
    ang=np.arctan2(Cp[:,0],Cp[:,1]); k=(Cp[:,1]*Cpp[:,0]-Cp[:,0]*Cpp[:,1])/(speed*speed)
    C[:,0]*=np.sign(a);ang*=np.sign(a);k*=np.sign(a)
    return np.c_[C,ang,k],speed
def hermite_test():
    u=np.linspace(0,1,1025);rec=[]
    tables=[]
    for n in [17,33,65]:
        raw=table(n,n);v=np.linspace(0,1,n)
        data=raw.copy()
        tv=np.stack([np.sin(data[:,:,2]),np.cos(data[:,:,2])],axis=-1)
        data[:,:,1]-=v[None,:]
        data[:,:,2:]=tv
        for kind in ['half','float']:
          tables.append([n,kind,data.astype(np.float16 if kind=='half' else np.float32).astype(float)])
    for a in np.r_[rng.uniform(.01,1.5,35),np.linspace(.025,1.5,31)]:
      r,L=ref(a,u);res=[]
      for n,kind,t in tables:
        v,sp=hermite(t,a,u)
        res.append([n,kind,metrics(v,r),float(np.max(abs(sp-1))),float(np.min(sp)),float(np.max(abs(v[:,3]-r[:,3])))])
      rec.append([float(a),res])
    print(json.dumps(rec))
hermite_test()
