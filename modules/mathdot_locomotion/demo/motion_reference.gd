extends "res://path_reference.gd"
# Separate explicit stock reference. Workers use only immutable numeric snapshots, no scene access.
class MatchJob extends RefCounted:
 var features:PackedFloat32Array
 var scales:PackedFloat32Array
 var flags:PackedByteArray
 var query:PackedFloat32Array
 var weights:Vector3
 var required_contacts:=-1
 var result:Dictionary={}
 func run()->void:
  var inv:=PackedFloat64Array()
  var q:=PackedFloat64Array()
  inv.resize(24);q.resize(24)
  for d in 24:
   inv[d]=1.0/float(scales[d])
   q[d]=float(query[d])*inv[d]
  var row:=-1
  var best:=INF
  var tested:=0
  for i in flags.size():
   if not flags[i]&1:continue
   if required_contacts>=0 and (not flags[i]&32 or ((flags[i]>>3)&3)!=required_contacts):continue
   var cost:=0.0
   for d in 24:
    var e:=float(features[24*i+d])*inv[d]-q[d]
    cost+=float(weights[0 if d<9 else 1 if d<18 else 2])*e*e
   tested+=1
   if cost<best or (cost==best and (row<0 or i<row)):
    best=cost;row=i
  result={"row":row,"cost":best,"rows":tested,"nodes":0}
var motion_table:Resource
var matching:=false
var task:=-1
var job:MatchJob
var epoch:=0
var request_epoch:=0
var request_generation:=0
var match_request_clip:=""
var request_now:=0.0
var request_max_cost:=64.0
var request_path_revision:=0
var request_path_enabled:=false
var last_row:=-1
var last_switch:=-1e10
var match_error:=""
var match_samples:=0
var cache:=PackedFloat64Array()
var protected_clips:Dictionary={}
func set_motion_table(table:Resource)->void:
 motion_table=table
 matching=false
 invalidate_motion_match()
 protected_clips.clear()
 if table!=null:
  for i in table.flags.size():
   if table.flags[i]&2:protected_clips[table.clips[i]]=true
func set_motion_matching_enabled(value:bool)->void:
 if value and (motion_table==null or not enabled):
  match_error="Configure table and gait."
  return
 matching=value
 invalidate_motion_match()
func is_motion_matching_enabled()->bool:return matching
func is_motion_match_pending()->bool:return task!=-1
func invalidate_motion_match()->void:
 epoch+=1
 match_samples=0
 last_row=-1
 last_switch=-1e10
func reset_path()->void:
 super.reset_path()
 invalidate_motion_match()
func reset_history()->void:
 super.reset_history()
 invalidate_motion_match()
func get_motion_match_error()->String:return match_error
func can_match(current_clip:String,interruptible:bool,finished:bool)->bool:
 return interruptible and (finished or not protected_clips.has(current_clip))
func request_motion_match(query:PackedFloat32Array,weights:Vector3,current_clip:String,now:float,generation:int,interruptible:bool=true,clip_finished:bool=false,max_cost:float=64.0,required_contacts:int=-1)->bool:
 if not matching or not enabled or motion_table==null or (path_enabled and mode!=CRUISE):
  match_error="Fallback path action active or disabled."
  return false
 if not can_match(current_clip,interruptible,clip_finished):
  epoch+=1;match_error="protected";return false
 if task!=-1:
  match_error="busy";return false
 if query.size()!=24 or not weights.is_finite() or minf(weights.x,minf(weights.y,weights.z))<0 or maxf(weights.x,maxf(weights.y,weights.z))>100 or not is_finite(now) or now<0 or not is_finite(max_cost) or max_cost<0 or max_cost>1e12 or required_contacts< -1 or required_contacts>3:return false
 for f in query:
  if not is_finite(f) or absf(f)>1e4:return false
 job=MatchJob.new()
 job.features=motion_table.features
 job.scales=motion_table.scales
 job.flags=motion_table.flags
 job.query=query
 job.weights=weights
 job.required_contacts=required_contacts
 request_epoch=epoch
 request_generation=generation
 match_request_clip=current_clip
 request_now=now
 request_max_cost=max_cost
 request_path_revision=revision
 request_path_enabled=path_enabled
 task=WorkerThreadPool.add_task(job.run,false,"Stock motion-match oracle")
 return task!=-1
func poll_motion_match(now:float,generation:int,current_clip:String,current_clip_time:float,interruptible:bool=true,clip_finished:bool=false)->Dictionary:
 if task==-1:return {"status":"idle"}
 if not WorkerThreadPool.is_task_completed(task):return {"status":"pending"}
 WorkerThreadPool.wait_for_task_completion(task)
 task=-1
 var r:Dictionary=job.result
 var required:int=job.required_contacts
 job=null
 if not matching or not enabled or motion_table==null or request_epoch!=epoch or request_generation!=generation or match_request_clip!=current_clip or (required>=0 and get_locked_mask()!=required) or not is_finite(now) or now<request_now or now-request_now>0.25 or not is_finite(current_clip_time) or current_clip_time<0 or request_path_enabled!=path_enabled or (path_enabled and (mode!=CRUISE or revision!=request_path_revision)):
  r.status="stale";match_error="stale";return r
 if not can_match(current_clip,interruptible,clip_finished):
  r.status="protected";return r
 r.age=now-request_now
 if r.row<0:
  r.status="no_match";return r
 if r.cost>request_max_cost:
  r.status="infeasible";return r
 var selected:String=motion_table.clips[r.row]
 var time:float=motion_table.times[r.row]
 var duration_value:float=motion_table.durations[r.row]
 r.clip=selected
 r.time=time
 var delta:=absf(time-current_clip_time)
 if motion_table.flags[r.row]&4:
  delta=fposmod(delta,duration_value)
  delta=minf(delta,duration_value-delta)
 if selected==current_clip and (delta<=0.08 or last_row==r.row):
  r.status="continue";return r
 if now-last_switch<0.12:
  r.status="cooldown";return r
 last_switch=now
 last_row=r.row
 r.status="switch"
 return r
func _exit_tree()->void:
 if task!=-1:
  WorkerThreadPool.wait_for_task_completion(task)
  task=-1
func _process_modification_with_delta(dt:float)->void:
 super(dt)
 if not matching or not enabled or dt<=1e-6 or g.size()!=8:return
 var sk:=get_skeleton()
 var hp:=sk.get_bone_global_pose(g[0]).origin
 var positions:=[hp-sk.get_bone_global_rest(g[0]).origin,sk.get_bone_global_pose(g[4]).origin-hp,sk.get_bone_global_pose(g[7]).origin-hp]
 cache.resize(24)
 for i in 3:
  for d in 3:
   var j:=i*3+d
   var x:float=positions[i][d]
   cache[9+j]=(x-cache[j])/dt if match_samples else 0.0
   cache[j]=x
 match_samples=mini(2,match_samples+1)
func build_motion_query(actual_velocity:Vector3,future_world_offsets:PackedVector3Array)->PackedFloat32Array:
 if not matching or match_samples<2 or future_world_offsets.size()!=3 or not actual_velocity.is_finite():return PackedFloat32Array()
 var inv:=get_skeleton().global_basis.inverse()
 var v:=inv*actual_velocity
 var out:=PackedFloat32Array()
 for x in cache:out.append(x)
 out[9]+=v.x;out[10]+=v.y;out[11]+=v.z
 for i in 3:
  var offset:=inv*future_world_offsets[i]
  out[18+2*i]=offset.x;out[19+2*i]=offset.z
 return out


func can_keep_motion_contacts(world_velocity:Vector3,remaining:PackedFloat32Array,margin:float=0.03)->bool:
 if not enabled or remaining.size()!=2 or not world_velocity.is_finite() or not is_finite(margin) or margin<0 or margin>0.15:return false
 var sk:=get_skeleton()
 var parent:=sk.global_transform*sk.get_bone_global_pose(g[0])
 if absf(parent.basis.determinant())<1e-8:return false
 for side in 2:
  var l:=legs[side]
  if not l.locked:continue
  var seconds:float=remaining[side]
  if not is_finite(seconds) or seconds<0 or seconds>2:return false
  var hs:=sk.get_bone_pose_scale(l.hip)
  var ks:=sk.get_bone_pose_scale(l.knee)
  if hs.x<=1e-5 or ks.x<=1e-5:return false
  var limit:float=sk.get_bone_pose_position(l.knee).length()*hs.x+sk.get_bone_pose_position(l.foot).length()*hs.x*ks.x-margin
  var origin:=sk.get_bone_pose_position(l.hip)
  var a:Vector3=parent.affine_inverse()*l.target-origin
  var b:Vector3=parent.affine_inverse()*(l.target-world_velocity*seconds)-origin
  if maxf(a.length(),b.length())>limit:return false
 return true
