"""Archive actual compressed native payloads for future hardware fixture (one cutout material).
Same encoder/provenance as main.py, source masks and exact sidecar unchanged.
"""
import sys,runpy,json,hashlib,base64
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]).resolve();sys.argv=['main.py','library',str(P)]
g=runpy.run_path(str(P/'main.py'));M=g['R'].chain(g['source']('cutout'))
alpha=json.loads((P/'native-alpha.json').read_text())['cutout']['plain']
rows={}
for mode in ['BC','BC7']:
 for style in ['native','split']:
  if style=='split' and mode=='BC':continue
  levels=[];blob=bytearray()
  for l,a in enumerate(M):
   al=None if style=='split' else np.array(alpha[l],dtype=float).reshape(len(a),len(a))/255
   _,size,blocks=g['native'](a,mode,al);assert sum(map(len,blocks))==size
   level={'size':len(a),'planes':[]}
   for block in blocks:
    level['planes'].append({'offset':len(blob),'bytes':len(block),'sha256':hashlib.sha256(block).hexdigest()});blob.extend(block)
   levels.append(level)
  name=mode+'-'+style;rows[name]={'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'levels':levels}
  s=base64.b64encode(blob).decode()
  for p in range(0,len(s),12000):(P/(name+'-payload-'+str(p//12000)+'.b64')).write_text(s[p:p+12000]+'\n')
al,payload,off=g['alpha_counts'](M[0][:,:,8]);rows['packed-alpha']={'bytes':len(payload),'offsets':off,'sha256':hashlib.sha256(payload).hexdigest(),'metadata_bytes':32}
(P/'packed-alpha-payload.b64').write_text(base64.b64encode(payload).decode()+'\n')
rows['bc7_compare']=g['BC7_COMPARE']
(P/'payload-manifest.json').write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
