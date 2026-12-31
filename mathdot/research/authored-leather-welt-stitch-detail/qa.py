"""Independent authored seam metric/placement QA, no simulation or native LOD claim."""
import numpy as np
from scipy.spatial import cKDTree
from design import *
def J(uv):
 u,v=uv;h=1e-5
 return np.column_stack([(panel(u+h,v)-panel(u-h,v))/(2*h),(panel(u,v+h)-panel(u,v-h))/(2*h)])
def run():
 w,s,st,Lw,Ls,pitch=setup();P=np.array([panel(*p) for p in w]);T=cKDTree(P)
 lengths=[];arch=[];tips=[];clear=[];rad=[];lows=[];highs=[]
 for uv,r,hl in st:
  base=np.array([panel(*p) for p in uv]);actual=np.array([panel(*p)+normal(*p)*h for p,h in zip(uv,hl)])
  lengths.append(np.linalg.norm(np.diff(base,axis=0),axis=1).sum());arch.append(np.linalg.norm(np.diff(actual,axis=0),axis=1).sum())
  tips.append(base[len(base)//2]);clear.extend(T.query(base)[0]);rad.append(r);lows.extend(hl-r);highs.extend(hl+r)
 # Adjacent stitch center physical chord, not exact arc
 A=np.array(tips);d=np.linalg.norm(np.roll(A,-1,axis=0)-A,axis=1)
 print('WELT+STITCH',len(st),'arclength pitch mm',pitch*1000,'center chord mm min/median/max',*(np.array([d.min(),np.median(d),d.max()])*1000))
 print('STITCH length mm base min/median/max',*(np.array([min(lengths),np.median(lengths),max(lengths)])*1000),'arch median',np.median(arch)*1000)
 print('radius mm range',min(rad)*1000,max(rad)*1000,'endpoint support extent min',min(lows)*1000,'max height',max(highs)*1000,'nearest welt path sampled mm',min(clear)*1000,'combined radius max mm',(max(rad)+.0023)*1000)
 # Verify local metric approximation around authored paths, against directly evaluated curved panel chord.
 rng=np.random.default_rng(321);errs=[[],[]];rat=[];count=0
 for i in range(12000):
  k=rng.integers(len(w)) if i%2 else rng.integers(len(s));uv=(w if i%2 else s)[k];M=J(uv);d=rng.normal(size=2);d=d/np.linalg.norm(M@d)*rng.uniform(.0001,.0027)
  q=uv+d
  if np.any(q<0) or np.any(q>1):continue
  actual=np.linalg.norm(panel(*q)-panel(*uv));const=np.linalg.norm(d*[SX,SY]);metric=np.linalg.norm(M@d)
  errs[0].append(abs(const-actual)*1000);errs[1].append(abs(metric-actual)*1000);rat.append(np.linalg.svd(M,compute_uv=False)[-1]);count+=1
 print('METRIC heldout',count,'constant / local abs width error mm median p95 max')
 for a in errs:print(np.quantile(a,[.5,.95,1]))
 print('MIN local singular value range m/UV',min(rat),max(rat))
 # Physical footprint scale and geometry count; not a rendering guarantee.
 for span in [.34,.105]:
  px=span/384;print('ORTHO span m',span,'thread diameter pixels range',2*min(rad)/px,2*max(rad)/px,'welt diameter px',.0046/px,'pitch px',pitch/px)
if __name__=='__main__':run()
