from pathlib import Path
import json,zipfile,hashlib
root=Path(__file__).parent;r=json.loads((root/'results.json').read_text());out=root/'archives';out.mkdir(exist_ok=True);manifest={}
for name,row in r.items():
 p=out/(name+'.zip')
 members={'result.json':json.dumps(row,indent=2).encode()}
 for f in sorted((root/'payloads').glob(name+'-*')):
  if f.name.endswith('-godot_rgb.bc5'):
   assert f.read_bytes()==(f.parent/f.name.replace('-godot_rgb.bc5','-godot.bc5')).read_bytes()
   continue
  members[f.name]=f.read_bytes()
 with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in members.items():
   i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 with zipfile.ZipFile(p) as z:assert all(z.read(n)==b for n,b in members.items())
 manifest[p.name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'members':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in members.items()}}
(root/'archive-manifest.json').write_text(json.dumps(manifest,indent=2));print([(k,v['bytes']) for k,v in manifest.items()])
