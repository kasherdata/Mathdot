import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]).read_bytes()
assert hashlib.sha1(b'blob '+str(len(p)).encode()+b'\0'+p).hexdigest()=="d001bd4c55423da97066524ae892c890f3f6e7e7"
s=p.decode()
starts=[];at=0
while True:
 q=s.find("uint cluster_get_range_clip_mask(",at)
 if q<0: break
 e=s.index("\n}",q)+2
 starts.append(s[q:e]);at=e
assert len(starts)==2 and starts[0]==starts[1]
Path("baseline.inc").write_text(starts[0]+"\n")
