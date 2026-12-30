import json,hashlib,urllib.request,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
m=json.loads((P/'bc7-source.json').read_text());D=P/'vendor-bc7';D.mkdir(exist_ok=True)
for k,v in m['files'].items():
 b=urllib.request.urlopen(v['url'],timeout=60).read()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==v['sha']
 (D/k).write_bytes(b)
subprocess.run(['g++','-O2','-shared','-fPIC','-I'+str(D),str(P/'bc7_wrapper.cpp'),str(D/'bc7enc.cpp'),str(D/'bc7decomp.cpp'),'-o',str(P/'bc7-wrapper.so')],check=True)
print('Compiled',m['sha'],'binary SHA256',hashlib.sha256((P/'bc7-wrapper.so').read_bytes()).hexdigest())
