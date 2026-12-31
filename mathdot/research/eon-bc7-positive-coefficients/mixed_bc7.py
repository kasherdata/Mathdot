"""Native multi-mode BC7 candidate selection with per-block lower-bound verification.
Uses previous custom mode6 fallback and actual native encoder candidate passes; no runtime decoder.
"""
from safe_bc7 import *
def blocks(A):
 n=len(A);P=repad(A);s=len(P)//4
 return P.reshape(s,4,s,4,A.shape[-1]).transpose(0,2,1,3,4)
def image(B,n):
 s=B.shape[0];return B.transpose(0,2,1,3,4).reshape(s*4,s*4,B.shape[-1])[:n,:n]
def select(candidate_bytes,candidate,target,current_bytes,current):
 n=len(target);B=blocks(candidate);A=blocks(target);C=blocks(current)
 ok=np.all(B<=A+1e-12,axis=(2,3,4));loss=np.sum((B-A)**2,axis=(2,3,4));old=np.sum((C-A)**2,axis=(2,3,4));choose=ok&(loss<old)
 new=np.where(choose[:,:,None,None,None],B,C)
 br=np.frombuffer(candidate_bytes,dtype=np.uint8).reshape(*choose.shape,16);cr=np.frombuffer(current_bytes,dtype=np.uint8).reshape(*choose.shape,16)
 return np.where(choose[:,:,None],br,cr).tobytes(),image(new,n),int(choose.sum()),int(ok.sum())
def run_mix(engine,write=False):
 exact,packed,gates,scales,targets,inputs=build_levels()
 safe_bits={};safe={};counts={}
 for key,T in targets.items():
  j,name,k=key.split('-');j=int(j)
  if name not in ['U','m','T']:continue
  data,P=encode(T,scales[j,name]);safe_bits[key]=data;safe[key]=P
  counts[key]=len(data)//16
 current_bits=safe_bits.copy();current=safe.copy()
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);(root/'project.godot').write_text('[application]\nconfig/name="BC7 candidates"\n')
  shutil.copyfile(Path(__file__).with_name('codec.gd'),root/'codec.gd')
  raw,bits=encode_pass(root,inputs,engine,'std');Dv=decode_values(raw,scales,targets)
  std=Dv.copy();nativebits=bits.copy()
  adjusted={key:targets[key].copy() for key in safe}
  total=0
  for iteration in range(4):
   accepted=0;legal=0
   for key,P in Dv.items():
    if key not in safe:continue
    T=targets[key];result=select(bits[key],P,T,current_bits[key],current[key]);current_bits[key],current[key],picked,valid=result;accepted+=picked;legal+=valid
    j,name,k=key.split('-');j=int(j)
    # Lower each 4x4 block by its actual maximum positive reconstructed-vs-source excess.
    # One extra code guards repeated round-up; may cost quality, so retain best verified block.
    over=np.maximum(np.max(blocks(P-T),axis=(2,3)),0)
    adj=blocks(adjusted[key]);adjusted[key]=image(np.maximum(0,adj-over[:,:,None,None,:]-scales[j,name]/255),len(T))
   print('NATIVE_BLOCK_CANDIDATE_PASS',iteration,'legal',legal,'selected',accepted,'total blocks',sum(counts.values()),flush=True)
   total+=accepted
   if iteration==3:break
   inp={key:to_rgba(A,scales[int(key.split('-')[0]),key.split('-')[1]]) for key,A in adjusted.items()}
   raw,bits=encode_pass(root,inp,engine,'pass'+str(iteration));Dv=decode_values(raw,scales,targets)
 # Verify final composite actual BC7 payload independently, all levels and texels.
 bad=0
 for key,P in current.items():
  j,name,k=key.split('-');j=int(j);n=len(P)
  D=dds_decode(current_bits[key],max(n,4))[:n,:n,:3].astype(float)/255*scales[j,name]
  bad+=np.count_nonzero(D>targets[key]+1e-12)
  assert np.max(abs(D-P))<1e-12
 print('FINAL_MIXED blocks',sum(counts.values()),'updates',total,'decoded overshoot',bad,flush=True)
 # Imported global lower-bound loss certificate for unit projected directional radiance.
 for j,name in enumerate(NAMES):
  for mode,compressed in [('all',['U','m','T']),('Tonly',['T']),('Uonly',['U']),('monly',['m'])]:
   bounds=[]
   for k in range(LEVELS):
    D=[]
    for n in ['U','m','T']:
     key=f'{j}-{n}-{k}';A=targets[key];P=current[key] if n in compressed else packed[n][j][k][...,:3].astype(float)
     D.append(np.max(A-P,axis=(0,1)))
    bounds.append(float(np.max(D[0]+np.sqrt(2)*D[1]+AL*AL*D[2])/PI))
   print('LOSS_CERT',name,mode,'per mip',','.join('%.6g'%x for x in bounds),'global',max(bounds),flush=True)
 V0=build_decoded(std);F0=std.copy();F0.update(safe);V1=build_decoded(F0);F1=std.copy();F1.update(current);V2=build_decoded(F1)
 rng=np.random.default_rng(337);violation=0
 labels=['half9','nativeBC9','safe6mode','mixedBC9','mixedUhalf','mixedmhalf','mixedThalf','mixedTonly','mixedUonly','mixedmonly','ordinarySplit','ordinaryUncompressed','bc6']
 print('MIX_COLUMNS',','.join(labels),flush=True)
 for j,name in enumerate(NAMES):
  for lod in [0.,.4,1.2,2.5,4.1,6.5,7.,-1.]:
   R=[];P=[]
   for i in range(64 if lod>=0 else 256):
    t=i/64*2*PI;uv=np.array([.44+.63*np.sin(.45*t+.1),.32+.71*np.cos(.51*t+.24)])
    V=direction(np.array(.04+.91*(.5+.5*np.sin(t+.2))),np.array(.6+t*.8));L=direction(np.array(.03+.94*(.5+.5*np.cos(t*.9))),np.array(t*.6));z=lod
    if lod<0:
     uv=rng.uniform(-2,3,2);z=rng.uniform(0,7);V=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)));L=direction(np.array(rng.uniform(.002,1)),np.array(rng.uniform(0,2*PI)))
    uv=uv.astype(np.float32).astype(float);z=float(np.float32(z));V=V.astype(np.float32).astype(float);L=L.astype(np.float32).astype(float)
    O={n:sample(exact[n][j],uv,z) for n in TEX};A={n:sample(V0[n][j],uv,z) for n in TEX};B={n:sample(V1[n][j],uv,z) for n in TEX}
    C={n:sample(V2[n][j],uv,z) for n in TEX};H={n:sample(packed[n][j],uv,z) for n in TEX}
    fn=lambda X,physical=False:evaluate_sample(X,V,L,False,True,gates[j]<=.001,physical)[:,:3]
    split=A.copy();split['base']=np.r_[A['c'][:3],sample(V0['r'][j],uv,z)[0]]
    blend=lambda which:{**C,**{n:H[n] for n in which}}
    ref=fn(O,True)[0];safe=fn(C,True)[0];violation+=np.count_nonzero(safe>ref+1e-12)
    p=np.array([fn(H)[0],fn(A)[0],fn(B)[0],fn(C)[0],fn(blend(['U']))[0],fn(blend(['m']))[0],fn(blend(['T']))[0],
      fn(blend(['U','m']))[0],fn(blend(['m','T']))[0],fn(blend(['U','T']))[0],fn(split)[2],fn(O)[2],fn(A)[1]])
    P.append(p);R.append(ref)
   R,P=np.array(R),np.array(P);n=lambda a,b:np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-30)
   print('MIX_PROFILE',name,lod,'L2',','.join('%.7g'%n(P[:,k],R) for k in range(len(labels))),
    'motion',','.join('%.7g'%n(np.diff(P[:,k],axis=0),np.diff(R,axis=0)) for k in range(len(labels))) if lod>=0 else {},flush=True)
 print('FINAL_MIX directional exact h overshoot',violation,flush=True)
 if write:
  out=Path('bc7-mix-generated');out.mkdir(exist_ok=True)
  for n in MAPS:
   (out/(n+'.bc7')).write_bytes(b''.join(current_bits.get(f'{j}-{n}-{k}',nativebits[f'{j}-{n}-{k}']) for j in range(len(NAMES)) for k in range(LEVELS)))
  (out/'metadata.json').write_text(json.dumps({'scales':{f'{j}-{n}':v.tolist() for (j,n),v in scales.items()},'size':SIZE,'levels':LEVELS,'names':NAMES},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--godot',default='godot');p.add_argument('--write',action='store_true');a=p.parse_args();run_mix(a.godot,a.write)
