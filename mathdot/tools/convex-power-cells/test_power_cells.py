import json,time,tempfile,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from power_cells import solve, Rejected
def make(vertices,sites,f):
 v=np.asarray(vertices,float);h=ConvexHull(v);tri=[]
 for s,eq in zip(h.simplices,h.equations):
    a,b,c=v[s]
    if np.dot(np.cross(b-a,c-a),eq[:3])<0:s=s[[0,2,1]]
    tri.append(s.tolist())
 return {"vertices":v.tolist(),"triangles":tri,"sites":np.asarray(sites).tolist(),"fractions":list(f)}
cube=np.array([[x,y,z] for x in (0,1) for y in (0,1) for z in (0,1)],float)
rng=np.random.default_rng(233)
results=[]
def check(doc,**kwargs):
 a=time.perf_counter();r=solve(doc,**kwargs);elapsed=time.perf_counter()-a
 q=solve(doc,**kwargs);assert r==q
 assert abs(sum(c["actual_fraction"] for c in r["cells"])-1)<1e-7
 assert max(abs(c["actual_fraction"]/c["target_fraction"]-1) for c in r["cells"])<=kwargs.get('max_relative_error',.02)+1e-10
 assert all(c['compactness']>=kwargs.get('min_compactness',.03) for c in r['cells'])
 # Independently test every output cell geometric volume and directional halfspace query.
 o=np.array(r['normalization_origin']);s=r['normalization_scale'];p=(np.array(doc['sites'])-o)/s;w=np.array(r['weights_normalized'])
 h=ConvexHull(np.array(doc['vertices']))
 for c in r['cells']:
   v=np.array(c['vertices']);assert abs(ConvexHull(v).volume/h.volume-c['actual_fraction'])<1e-8
   x=(v-o)/s;cost=((x[:,None,:]-p)**2).sum(2)-w;assert np.max(cost[:,c['id']]-cost.min(axis=1))<1e-8
 return dict(elapsed=elapsed,err=r['max_relative_error'],ordinary=r['ordinary_max_relative_error'],min_compactness=min(c['compactness'] for c in r['cells']),iterations=r['iterations'])
def reject(doc,**kwargs):
 try:solve(doc,**kwargs)
 except (Rejected,ValueError,TypeError) as e:return str(e)
 raise AssertionError("expected reject")
for n in (4,8,16,24):
 for i in range(2):
   p=rng.uniform(.08,.92,(n,3));f=.4+np.linalg.norm(p-[0,.5,.5],axis=1);f/=f.sum()
   doc=make(cube,p,f)
   r=check(doc,max_relative_error=.002);results.append(dict(test='ordinary',n=n,rep=i,**r))
tet=np.array([[0,0,0],[1,0,0],[0,1,0],[0,0,1]])
p=np.array([[.1,.1,.1],[.5,.1,.1],[.1,.5,.1],[.1,.1,.5]])
results.append(dict(test='tetrahedron',**check(make(tet,p,[.1,.3,.3,.3]),max_relative_error=.002)))
doc=make(cube,[[.25,.5,.5],[.75,.5,.5]],[.25,.75])
r=check(doc,max_relative_error=.002);results.append(dict(test='analytic-two-cell',**r))
x=solve(doc,max_relative_error=.002);assert abs(max(v[0] for v in x['cells'][0]['vertices'])-.25)<1e-7
for n in (8,16):
 p=rng.uniform(.05,.95,(n,3));f=np.r_[.98,np.ones(n-1)*.02/(n-1)]
 results.append(dict(test='skew-reject',n=n,reason=reject(make(cube,p,f),min_compactness=.08,max_relative_error=.002)))
bad=[]
import copy
d=copy.deepcopy(doc);d['sites'][1]=d['sites'][0];bad.append(d)
d=copy.deepcopy(doc);d['sites'][1]=[2,.5,.5];bad.append(d)
d=copy.deepcopy(doc);d['fractions']=[.2,.2];bad.append(d)
d=copy.deepcopy(doc);d['fractions']=[0,1];bad.append(d)
d=copy.deepcopy(doc);d['triangles'].pop();bad.append(d)
d=copy.deepcopy(doc);d['triangles'][0][0]=999;bad.append(d)
d=copy.deepcopy(doc);d['triangles'][0].reverse();bad.append(d)
d=copy.deepcopy(doc);d['vertices'][0]=[.5,.5,.5];bad.append(d)
d=copy.deepcopy(doc);d['sites'][0][0]=float('nan');bad.append(d)
d=copy.deepcopy(doc);d['vertices']=(np.array(d['vertices'])+1e9).tolist();d['sites']=(np.array(d['sites'])+1e9).tolist();bad.append(d)
for i,d in enumerate(bad):results.append(dict(test='malformed-reject',i=i,reason=reject(d)))
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'bad.json').write_text(json.dumps(bad[2]));(p/'good.json').write_text(json.dumps(doc))
 cmd=[sys.executable,'power_cells.py']
 assert subprocess.run(cmd+[str(p/'bad.json'),str(p/'out.json')],capture_output=True).returncode==2 and not (p/'out.json').exists()
 assert subprocess.run(cmd+[str(p/'good.json'),str(p/'out.json')],capture_output=True).returncode==0
 old=(p/'out.json').read_bytes()
 assert subprocess.run(cmd+[str(p/'good.json'),str(p/'out.json')],capture_output=True).returncode==2 and (p/'out.json').read_bytes()==old
 results.append(dict(test='cli-no-partial-or-overwrite',status='pass'))
 # CLI JSON types must not be silently coerced. Programmatic solver input behavior is unchanged.
 controls=[]
 for field, row, col, value in (
    ('vertices',0,0,False),('sites',0,0,'0.25'),('fractions',0,None,'0.25'),
    ('vertices',0,0,'0'),('sites',0,0,True),('fractions',0,None,True),
    ('sites',0,0,float('inf')),('vertices',0,0,10**400)):
   d=copy.deepcopy(doc)
   if col is None:d[field][row]=value
   else:d[field][row][col]=value
   inp=p/'schema_bad.json'; dst=p/'schema_bad_output.json';inp.write_text(json.dumps(d))
   run=subprocess.run(cmd+[str(inp),str(dst)],capture_output=True)
   assert run.returncode==2 and not dst.exists(),(field,value,run.stderr)
   controls.append(field)
 results.append(dict(test='cli-strict-json-number-types',cases=len(controls),status='pass'))
print(json.dumps(results,indent=2))
