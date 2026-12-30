from analyze import *
def improved_guard(d,c,depth=3):
 j=F[:,[1,2]];i=F[:,0,None]
 def fields(d):
  Q0=d['P'];Q1=Q0+d['D'];W=d['W'][:,None]
  return Q0,Q1,W*(Q0-pivot),W*(Q1-pivot)
 def diff(x):return x[j]-x[i]
 R=[diff(x)for x in fields(d)];S=[diff(x)for x in fields(c)];D=[b-a for a,b in zip(R,S)]
 R0,RM,S0,SM=R[0],R[1]-R[0],R[2],R[3]-R[2]
 D0,DM,V0,VM=D[0],D[1]-D[0],D[2],D[3]-D[2]
 anchor=d['W'][F].mean(axis=1)>.5
 # Common rigid rotation does not change angle/area. In frame A^T, use complement weight 1−w.
 S0=np.where(anchor[:,None,None],R0-S0,S0); SM=np.where(anchor[:,None,None],RM-SM,SM)
 V0=np.where(anchor[:,None,None],D0-V0,V0); VM=np.where(anchor[:,None,None],DM-VM,VM)
 total=85*90;passed=0.;unknown=0.;accepted=0;unresolved=0;checks=0;leaves=0;min_margin=1e30
 def volume(c):return (c[1]-c[0])*(c[3]-c[2])*(c[5]-c[4])/total
 def rec(cell,ix,dep):
  nonlocal passed,unknown,accepted,unresolved,checks,leaves,min_margin
  checks+=len(ix);bl,bh,tl,th,al,ah=cell;b=(bl+bh)/2;t=(tl+th)/2;a=(al+ah)/2
  A=rotation(b,t);M=np.where(anchor[ix,None,None],A-np.eye(3),A.T-np.eye(3));rad=np.radians((bh-bl+th-tl)/2);da=(ah-al)/2;kk=2*np.sin(np.radians(bh+max(abs(tl),abs(th)))/2)
  e=R0[ix]+a*RM[ix]+np.einsum('nki,nij->nkj',S0[ix]+a*SM[ix],M)
  de=D0[ix]+a*DM[ix]+np.einsum('nki,nij->nkj',V0[ix]+a*VM[ix],M)
  er=rad*np.maximum(np.linalg.norm(S0[ix]+al*SM[ix],axis=-1),np.linalg.norm(S0[ix]+ah*SM[ix],axis=-1))+da*(np.linalg.norm(RM[ix],axis=-1)+kk*np.linalg.norm(SM[ix],axis=-1))
  dr=rad*np.maximum(np.linalg.norm(V0[ix]+al*VM[ix],axis=-1),np.linalg.norm(V0[ix]+ah*VM[ix],axis=-1))+da*(np.linalg.norm(DM[ix],axis=-1)+kk*np.linalg.norm(VM[ix],axis=-1))
  E=np.linalg.norm(e,axis=-1);Dlen=np.linalg.norm(de,axis=-1)
  C=np.cross(e[:,0],e[:,1]);DC=np.cross(e[:,0]+de[:,0],e[:,1]+de[:,1])-C
  low=np.linalg.norm(C,axis=-1)-E[:,0]*er[:,1]-E[:,1]*er[:,0]-er[:,0]*er[:,1]
  # Variation of reference/candidate cross difference over cell, preserving center vector cancellation.
  vr=er[:,0]*Dlen[:,1]+(E[:,0]+er[:,0])*dr[:,1]+er[:,1]*Dlen[:,0]+(E[:,1]+er[:,1])*dr[:,0]+dr[:,0]*Dlen[:,1]+(Dlen[:,0]+dr[:,0])*dr[:,1]
  up=np.linalg.norm(DC,axis=-1)+vr
  margin=np.sin(np.radians(3))*low-up
  good=(low>0)&(margin>=0)
  if good.all():
   accepted+=1;passed+=volume(cell);min_margin=min(min_margin,float(margin.min()));return
  ix=ix[~good]
  if dep==0:
   unresolved+=1;unknown+=volume(cell);leaves+=len(ix);return
  # Bisect all three intervals; already-certified triangles do not require reevaluation.
  for b0,b1 in [(bl,b),(b,bh)]:
   for t0,t1 in [(tl,t),(t,th)]:
    for a0,a1 in [(al,a),(a,ah)]:
     rec((b0,b1,t0,t1,a0,a1),ix,dep-1)
 # Initial boxes 6×6×2. Work bounded by maximum depth; conditional cells not tested are not accepted.
 for b0,b1 in zip(np.linspace(0,85,7)[:-1],np.linspace(0,85,7)[1:]):
  for t0,t1 in zip(np.linspace(-45,45,7)[:-1],np.linspace(-45,45,7)[1:]):
   for a0,a1 in [(0,.5),(.5,1)]:rec((b0,b1,t0,t1,a0,a1),np.arange(len(F)),depth)
 return dict(accepted=accepted,unresolved=unresolved,accepted_volume=passed,unresolved_volume=unknown,checks=checks,unresolved_triangle_cells=leaves,min_margin=min_margin if accepted else None)
def high(d,bits):
 bp,bm,bw=bits;qp,p,*_=quant(d['P'],bp);qm,m,*_=quant(d['D'],bm);qw=np.rint(d['W']*((1<<bw)-1)).astype(np.int64);w=(qw.astype(np.float32)/np.float32((1<<bw)-1)).astype(float)
 c={**d,'P':p,'D':m,'W':w};no={}
 for k in ['N','T','N1','T1']:no[k],c[k]=octencode(d[k])
 st={'P':stream(qp,bp,3),'D':stream(qm,bm,3),'W':stream(qw,bw,1)}
 for k,q in no.items():st[k]=stream(q,16,2)
 extra=4*len(qp)+(2*len(qp)+7)//8
 return c,st,sum(x['selected']for x in st.values())+extra,sum(x['raw']for x in st.values())+extra
for r in map(json.loads,open('results.jsonl')):
 if r.get('refused'):continue
 kind,seed=r['kind'],r['seed'];d=generate(kind,seed)
 low=dict(np.load(f'packed_{kind}_{seed}.npz'))
 for label,c,bits,st,total,raw in [('low',low,r['bits'],r['streams'],r['total'],r['direct']),('high',*([None]*5))]:
  if label=='high':
   bits=[14,12,14];c,st,total,raw=high(d,bits)
  cg=improved_guard(d,c,depth=2);Q=pose_quality(d,c,TRAIN+HELD)
  print(json.dumps(dict(kind=kind,seed=seed,tier=label,bits=bits,total=total,direct=raw,pb=float(position_bound(d,c).max()),facet=max(x['maxfacet'] for x in Q),normal=max(x['maxnormal']for x in Q),tangent=max(x['maxtangent']for x in Q),guard=cg)),flush=True)
  np.savez(f'{label}_{kind}_{seed}.npz',**{k:c[k]for k in ['P','D','W','N','T','N1','T1','UV']})
