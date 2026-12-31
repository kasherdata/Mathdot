#!/usr/bin/env python3
"""Verify metadata rows match exact pinned work index, regenerate P1 queue (no network)."""
import argparse,csv,pathlib,collections,json,re
def tsv(path):
 with path.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))
p=argparse.ArgumentParser();p.add_argument('index',type=pathlib.Path);p.add_argument('survey',type=pathlib.Path);a=p.parse_args()
src=[r for f in sorted(a.index.glob('part-*.tsv')) for r in tsv(f)]
expected={r['repository']+'/'+r['work_path'] for r in src}
ar=[r for f in sorted((a.survey/'checkpoints').glob('batches-*.tsv')) for r in tsv(f)]
non=tsv(a.survey/'non-arxiv-source-metadata.tsv')
keys=[r['work'] for r in ar+non];got=set(keys)
assert len(src)==24834 and len(expected)==24834
assert len(ar)==24668 and len(non)==166
assert len(keys)==len(got)==len(expected) and got==expected
assert all(r['version_url'] for r in ar)
def norm(r):
 s=r['work'].split('/arxiv/',1)[1]
 return re.sub(r'-(\d{7})$',r'/\1',s)
assert all(norm(r)==r['id'] for r in ar)
assert all(r['title'] for r in ar if r['status']=='METADATA_ONLY_NOT_PROOF_READ')
assert all(r['title'] for r in non if r['status']=='PINNED_TITLE_METADATA_ONLY')
p1=sorted((r for r in ar if r['priority']=='P1'),key=lambda r:(-int(r['score']),r['primary'],r['id']))
assert len(p1)==1131
print(json.dumps({'expected':len(expected),'arxiv':len(ar),'nonarxiv':len(non),'missing':0,'extra':0,'duplicates':0,'id_mismatches':0,'priority':dict(collections.Counter(r['priority'] for r in ar)), 'status':dict(collections.Counter(r['status'] for r in ar)), 'P1':len(p1)},indent=2))
