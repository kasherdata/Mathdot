import numpy as np,json,subprocess,struct,os
from study import shape,cams,assemble
K=['organic','ribbed','blade','crease']
def read(p):
 with open(p,'rb')as f:
  n,m=struct.unpack('<II',f.read(8));P=np.fromfile(f,dtype='<f4',count=n*3).reshape(-1,3);N=np.fromfile(f,dtype='<f4',count=n*3).reshape(-1,3);F=np.fromfile(f,dtype='<u4',count=m).reshape(-1,3)
 return P,N,F
def write(f,lab,P,N,F):
 f.write(f'{lab} {len(P)} {len(F)}\n');np.savetxt(f,np.concatenate([P,N],1),fmt='%.9g');np.savetxt(f,F,fmt='%d')
def line(f,eye,B):f.write(' '.join(map(str,eye))+'\n'+' '.join(map(str,B.ravel()))+'\n')
for k in K:
 data=np.load(k+'.ref.npz');cs=cams(k);frames=[];native_cache={}
 for z,(eye,B)in enumerate(cs):
  fn=f'{k}.hybrid_frame{z}.txt';frames.append(fn)
  with open(fn,'w')as f:
   line(f,eye,B);write(f,'ref',data['P'],data['N'],data['F'])
   for bud in [16,48]:
    for lab in ['hybrid_screen','hybrid_normal']:
     name=f'{k}.{z}.{bud}.{lab}';d=np.load(name+'.npz');write(f,f'{lab}{bud}',d['P'],d['N'],d['F'])
     n=len(d['F'])
     if n not in native_cache:
      path=f'{k}.native.{n}.src';r=subprocess.run(['./native',k+'.src',path,str(n)],capture_output=True,text=True,check=True);print(r.stderr.strip(),flush=True);native_cache[n]=read(path)
     write(f,f'native_{lab}{bud}',*native_cache[n])
    if k=='crease':
     n=bud*4;path=f'{k}.lock.{n}.src'
     if not os.path.exists(path):r=subprocess.run(['./native',k+'.src',path,str(n),'lock'],capture_output=True,text=True,check=True);print(r.stderr.strip(),flush=True)
     write(f,f'native_lock{bud}',*read(path))
 with open(k+'.hybrid_raster.log','w')as f:subprocess.run(['./raster',*frames],stdout=f,check=True)
