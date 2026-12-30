import numpy as np,json
import witness as w
orig=w.packed_decode
ALL=[]
def wrapper(M,locs,options,sel,act,const,opaque,verify_atlas=True):
 out,info=orig(M,locs,options,sel,act,const,opaque,verify_atlas)
 if not verify_atlas:return out,info
 D=len(act);payload=bytearray();desc={};banks={}
 for (l,y,x,s),C,j in zip(locs,options,sel):
  c=C[j];mode=c['mode']
  if mode[0].startswith('astc'):
   bank=banks.setdefault((l,mode[0]),[]);index=len(bank);bank.append(c['Q']);off=index
  else:off=len(payload)//4;payload.extend(c['payload'])
  desc[l,y//s,x//s]=(w.MODE[mode]<<28)|off
 def address(l,x,y):
  n=len(M[l]);s=min(n,16);x%=n;y%=n;key=(l,y//s,x//s);p=(y%s)*s+(x%s);d=desc[key]
  return key,w.INV[d>>28],d&((1<<28)-1),p,s
 def latent(p,mode,s,pix):
  typ,b=mode;r=0 if typ=='constant' else 1 if typ=='rank1' else 2;k=(1<<(b-1))-1
  hw=((D*(r+1)+4)//4)*4
  if r==0:return np.empty(0),hw
  if typ!='sparse':return np.array([w.read_bits(p[hw:],(pix*r+j)*b,b)-k for j in range(r)])/k,hw
  q=w.read_bits(p[hw:],pix*b,b)-k;after=hw+((s*s*b+31)//32)*4;outer=int.from_bytes(p[after:after+4],'little')
  y,x=divmod(pix,s);ss=min(s,4);g=(y//ss)*max(1,s//4)+x//ss;u=(y%ss)*ss+x%ss;q2=0
  if outer&(1<<g):
   i=(outer&((1<<g)-1)).bit_count();rec=int.from_bytes(p[after+4+4*i:after+8+4*i],'little');mask=rec&65535
   if mask&(1<<u):
    qidx=(rec>>16)+(mask&((1<<u)-1)).bit_count();off=after+4+4*outer.bit_count();q2=w.read_bits(p[off:],qidx*b,b)-k
  return np.array([q,q2])/k,hw
 def point(a):
  key,mode,off,pix,s=a
  if mode[0].startswith('astc'):return banks[key[0],mode[0]][off].reshape(-1,9)[pix]
  p=memoryview(payload)[off*4:]
  if mode[0]=='raw':X=np.frombuffer(p[pix*D:(pix+1)*D],np.uint8)/255
  else:X=w.decode_payload(p,mode,s,D,pix)
  return w.expand(X[None],act,const)[0]
 fast=0;cross=0;sparse_fast=0;afallback=0;n=0;err=0;normal=0;alpha=0;fp32err=0;near_alpha=0
 def bil(l,uv):
  nonlocal fast,cross,sparse_fast,afallback,fp32err,n
  dim=len(M[l]);xy=uv*dim-.5;i=np.floor(xy).astype(int);f=xy-i;x,y=i;fx,fy=f
  ws=np.array([(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy])
  add=[address(l,x,y),address(l,x+1,y),address(l,x,y+1),address(l,x+1,y+1)]
  same=all(t[0]==add[0][0] for t in add);mode=add[0][1];aff=mode[0] in ('constant','rank1','rank2','sparse');n+=1;cross+=not same
  if same and aff:
   off=add[0][2];p=memoryview(payload)[off*4:];zs=np.array([latent(p,mode,t[4],t[3])[0] for t in add]);r=zs.shape[1]
   if p[D*(r+1)]==1:
    mu=np.frombuffer(p[:D],np.uint8)/255;B=np.frombuffer(p[D:D*(r+1)],np.int8).reshape(r,D)/127
    X=np.clip(mu+(ws@zs)@B,0,1);fast+=1;sparse_fast+=mode[0]=='sparse'
    mu32=mu.astype(np.float32);B32=B.astype(np.float32);ws32=ws.astype(np.float32);z32=zs.astype(np.float32)
    f32=np.clip(mu32+(ws32@z32)@B32,0,1);r32=ws32@np.clip(mu32+z32@B32,0,1)
    fp32err=max(fp32err,float(np.max(abs(f32-r32))))
    return w.expand(X[None],act,const)[0]
  if same and aff:afallback+=1
  return ws@np.array([point(a) for a in add])
 rng=np.random.default_rng(8710);uv=rng.uniform(-1,2,(2048,2));lod=rng.uniform(0,len(M)-1,len(uv));ref=w.tri(out,uv,lod)
 for i in range(len(uv)):
  l=int(lod[i]);f=lod[i]-l;res=(1-f)*bil(l,uv[i])+f*bil(min(l+1,len(M)-1),uv[i])
  err=max(err,float(np.max(abs(res-ref[i]))));normal=max(normal,float(np.linalg.norm(w.norm(res)-w.norm(ref[i]))));alpha+=int((res[8]>=.5)!=(ref[i,8]>=.5));near_alpha+=abs(ref[i,8]-.5)<1e-6
 assert err<1e-12
 result=dict(total_bilinear=n,fast=fast,sparse_fast=sparse_fast,cross_tile=cross,unclamped_refused=afallback,max_fp64_abs=err,max_fp32_fast_abs=fp32err,max_normal_vector_diff=normal,alpha_class_diff=alpha,near_alpha=int(near_alpha),actual_astc_atlas_tiles=info['actual_astc_atlas_tiles'])
 ALL.append(result);info['filtering_verify']=result
 return out,info
w.packed_decode=wrapper
for name,A in w.fixtures():
 if name not in ['sparse-defect','wood_floor-atlas128','cutout']:continue
 R=w.run_fixture(name,A)
 print('ROW='+json.dumps({name:R}),flush=True)
print('RESULTS='+json.dumps(ALL))
