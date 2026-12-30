from analyze import *
import pathlib
NATIVE={(a['kind'],int(a['seed'])):a['pose_lods'] for a in map(json.loads,open('native_lods.jsonl'))}
G={(a['kind'],a['seed']):a for a in map(json.loads,open('guard_final.jsonl'))}
HIGH={(a['kind'],a['seed']):a for a in map(json.loads,open('guard_anchor.jsonl')) if a['tier']=='high'}
POSE_RENDER=[(0,0,0),(85,45,1),(85,-45,0),(47,-32,.45)]
ATTR_POSES=[(0,0,1),(85,45,1),(85,-45,0),(45,0,.5)]
BITS=3*14+3*12+14+4*32+32+2
HEADERS=7*24+96
def cost(tri,implicit=False):
 v=len(np.unique(tri))
 return (v*BITS+7)//8+HEADERS+(0 if implicit else 6*len(tri))
def target(d,budget,tag,mode):
 p=d['P'];n=d['N'];t=d['T'];w=d['W'];D=d['D']
 # Positional geometry either rest or training bent pose; normals, tangents, skin weights, morph displacement, UV and 4 posed positions.
 # Meshoptimizer weights use relative scale for position-like attributes; no proprietary method or hidden source.
 if mode=='pose':p,n,t=skin(d,(85,45,1))
 attrs=np.column_stack([n,t,w,D/.6,d['UV']]+[skin(d,v)[0]/.6 for v in ATTR_POSES])
 ww=np.array([1]*3+[.5]*3+[1.5]+[2]*3+[.5]*2+[1]*12,np.float32)
 assert attrs.shape[1]==len(ww)
 path=tag+'.src';open(path,'wb').write(struct.pack('<III',len(p),F.size,len(ww))+p.astype('<f4').tobytes()+attrs.astype('<f4').tobytes()+ww.astype('<f4').tobytes()+F.astype('<u4').tobytes())
 target=min(len(F),int((budget-HEADERS-100)/(BITS/16+6)))
 for _ in range(20):
  text=subprocess.check_output(['./simplify',path,str(target),tag+'.idx'],text=True).split()
  tri=np.fromfile(tag+'.idx',dtype='<u4').reshape(-1,3);c=cost(tri)
  if c<=budget:return tri,c,float(text[1]),target
  target-=max(2,int((c-budget)/(BITS/16+6))+2)
 raise RuntimeError('no exact target')
def structured(d,budget):
 # Strong direct structured control: optimize angular/axial split ratios under same geometric stream budget.
 # Choose by max source-grid positional error over four authored training poses; actual raster all four later.
 ref=[skin(d,p)[0].reshape(-1,3)[:(N+1)**2].reshape(N+1,N+1,3) for p in ATTR_POSES]
 best=None
 for ratio in [.5,.75,1,1.5,2]:
  for nx in range(8,N+1):
   ny=min(N,int(round(nx*ratio)))
   if ny<8:continue
   kx=np.rint(np.linspace(0,N,nx+1)).astype(int);ky=np.rint(np.linspace(0,N,ny+1)).astype(int)
   if len(np.unique(kx))!=nx+1 or len(np.unique(ky))!=ny+1:continue
   v=(nx+1)*(ny+1)+2;c=(v*BITS+7)//8+HEADERS
   if c>budget:continue
   # only maximal feasible count along this ratio, skip smaller unless next ratio saturates.
   nx1=min(N,nx+1);ny1=min(N,int(round(nx1*ratio)))
   if nx<N and ((nx1+1)*(ny1+1)+2)*BITS/8+HEADERS<=budget:continue
   x=np.arange(N+1);i=np.minimum(np.searchsorted(kx,x,side='right')-1,len(kx)-2);j=np.minimum(np.searchsorted(ky,x,side='right')-1,len(ky)-2)
   u=((x-kx[i])/(kx[i+1]-kx[i]))[:,None,None];vfrac=((x-ky[j])/(ky[j+1]-ky[j]))[None,:,None]
   maxe=0
   for h in ref:
    A=h[np.ix_(kx[i],ky[j])];B=h[np.ix_(kx[i+1],ky[j])];C=h[np.ix_(kx[i],ky[j+1])];D=h[np.ix_(kx[i+1],ky[j+1])]
    pred=np.where(u>=vfrac,A+(B-A)*u+(D-B)*vfrac,A+(D-C)*u+(C-A)*vfrac)
    maxe=max(maxe,float(np.max(np.linalg.norm(pred-h,axis=-1))))
   tr=triangles(kx,ky);p=(maxe,c,tr,nx,ny)
   if best is None or p[0]<best[0]:best=p
 return best
def write(f,label,P,n,t,tri):
 used=np.unique(tri);remap=np.full(len(P),-1,int);remap[used]=np.arange(len(used))
 f.write(f'{label} {len(used)} {len(tri)}\n');np.savetxt(f,np.column_stack([P[used],n[used],t[used]]),fmt='%.10g');np.savetxt(f,remap[tri],fmt='%d')
def pose_cert(g,pose):
 b,t,a=pose
 if not(0<=b<=85 and -45<=t<=45 and 0<=a<=1):return False
 x,y,z=b/85*96,(t+45)/90*96,a*32
 return not any(q[0]-1e-12<=x<=q[1]+1e-12 and q[2]-1e-12<=y<=q[3]+1e-12 and q[4]-1e-12<=z<=q[5]+1e-12 for q in g['unresolved_boxes'])
for k,s in HIGH:
 d=generate(k,s);c=dict(np.load(f'high_{k}_{s}.npz'));g=G[k,s];budget=HIGH[k,s]['total']+g['guard_bytes']+96
 explicit=budget+6*len(F);control=[]
 # Actual native rest/bent hints - all eligible near-memory discrete levels, no hidden pose selection.
 for ii,v in enumerate(NATIVE[k,s]):
  lods=[np.array(l['indices']).reshape(-1,3)for l in v['lods']]
  for name,b in [('implicit',budget),('explicit',explicit)]:
   eligible=[a for a in lods if cost(a)<=b]
   tr=max(eligible,key=len) if eligible else min(lods,key=cost)
   control.append((f'native{ii}_{name}',tr,cost(tr),None))
 # Standalone strong exact-target rest and posed geometry with all authored deformation attributes.
 for mode in ['rest','pose']:
  for name,b in [('implicit',budget),('explicit',explicit)]:
   tr,co,e,t=target(d,b,k+str(s)+mode+name,mode)
   control.append((f'exact_{mode}_{name}',tr,co,e))
 ge,gc,gt,nx,ny=structured(d,budget);control.append(('direct_grid_implicit',gt,gc,ge))
 for pi,po in enumerate(POSE_RENDER):
  ok=pose_cert(g,po);p,n,t=skin(d,po);q,m,u=skin(c,po)
  with open(f'posed_{k}_{s}_{pi}.txt','w') as f:
   write(f,'ref',p,n,t,F)
   write(f,'packed_full' if ok else 'fallback_raw',q if ok else p,m if ok else n,u if ok else t,F)
   for lab,tr,co,e in control:write(f,lab,q,m,u,tr)
 print(json.dumps(dict(kind=k,seed=s,implicit_budget=budget,explicit_budget=explicit,pose_cert=[pose_cert(g,p) for p in POSE_RENDER],controls=[dict(label=a,tris=len(b),vertices=len(np.unique(b)),bytes=c,error=d)for a,b,c,d in control],grid=[nx,ny],bits_per_vertex=BITS)),flush=True)
