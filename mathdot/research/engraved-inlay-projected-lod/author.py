"""Original virtual ornamental steel/gold relief; no external artwork."""
import numpy as np
from pathlib import Path
ROOT=Path(__file__).parent
K=.045
def macro(x,y):return .09-K*(x*x+y*y)
def field(x,y):
 r=np.sqrt(x*x+y*y);t=np.arctan2(y,x);q=np.maximum(np.abs(x),np.abs(y))
 # Eight petal engraved ribbons, nested ring filigree, woven edge notches and stamped fine hatch.
 f=np.minimum(abs(r-(.36+.12*np.cos(8*t))),abs(r-(.60+.045*np.cos(16*t))))
 f=np.minimum(f,abs(r-.16));f=np.minimum(f,abs(r-.202))
 f=np.minimum(f,abs(q-(.80+.025*np.cos(25*(x+y)))))
 f=np.minimum(f,abs(q-.88))
 # Angular stipple only in medial band; no discontinuous height at the seam.
 f=np.minimum(f,np.maximum(abs(np.sin(24*t))*.052,abs(r-.705)-.012))
 return f
def shape(f):
 # Inlay sunk .0035; flank V groove .012 deep; top returns to macro beyond support.
 return np.interp(f,[0,.009,.014,.021,.031],[.001,.001,-.012,-.004,0])
def inside(x,y):return np.maximum(abs(x)-.83,0)**2+np.maximum(abs(y)-.83,0)**2<=.17**2
def build(n,a):
 x=np.linspace(-1,1,n+1);X,Y=np.meshgrid(x,x);z=macro(X,Y)+a*shape(field(X,Y));dy,dx=np.gradient(z,2/n,2/n);norm=np.stack((-dx,-dy,np.ones_like(z)),-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
 vs=np.concatenate((np.stack((X,Y,z),-1),norm),-1).reshape(-1,6);v=np.arange((n+1)**2).reshape(n+1,n+1)
 idx=np.stack((np.stack((v[:-1,:-1],v[:-1,1:],v[1:,1:]),-1),np.stack((v[:-1,:-1],v[1:,1:],v[1:,:-1]),-1)),-2).reshape(-1,3)
 idx=idx[inside(vs[idx,0],vs[idx,1]).all(1)]
 return vs[idx].astype(np.float32),np.zeros(len(idx),np.int32)
def generate():
 meshes=[build(96,0),build(256,1),build(512,1)]
 return meshes,{'macro_triangles':len(meshes[0][0]),'mid_triangles':len(meshes[1][0]),'fine_triangles':len(meshes[2][0]),'nominal_max_abs_profile':.012,'nominal_range':[-.012,.001],'width':2,'fine_grid':512,'mid_grid':256,'macro_grid':96,'geometry_scope':'continuous single-valued displacement, explicit authored dark steel/gold inlay motif'}
