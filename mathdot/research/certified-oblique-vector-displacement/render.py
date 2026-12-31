import numpy as np,json,subprocess
from scipy.spatial import cKDTree
from study import *
from guard import exact_error,exact_oblique
def native(P,Nn,F,target,tag):
 with open(tag+'.bin','wb')as f:np.asarray([P.size//3,F.size],np.uint32).tofile(f);P.reshape(-1,3).astype(np.float32).tofile(f);Nn.astype(np.float32).tofile(f);F.astype(np.uint32).tofile(f)
 subprocess.run(['./native',tag+'.bin',tag+'.out',str(target),'lock'],check=True)
 with open(tag+'.out','rb')as f:n,m=np.fromfile(f,np.uint32,2);p=np.fromfile(f,np.float32,3*n).reshape(-1,3);nn=np.fromfile(f,np.float32,3*n).reshape(-1,3);ff=np.fromfile(f,np.uint32,m).reshape(-1,3)
 return p,nn,ff
def codec(A):
 Q,q,s=qs(A,16);v=q.astype(np.int16).view(np.uint16).reshape(-1,3);v=np.c_[v,np.zeros(len(v),np.uint16)].astype(np.uint16)
 with open('codec.bin','wb')as f:np.array([len(v)],np.uint32).tofile(f);v.tofile(f)
 return int(subprocess.check_output(['./codec','codec.bin']))+12
def bary(n):
 b=[];idx={}
 for i in range(n+1):
  for j in range(n+1-i):idx[i,j]=len(b);b.append([1-(i+j)/n,i/n,j/n])
 F=[]
 for i in range(n):
  for j in range(n-i):
   F.append([idx[i,j],idx[i+1,j],idx[i,j+1]])
   if i+j<n-1:F.append([idx[i+1,j],idx[i+1,j+1],idx[i,j+1]])
 return np.array(b),np.array(F)
def native_ideal_normals(M,P,Nn,F):
 p,n,f=M;lev=max(1,int(np.sqrt(len(F)/len(f))));b,z=bary(lev);Q=np.einsum('vi,fik->fvk',b,p[f]).reshape(-1,3);I=cKDTree(P.reshape(-1,3)).query(Q)[1];Z=(z[None]+np.arange(len(f))[:,None,None]*len(b)).reshape(-1,3)
 return Q,Nn[I],Z
def top(P,B,F,tag):
 with open(tag+'.top.bin','wb')as f:np.asarray([P.size//3,len(F)],np.uint32).tofile(f);P.astype(np.float64).tofile(f);F.astype(np.uint32).tofile(f)
 msg=subprocess.check_output(['./top',tag+'.top.bin',tag+'.top.out']).decode().strip()
 with open(tag+'.top.out','rb')as f:h=np.fromfile(f,np.float64,M*M).reshape(M,M);n=np.fromfile(f,np.float64,M*M*3).reshape(-1,3)
 Q=B.copy();Q[...,2]=h;return Q,n,msg
def transform(M,t):
 P,N,F=M;a=.17*np.sin(2*PI*t);R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]);A=np.array([[1,.07*t,0],[0,1,.03*t],[0,0,.95+.1*t]]);T=R@A
 return P@T.T,unit(N@np.linalg.inv(T)),F
def camera(t,i):
 dirs=[np.array([.08,-.12,.79]),np.array([.72,.15,.19]),np.array([-.70,.12,.14]),np.array([.48,-.55,.04])]
 a=.22*np.sin(2*PI*t);R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]);eye=R@dirs[i];Z=unit(np.array([0,0,.015])-eye);X=unit(np.cross(Z,[0,0,1]));Y=np.cross(X,Z);return eye,np.stack([X,Y,Z],1)
def run():
 D={}
 for fn in ['study.jsonl','ornate.jsonl','strong.jsonl']:
  for x in open(fn):
   a=json.loads(x);D.setdefault(a['kind'],[]).append(a)
 for k in ['constant','varying','chip','shear','height','ornate','ornate_chip']:
  X=np.load(k+'.npz');P=X['P'];B=X['B'];F=X['F'];Nn,_=geomnormal(P,F);data=[a for a in D[k]if a.get('eligible')]
  direct=min([a for a in data if a['method'].startswith('director')],key=lambda a:a['raw'])
  vs=[a for a in data if not a['method'].startswith('director')and not a['method'].startswith('vector_down')];best=min(vs,key=lambda a:a['raw']);vbest=min([a for a in vs if a['method'].startswith('vector')or a['method'].startswith('channel')],key=lambda a:a['raw'])
  def get(a):return np.load(k+'.'+a['method']+'.npy')if a['method'].startswith('channel')else X[a['method']]
  Q=get(direct);Z=get(best);V=get(vbest)
  for name,Z0 in [('director',Q),('best',Z),('vector_best',V)]:
   E=exact_error(P,Z0,F);G=exact_oblique(Z0,X['k']);assert E['certified'] and G['certified']
   print(json.dumps(dict(kind=k,method=name,source_method={'director':direct,'best':best,'vector_best':vbest}[name]['method'],exact_errors=E,exact_oblique=G)),flush=True)
  models=[('ref',(P.reshape(-1,3),Nn,F))]
  for name,Q0 in [('director',Q),('best',Z),('vector_best',V),('vector16',X['vector16']),('scalar',X['scalar'])]:
   n,_=geomnormal(Q0,F);models.append((name,(Q0.reshape(-1,3),n,F)))
  models.append(('scalar_normal_oracle',(X['scalar'].reshape(-1,3),Nn,F)))
  if k!='shear':
   Q0,n,msg=top(P,B,F,k);n0,_=geomnormal(Q0,F);models.append(('top_height',(Q0.reshape(-1,3),n0,F)));models.append(('top_normal_oracle',(Q0.reshape(-1,3),n,F)));print(json.dumps(dict(kind=k,method='top_layer',result=msg)),flush=True)
  budget=direct['raw'];target=max(512,int(budget/14));M0=native(P,Nn,F,target,k+'.native');bytes0=len(M0[0])*16+len(M0[2])*6
  # Exact actual source budget, choose lower target if needed (border lock may prevent reach).
  if bytes0>budget:
   target=max(512,int(target*budget/bytes0)-16);M0=native(P,Nn,F,target,k+'.native2');bytes0=len(M0[0])*16+len(M0[2])*6
  M1=native_ideal_normals(M0,P,Nn,F);models.extend([('native_budget',M0),('native_normal_oracle',M1)])
  print(json.dumps(dict(kind=k,method='native_storage',director_raw=budget,native_vertices=len(M0[0]),native_tri=len(M0[2]),native_bytes=bytes0,native_ideal_tri=len(M1[2]),codec_full_pos=codec(P),codec_full_vector=codec(P-B),full_vertices=P.size//3,full_tri=len(F))),flush=True)
  for ci in range(4):
   for fr,t in enumerate(np.linspace(0,1,4)):
    eye,Z=camera(t,ci)
    with open(f'{k}.{ci}.{fr}.txt','w')as f:
     f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,Z.ravel()))+'\n')
     for lab,A in models:
      p,n,T=transform(A,t);f.write(f'{lab} {len(p)} {len(T)}\n');np.savetxt(f,np.c_[p,n],fmt='%.10g');np.savetxt(f,T[:,[0,2,1]],fmt='%d')
if __name__=='__main__':run()
