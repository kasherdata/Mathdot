from response import *
def gridcheck():
 for kind in ['ear','flat_thin','wax']:
  refs=[]
  for h,step in [(.4,2),(.2,4)]:
   sc=domain(kind,h);p=ports(sc,step)
   print('grid',kind,h,sc['N'],p['M'],flush=True)
   cases={}
   for case in ['front','back','pattern']:
    L,q,I=grouped(sc,p,case);u,it=full(sc,q,1e-10);a=projected(sc,p,u)
    X=np.zeros(tuple(p['shape'])+(3,));X[tuple(p['ij'].T)]=a;cases[case]=(X,q)
   refs.append(cases)
  for case in ['front','back','pattern']:
   A=refs[0][case][0];B=refs[1][case][0];print('grid convergence',kind,case,'total L2',err(A,B),'side L2',[err(A[i],B[i]) for i in range(2)],'integrated exit ratio',A.sum((0,1,2))/B.sum((0,1,2)),flush=True)
if __name__=='__main__':gridcheck()
