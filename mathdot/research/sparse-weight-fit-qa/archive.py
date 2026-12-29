import numpy as np,json,gzip,sys
from pathlib import Path
if len(sys.argv)>1 and sys.argv[1]=='restore':
    raw=gzip.decompress(b''.join(p.read_bytes() for p in sorted(Path('.').glob('native.f32.gz.part*'))))
    out=[];i=0
    while i<len(raw):
        n=raw[i];i+=1;size=12*n*3*4
        out.append(np.frombuffer(raw[i:i+size],'<f4').astype(float).reshape(12,n,3).tolist());i+=size
    Path('native.json').write_text(json.dumps(out,separators=(',',':')))
else:
    rows=json.load(open('native.json'));parts=[];err=0
    for r in rows:
        x=np.array(r);n=x.shape[1];f=x.astype('<f4');err=max(err,float(np.max(abs(x-f.astype(float)))));parts.append(bytes([n])+f.tobytes())
    Path('native.f32.gz').write_bytes(gzip.compress(b''.join(parts),mtime=0))
    for f in ['solutions','relative_solutions']:
        rows=json.load(open(f+'.json'))['rows']
        o=[{'family':r['family'],'k':r['k'],'n':r['n'],'q':r['q'],'accepted':r.get('accepted',None)} for r in rows]
        Path(f+'_codes.json.gz').write_bytes(gzip.compress(json.dumps(o,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    print('native exact float32 archive rows',len(rows),'max JSON rounding',err)
