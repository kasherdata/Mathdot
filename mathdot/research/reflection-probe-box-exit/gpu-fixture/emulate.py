import json, numpy as np
from math import atan2
rows=json.load(open('fixture.json'))['rows']
f=np.float32;mx=0;count=[0,0];errors=[]
for i,row in enumerate(rows):
 e,p,o=[np.asarray(row['input'][j:j+3],dtype=f) for j in [0,4,8]]
 for j in range(2):
  r=np.asarray(row['directions'][j*4:j*4+3],dtype=np.uint32).view(f)
  want=row['expected'][j]
  valid=all(e>0) and all(abs(p)<=e) and all(abs(o)<e) and any(r!=0)
  if valid:
   candidates=[(f((f(e[k] if r[k]>0 else -e[k])-p[k])/r[k]),k) for k in range(3) if r[k]!=0]
   t,k=min(candidates)
   q=np.asarray(r.astype('float64')*float(t)+(p-o).astype('float64'),dtype=f)
   q[k]=f((e[k] if r[k]>0 else -e[k])-o[k])
   valid=all(np.isfinite(q)) and sum(abs(q))>0
  count[int(valid)]+=1
  if valid != (want is not None):errors.append(('status',i,j));continue
  if valid:
   q=q/f(np.sqrt(np.dot(q,q)))
   ref=np.array(want);err=atan2(np.linalg.norm(np.cross(q,ref)),np.dot(q,ref));mx=max(mx,err)
   if err>=2e-5:errors.append(('angle',i,j,err))
print('CPU emulator counts',count,'max_angle',mx,'failures',len(errors))
assert not errors
