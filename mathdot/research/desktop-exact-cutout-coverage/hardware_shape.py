"""Hardware-shaped filtering/storage counterproposal, actual BC1 binary-base codec and affine count tails.
No real GPU sampling; F32 point arithmetic is not physical hardware filter precision.
"""
import sys,runpy,json
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]).resolve();sys.argv=['main.py','library',str(P)];g=runpy.run_path(str(P/'main.py'));R=g['R'];N=128
out={}
for k in g['MASKS'][:-1]:
 A=g['source'](k);M=R.chain(A);al,payload,off=g['alpha_counts'](A[:,:,8]);m0=al[0]
 B,bb,raw=g['block'](np.repeat(m0[:,:,None],3,axis=-1),'DXT1')
 assert np.array_equal(B[:,:,0],m0)
 # Exact ideal affine decoded count per mip; R8 covers l1..3; R32F tail 4..7.
 # Hardware normalized filtering is affine, but precision/tie behavior requires native validation.
 ideal=[m0];encoded=[B[:,:,0].astype(np.float32)];scale=[1.]
 for l in range(1,8):
  d=4**l;c=np.rint(al[l]*d).astype(int)
  if l<=3:
   mult=255//d;q=(c*mult).astype(np.uint8);enc=q.astype(float)/255;factor=255/(mult*d)
   assert np.max(abs(enc*factor-al[l]))<1e-14
   encoded.append(enc.astype(np.float32));scale.append(factor)
  else:encoded.append(al[l].astype(np.float32));scale.append(1.)
  ideal.append(encoded[-1].astype(float)*scale[-1])
 # Distinct native mip sample then scale, blend; float64 models ideal affine maps, F32 stored normalized approximants.
 rng=np.random.default_rng(883);uv=rng.random((4096,2));lod=rng.uniform(0,7,4096)
 y,x=np.mgrid[:N,:N];q=np.stack(((x+.5)/N,(y+.5)/N),-1).reshape(-1,2)
 uv=np.concatenate((uv,q+np.array([.5/N,0]),q));lod=np.concatenate((lod,np.ones(len(q)),np.full(len(q),2)))
 D=R.tri(M,uv,lod)[:,8]
 chain=[];forbid=[]
 for l in range(8):
  v=np.zeros_like(M[l]);v[:,:,8]=ideal[l];chain.append(v)
 S=R.tri(chain,uv,lod)[:,8]
 d={'bc1_base_bytes':bb,'bc1_base_exact_all':bool(np.array_equal(B[:,:,0],m0)),'bc1_base_sha256':__import__('hashlib').sha256(raw).hexdigest(),'packed_alpha_bytes':len(payload)+32,'bc1base_packedtail_bytes':bb+(len(payload)+32-2048-4)+8,'bc1base_R8tail_R32Ftail_bytes':bb+sum((N>>l)**2 for l in range(1,4))+sum(4*(N>>l)**2 for l in range(4,8))+32,'r16f_exact_low_tail_R32_bytes':sum(2*(N>>l)**2 for l in range(6))+sum(4*(N>>l)**2 for l in range(6,8))+32,'queries':len(D),'normalized_float32_stored_then_affine_decode_max_abs':float(np.max(abs(S-D))),'class_diffs_vs_exact_continuous':int(np.sum((S>=.5)!=(D>=.5))),'class_diffs_outside_2e-6_diagnostic':int(np.sum(((S>=.5)!=(D>=.5))&(abs(D-.5)>2e-6))),'binary_bc1_alpha_lod0_exact_point':True}
 out[k]=d;print(k,d)
(P/'hardware-shape-results.json').write_text(json.dumps(out,indent=2))
