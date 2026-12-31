from pathlib import Path
import urllib.request,json,hashlib
from PIL import Image
ROOT=Path(__file__).parent
expected={"wood_floor":{"url":"https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/wood_floor/wood_floor_nor_gl_1k.png","md5":"2ae3e80b1a9b5e0aba44047839b75837","size":4873122,"sha256":"70e1a41420a161bb7dd046b1e6c5e5d4cbacb681f1731279c06ffd54855682c6"},"fabric_leather_01":{"size":1793187,"md5":"03d957452528dc9d26894cea054be207","url":"https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/fabric_leather_01/fabric_leather_01_nor_gl_1k.png","sha256":"dfdc5cf745c3a8223a19eb5603f9b42ab96e56024bfdffe9a33d9300c87ef764"},"denim_fabric":{"size":1558753,"md5":"a69dde8ef7f9943fe3a62805b5357eb2","url":"https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/denim_fabric/denim_fabric_nor_gl_1k.png","sha256":"4f79950c299e972f0fd3edaa5a6c0cdb625ae7c413c1b90e8da51d9cff7ae685"},"rock_04":{"size":2167854,"md5":"8db7a7f8585aae6441870f1045990322","url":"https://dl.polyhaven.org/file/ph-assets/Textures/png/1k/rock_04/rock_04_nor_gl_1k.png","sha256":"50fbc3c05987f368eb50b110c5574baf556d19448aa1558f8d4fad1d0897622d"}}
records={}
for a,f in expected.items():
 try:
  p=ROOT/(a+'.png'); q=urllib.request.Request(f['url'],headers={'User-Agent':'Mathdot-public-CC0-normal-research'})
  if not p.exists(): p.write_bytes(urllib.request.urlopen(q,timeout=60).read())
  b=p.read_bytes(); assert hashlib.md5(b).hexdigest()==f['md5']; assert hashlib.sha256(b).hexdigest()==f['sha256']
  records[a]={'url':f['url'],'sha256':hashlib.sha256(b).hexdigest(),'md5':f['md5'],'map':'nor_gl','shape':Image.open(p).size,'license':'CC0 https://polyhaven.com/license'}
 except Exception as e: records[a]={'error':repr(e)}
(ROOT/'sources.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
