import numpy as np,json,ast,subprocess,tempfile
from pathlib import Path
from math import ceil
import advanced as A
from witness import *
R=A.R
def ok(m,r):
 return m['alpha_class']==0 and m['normal_p99']<=max(2,1.2*r['normal_p99']) and m['shade']<=max(.01,1.1*r['shade']) and all(m[k]<=max(.02,1.1*r[k]) for k in ['rgb','rough','metal','ao'])
def extract_blocks(data,dim,s,x,y,bs):
 stride=ceil(dim/bs);bw=ceil(s/bs)
 return b''.join(data[16*((y//bs+i)*stride+x//bs):16*((y//bs+i)*stride+x//bs+bw)] for i in range(bw))
def header(bs,w,h):return b'\x13\xab\xa1\x5c'+bytes([bs,bs,1])+w.to_bytes(3,'little')+h.to_bytes(3,'little')+bytes([1,0,0])
def atlas_verify(bank,bs,s,opaque):
 side=max(s,bs);n=len(bank);bw=ceil(s/bs);dec=[]
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)
  for j in range(len(bank[0][0])):
   data=b''.join(b''.join(c[0][j][16*bw*y:16*bw*(y+1)] for c in bank) for y in range(bw))
   assert len(data)==16*bw*bw*n;(p/'a.astc').write_bytes(header(bs,side*n,side)+data)
   subprocess.run([str(R.ASTC),'-ds' if j==0 else '-dl',str(p/'a.astc'),str(p/'out.png'),'-j','1','-silent'],check=True,capture_output=True)
   dec.append(np.asarray(R.Image.open(p/'out.png').convert('RGBA')).astype(float)/255)
 c,nrm=dec[0],dec[1];Q=np.concatenate((R.linear(c[:,:,:3]),nrm[:,:,:4],c[:,:,3:4],np.ones((side,side*n,1))),-1) if opaque else np.concatenate((R.linear(c[:,:,:3]),nrm[:,:,:2],dec[2][:,:,[1,2,0]],c[:,:,3:4]),-1)
 for j,(_,expect) in enumerate(bank):assert np.max(abs(Q[:s,j*side:j*side+s]-expect))<1e-12
 return n
def patch(M,Q,baseBC,astc,active,const,opaque,exact_alpha):
 out=[q.copy() for q in Q];banks={};rawdata=bytearray();descr={};total=0;before=0;usedbytes=0;meta=4*len(M);npatch=0
 for l,a in enumerate(M):
  n=len(a);s=min(n,16);r=R.resize(baseBC[max(0,l-1)],n);patches=[]
  for y in range(0,n,s):
   for x in range(0,n,s):
    total+=1;t=a[y:y+s,x:x+s];b=out[l][y:y+s,x:x+s];ref=R.metrics(t,r[y:y+s,x:x+s],R.ANGLES_T)
    if ok(R.metrics(t,b,R.ANGLES_T),ref):before+=1;continue
    options=[]
    for bs in [8,4]:
     V=astc[bs][l];native=V[0][y:y+s,x:x+s].copy();q=native.copy()
     if exact_alpha:q[:,:,8]=t[:,:,8]
     p=[extract_blocks(d,n,s,x,y,bs) for d in V[2]]
     if ok(R.metrics(t,q,R.ANGLES_T),ref):options.append((sum(map(len,p)),bs,q,p,native))
    q=R.fmt(t)/255
    if exact_alpha:q[:,:,8]=t[:,:,8]
    for c in range(9):
     if c not in active:q[:,:,c]=const[c]
    p=R.fmt(q[:,:,active]).tobytes();p+=bytes((-len(p))%4)
    if ok(R.metrics(t,q,R.ANGLES_T),ref):options.append((len(p),0,q,p,None))
    if not options:return None,{'reason':'no-local-patch','before':before,'total':total}
    length,mode,q,p,native=min(options,key=lambda a:a[0])
    if mode:
     k=(l,mode,s);bank=banks.setdefault(k,[]);off=len(bank);bank.append((p,native))
    else:off=len(rawdata)//4;rawdata.extend(p)
    idx=(y//s)*(n//s)+x//s;patches.append((idx,mode,off));out[l][y:y+s,x:x+s]=q;usedbytes+=length;npatch+=1
  if patches:
   # one fixed mask per level, byte prefix per word (word-rounded), one 32-bit
   # patch descriptor per selected tile. Mode+atlas index or raw word offset.
   tiles=(n//s)**2;words=ceil(tiles/32);mask=np.zeros(words,np.uint32)
   for i,_,_ in patches:mask[i//32]|=np.uint32(1<<(i%32))
   pref=[];c=0
   for m in mask:pref.append(c);c+=int(m).bit_count()
   records=[(1 if m==8 else 2 if m==4 else 3)<<28|off for _,m,off in patches]
   for i in range(tiles):
    if int(mask[i//32])&(1<<(i%32)):
     rank=pref[i//32]+(int(mask[i//32])&((1<<(i%32))-1)).bit_count();assert patches[rank][0]==i
   descr[l]=(mask,pref,records);meta+=16+4*words+4*ceil(words/4)+4*len(records)
 meta+=16*len(banks)
 atl=0
 for (l,b,s),bank in banks.items():atl+=atlas_verify(bank,b,s,opaque or exact_alpha)
 # source point data of selected patches and CPU native block banks verified; raw bytes accounted.
 return out,{'base_local_pass':before,'tiles':total,'patched_tiles':npatch,'patch_payload_bytes':usedbytes,'patch_metadata_bytes':meta,'patch_bytes':usedbytes+meta,'actual_atlas_tiles':atl}
def parse(k):
 if '-shift' in k:
  bs=int(k.split('-')[0]);shift=int(k.split('-')[1].replace('shift',''));alpha=k.split('-')[2]=='alphaTrue';cfg=ast.literal_eval(k[k.index('('):])
 else:bs=int(k.split('-',1)[0]);shift=1;alpha=False;cfg=ast.literal_eval(k.split('-',1)[1])
 return bs,shift,alpha,cfg
def eval_fixture(name,source,old):
 M=R.chain(source);opaque=bool(np.all(source[:,:,8]==1));const=R.fmt(source[0,0])/255
 active=np.union1d(np.where(np.ptp(source.reshape(-1,9),axis=0)>1e-12)[0],np.where(abs(source[0,0]-const)>1e-12)[0]).tolist()
 B=[R.bc(a,opaque) for a in M];AST={bs:[R.astc(a,bs,opaque) for a in M] for bs in [4,6,8]};opaque_ast={}
 base=old['baseline'];C=old['candidates'];short=set()
 for budget in [base['BC-half']['bytes'],base['BC-full']['bytes']//2,base['ASTC8']['bytes'],base['ASTC6']['bytes']]:
  options=[(k,v) for k,v in C.items() if v['bytes']<budget and not v['local_all_pass']]
  # optimistic estimate: one ASTC8 tile128B, fewer at tail; try top 3 by
  # feasibility slack, plus best heldout shade if enough nominal slack.
  ranked=sorted(options,key=lambda x:(x[1]['local_total']-x[1]['local_pass'])*128+x[1]['bytes']-budget)
  short.update(k for k,v in ranked[:3])
  feasible=[(k,v) for k,v in options if v['bytes']+(v['local_total']-v['local_pass'])*64+64<=budget]
  if feasible:short.add(min(feasible,key=lambda x:x[1]['trilinear']['shade'])[0])
 rng=np.random.default_rng(1937);uv=rng.random((4096,2));lod=rng.uniform(0,4,4096);target=R.tri(M,uv,lod);res={}
 for k in sorted(short):
  bs,shift,alpha,cfg=parse(k)
  if alpha and not opaque_ast:opaque_ast={q:[R.astc(a,q,True) for a in M] for q in [4,6,8]}
  native=opaque_ast if alpha else AST;Q,I=A.candidate(M,native[bs][shift:],active,cfg,shift,alpha)
  out,info=patch(M,Q,[v[0] for v in B[1:]],native,active,const,opaque,alpha)
  if out is None:res[k]=info;continue
  P,T=R.metrics(source,out[0],R.ANGLES_V),R.metrics(target,R.tri(out,uv,lod),R.ANGLES_V);L=A.local_tile_pass(M,out,[v[0] for v in B[1:]])
  res[k]={'bytes':I['bytes']+info['patch_bytes'],'original_bytes':I['bytes'],'point':P,'trilinear':T,**info,**L,'point_gate_vs_BC_half':quality(P,base['BC-half']['point']),'trilinear_gate_vs_BC_half':quality(T,base['BC-half']['trilinear'])}
 return {'baseline':base,'patched':res}
if __name__=='__main__':
 old={}
 for n in ['advanced-alpha','advanced-public1','advanced-public2']:
  for line in (HERE/(n+'.txt')).read_text().splitlines():
   if line.startswith('ROW='):old.update(json.loads(line[4:]))
 import sys
 out={}
 for name,s in R.fixtures():
  if name not in old or (len(sys.argv)>1 and not any(k in name for k in sys.argv[1:])):continue
  D=eval_fixture(name,s,old[name]);out[name]=D
  print(name,[(k,v.get('bytes'),v.get('patched_tiles'),v.get('local_all_pass'),v.get('trilinear',{}).get('shade')) for k,v in D['patched'].items()],flush=True)
  print('ROW='+json.dumps({name:D}),flush=True)
 print('RESULTS='+json.dumps(out))
