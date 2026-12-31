"""truth.py <folder of the run with frame generation> <folder of the true pictures>: generated pictures against really drawn ones of the same moment"""
import sys,glob,os,struct
import numpy as np
from PIL import Image
G=''
a,b=sys.argv[1:3]
T={int(os.path.basename(f)[5:9]):np.asarray(Image.open(f).convert('RGB')).astype(int) for f in sorted(glob.glob(G+b+'/true_*.png'))}
def raw(f):
    d=open(f,'rb').read(); w,h=struct.unpack('<II',d[:8]); return np.frombuffer(d,np.uint8,offset=8).reshape(h,w,4)[:1080,:1920,:3].astype(int)
S=lambda x,y:np.abs(x-y).mean()
for f in sorted(glob.glob(G+a+'/*_between.raw')):
    n=os.path.basename(f)[:4]; out=[]
    for k in('between','real'):
        p=raw(f.replace('between',k)); r=sorted((S(p,t),m) for m,t in T.items())[:3]; out.append(k+' nearest '+', '.join(f'{m} ms ({d:.2f})' for d,m in r))
        if k=='between':
            m=r[0][1]; e=np.abs(p-T[m]).max(2); q=[np.asarray(p,np.uint8),np.asarray(T[m],np.uint8),np.repeat(np.minimum(e*3,255).astype(np.uint8)[:,:,None],3,2)]
            Image.fromarray(np.concatenate(q,1)).save(f'{G}{a}/{n}_made_true_error.png',compress_level=1)
    print(a,n,' | '.join(out))
