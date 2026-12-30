import json, math, sys
def add(a,b): return [x+y for x,y in zip(a,b)]
def sub(a,b): return [x-y for x,y in zip(a,b)]
def mul(a,s): return [x*s for x in a]
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def norm(a): return math.sqrt(dot(a,a))
def unit(a):
 n=norm(a)
 return mul(a,1/n) if n>1e-15 else [0,0,0]
def angle(a,b):
 aa,bb=unit(a),unit(b)
 return math.degrees(math.atan2(norm(cross(aa,bb)),dot(aa,bb))) if norm(aa)>0 and norm(bb)>0 else 180.0
def mean(P): return [sum(p[i] for p in P)/len(P) for i in range(3)]
def ideal(q,h,r): return unit([q[0]/(r*r),q[1]/(h*h),q[2]/(r*r)])
def report(d):
 m=d['mesh'];V=m['V'];N=m['N'];I=m['I'];T=m['T'];UV=m['UV'];k=d['kind'];h=d['height'] if k!='full' else d['height']/2;r=d['radius'];cap_ids=set();side_ids=set()
 stats={s:{'triangles':0,'area':0,'vertex_error_max':0,'centroid_error_max':0,'centroid_error_gt_1':0,'centroid_error_gt_15':0,'centroid_error_gt_45':0,'outward_opposed_centroids':0,'vertex_negative_y_triangles':0,'weighted_square_error':0,'tangent_normal_dot_max':0,'corrected_tangent_normal_dot_max':0,'uv_zero_area':0} for s in ['cap','side']}
 deg=0
 for j in range(0,len(I),3):
  ids=I[j:j+3];p=[V[i] for i in ids];ns=[N[i] for i in ids]
  geom=cross(sub(p[2],p[0]),sub(p[1],p[0]));area=norm(geom)/2
  if area<=1e-10: deg+=1;continue
  cap=False
  if k=='hemi': cap=all(abs(x[1])<=1e-6*max(1,h) for x in p)
  elif k=='cylinder': cap=all(abs(x[1]-h/2)<=1e-6 for x in p) or all(abs(x[1]+h/2)<=1e-6 for x in p)
  if cap:
   expected=[[0,-1 if k=='hemi' or p[0][1]<0 else 1,0]]*3;cap_ids.update(ids)
  else:
   side_ids.update(ids)
   if k=='cylinder': expected=[unit([q[0],.3*math.hypot(q[0],q[2]),q[2]]) for q in p]
   else: expected=[ideal(q,h,r) for q in p]
  ref=unit(mean(expected));obs=unit(mean(ns));e=angle(obs,ref);z=stats['cap' if cap else 'side'];z['triangles']+=1;z['area']+=area;z['vertex_error_max']=max(z['vertex_error_max'],max(angle(a,b) for a,b in zip(ns,expected)));z['centroid_error_max']=max(z['centroid_error_max'],e);z['centroid_error_gt_1']+=e>1;z['centroid_error_gt_15']+=e>15;z['centroid_error_gt_45']+=e>45;z['outward_opposed_centroids']+=dot(obs,geom)<0;z['vertex_negative_y_triangles']+=any(n[1]<-1e-4 for n in ns);z['weighted_square_error']+=area*e*e
  u=[UV[i] for i in ids];du=sub(u[1],u[0]);dv=sub(u[2],u[0]);z['uv_zero_area']+=abs(du[0]*dv[1]-du[1]*dv[0])<1e-12
  for idx,n,nn in zip(ids,ns,expected):
   t=unit(T[4*idx:4*idx+3]);z['tangent_normal_dot_max']=max(z['tangent_normal_dot_max'],abs(dot(unit(n),t)));z['corrected_tangent_normal_dot_max']=max(z['corrected_tangent_normal_dot_max'],abs(dot(nn,t)))
 for z in stats.values():
  z['area_weighted_rms_error']=math.sqrt(z['weighted_square_error']/z['area']) if z['area'] else 0
  del z['weighted_square_error']
 rim=cap_ids&side_ids
 return {**{k:d[k] for k in d if k!='mesh'},'vertices':len(V),'degenerate_triangles':deg,'shared_cap_side_vertices':len(rim),'rim_normals_y_range':[min(N[i][1] for i in rim),max(N[i][1] for i in rim)] if rim else None,'rim_radius_range':[min(math.hypot(V[i][0],V[i][2]) for i in rim),max(math.hypot(V[i][0],V[i][2]) for i in rim)] if rim else None,'max_radial_extent':max(math.hypot(p[0],p[2]) for p in V),'stats':stats}
def parse(path):
 with open(path) as f:
  raw=f.read()
 return json.loads(next(x for x in raw.splitlines() if x.startswith('{')))
if False:
 data=parse(sys.argv[1]);reports={k:report(v) for k,v in data.items()};print(json.dumps(reports,separators=(',',':')))

data=parse(sys.argv[1])
out={}
for k,d in data.items():
 if not k.startswith('base_'): continue
 s='split_'+k[5:];a=d['mesh'];b=data[s]['mesh'];ar=report(d);br=report(data[s])
 assert len(a['I'])==len(b['I'])
 diff={n:0 for n in ['V','UV','UV2','T']}
 for i,j in zip(a['I'],b['I']):
  for n in ['V','UV','UV2']:
   diff[n]=max(diff[n],max(abs(x-y) for x,y in zip(a[n][i],b[n][j])))
  diff['T']=max(diff['T'],max(abs(x-y) for x,y in zip(a['T'][4*i:4*i+4],b['T'][4*j:4*j+4])))
 out[k[5:]]={'base':ar,'split':br,'corner_attribute_diff':diff,'vertex_additions':len(b['V'])-len(a['V']),'same_index_count':len(a['I'])==len(b['I'])}
print(json.dumps(out,separators=(',',':')))
