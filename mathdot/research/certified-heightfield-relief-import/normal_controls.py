"""Additional normal/heightfield controls. Run python normal_controls.py <witness dir>.
The main script certifies vertical error; this measures separate geometric-normal error.
"""
import sys,json,runpy,math
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]);sys.argv=['relief.py','library',str(P)]
g=runpy.run_path(str(Path(__file__).with_name('relief.py')))
N=g['N'];fixture=g['fixture'];uniform=g['uniform'];adaptive=g['adaptive'];normal_at=g['normal_at']
native=json.loads((P/'native.json').read_text())
rng=np.random.default_rng(7721);weights=rng.dirichlet(np.ones(3),size=32)
def normal_error(H,V,I):
 U=V[I].copy();U[:,:,:2]/=N
 cross=np.cross(U[:,1]-U[:,0],U[:,2]-U[:,0]);cross[cross[:,2]<0]*=-1
 lengths=np.linalg.norm(cross,axis=-1);valid=(lengths>1e-16)&(cross[:,2]>1e-16)
 if not valid.any():return {'refused':True}
 norm=cross[valid]/lengths[valid,None];loc=np.einsum('ka,tad->tkd',weights,V[I[valid]])
 true=normal_at(H,loc[:,:,0],loc[:,:,1]);ang=np.degrees(np.arccos(np.clip(np.einsum('tki,ti->tk',true,norm),-1,1)))
 projected_area=cross[valid,2]/2;w=np.repeat(projected_area/len(weights),len(weights));x=ang.ravel();order=np.argsort(x);acc=np.cumsum(w[order])/w.sum()
 return {'mean_deg_projected':float(np.sum(x*w)/w.sum()),'p99_deg_projected':float(x[order[np.searchsorted(acc,.99)]]),'max_deg':float(np.max(x)),'samples':len(x),'zero_projected_triangles':int((~valid).sum())}
res={}
for k in g['KINDS']:
 H=fixture(k);d={};V,I=uniform(H,1);d['full']=normal_error(H,V,I)
 Q=np.array(native[k]['vertices'])*np.array([N,N,1])
 for j,v in enumerate(native[k]['lods']):d['native-'+str(j)]=normal_error(H,Q,np.array(v['indices']).reshape(-1,3))
 for mm in (1,2,4):
  for locked in (True,False):
   V,I,_=adaptive(H,mm/1000,locked);d['adapt-'+str(mm)+'-'+str(int(locked))]=normal_error(H,V,I)
 mix=np.max(abs(H[:-1,:-1]+H[1:,1:]-H[1:,:-1]-H[:-1,1:]));d['reference_dense_halfstep_height_error_bound_mm']=float(1000*mix/16)
 d['uniform_refinement']={str(mm):{'subdivisions_each_texel':max(1,math.ceil(math.sqrt(mix/(4*mm/1000)))),'triangles':2*N*N*max(1,math.ceil(math.sqrt(mix/(4*mm/1000))))**2} for mm in (1,2,4)}
 res[k]=d
 (P/(k+'-normal.json')).write_text(json.dumps(d,indent=2,allow_nan=False))
 print(k, d['full'],d['adapt-2-1'],flush=True)
(P/'normal-results.json').write_text(json.dumps(res,indent=2,allow_nan=False))
