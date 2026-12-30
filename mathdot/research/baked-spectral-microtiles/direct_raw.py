import numpy as np,json,io
import baked as B
M=B.M;R=B.R;N=128;HERE=B.HERE
def tile_alt(F,mode):
 Z,W,meta=(F.copy(),None,{}) if mode=='directRGBA8' else B.linear_model(F);D=Z.shape[-1];Z=Z-Z.mean((0,1));scale=np.maximum(abs(Z).max((0,1)),1e-8).astype(np.float16).astype(float);scale=np.maximum(scale,1e-8);a=np.clip(Z/scale*.5+.5,0,1);mips=[a];out=[];total=0
 while len(mips[-1])>1:mips.append(B.mip(mips[-1]))
 for Q in mips:
  n=len(Q)
  if mode in ['RGBA8','directRGBA8']:
   d=np.rint(Q*255).astype(np.uint8).astype(float)/255;total+=n*n*D
  else:
   p=max(4,n);q=np.pad(Q,((0,p-n),(0,p-n),(0,0)),mode='edge');d=np.empty_like(Q)
   for g in [[0,3],[1,2]]:
    v=np.rint(q[:,:,[g[0],g[1],g[1]]]*255).astype(np.uint8);buf=io.BytesIO();R.Image.fromarray(v).save(buf,format='DDS',pixel_format='BC5');total+=len(buf.getvalue())-148
    z=np.asarray(R.Image.open(buf)).astype(float)/255
    d[:,:,g]=z[:n,:n,:2]
  out.append((d*2-1)*scale)
 center=out[0].mean((0,1)).astype(np.float16).astype(float);out=[q-center for q in out]
 return {'mips':out,'matrix':W,'rank1':W is not None,'bytes':total+(72 if W is not None else 48),'payload_bytes':total,'metadata_bytes':72 if W is not None else 48,'decoded_mip_bias':[q.mean((0,1)).tolist() for q in out],'meta':meta,'scale':scale,'center':center}
def run(asset,A,old,nativeold):
 train=[A[y:y+N,x:x+N] for x,y in [(0,0),(512,0),(0,512),(512,512)]];D=[M.residual(a) for a in train];models={}
 for s in [32]:
  F,_=B.spectral_field(D,s,count=128)
  for mode in ['directRGBA8']:models[f'{s}-{mode}']=tile_alt(F,mode)
 out={'tile_models':{k:{'bytes':v['bytes'],'physical_guard':B.tile_physical_guard(v),**v['meta']} for k,v in models.items()},'heldout':{}}
 for i,(x,y) in enumerate([(256,256),(768,768)]):
  source=A[y:y+N,x:x+N];native=[R.astc(q,6,True) for q in R.chain(source)[2:]];held=old['heldout'][str(i)];low=nativeold[str(i)]['low-direct-native'];res={}
  for k,T in models.items():
   C=len(T['mips'][0]);Q,F,_=B.evaluated(source,T,C,C*.25,631+i,native);g=B.gate(asset,old['train_diagnostics'],held,F,low);F['gate_pass']=all(g.values());F['gate_failed']=[k for k,v in g.items() if not v];F['physical_curl_gate']=F['detail_stats']['curl_fraction']<=max(.1,held['source_curl']+.05);res[k]=F
  out['heldout'][str(i)]=res
 return out
if __name__=='__main__':
 old={};native={}
 for f in ['corrected-wood','corrected-fabric','corrected-rock-ood']:
  for l in (HERE/(f+'.txt')).read_text().splitlines():
   if l.startswith('ROW='):old.update(json.loads(l[4:]))
 for l in (HERE/'native-mips.txt').read_text().splitlines():
  if l.startswith('ROW='):native.update(json.loads(l[4:]))
 out={}
 for asset in ['rock_04']:
  r=run(asset,R.public(asset),old[asset],native[asset]);out[asset]=r;print(asset,[(k,[ (v[k]['bytes'],v[k]['gate_failed'],v[k]['physical_curl_gate'],round(v[k]['detail_stats']['curl_fraction'],3),round(v[k]['shade_distribution']['quantile_mae'],5)) for v in r['heldout'].values()]) for k in r['tile_models']],flush=True);print('ROW='+json.dumps({asset:r}),flush=True)
 print('RESULTS='+json.dumps(out))
