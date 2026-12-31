"""Native serialized/readback independent exact cylindrical and seam audit.
All BigInt determinants use prior exact represented source predicate."""
import os,sys,struct,json,hashlib
import numpy as np
from author_v2 import audit
ROOT=sys.argv[1];G=ROOT+'/generated';R=ROOT+'/native'
def source(path):
 with open(path,'rb') as f:
  tag,ver,vc,ic,n,bc=struct.unpack('<4sIIIII',f.read(24));assert tag==b'COLM' and ver==1 and bc==4*n
  v=np.fromfile(f,dtype='<f4',count=vc*16).reshape(vc,16);t=np.fromfile(f,dtype='<u4',count=ic).reshape(-1,3);b=np.fromfile(f,dtype='<u4',count=bc);left=np.fromfile(f,dtype='<u4',count=n+1);right=np.fromfile(f,dtype='<u4',count=n+1)
  assert not f.read()
 return v,t,b,left,right,n
def native(path):
 with open(path,'rb') as f:
  tag,ver,vc,ic=struct.unpack('<4sIII',f.read(16));assert tag==b'CNAT' and ver==1
  v=np.fromfile(f,dtype='<f4',count=vc*16).reshape(vc,16);t=np.fromfile(f,dtype='<u4',count=ic).reshape(-1,3);assert not f.read()
 return v,t[:,[0,2,1]].copy()
def sha(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def seams(data):
 rows=[]
 for k in range(4):
  v,t,b,l,r,n=data[k];w,tt,bb,ll,rr,nn=data[(k+1)%4];a=v[r];c=w[ll];assert len(a)==len(c)==n+1
  d=a[:,6:8].astype(float)-c[:,6:8].astype(float);d[:,0]-=1 if k==3 else 0
  rows.append({'seam':k,'samples':n+1,'position_exact':bool(np.array_equal(a[:,:3],c[:,:3])),'normal_exact':bool(np.array_equal(a[:,3:6],c[:,3:6])),'tangent_exact':bool(np.array_equal(a[:,8:12],c[:,8:12])),'custom_material_attrs_exact':bool(np.array_equal(a[:,12:16],c[:,12:16])),'uv_periodic_exact':bool(np.all(d==0)),'max_position_delta':float(np.max(np.linalg.norm(a[:,:3]-c[:,:3],axis=1))),'max_periodic_uv_delta':float(np.max(abs(d))),'all_source_seam_vertices_used':set(r)<=set(np.unique(t)) and set(ll)<=set(np.unique(tt))})
 return rows
def chart_gate(a):
 return a['negative']==a['zero']==a['nonmanifold']==a['internal_orient_errors']==0 and a['chi']==1 and a['components']==1 and a['directed_border'] and a['bad_links'] in (0,None) and a['strict_wedge'] and a['side_exact'] and all(a['boundary'].values())
def seam_gate(s):
 return all(all(x[k] for k in ['position_exact','normal_exact','tangent_exact','custom_material_attrs_exact','uv_periodic_exact','all_source_seam_vertices_used']) for x in s)
rows=[]
for m in range(2):
 for mode in ['fine','raw-low','repair-low','raw-high','repair-high','macro']:
  src=[source(f'{G}/{m}-{mode}-{k}.meshbin') for k in range(4)]
  ss=seams(src);assert seam_gate(ss)
  for layout in ['seg','joined']:
   for comp in (False,True):
    data=[];records=[];suffix='-compressed' if comp else ''
    for k,(v,t,b,l,r,n) in enumerate(src):
     p,it=native(f'{R}/{m}-{mode}-{layout}{suffix}.res.chart{k}.readback')
     assert np.array_equal(t,it) and len(p)==len(v)
     data.append((p,it,b,l,r,n))
     # Native readback topology preserved exactly. Independently rerun actual
     # links for both repaired modes, all layouts/compression.
     a=audit((p,it,b),k,n,mode.startswith('repair'))
     record={'chart':k,'audit':a,'source_indices_exact':True,'source_positions_exact':bool(np.array_equal(p[:,:3],v[:,:3])),'source_border_xyz_exact':bool(np.array_equal(p[b,:3],v[b,:3])),'source_custom_exact':bool(np.array_equal(p[:,12:16],v[:,12:16])),'source_uv_exact':bool(np.array_equal(p[:,6:8],v[:,6:8])),'author_index_sha256':sha(it),'native_position_sha256':sha(p[:,:3]),'native_attrs_sha256':sha(p[:,3:]),'max_position_delta':float(np.max(np.linalg.norm(p[:,:3]-v[:,:3],axis=1)))}
     records.append(record)
    ss=seams(data);gate=all(chart_gate(x['audit']) for x in records) and seam_gate(ss);strict=gate and all(x['source_positions_exact'] and x['source_border_xyz_exact'] and x['source_custom_exact'] and x['source_uv_exact'] for x in records)
    row={'motif':m,'mode':mode,'layout':layout,'compressed':comp,'source_seams':seams(src),'native_seams':ss,'records':records,'cylindrical_and_seam_gate':gate,'strict_source_gate':strict};rows.append(row)
    print(m,mode,layout,comp,'geom',gate,'strict',strict,'bad',sum(x['audit']['negative']+x['audit']['zero'] for x in records),'max seam',max(x['max_position_delta'] for x in ss),'seam exact',seam_gate(ss),'attrs',[(x['position_exact'],x['normal_exact'],x['tangent_exact'],x['uv_periodic_exact'],x['custom_material_attrs_exact']) for x in ss],flush=True)
json.dump(rows,open(ROOT+'/native-audit.json','w'),indent=2)
assert all(x['strict_source_gate'] for x in rows if x['mode'].startswith('repair') and not x['compressed'])
