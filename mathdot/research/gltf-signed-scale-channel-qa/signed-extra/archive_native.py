"""Archive actual Godot float32 numeric fields losslessly at native scalar precision."""
import numpy as np,json,gzip,sys
from pathlib import Path
fields=['vertices','weights','bind','rest','local_rest','initial','poses','local_poses','native_points','skeleton_global','mesh_global']
if len(sys.argv)>1 and sys.argv[1]=='restore':
    meta=json.load(gzip.open('native.metadata.json.gz'));raw=gzip.decompress(b''.join(p.read_bytes() for p in sorted(Path('.').glob('native.f32.gz.part*'))))
    for r in meta['rows']:
        for name in fields:
            off,shape=r[name];n=int(np.prod(shape))*4
            r[name]=np.frombuffer(raw[off:off+n],'<f4').astype(float).reshape(shape).tolist()
    Path('native.json').write_text(json.dumps(meta,separators=(',',':')))
else:
    data=json.load(open('native.json'));raw=bytearray();err=0.
    for r in data['rows']:
        for name in fields:
            x=np.array(r[name]);a=x.astype('<f4');err=max(err,float(np.max(abs(x-a.astype(float)))))
            r[name]=[len(raw),list(a.shape)];raw+=a.tobytes()
    Path('native.f32.gz').write_bytes(gzip.compress(bytes(raw),mtime=0))
    Path('native.metadata.json.gz').write_bytes(gzip.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    print('native fields rows',len(data['rows']),'max JSON numerical rounding vs native float32',err)
