from q2_equal_arc import mesh,R,bits,dat,basis
import numpy as np,itertools as it,math,json
n=4;m=1;a=.45;A=a*R;V,C=mesh(n,m,a);P=V[C]
vol={}
for order in (3,4,6):
 g,w=np.polynomial.legendre.leggauss(order);g=(g+1)/2;w=w/2
 vv=np.zeros(len(C))
 for ijk in it.product(range(order),repeat=3):
  _,d=dat([g[j] for j in ijk]);J=np.linalg.det(np.einsum('cni,nj->cij',P,d));vv+=np.prod([w[j] for j in ijk])*J
 vol[order]=vv
# patch test a fixed arbitrary affine field evaluated using actual Q2 map
Amap=np.array([[.12,.13,-.07],[-.08,-.03,.05],[.11,-.04,.09]])
bmap=np.array([.003,.002,.001])
U=P@Amap.T+bmap
perr=gerr=0.;jmin=1e99
for q in it.product(np.linspace(0,1,7),repeat=3):
 sh,d=dat(q);X=np.einsum('cni,n->ci',P,sh);u=np.einsum('cni,n->ci',U,sh);J=np.einsum('cni,nj->cij',P,d);du=np.einsum('cni,nj->cij',U,d)
 perr=max(perr,float(np.max(np.abs(u-(X@Amap.T+bmap)))))
 gerr=max(gerr,float(np.max(np.abs(du@np.linalg.inv(J)-Amap))))
 jmin=min(jmin,float(np.linalg.det(J).min()))
# Outer surface fit to the original RINGS16 AROUND48 nodes via nominal ray chart.
def outer_node(i,j,k):
 p=np.array([A*(i/n-1),A*(j/n-1),A*k/n]) # nz=1,n=2
 direction=p/np.linalg.norm(p)
 if k==0 and i in (0,2*n) and j%2:
  u=p.copy();v=p.copy();u[1]-=A/n;v[1]+=A/n
  direction=u/np.linalg.norm(u)+v/np.linalg.norm(v);direction/=np.linalg.norm(direction)
 elif k==0 and j in (0,2*n) and i%2:
  u=p.copy();v=p.copy();u[0]-=A/n;v[0]+=A/n
  direction=u/np.linalg.norm(u)+v/np.linalg.norm(v);direction/=np.linalg.norm(direction)
 return R*direction
orig=[[0.,0.,R]]
for i in range(1,17):
 th=i*math.pi/32
 for j in range(48):
  ph=2*math.pi*j/48
  orig.append([R*math.sin(th)*math.cos(ph),R*math.sin(th)*math.sin(ph),0. if i==16 else R*math.cos(th)])
err=[];rad=[];outer_err=[]
for v in np.array(orig):
 idx=int(np.argmax(np.abs(v)));side=int(v[idx]>=0);p=A*v/max(np.abs(v));tang=[j for j in range(3) if j!=idx]
 coord=[(p[t]+A)/(2*A)*n if t!=2 else p[t]/A*(n//2) for t in tang];counts=[n if t!=2 else n//2 for t in tang]
 ij=[min(c-1,max(0,math.floor(q))) for q,c in zip(coord,counts)];uv=[min(1,max(0,x-j)) for x,j in zip(coord,ij)]
 X=np.zeros(3)
 for x,y in it.product(range(3),repeat=2):
  k=[0]*3;k[idx]=(2*n if idx!=2 else n)*side;k[tang[0]]=2*ij[0]+x;k[tang[1]]=2*ij[1]+y
  X+=basis(uv[0])[x]*basis(uv[1])[y]*outer_node(*k)
 err.append(float(np.linalg.norm(X-v)));rad.append(float(np.linalg.norm(X)-R))
# geometry comparison after ignoring ray chart tangential mismatch: closest radial error only
print(json.dumps(dict(max_cell_vol_rel_gl4=float(np.max(np.abs(vol[4]/vol[3]-1))),max_cell_vol_rel_gl6=float(np.max(np.abs(vol[6]/vol[3]-1))),affine_position_max_m=perr,affine_gradient_max=gerr,det_sample_min=jmin,surface_vertices=len(err),nominal_ray_map_max_deviation_m=max(err),nominal_ray_map_rms_deviation_m=float(np.sqrt(np.mean(np.array(err)**2))),surface_radial_max_m=max(rad),surface_radial_min_m=min(rad)),indent=2))
