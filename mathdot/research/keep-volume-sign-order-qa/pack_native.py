import numpy as np,json,struct,sys,gzip
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='restore':
    raw=gzip.decompress(b''.join(p.read_bytes() for p in sorted(Path('.').glob('native.f32.gz.part*'))))
    i=0;out=[]
    while i<len(raw):
        n=raw[i];i+=1
        x=np.frombuffer(raw[i:i+17*n*4],'<f4').astype(float).reshape(n,17);i+=17*n*4
        out.append({'w':x[:,0].tolist(),'r':x[:,1:10].reshape(n,3,3).tolist(),'t':x[:,10:13].tolist(),'native_quaternion':x[:,13:17].tolist()})
    Path('native.json').write_text(json.dumps(out,separators=(',',':')))
else:
    d=json.load(open('native.json'));parts=[];err=0
    for r in d:
        n=len(r['w']);x=np.concatenate([np.array(r['w'])[:,None],np.array(r['r']).reshape(n,9),np.array(r['t']),np.array(r['native_quaternion'])],axis=1)
        f=x.astype('<f4');err=max(err,float(np.max(abs(x-f.astype(float)))))
        parts.append(bytes([n])+f.tobytes())
    raw=b''.join(parts);Path('native.f32.gz').write_bytes(gzip.compress(raw,mtime=0))
    print('native float32 field count',len(d),'max JSON serialization vs exact float32',err)
