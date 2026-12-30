"""Recreate hardware resources from exact previous witness. Usage:
python prepare.py <directory containing archived relief.py/native.json/*-result.json> <output dir>
No GPU; previous native triangles retained, compaction only; all geometry readback gates checked.
"""
import json,runpy,sys,hashlib
from pathlib import Path
import numpy as np
old=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
sys.argv=['relief.py','library',str(old)]
g=runpy.run_path(str(old/'relief.py'))
N=g['N'];native=json.loads((old/'native.json').read_text())
cases={'wave1':('wave',1,0),'wave2':('wave',2,1),'wave4':('wave',4,1),'pit1':('pit',1,1),'pit2':('pit',2,1),'pit4':('pit',4,2)}
data={'meshes':{},'heightmaps':{},'cases':{},'source_commit':'6e7f8ba316e93608ecd6f7848ad75d9c81ed8400'}
def pack(name,H,V,I,expected,require_mm=None,plane=False):
 if name in data['meshes']:return
 used,inv=np.unique(I.ravel(),return_inverse=True);V=V[used];I=inv.reshape(-1,3)
 # Original source axes (x,y,h) -> Godot (x,h,-y), clockwise front faces.
 pp=np.stack((V[:,0]/N,V[:,2],-V[:,1]/N),-1).astype(np.float32)
 rn=g['normal_at'](H,V[:,0],V[:,1]);pn=np.stack((rn[:,0],rn[:,2],-rn[:,1]),-1).astype(np.float32)
 uv=(V[:,:2]/N).astype(np.float32)
 # To match native forward front orientation, force positive source projected area then reverse.
 v=V[I];sg=(v[:,1,0]-v[:,0,0])*(v[:,2,1]-v[:,0,1])-(v[:,1,1]-v[:,0,1])*(v[:,2,0]-v[:,0,0]);assert (sg!=0).all()
 I[sg<0]=I[sg<0][:,[0,2,1]];I=I[:,[0,2,1]]
 assert len(I)==expected
 if not plane:
  exact=np.stack((pp[:,0]*N,-pp[:,2]*N,pp[:,1]),-1).astype(float);e=max(g['err'](H,exact[t]) for t in I)
  if require_mm is not None:assert e*1000<=require_mm
 else:e=None
 data['meshes'][name]={'p':pp.tolist(),'n':pn.tolist(),'uv':uv.tolist(),'i':I.ravel().tolist(),'vertices':len(V),'triangles':len(I),'post_f32_height_mm':1000*e if e is not None else None}
for a in ['wave','pit']:
 H=g['fixture'](a);V,I=g['uniform'](H,1);pack(a+'-full',H,V,I,2048)
 # Flat proxy at maximum authored height so POM can travel downward. Distinct visual comparator.
 p=np.full_like(H,float(H.max()));V,I=g['uniform'](p,N);pack(a+'-plane',H,V,I,2,plane=True)
 data['heightmaps'][a]={'size':N+1,'values':H.astype(np.float32).ravel().tolist(),'min':float(H.min()),'max':float(H.max())}
for case,(a,mm,j) in cases.items():
 H=g['fixture'](a);prior=json.loads((old/(a+'-result.json')).read_text());q=prior['adapt-'+str(mm)+'-1'];assert q['qualified'];V,I,ex=g['adaptive'](H,mm/1000,True);assert ex['refused_cells']==0
 ad=a+'-adaptive-'+str(mm);pack(ad,H,V,I,q['triangles'],mm)
 na=a+'-native-'+str(j);r=prior['native-'+str(j)];assert r['height_error_mm']<=mm
 V=np.array(native[a]['vertices'])*np.array([N,N,1]);I=np.array(native[a]['lods'][j]['indices']).reshape(-1,3);pack(na,H,V,I,r['triangles'],mm)
 data['cases'][case]={'asset':a,'tolerance_mm':mm,'full':a+'-full','adaptive':ad,'native':na,'normal':a+'-plane','pom':a+'-plane','native_triangles':r['triangles'],'adaptive_triangles':q['triangles']}
(out/'fixture_source.json').write_text(json.dumps(data,separators=(',',':')))
manifest={'source_commit':data['source_commit'],'cases':data['cases'],'meshes':{k:{p:v[p] for p in ['vertices','triangles','post_f32_height_mm']} for k,v in data['meshes'].items()},'heightmaps':{k:{p:v[p] for p in ['size','min','max']} for k,v in data['heightmaps'].items()},'raw_source_sha256':hashlib.sha256((out/'fixture_source.json').read_bytes()).hexdigest()}
(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(manifest,indent=2))
