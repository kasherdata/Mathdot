import importlib.util,sys,hashlib,numpy as np
p=sys.argv[1];raw=open(p,'rb').read()
assert hashlib.sha1(('blob '+str(len(raw))+'\0').encode()+raw).hexdigest()=='5f7963e2b7ea4a66dc46ae34df58e1b912c031d1'
spec=importlib.util.spec_from_file_location('exact_guard',p);g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
s=np.array([1.2,-.7,-1.3]);q=np.array([0.,0.,0.,1.]);S=np.tile(s,(3,1));Q=np.tile(q,(3,1))
for label,sk,rk,interp in [('signchange',S*np.array([[1,1,1],[1,-1,1],[1,1,1]]),Q,'LINEAR'),('zero',S*np.array([[1,1,1],[1,0,1],[1,1,1]]),Q,'LINEAR'),('cubic',S,Q,'CUBICSPLINE'),('step',S,Q,'STEP'),('negative_zero',S*np.array([[1,1,1],[1,-0.,1],[1,1,1]]),Q,'LINEAR'),('missing_rotation',S,np.empty((0,4)),'LINEAR'),('missing_scale',np.empty((0,3)),Q,'LINEAR')]:
 r=g.canonical_fixed(s,sk,q,rk,interp);print(label,'refuse' if r is None else 'accepted')
 assert (r is None)==(not label.startswith('missing_'))
