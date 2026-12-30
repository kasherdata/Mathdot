import numpy as np,json,base64,hashlib
import baked as B
import physical_variant as P
M=B.M;R=B.R
def encode64(b):return {'sha256':hashlib.sha256(b).hexdigest(),'base64':base64.b64encode(b).decode('ascii')}
out={}
for name,kind,bs,rank in [('wood_floor','spectral',4,True),('fabric_leather_01','spectral',4,True),('rock_04','exemplar',6,False)]:
 A=R.public(name);D=[M.residual(A[y:y+128,x:x+128]) for x,y in [(0,0),(512,0),(0,512),(512,512)]]
 F=B.spectral_field(D,32,count=128)[0] if kind=='spectral' else B.exemplar_field(D,32)
 T=B.tile_codec(F,bs,rank);r={'tile_size':32,'cell_size':32,'blend_width':8,'seed':631,'rank1':rank,'ASTC_block':bs,'scale':T['scale'].tolist(),'center':T['center'].tolist(),'matrix':T['matrix'].T.tolist() if rank else None,'mip_level_files':[[encode64(z) for z in q] for q in T['raws']]}
 if name=='wood_floor':
  h=P.precomp(F[:,:,7],2);scale=float(np.float16(max(abs(h).max(),1e-12)));mips=[]
  while True:
   z=np.rint(np.clip(h/scale*.5+.5,0,1)*255).astype(np.uint8);dec=(z.astype(float)/255*2-1)*scale;mips.append({'dim':len(h),'height_scale':2*scale,'height_mean':scale+float(dec.mean()),**encode64(z.tobytes())})
   if len(h)==1:break
   h=B.mip(h[:,:,None])[:,:,0]
  r['physical_R8_height_gain2']=mips
 out[name]=r
print(json.dumps(out))
