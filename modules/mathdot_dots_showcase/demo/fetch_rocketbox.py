"""Pinned public MIT Microsoft Rocketbox avatar, local staging only."""
import hashlib, json, urllib.request, concurrent.futures
from pathlib import Path
ROOT=Path(__file__).parent/'rocketbox_source'
PIN='0943055db6ec570bcef9f2c8b41c9e5467c808f9'
BASE='https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/'+PIN+'/'
ASSET='Assets/Avatars/Adults/Female_Adult_15/'
FILES=[('Export/Female_Adult_15.fbx',651088,'4ba89224f99fb8b9139f6c6ed31927238bd1f565'),('Export/Female_Adult_15_facial.fbx',2206336,'282e9d33b9fa2922973f951452c28b928c8a36f7'),('Textures/f018_body_color.tga',12582956,'4636f4dbe6da255187038d7765d8786abdcda393'),('Textures/f018_body_normal.tga',12582956,'3619d3a63c2effbc69c1c4e17901003ac091c219'),('Textures/f018_body_specular.tga',12582956,'3f967477865ecbee50f38d80d8bf59d7135940d6'),('Textures/f018_head_color.tga',12582956,'5e35ad71ccf6cac670a3c55a8aecfee4e4c7038c'),('Textures/f018_head_normal.tga',12582956,'b7c016147cf2efd5496688d0bc7632131fb38aff'),('Textures/f018_head_specular.tga',12582956,'35ee362c09d8b37ba82dc0fe6495fea9094f326a'),('Textures/f018_opacity_color.tga',16777260,'8fcbb41c3d537049e0ed1b6e07d0c94bb6a8e3fb')]
def get(row):
 rel,size,sha=row;path=ROOT/rel;path.parent.mkdir(parents=True,exist_ok=True)
 url=BASE+ASSET+rel
 req=urllib.request.Request(url,headers={'User-Agent':'Mathdot-Showcase/1.0'})
 if path.exists() and path.stat().st_size==size:b=path.read_bytes()
 else:
  with urllib.request.urlopen(req,timeout=120) as res:b=res.read(size+1)
 if len(b)!=size or hashlib.sha1(f'blob {size}\0'.encode()+b).hexdigest()!=sha:raise ValueError('pinned Git blob mismatch '+rel)
 path.write_bytes(b)
 print(rel,len(b),flush=True)
 return {'path':rel,'url':url,'bytes':size,'git_blob':sha,'sha256':hashlib.sha256(b).hexdigest(),'license':'MIT'}
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(get,FILES))
 req=urllib.request.Request(BASE+'LICENSE.md',headers={'User-Agent':'Mathdot-Showcase/1.0'})
 with urllib.request.urlopen(req,timeout=30) as r:b=r.read(4096)
 if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!='9bcfb3ece5301a55d3a41bbd00a029ab27d61d13':raise ValueError('license mismatch')
 (ROOT/'LICENSE.md').write_bytes(b)
 (ROOT/'source_manifest.json').write_text(json.dumps({'commit':PIN,'license_url':BASE+'LICENSE.md','files':rows},indent=2))
