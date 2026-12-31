"""Calculated authored wetline geometry/tessellation error, not measured tear anatomy.
Uses same parametric strip as renderer; evaluate independent dense off-grid points.
"""
import numpy as np,math
PI=math.pi;R=.0125
def globe_z(x,y):return math.sqrt(max(.000001**2,R*R-x*x-y*y))
def aperture(phi):
 c=math.cos(phi);s=math.sin(phi);return np.array([.0116*c,(.00465 if s>=0 else .00365)*s*(.88+.12*(1-c*c))+.00044*c])
def normal2(phi):
 p=aperture(phi+.0001)-aperture(phi-.0001);n=np.array([p[1],-p[0]]);return n/max(np.linalg.norm(n),1e-12)
def patch_at(phi,u):
 p=aperture(phi);outer=np.array([.024*math.cos(phi),.018*math.sin(phi)+.00055*math.cos(phi)])
 q=(1-u)*p+u*outer;x,y=q;z0=globe_z(*p)+.00014
 zouter=.0078+.0017*math.exp(-((y+.004)/.010)**2)+.0009*math.sin(phi)**2
 z=(1-u)*z0+u*zouter
 lift=(.00062 if math.sin(phi)>0 else .00052)*math.exp(-((u-.12)/.10)**2);crease=(-.00023 if math.sin(phi)>0 else -.00010)*math.exp(-((u-.34)/.045)**2)
 z+=lift*(1-math.exp(-u/.028))+crease
 if x*x+y*y<R*R:z=max(z,globe_z(x,y)+.00011)
 z+=.000015*math.sin(1250*x+318*y)*math.sin(1400*y-102*x)*min(u*6,1)
 return np.array([x,y,z])
def point(t,q,side=0):
 phi=PI+.15+(PI-.30)*t;p=aperture(phi);n=normal2(phi);taper=.58+.42*math.sin(PI*t)**.7;width=.00048*taper
 outer=patch_at(phi,.022);inward=p-n*width*.78;inner=np.r_[inward,globe_z(*inward)+.000025]
 xy=(1-q)*outer[:2]+q*inner[:2];z=(1-q)*outer[2]+q*inner[2];g=globe_z(*xy)+.000012
 if side==0:z=max(g+.000010,z+.000026+.000080*taper*math.sin(PI*q)**2)
 elif side==1:z=min(g-.000045,z-.000065)
 else:z=max(g,z-.000014)
 return np.r_[xy,z]
def normal(t,q):
 h=2e-5
 a=point(min(1,t+h),q)-point(max(0,t-h),q);b=point(t,min(1,q+h))-point(t,max(0,q-h));n=np.cross(a,b);return n/np.linalg.norm(n)
def test(n,m,tt,qq,P,N):
 grid=np.array([[point(t,q) for q in np.linspace(0,1,m+1)] for t in np.linspace(0,1,n+1)])
 I=np.minimum(n-1,np.floor(tt*n).astype(int));J=np.minimum(m-1,np.floor(qq*m).astype(int));a=tt*n-I;b=qq*m-J
 A=grid[I,J];B=grid[I+1,J];C=grid[I+1,J+1];D=grid[I,J+1]
 # Two possible triangle diagonals, both evaluated; do not assume Blender triangulator.
 d0=np.where((a>=b)[:,None],A*(1-a[:,None])+B*(a-b)[:,None]+C*b[:,None],A*(1-b[:,None])+C*a[:,None]+D*(b-a)[:,None])
 d1=np.where((a+b<=1)[:,None],A*(1-a-b)[:,None]+B*a[:,None]+D*b[:,None],B*(1-b)[:,None]+C*(a+b-1)[:,None]+D*(1-a)[:,None])
 n0=np.where((a>=b)[:,None],np.cross(B-A,C-A),np.cross(C-A,D-A));n1=np.where((a+b<=1)[:,None],np.cross(B-A,D-A),np.cross(C-B,D-B))
 def nang(x):
  x=x/np.maximum(np.linalg.norm(x,axis=1)[:,None],1e-20);return np.degrees(np.arccos(np.clip(abs(np.sum(x*N,axis=1)),-1,1)))
 e=np.maximum(np.linalg.norm(P-d0,axis=1),np.linalg.norm(P-d1,axis=1))*1e6;a1=np.maximum(nang(n0),nang(n1))
 print('TESSELLATION',n,m,'verts',2*(n+1)*(m+1),'approx triangles',4*n*m+4*n+4*m,'pos um p95/max',np.quantile(e,.95),np.max(e),'flat facet angular error p95/max',np.quantile(a1,.95),np.max(a1))
if __name__=='__main__':
 rng=np.random.default_rng(6480);tt=rng.uniform(0,1,8000);qq=rng.uniform(0,1,8000)
 P=np.array([point(t,q) for t,q in zip(tt,qq)]);N=np.array([normal(t,q) for t,q in zip(tt,qq)])
 B=np.array([point(t,q,1) for t,q in zip(tt,qq)])
 thick=(P[:,2]-B[:,2])*1000
 S=np.array([point(t,q,2) for t,q in zip(tt,qq)]);relief=(P[:,2]-S[:,2])*1000
 print('EXPOSED top minus authored support mm',relief.min(),np.median(relief),relief.max())
 width=np.array([np.linalg.norm(point(t,0)[:2]-point(t,1)[:2])*1000 for t in np.linspace(0,1,401)])
 print('AUTHORED thickness_mm min/median/max',thick.min(),np.median(thick),thick.max(),'xy footprint_width_mm',width.min(),np.median(width),width.max())
 print('PIXEL FOOTPRINT front 33mm/320 projected XY width pixels approx',width.min()/.103125,width.max()/.103125)
 for n,m in [(160,12),(80,6),(40,4)]:test(n,m,tt,qq,P,N)
