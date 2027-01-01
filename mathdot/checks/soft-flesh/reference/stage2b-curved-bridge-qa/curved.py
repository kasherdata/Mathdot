"""Analytic five-face radial chart, neutral hemisphere, no solver/native assumptions."""
import numpy as np,math,itertools as it,json
R=.065
bits=np.array(list(it.product((0,1),repeat=3)))
b2=np.array(list(it.product((0,1),repeat=2)))
def q1(bits,p):return np.prod(np.where(bits,np.array(p),1-np.array(p)),axis=1)
def integrate(n,m,a,order):
    nz=n//2; counts=[n,n,nz]; inner=a*R; step=2*inner/n
    nodes=[];ids={};cell_count=0
    def idx(i,j,k,l):
        t=(i,j,k,l)
        if t not in ids:ids[t]=len(nodes);nodes.append(t)
        return ids[t]
    def p0(i,j,k):return np.array([step*i-inner,step*j-inner,step*k])
    g,w=np.polynomial.legendre.leggauss(order);g=(g+1)*.5;w=w*.5
    grid=list(it.product(range(order),repeat=3))
    q=np.array([[g[i],g[j],g[k]] for i,j,k in grid]);ww=np.array([w[i]*w[j]*w[k] for i,j,k in grid])
    shapes=np.array([q1(bits,row) for row in q])
    mass={};support={};volume=0.; area=0.;min_det=1e99
    def accum(out,ids,values):
      for i,v in zip(ids,values):out[i]=out.get(i,0.)+v
    base_vol=step**3
    for i,j,k in it.product(range(n),range(n),range(nz)):
        cell_count+=1;c=[idx(i+x,j+y,k+z,0) for x,y,z in bits]
        volume+=base_vol;accum(mass,c,[base_vol/8]*8)
        min_det=min(min_det,base_vol)
        if k==0:
            f=[idx(i+x,j+y,k,0) for x,y in b2]
            area+=step**2;accum(support,f,[step**2/4]*4)
    tangential_grid=list(it.product(range(order),repeat=2))
    p2=np.array([[g[i],g[j]] for i,j in tangential_grid]);w2=np.array([w[i]*w[j] for i,j in tangential_grid]);s2=np.array([q1(b2,row) for row in p2])
    for axis,side in [(0,0),(0,1),(1,0),(1,1),(2,1)]:
        tang=[i for i in range(3) if i!=axis]
        fixed=counts[axis]*side
        for i,j,l in it.product(range(counts[tang[0]]),range(counts[tang[1]]),range(m)):
            cell_count+=1;origin=[0]*3;origin[axis]=fixed;origin[tang[0]]=i;origin[tang[1]]=j
            p=np.repeat(p0(*origin)[None,:],len(q),axis=0);p[:,tang[0]]+=step*q[:,0];p[:,tang[1]]+=step*q[:,1]
            rr=np.linalg.norm(p,axis=1);k=R/rr-1;ss=(l+q[:,2])/m;lam=1+ss*k
            det=lam**2*k*step**2*inner/m
            assert min(det)>0
            certificate=(1/(a*math.sqrt(3))-1)*step**2*inner/m
            min_det=min(min_det,certificate)
            C=[]
            for x,y,z in bits:
                here=origin.copy();here[tang[0]]+=x;here[tang[1]]+=y;C.append(idx(*here,l+z))
            volume+=np.dot(ww,det);accum(mass,C,shapes.T@(ww*det))
            if 2 in tang and origin[2]==0:
                other=tang[0] if tang[1]==2 else tang[1]
                p=np.repeat(p0(*origin)[None,:],len(p2),axis=0);p[:,other]+=step*p2[:,0]
                rr=np.linalg.norm(p,axis=1);k=R/rr-1;ss=(l+p2[:,1])/m;lam=1+ss*k
                da=lam*k*step*inner/m
                C=[]
                for x,s in b2:
                    here=origin.copy();here[other]+=x;C.append(idx(*here,l+s))
                area+=np.dot(w2,da);accum(support,C,s2.T@(w2*da))
    return dict(n=n,m=m,a=a,order=order,cells=cell_count,points=len(nodes),support_nodes=len(support),ratio=volume/(2*math.pi*R**3/3),area_ratio=area/(math.pi*R**2),min_mass_kg=min(mass.values())*1000,min_support_area=min(support.values()),min_det_positive_bound=min_det,mass_integral_rel=sum(mass.values())/volume-1,area_integral_rel=sum(support.values())/area-1,volume=volume,area=area)
if __name__=='__main__':
 print(json.dumps([integrate(n,m,.45,o) for n,m in ((2,1),(4,1),(4,2),(6,1),(8,1)) for o in (2,3,4,6,8)],indent=2))
