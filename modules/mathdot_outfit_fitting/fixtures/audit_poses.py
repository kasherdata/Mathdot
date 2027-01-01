"""Replay exact Stage2A body topology/self QA, never hide invalid poses."""
import json, pathlib, subprocess, sys, re, concurrent.futures
root=pathlib.Path(__file__).parent
exe=sys.argv[1] if len(sys.argv)>1 else '/tmp/outfit-fixture-body-qa'
tasks=[]
for fn in sorted(root.glob(sys.argv[2] if len(sys.argv)>2 else '*bind8.json')):
 d=json.loads(fn.read_text()); name=fn.stem; faces=d['triangles_clockwise']
 folder=root/'all_pose_meshes'; folder.mkdir(exist_ok=True)
 for pose in d['poses']:
  file=folder/(name+'_'+pose['name']+'.txt')
  v=pose['positions']
  with file.open('w') as out:
   print(len(v),len(faces),file=out)
   for p in v: print(*p,file=out)
   for f in faces: print(*f,file=out)
  tasks.append((name,pose['name'],pose['withheld'],pose.get('blender_cpu_lbs_replay_max_m',pose.get('difference_from_linear_blend_max_m')),file))
def audit(task):
 name,pose,held,replay,file=task
 r=subprocess.run([exe,str(file)],text=True,capture_output=True,check=False)
 first=r.stdout.splitlines()[0] if r.stdout else ''
 pairs=dict(re.findall(r'(\w+)=([^ ]+)',first))
 result=dict(body=name,pose=pose,withheld=held,return_code=r.returncode,cpu_comparison_max_m=replay,summary=pairs,issues=r.stdout.splitlines()[1:])
 return result
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(audit,tasks))
assert len(results)==50,'expected exactly 50 actual pose references'
for r in results: print(r['body'],r['pose'],r['summary'].get('self_clear'),r['summary'].get('contacts'),r['summary'].get('unknown'),r['cpu_comparison_max_m'])
counts=dict(total=len(results),clear=sum(r['summary'].get('self_clear')=='1' for r in results),actual_contact_cases=sum(int(r['summary'].get('contacts',0))>0 for r in results),unknown_only=sum(int(r['summary'].get('contacts',0))==0 and int(r['summary'].get('unknown',0))>0 for r in results),budget_fail=sum(r['summary'].get('budget')=='1' for r in results),max_comparison_m=max(r['cpu_comparison_max_m'] for r in results))
print('POSE_QA_COUNTS',counts)
(root/(sys.argv[3] if len(sys.argv)>3 else 'all_pose_qa.json')).write_text(json.dumps(dict(counts=counts,results=results),indent=2,sort_keys=True)+'\n')
