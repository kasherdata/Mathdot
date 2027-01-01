"""Materialize only the pinned, license-listed public showcase inputs."""
import concurrent.futures,hashlib,json,urllib.request,subprocess,sys
from pathlib import Path,PurePosixPath
from PIL import Image
ROOT=Path(__file__).parent
ASSETS=ROOT/'assets'
UA='Mathdot-Showcase/1.0 (public graphics benchmark; Poly Haven CC0)'
def fetch(row):
 p=PurePosixPath(row['path']);url=row['url'];size=row['bytes']
 if p.is_absolute() or '..' in p.parts or not url.startswith('https://dl.polyhaven.org/') or size>50_000_000 or row.get('license')!='CC0':raise ValueError('unexpected asset path/license/size')
 path=ASSETS/str(p);path.parent.mkdir(parents=True,exist_ok=True)
 def valid(data):return len(data)==size and hashlib.sha256(data).hexdigest()==row['sha256'] and hashlib.md5(data).hexdigest()==row['md5']
 if path.exists() and valid(path.read_bytes()):return str(path)
 req=urllib.request.Request(url,headers={'User-Agent':UA})
 with urllib.request.urlopen(req,timeout=120) as response:data=response.read(size+1)
 if not valid(data):raise ValueError('asset changed '+str(p))
 path.write_bytes(data);return str(path)
def main():
 rows=json.loads((ROOT/'polyhaven_assets.json').read_text());assert len(rows)==74 and sum(x['bytes'] for x in rows)==92927822
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  for p in pool.map(fetch,rows):print('Verified',p,flush=True)
 subprocess.run([sys.executable,str(ROOT/'fetch_rocketbox.py')],check=True)
 src=ROOT/'rocketbox_source';out=src/'Derived';out.mkdir(exist_ok=True)
 for p in sorted((src/'Textures').glob('*.tga')):
  im=Image.open(p);im.thumbnail((1024,1024),Image.Resampling.LANCZOS)
  if 'opacity' in p.stem or 'normal' in p.stem:im.save(out/(p.stem+'.png'),optimize=True)
  else:im.convert('RGB').save(out/(p.stem+'.jpg'),quality=94,subsampling=0)
 subprocess.run(['blender','-b','-t','2','--python-exit-code','1','--python',str(ROOT/'convert_avatar.py')],check=True)
 avatar=ASSETS/'avatar/rocketbox_f018.glb';assert avatar.is_file() and avatar.stat().st_size>1_000_000
 total=sum(p.stat().st_size for p in ASSETS.rglob('*') if p.is_file());assert total<150_000_000,(total,'asset budget')
 print('SHOWCASE_ASSET_BYTES',total,'avatar_sha256',hashlib.sha256(avatar.read_bytes()).hexdigest())
if __name__=='__main__':main()
