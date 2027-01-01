#!/usr/bin/env python3
"""Diagnostic full 3D cross/reference-normal checks for bounded projected witnesses."""
import argparse,json
from pathlib import Path
from fractions import Fraction
import morph_orientation as m
def edges_for(base,ds,ids,weights,denom,tri,pose):
 a,b,c=ids[3*tri:3*tri+3]
 e0=m.sub(base[b],base[a]);f0=m.sub(base[c],base[a]);e=[x*denom for x in e0];f=[x*denom for x in f0]
 for k,w in enumerate(weights[pose]):
  if w and ds[k] is not None:
   de=m.sub(ds[k][b],ds[k][a]);df=m.sub(ds[k][c],ds[k][a])
   for j in range(3):e[j]+=w*de[j];f[j]+=w*df[j]
 return e,f
def inspect(data,manifest,max_triangles=10000,max_work=2000000,report_limit=1000):
 report=m.validate(data,manifest,max_triangles=max_triangles,max_work=max_work,max_report=report_limit)
 doc,raw=m.unpack_glb(data)
 base,ds,ids,weights,denom,ref=m.select_geometry(doc,raw,manifest,max_triangles)
 counts=dict(report['counts'])
 counts.update({'checked_witnesses':0,'witness_full3d_zero':0,'witness_reference_dot_pos':0,'witness_reference_dot_zero':0,'witness_reference_dot_neg':0,'checked_base_exact_zero':0})
 pose_counts={}
 for d in report['details']:
  tri=d['triangle'];e0,f0=edges_for(base,ds,ids,weights,denom,tri,ref);n0=m.cross(e0,f0)
  if d['status']=='unknown':
   if all(x==0 for x in n0):counts['checked_base_exact_zero']+=1
   continue
  if d['status']!='projected_nonpositive':continue
  witness=[(w['pose'],Fraction(w['weight'])) for w in d['witness']]
  if sum(w for _,w in witness)!=1 or any(w<0 for _,w in witness):raise RuntimeError('invalid internal witness')
  e=[Fraction(0)]*3;f=[Fraction(0)]*3
  for p,w in witness:
   a,b=edges_for(base,ds,ids,weights,denom,tri,p)
   for k in range(3):e[k]+=a[k]*w;f[k]+=b[k]*w
  n=m.cross(e,f);counts['checked_witnesses']+=1
  if all(x==0 for x in n):kind='full3d_zero'
  else:
   v=m.dot(n,n0)
   kind='reference_dot_pos' if v>0 else 'reference_dot_neg' if v<0 else 'reference_dot_zero'
  counts['witness_'+kind]+=1
  tag=kind+'_'+'+'.join(str(p) for p,w in witness if w>0)
  pose_counts[tag]=pose_counts.get(tag,0)+1
 counts['unreported_projected_witnesses']=counts['projected_nonpositive']-counts['checked_witnesses']
 return {'scope':'only reported projected witnesses; exact full 3D cross and neutral-reference dot in mesh local coordinates, not global area/collision validation or rig defect verdict','counts':counts,'pose_counts':pose_counts}
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--glb',required=True);ap.add_argument('--poses',required=True);ap.add_argument('--max-triangles',type=int,default=10000);ap.add_argument('--max-work',type=int,default=2000000);ap.add_argument('--report-limit',type=int,default=1000)
 a=ap.parse_args()
 try:
  result=inspect(m.bounded_read(a.glb,m.MAX_FILE),m.json_data(m.bounded_read(a.poses,m.MAX_MANIFEST)),a.max_triangles,a.max_work,a.report_limit)
 except (m.Unsupported,OSError,TypeError,KeyError,OverflowError,RuntimeError):
  print(json.dumps({'complete':False,'status':'unknown','reason':'unsupported or unavailable diagnostic input'}));return 2
 print(json.dumps(result,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
