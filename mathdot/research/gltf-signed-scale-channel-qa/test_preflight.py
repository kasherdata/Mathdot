"""Read the actual fixed synthetic native test GLBs, never modify them."""
import json,struct,sys,math
from pathlib import Path
from hemisphere_preflight import *
def fixture_read(path):
 raw=path.read_bytes();magic,ver,total=struct.unpack_from('<III',raw);assert (magic,ver,total)==(0x46546c67,2,len(raw))
 n,typ=struct.unpack_from('<II',raw,12);assert typ==0x4e4f534a;D=json.loads(raw[20:20+n]);off=20+n;size,typ=struct.unpack_from('<II',raw,off);assert typ==0x004e4942;B=raw[off+8:off+8+size]
 def acc(i,width):
  a=D['accessors'][i];v=D['bufferViews'][a['bufferView']];assert a['componentType']==5126 and 'sparse' not in a and 'byteStride' not in v and v['buffer']==0
  o=v.get('byteOffset',0)+a.get('byteOffset',0);return list(struct.iter_unpack('<'+'f'*width,B[o:o+4*width*a['count']]))
 node=next(i for i,n in enumerate(D['nodes']) if n['name']=='Bone1');n=D['nodes'][node];Q=[];S=[];qm=sm='LINEAR'
 for a in D['animations']:
  for c in a['channels']:
   if c['target']['node']!=node:continue
   sam=a['samplers'][c['sampler']];times=[x[0] for x in acc(sam['input'],1)];assert all(math.isfinite(x) for x in times) and all(a<b for a,b in zip(times,times[1:]));kind=c['target']['path']
   if kind=='rotation':Q=acc(sam['output'],4);qm=sam.get('interpolation','LINEAR');assert len(Q)==len(times)
   if kind=='scale':S=acc(sam['output'],3);sm=sam.get('interpolation','LINEAR');assert len(S)==len(times)
 return check([stored_f32(x) for x in n['scale']],[stored_f32(x) for x in n['rotation']],S,Q,sm,qm)
def expect(result,want):assert (result.startswith('STRUCTURAL') if want=='PASS' else result==want),(result,want)
paths=[Path(x) for x in sys.argv[1:]];assert len(paths)==3
for p in paths[:2]:
 fs=sorted(p.glob('*_original.glb'));assert len(fs) in [18,24];counts={}
 for file in fs:
  z=fixture_read(file);expect(z,'PASS');counts[z]=counts.get(z,0)+1
 print(p.name,'actual original ordinary fixture records',len(fs),counts)
fs=sorted(paths[2].glob('*_original.glb'));assert len(fs)==16;counts={}
for file in fs:
 i=int(file.name[4:6]);z=fixture_read(file);expect(z,'HALF_TURN_CLEARANCE' if i<12 else 'PASS');counts[z]=counts.get(z,0)+1
print('independent actual original challenging fixture records',len(fs),counts)
q=[0.,0.,0.,1.];s=[-1.,1.,1.];P='PASS'
for name,res,want in [
 ('constant omitted',check(s,q,[],[]),P),
 ('scale-only',check(s,q,[s,[-2.,1.,1.]],[]),P),
 ('exact half-turn',check(s,q,[],[q,[1.,0.,0.,0.]]),'HALF_TURN_CLEARANCE'),
 ('antipodal same rotation',check(s,q,[],[q,[0.,0.,0.,-1.]]),P),
 ('sign-change',check(s,q,[[1.,1.,1.]],[]),'SIGN_CHANGE'),
 ('zero',check(s,q,[[0.,1.,1.]],[]),'ZERO_OR_INVALID_SCALE'),
 ('invalid scale',check(s,q,[[float('nan'),1.,1.]],[]),'ZERO_OR_INVALID_SCALE'),
 ('nonunit',check(s,q,[],[[0.,0.,0.,2.]]),'NONUNIT_OR_NOT_STORED_F32'),
 ('cubic',check(s,q,[],[],rotation_mode='CUBICSPLINE'),'UNSUPPORTED_INTERPOLATION'),
 ('step',check(s,q,[],[],scale_mode='STEP'),'UNSUPPORTED_INTERPOLATION'),
 ('tiny input',check(s,q,[],[q,[stored_f32(2**-140),0.,0.,1.]]),'SUBNORMAL_INPUT'),
 ('tiny product',check(s,q,[],[[stored_f32(2**-80),0.,0.,1.],[stored_f32(2**-80),0.,0.,1.]]),'TINY_PRODUCT')]:
 expect(res,want);print(name,res)
print('PASS all represented-source preflight checks; no automatic rewrite or native end-to-end certification')
