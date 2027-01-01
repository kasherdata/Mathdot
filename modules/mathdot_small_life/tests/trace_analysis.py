"""Positional recurrence proxy, not a substitute for watching lifelike motion."""
import json,sys,numpy as np
rows=[]
for i,line in enumerate(open(sys.argv[1])):
 if i%10==0:rows.append(np.array(json.loads(line)["rows"],dtype=float))
x=np.array(rows);pos=x[:,:,:3];yaw=x[:,:,3];state=x[:,:,7];scores=[]
for a in range(200):
 best=0.
 for lag in range(5,61):
  move=(~np.isin(state[lag:,a],[1,3,5]))&(~np.isin(state[:-lag,a],[1,3,5]))
  if move.sum()<15:continue
  dist=np.linalg.norm(pos[lag:,a]-pos[:-lag,a],axis=1)
  angle=np.abs(np.arctan2(np.sin(yaw[lag:,a]-yaw[:-lag,a]),np.cos(yaw[lag:,a]-yaw[:-lag,a])))
  best=max(best,float(np.mean((dist[move]<.15)&(angle[move]<.3))))
 scores.append(best)
print("1Hz 121 points; lag 5..60s; moving-only position within 15cm AND yaw within .3rad.")
print("Largest repeated-position/heading fraction per agent median",float(np.median(scores)),"p95",float(np.percentile(scores,95)),"max",max(scores))
print("Not a perceptual test or proof of nonperiodicity; resting/perched/feeding excluded.")
