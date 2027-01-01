#!/usr/bin/env python3
import argparse,json,numpy as np
p=argparse.ArgumentParser();p.add_argument('prefix',nargs='+');p.add_argument('--check-repaired',action='store_true');args=p.parse_args()
failed=0
for prefix in args.prefix:
 for side in (0,1):
  with open(f'{prefix}_{side}.jsonl') as f:
   rows=[json.loads(line) for line in f]
  data=rows[1:];joints=[0,7,8,9,10,11,12]
  def pos(d,b):
   sk=np.asarray(d['sk']);return sk[:3].T@np.asarray(d['poses'][b][3])+sk[3]
  poses=np.array([[pos(d,b) for b in joints] for d in data])
  jumps=np.linalg.norm(np.diff(poses,axis=0),axis=2)
  failures=[];feasible=[];retained=[];last=None
  for i,d in enumerate(data):
   mask=d.get('mask',0);bad=d.get('bad',0)
   for leg in range(2):
    if not mask&(1<<leg):continue
    ankle=pos(d,9+3*leg);hip=pos(d,7+3*leg);knee=pos(d,8+3*leg);target=np.array(d['targets'][leg])
    err=np.linalg.norm(ankle-target)
    if bad&(1<<leg):failures.append((d['t'],leg,err,np.linalg.norm(target-hip),np.linalg.norm(knee-hip)+np.linalg.norm(ankle-knee)))
    else:feasible.append(err)
    if last is not None and last.get('mask',0)&(1<<leg):retained.append(np.linalg.norm(np.array(last['targets'][leg])-target))
   last=d
  # Actual sole vertices from original skin weights, not nominal ankle position.
  floor_min=[];floor_locked=[]
  for d in data:
   sk=np.asarray(d['sk']);pose=d['poses'];meta=rows[0]
   for side_id in range(2):
    bone=9+3*side_id
    for surf in meta['surfaces']:
     for n,v in enumerate(surf['v']):
      bind_id=surf['b'][4*n]
      bind=meta['binds'][bind_id]
      if bind['bone']!=bone or abs(surf['w'][4*n]-1)>1e-7:continue
      bp=np.asarray(bind['matrix']);jp=np.asarray(pose[bone]);v=bp[:3].T@np.asarray(v)+bp[3]
      w=sk[:3].T@(jp[:3].T@v+jp[3])+sk[3];height=w[1]+.025
      floor_min.append(height)
      if d.get('mask',0)&(1<<side_id):floor_locked.append(height)
  print(prefix,'actor',side,'frames',len(data),'max_joint_step_m',jumps.max(),'max_pelvis_step_m',jumps[:,0].max(),'max_ankle_step_m',jumps[:,[3,6]].max(),'max_feasible_target_error_m',max(feasible,default=0),'max_retained_target_change_m',max(retained,default=0),'min_foot_vertex_above_floor_m',min(floor_min,default=0),'min_locked_foot_vertex_above_floor_m',min(floor_locked,default=0),'unreachable',len(failures),'max_miss_m',max((x[2] for x in failures),default=0))
  for row in failures: print('  MISS t,leg,error,demand,physical_reach',row)
  if args.check_repaired and side==1:
   # Fixture acceptance bounds, not a universal gait guarantee.
   ok=(not failures and max(feasible,default=0)<.01 and max(retained,default=0)<1e-6 and jumps.max()<.13 and jumps[:,0].max()<.06 and jumps[:,[3,6]].max()<.10)
   print('RECORDED FIXTURE BOUNDS', 'PASS' if ok else 'FAIL')
   failed+=not ok
if failed:raise SystemExit(1)
