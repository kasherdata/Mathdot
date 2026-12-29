"""Read captured native log and independently challenge exact research candidate.
Usage: python challenge.py /path/to/witness_final.py native_plane.log
"""
import importlib.util,sys,json,hashlib, numpy as np
p=sys.argv[1]
raw=open(p,'rb').read()
blob=hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()
assert blob=='e5a177f95904a4bbaabab7a3735ee377d7a426dd',blob
spec=importlib.util.spec_from_file_location('exact_witness',p)
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
j=json.loads(next(l for l in open(sys.argv[2]) if l.startswith('{')))
A=[tuple(p) for p in j['chart_A']];B=[tuple(p) for p in j['chart_B']];n=(0.,0.,-1.);d=-B[0][2]
r,pairs,_=w.candidate(A,B,n,d,n,j['old_pairs']>0,tuple(j['origin']),mode='clip')
world=np.array(j['world_B'],dtype=np.float32);a,b,c=world[:3]
world_cross=np.cross(a-c,a-b)
print('actual ordered hull',len(A),len(B),'old',j['old_pairs'],'overlap',j['overlap'],'source world cross',world_cross,'model candidate',r,len(pairs),'margin',32*w.EPS32*max(map(abs,j['origin'])),'depth',d)
print('pairs',pairs)
assert j['overlap'] and not j['old_pairs'] and np.array_equal(world_cross,[0,0,0]) and r=='recovered' and len(pairs)==4
