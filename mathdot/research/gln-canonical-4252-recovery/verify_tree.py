import csv,json,pathlib,urllib.request,concurrent.futures
root=pathlib.Path(__file__).parent
rows=list(csv.DictReader(open(root/'canonical-4252.tsv'),delimiter='\t'))
r=json.load(open(root/'root.json')); tree={a['path']:a['sha'] for a in r['tree'] if a['type']=='tree'}
roots=set(x['module_path'].lstrip(',').split('/')[0] for x in rows)
def get(k):
 p=root/f'{k}.tree.json'
 if not p.exists():
  req=urllib.request.Request(f'https://api.github.com/repos/constantterm/gln/git/trees/{tree[k]}?recursive=1',headers={'User-Agent':'Mathdot-public-GLn-metadata-audit'})
  with urllib.request.urlopen(req,timeout=45) as f: p.write_bytes(f.read())
 data=json.load(open(p))
 return k,data.get('truncated'),{k+'/'+a['path']:a['sha'] for a in data['tree'] if a['type']=='blob'}
M={}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as t:
 for k,trunc,m in t.map(get,sorted(roots)):
  print(k,'truncated',trunc,'blobs',len(m),flush=True);M.update(m)
mismatch=[]; repaired=[];verified=[]
for row in rows:
 p=row['module_path'];blob=row['source_blob_sha']
 if M.get(p)!=blob:
  if p.startswith(',') and M.get(p[1:])==blob:
   repaired.append((p,p[1:],blob));row['module_path']=p[1:];verified.append(row)
  else: mismatch.append((p,blob,M.get(p)))
 else: verified.append(row)
print('initial rows',len(rows),'verified',len(verified),'mismatch',len(mismatch),'corrected comma',len(repaired),'unique canonical',len(set(x['module_path'] for x in verified)))
print('mismatch examples',mismatch[:10])
with open(root/'metadata-mismatch.tsv','w') as f:
 for a in mismatch:f.write('\t'.join(str(x) for x in a)+'\n')
with open(root/'corrected-comma.tsv','w') as f:
 for a in repaired:f.write('\t'.join(a)+'\n')
with open(root/'verified-canonical.tsv','w') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(sorted(verified,key=lambda x:x['module_path']))
