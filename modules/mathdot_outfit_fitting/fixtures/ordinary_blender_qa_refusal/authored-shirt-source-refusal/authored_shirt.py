# Authored neutral sewn shirt geometry-only source. No dynamic acceptance.
import numpy as np, json, base64, itertools, collections, hashlib, sys, math
from pathlib import Path
P=Path('outfit-native0700/pose-export.json')
RAW=P.read_bytes(); assert hashlib.sha256(RAW).hexdigest()=='b6202a11687c1540b75e0d6679ae956b7f8cc4685513e475a71ef6fe8cb11898'
Q=json.loads(RAW)
def arr(d,key,typ,width):
 b=base64.b64decode(d[key]['base64']);assert hashlib.sha256(b).hexdigest()==d[key]['sha256'];return np.frombuffer(b,typ).reshape(-1,width).copy()
# Separate torso rings, two removed side armhole patches, regular short sleeve
# rings stitched to each perimeter by shared canonical seam IDs. One design,
# measured rest A proportions only; no collision-informed tuning or held poses.
def pattern():
 N=24; levels=[(.94,.19,.105),(1.02,.175,.105),(1.10,.175,.115),(1.18,.18,.12),(1.26,.19,.12),(1.34,.195,.12),(1.42,.19,.115),(1.47,.115,.09),(1.495,.085,.080)]
 vs=[]; fs=[]; tags=[]; seams=[]
 for y,rx,rz in levels:
  for j in range(N):
   a=2*np.pi*j/N;vs.append([rx*np.cos(a),y,rz*np.sin(a)])
 idx=lambda i,j:i*N+j%N
 def tri(a,b,c,tag):fs.append([a,b,c]);tags.append(tag)
 for i in range(len(levels)-1):
  for j in range(N):
   if 4<=i<7 and (j in [N-3,N-2,N-1,0,1,2] or j in [9,10,11,12,13,14]):continue
   # CCW exterior winding, flipped to Godot clockwise on output.
   a,b,c,d=idx(i,j),idx(i,j+1),idx(i+1,j),idx(i+1,j+1)
   tri(a,c,b,'torso');tri(b,c,d,'torso')
 for side,ctr in [(1,0),(-1,12)]:
  lo,hi=ctr-3,ctr+3
  seam=[idx(4,j) for j in range(lo,hi+1)]+[idx(i,hi) for i in range(5,8)]+[idx(7,j) for j in range(hi-1,lo-1,-1)]+[idx(i,lo) for i in range(6,4,-1)]
  # Each seam edge orientation must be opposite the surviving torso face.
  orient={(f[k],f[(k+1)%3]) for f in fs for k in range(3)}
  if (seam[0],seam[1]) in orient:seam=seam[::-1]
  assert all((seam[(j+1)%len(seam)],seam[j]) in orient for j in range(len(seam)))
  seam_xyz=np.array([vs[j] for j in seam]);mid=seam_xyz.mean(0)
  axis=np.array([side*.72,-.694,0]);axis/=np.linalg.norm(axis);up=np.array([side*.694,.72,0]);up/=np.linalg.norm(up)
  z=np.array([0,0,1]);angle=np.arctan2((seam_xyz-mid)@z,(seam_xyz-mid)@up)
  # Freeze a true regular angular sequence, oriented by the existing seam
  # traversal; preserve one-to-one seam vertex correspondence.
  dif=np.angle(np.exp(1j*(np.roll(angle,-1)-angle)));orientation=1 if dif.sum()>0 else -1
  regular=angle[0]+orientation*np.arange(len(seam))*2*np.pi/len(seam)
  prior=seam
  for x,y,r in [(.265,1.323,.112),(.315,1.275,.103),(.365,1.226,.094)]:
   centre=np.array([side*x,y,0]); ring=[]
   for a in regular:
    ring.append(len(vs));vs.append((centre+r*(np.cos(a)*up+np.sin(a)*z)).tolist())
   for j in range(len(seam)):
    k=(j+1)%len(seam);tri(prior[j],prior[k],ring[j],'sleeve_L' if side<0 else 'sleeve_R');tri(prior[k],ring[k],ring[j],'sleeve_L' if side<0 else 'sleeve_R')
   prior=ring
  seams.append(seam)
 # Compact away vertices inside the deleted armhole patches, only retain used.
 used=sorted(set(itertools.chain.from_iterable(fs)));mapping={old:new for new,old in enumerate(used)}
 vs=np.array(vs,np.float32)[used];fs=np.array([[mapping[x] for x in f] for f in fs],np.int32)
 seams=[[mapping[x] for x in s] for s in seams]
 return vs,fs,tags,seams
def topology(v,f):
 edges=collections.defaultdict(list);adj=collections.defaultdict(set)
 for face in f:
  assert len(set(face))==3
  for a,b in zip(face,np.roll(face,-1)):
   edges[tuple(sorted((a,b)))].append((a,b));adj[a].add(b);adj[b].add(a)
 assert all(len(z)<=2 and (len(z)==1 or z[0]==z[1][::-1]) for z in edges.values())
 boundary=collections.defaultdict(list)
 for (a,b),z in edges.items():
  if len(z)==1:boundary[a].append(b);boundary[b].append(a)
 assert all(len(z)==2 for z in boundary.values())
 def components(g):
  seen=set();n=0
  for a in g:
   if a in seen:continue
   n+=1;stack=[a]
   while stack:
    i=stack.pop()
    if i in seen:continue
    seen.add(i);stack.extend(g[i])
  return n
 result={'v':len(v),'f':len(f),'e':len(edges),'boundary_loops':components(boundary),'components':components(adj),'euler':len(v)-len(edges)+len(f)}
 assert result['components']==1 and result['boundary_loops']==4 and result['euler']==-2
 return result
def chart(v,body,faces):
 # Orthogonal projection onto any original face interior, positive outward
 # displacement. Exact face normal representation or refuse; no nearest point
 # outside a face, no remeshing, no body change. Smallest positive h.
 tr=body[faces].astype(np.float64);a=tr[:,0];u=tr[:,1]-a;w=tr[:,2]-a
 n=np.cross(w,u);l=np.linalg.norm(n,axis=1);assert np.all(l>0);n/=l[:,None]
 uu=np.sum(u*u,1);ww=np.sum(w*w,1);uw=np.sum(u*w,1);den=uu*ww-uw*uw
 out=[]
 for p in v.astype(np.float64):
  d=p-a;h=np.sum(d*n,1);du=np.sum(d*u,1);dw=np.sum(d*w,1)
  b=(du*ww-dw*uw)/den;c=(dw*uu-du*uw)/den;A=1-b-c
  ok=(h>=.005)&(h<=.22)&(A>=0)&(b>=0)&(c>=0)
  if not np.any(ok):out.append(None);continue
  t=int(np.argmin(np.where(ok,h,np.inf)));out.append((t,np.array([A[t],b[t],c[t]],np.float32),np.float32(h[t])))
 return out
def fit(body,faces,chartx,weights,bones):
 tr=body[faces].astype(np.float64);n=np.cross(tr[:,2]-tr[:,0],tr[:,1]-tr[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 out=[];drop=[]
 for item in chartx:
  if item is None:out.append(None);continue
  fi,b,h=item; b=b.astype(np.float64);b/=b.sum()
  out.append((b@tr[fi]+float(h)*n[fi]).astype(np.float32).tolist())
  if weights is not None:
   vals=collections.defaultdict(float)
   for node,coef in zip(faces[fi],b):
    for k,w in zip(bones[node],weights[node]):vals[int(k)]+=float(w)*float(coef)
   ordered=sorted(vals.items(),key=lambda z:(-z[1],z[0]));drop.append(sum(x[1] for x in ordered[8:]))
 return out,max(drop,default=0.0)
v,f,tags,seams=pattern();top=topology(v,f)
b0=Q['bodies'][0];body=arr(b0['rest_body'],'xyz_f32le','<f4',3);bf=arr(b0['rest_body'],'tri_i32le','<i4',3);ch=chart(v,body,bf)
report={'scope':'one freeze-authored neutral pattern; diagnostic only, no native LBS palette or collision acceptance','input_sha256':hashlib.sha256(RAW).hexdigest(),'pattern':top,'panels':dict(collections.Counter(tags)),'seam_vertices':[len(s) for s in seams],'anchor_refused':sum(c is None for c in ch),'chart_offsets':[float(min(c[2] for c in ch if c)),float(max(c[2] for c in ch if c))],'bodies':[]}
data={'source_v':v.tolist(),'faces_clockwise':f[:,[0,2,1]].tolist(),'faces_ccw':f.tolist(),'seams':seams,'charted':[]}
for b in Q['bodies']:
 rb=b['rest_body'];bv=arr(rb,'xyz_f32le','<f4',3);fi=arr(rb,'tri_i32le','<i4',3);assert np.array_equal(fi,bf);weights=arr(rb,'weights_f32le','<f4',8);bones=arr(rb,'bones_i32le','<i4',8)
 fitted,discarded=fit(bv,bf,ch,weights,bones)
 re={'body':b['name'],'rest_fit_all_charted':all(x is not None for x in fitted),'max_discarded_mass':discarded}
 if b is Q['bodies'][0] and all(x is not None for x in fitted):re['source_reconstruct_max_m']=float(np.linalg.norm(np.array(fitted)-v,axis=1).max())
 report['bodies'].append(re)
 if re['rest_fit_all_charted']:
  data['charted'].append({'body':b['name'],'rest_body':bv.tolist(),'body_faces_clockwise':bf.tolist(),'rest_garment':fitted})
data['source_body']=body.tolist();data['body_faces']=bf.tolist();print(json.dumps({'report':report,'geometry':data}))
