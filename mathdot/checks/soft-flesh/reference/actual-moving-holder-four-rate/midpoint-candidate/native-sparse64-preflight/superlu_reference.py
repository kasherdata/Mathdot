"""Ordinary offline SciPy SuperLU on exact native accepted-state tangents."""
import json, math, time, numpy as np, scipy
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import splu
from pathlib import Path
n=1134; nnz=38954; steps=120
idx=np.fromfile("tangent120.index.bin",dtype="<u4")
rp,ci=idx[:n+1],idx[n+1:]
assert len(ci)==nnz and rp[-1]==nnz and rp[0]==0
assert all(np.all(np.diff(ci[rp[i]:rp[i+1]].astype(np.int64))>0) and i in ci[rp[i]:rp[i+1]] for i in range(n))
vals=np.fromfile("tangent120.values.bin",dtype="<f8").reshape(steps,nnz)
rhs=np.fromfile("tangent120.rhs.bin",dtype="<f8").reshape(steps,n)
dense=np.fromfile("tangent120.dense.bin",dtype="<f8").reshape(steps,n)
rows=[]; output=[]
for k in range(steps):
    b=rhs[k];t=time.perf_counter()
    A=csr_matrix((vals[k],ci,rp),shape=(n,n));C=A.tocsc()
    t1=time.perf_counter();lu=splu(C,permc_spec="COLAMD",diag_pivot_thresh=1.0)
    t2=time.perf_counter();d=lu.solve(b)
    t3=time.perf_counter();r=A@d-b;rel=max(abs(r))/max(max(abs(b)),1e-12)
    assert np.all(np.isfinite(d)) and rel<=1e-8
    output.append(d)
    rows.append(dict(step=k+1,csr_csc_ms=(t1-t)*1000,factor_ms=(t2-t1)*1000,solve_ms=(t3-t2)*1000,actual_relative=float(rel),max_delta_diff=float(max(abs(d-dense[k]))),nnz_factors=int(lu.L.nnz+lu.U.nnz)))
np.asarray(output,dtype="<f8").tofile("superlu.delta.bin")
keys=["csr_csc_ms","factor_ms","solve_ms","actual_relative","max_delta_diff","nnz_factors"]
summary={k:dict(min=float(min(row[k] for row in rows)),median=float(np.median([row[k] for row in rows])),maximum=float(max(row[k] for row in rows))) for k in keys}
Path("superlu-result.json").write_text(json.dumps(dict(scope="offline sparse direct frozen tangent solves only; not full-step timings", scipy=scipy.__version__, numpy=np.__version__,rows=rows,summary=summary),indent=2)+"\n")
print(json.dumps(summary,indent=2))
