"""Ordinary SciPy SuperLU on five actual nonzero-trial nonsymmetric matrices."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import splu
n=1134;z=38954
p=np.fromfile('nonsym10.index.bin',dtype='<u4');r,c=p[:n+1],p[n+1:]
v=np.fromfile('nonsym10.values.bin',dtype='<f8').reshape(10,z);b=np.fromfile('nonsym10.rhs.bin',dtype='<f8').reshape(10,n)
out=[]
for a,y in zip(v,b):
    A=csr_matrix((a,c,r),shape=(n,n));C=A.tocsc()
    x=np.linspace(-1,1,n)
    assert np.max(abs(A@x-C@x))<1e-10 and np.max(abs(A.T@x-C.T@x))<1e-10
    out.append(splu(C,permc_spec='COLAMD',diag_pivot_thresh=1).solve(y))
np.asarray(out,dtype='<f8').tofile('superlu-nonsym.delta.bin')
