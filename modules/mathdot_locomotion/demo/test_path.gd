extends SceneTree
const F=preload("res://fixture.gd")
const P=preload("res://path_fixture.gd")
const Ref=preload("res://reference.gd")
const Witness=preload("res://path_witness.gd")
var checks:=0
var failures:=0
var lock_samples:=0
var unreachable:=0
var miss_modes:Dictionary={}
var miss_spans:Dictionary={}
var feasible_max:=0.0
var max_missed:=0.0
var max_stop_prediction:=0.0
var max_stop_root:=0.0
var max_lift:=0.0
var max_target_change:=0.0
var max_lock_angle:=0.0
var startup_steps:=0
var turn_steps:=0
var stops:=0
var special_choices:=0
var fallback_choices:=0
var records:Dictionary={}
var ordered:Dictionary={}
func _initialize()->void:call_deferred("run")
func check(ok:bool,msg:String)->void:
 checks+=1
 if not ok:
  failures+=1
  if failures<=24:printerr("FAIL ",msg)
func capture(r:Dictionary,slot:int)->void:
 var s:Skeleton3D=r.sk
 var m:SkeletonModifier3D=r.mod
 var world_q:=s.global_basis.orthonormalized().get_rotation_quaternion()
 records[slot]={"rotations":[world_q*s.get_bone_global_pose(9).basis.orthonormalized().get_rotation_quaternion(),world_q*s.get_bone_global_pose(12).basis.orthonormalized().get_rotation_quaternion()],"ankles":[s.global_transform*s.get_bone_global_pose(9).origin,s.global_transform*s.get_bone_global_pose(12).origin],"mask":m.call("get_locked_mask"),"unreachable":m.call("get_unreachable_mask"),"targets":[m.call("get_lock_target",0),m.call("get_lock_target",1)],"root":s.get_bone_pose_position(0),"step":m.call("get_path_step_foot"),"serial":m.call("get_path_step_serial"),"goal":m.call("get_path_step_target"),"step_progress":m.call("get_path_step_progress"),"stop_progress":m.call("get_stop_progress"),"stop_prediction":m.call("get_stop_prediction_error")}
 ordered[slot]=1
func capture_plant(slot:int)->void:
 if ordered.get(slot,0)==1:ordered[slot]=2
func capture_hit(slot:int)->void:
 if ordered.get(slot,0)==2:ordered[slot]=3
func wait_cycle()->void:
 await process_frame
 await process_frame
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args()
 var lib:=P.library()
 var shared:=P.add_actor(root,reference,false,lib)
 if shared.is_empty():
  printerr("Native class unavailable. Stock oracle explicit --reference.")
  quit(2)
  return
 var metas:=P.metadata(shared.sk,lib)
 for c in metas:
  check(metas[c]!=null,"actual clip contact bake "+c)
 var left:float=metas.walk.free_phase(0)
 var right:float=metas.walk.free_phase(1)
 check(left>=0 and right>=0,"editor contact phase hints")
 for hz in [30,60,120]:
  var dt:float=1.0/float(hz)
  var batch:Array[Dictionary]=[]
  var states:Array[Dictionary]=[]
  for side in 8:
   var r:=P.add_actor(root,reference,side%2==1,lib,shared.mesh.mesh,shared.mesh.skin)
   r.mod.call("set_path_phase_hints",left,right,metas.walk.land_phase(0),metas.walk.land_phase(1))
   if side%4==1:r.actor.scale=Vector3(1.05,0.95,1.0)
   r.mod.modification_processed.connect(capture.bind(r,side))
   var plant:=Witness.new()
   var hit:=Witness.new()
   hit.is_plant=false
   r.sk.add_child(plant)
   r.sk.add_child(hit)
   plant.modification_processed.connect(capture_plant.bind(side))
   hit.modification_processed.connect(capture_hit.bind(side))
   batch.append(r)
   states.append({"rev":-1,"name":"idle","time":0.0,"phase_start":0.0,"prev_mask":0,"anchors":[Vector3.ZERO,Vector3.ZERO],"anchor_targets":[Vector3.ZERO,Vector3.ZERO],"anchor_rotations":[Quaternion.IDENTITY,Quaternion.IDENTITY],"serial":0,"step_start":Vector3.ZERO,"step_lift":0.0,"step_goal":Vector3.ZERO,"last_ankles":[],"stopped":false,"turns":0,"starts":0,"available":63 if side>=4 else 0})
  for f in range(int(4.35*hz)):
   var t:float=f*dt
   records.clear();ordered.clear()
   var outputs:Array[Dictionary]=[]
   for side in batch.size():
    var r:=batch[side]
    var state:=states[side]
    var game:=P.trajectory(t,TAU*(side%4)/4.0)
    r.actor.position=game.p+Vector3(side*4,0,0)
    r.actor.rotation.y=game.yaw
    var original:Transform3D=r.actor.transform
    var result:=P.driver(r,state,lib,metas,game,dt,state.available)
    outputs.append(result)
    check(result.ok and r.actor.transform==original,"same-frame authoritative motion")
   await wait_cycle()
   for side in batch.size():
    var state:=states[side]
    var data:Dictionary=records.get(side,{})
    if data.is_empty():
     check(false,"actual modifier callback")
     continue
    check(ordered.get(side,0)==3,"locomotion then plant witness then hit witness")
    var out:Dictionary=outputs[side]
    if out.changed:
     if out.clip.begins_with("start_") or out.clip.begins_with("stop_") or out.clip.begins_with("turn_"):
      special_choices+=1
      check(state.available==63,"special clip only when available")
     elif out.mode in [2,3,4]:fallback_choices+=1
    if data.serial!=state.serial and data.step>=0:
     state.serial=data.serial
     state.step_goal=data.goal
     state.step_start=state.last_ankles[data.step] if not state.last_ankles.is_empty() else data.ankles[data.step]
     state.step_lift=0.0
     if out.mode==2:
      if state.prev_mask==1 or state.prev_mask==2:check(data.step==(1 if state.prev_mask==1 else 0),"start or redirect chooses existing free foot")
      state.starts+=1;startup_steps+=1
      var intent:Vector3=P.trajectory(t,TAU*(side%4)/4.0).intent
      if intent.length()>0.01:check((data.goal-state.step_start).dot(intent.normalized())>0.005,"first free step toward input")
     if out.mode==4:
      state.turns+=1;turn_steps+=1
    if data.step>=0:
     state.step_lift=maxf(state.step_lift,data.ankles[data.step].y-state.step_start.y)
     max_lift=maxf(max_lift,state.step_lift)
     if data.step_progress>=0.999 and not(data.unreachable&(1<<data.step)):
      check(data.ankles[data.step].distance_to(data.goal)<0.01,"planned step actual landing endpoint")
      if out.mode==4:check(state.step_lift>0.04,"turn foot lifted instead of spun")
    if out.mode==3 and data.stop_progress>=0.999 and P.trajectory(t,0).v.length()<0.04:
     var prediction:float=data.stop_prediction
     max_stop_prediction=maxf(max_stop_prediction,prediction)
     var root_offset:=Vector2(data.root.x,data.root.z).length()
     max_stop_root=maxf(max_stop_root,root_offset)
     check(prediction<0.01,"predicted analytic stop equals authoritative endpoint")
     if out.clip.begins_with("stop_"):check(root_offset<0.01,"authored stop root aligned to actual game end")
     if not state.stopped:stops+=1;state.stopped=true
    elif out.mode!=3:state.stopped=false
    for leg in 2:
     if data.mask&(1<<leg):
      var actual:Vector3=data.ankles[leg]
      var target:Vector3=data.targets[leg]
      var err:=actual.distance_to(target)
      if data.unreachable&(1<<leg):
       unreachable+=1
       var key:String=str(out.mode)+":"+out.clip+":"+str(hz)
       miss_modes[key]=miss_modes.get(key,0)+1
       var time_bin:String=str(floor(t*10)/10.0)+":"+str(out.mode)
       miss_spans[time_bin]=miss_spans.get(time_bin,0)+1
       max_missed=maxf(max_missed,err)
      else:
       feasible_max=maxf(feasible_max,err)
       check(err<0.01,"actual ankle reached feasible retained target")
      if state.prev_mask&(1<<leg):
       var target_change:float=state.anchor_targets[leg].distance_to(target)
       max_target_change=maxf(max_target_change,target_change)
       check(target_change<1e-7,"lock target invariant between actual lifts")
       var angle_error:=Ref.qlog(data.rotations[leg]*state.anchor_rotations[leg].inverse()).length()
       max_lock_angle=maxf(max_lock_angle,angle_error)
       check(angle_error<0.003,"planted ankle orientation does not spin")
       var drift:=actual.distance_to(state.anchors[leg])
       # Only use independently measured first contact, and never claim an unreachable sample passed.
       if not(data.unreachable&(1<<leg)):
        if state.anchors[leg].distance_to(target)<0.01:
         lock_samples+=1
         feasible_max=maxf(feasible_max,drift)
         check(drift<0.01,"actual consecutive feasible contact holds")
      else:
       state.anchors[leg]=actual
       state.anchor_targets[leg]=target
       state.anchor_rotations[leg]=data.rotations[leg]
    state.prev_mask=data.mask
    state.last_ankles=data.ankles
  for r in batch:
   r.mesh.mesh=null
   r.actor.queue_free()
  await wait_cycle()
 check(startup_steps>=24 and turn_steps>=24 and stops>=24,"all path events occurred")
 check(special_choices>0 and fallback_choices>0,"special and fallback choices")
 check(lock_samples>1000,"measured consecutive contacts")
 # Explicit impossible contact, no target rebasing or game authority.
 var hard:=P.add_actor(root,reference,false,lib,shared.mesh.mesh,shared.mesh.skin)
 hard.mod.modification_processed.connect(capture.bind(hard,0))
 var hs:Dictionary={"rev":-1,"time":0.0,"name":"idle","phase_start":0.0}
 for frame in 4:
  P.driver(hard,hs,lib,metas,{"v":Vector3.ZERO,"intent":Vector3.ZERO,"face":Vector3.FORWARD},1.0/60,0)
  await wait_cycle()
 var retained:Vector3=hard.mod.call("get_lock_target",0)
 hard.actor.position.x+=3.0
 P.driver(hard,hs,lib,metas,{"v":Vector3.ZERO,"intent":Vector3.ZERO,"face":Vector3.FORWARD},1.0/60,0)
 await wait_cycle()
 var refusal:Dictionary=records[0]
 var hard_miss:float=refusal.ankles[0].distance_to(retained)
 check(hard.mod.call("get_locked_mask")==3 and hard.mod.call("get_unreachable_mask")!=0 and hard.mod.call("get_lock_target",0)==retained,"impossible movement reports retained contact, no silent rebase")
 check(hard.actor.position.x==3.0,"teleport remains authoritative")
 print("IMPOSSIBLE explicit retained miss ",hard_miss," m")
 hard.mesh.mesh=null
 hard.actor.queue_free()
 await wait_cycle()
 # Actual crowd scene; planning plus animation requests measured separately from wall frames.
 for count in [1,10,50]:
  var crowd:Array[Dictionary]=[]
  var cs:Array[Dictionary]=[]
  var update_us:=0
  var wall_us:=0
  for i in count:
   crowd.append(P.add_actor(root,reference,false,lib,shared.mesh.mesh,shared.mesh.skin))
   cs.append({"rev":-1,"time":0.0,"name":"idle","phase_start":0.0})
  for frame in 48:
   var begun:=Time.get_ticks_usec()
   var game:=P.trajectory(frame/60.0+0.15,0)
   for i in count:
    var r:=crowd[i]
    r.actor.position=game.p+Vector3(i*4,0,0)
    P.driver(r,cs[i],lib,metas,game,1.0/60,63)
   update_us+=Time.get_ticks_usec()-begun
   await wait_cycle()
   wall_us+=Time.get_ticks_usec()-begun
  print("CROWD ",count," script driver plus enqueue ms/frame ",update_us/48000.0," wall ",wall_us/48000.0)
  if count==50:
   for i in range(10,50):
    crowd[i].mod.call("set_path_enabled",false)
    check(not crowd[i].mod.call("is_path_enabled"),"distant path bypass")
  for r in crowd:
   r.mesh.mesh=null
   r.actor.queue_free()
  await wait_cycle()
 shared.mesh.mesh=null
 shared.actor.queue_free()
 await wait_cycle()
 print("EVENTS starts=",startup_steps," turn steps=",turn_steps," stops=",stops," special=",special_choices," fallback=",fallback_choices)
 print("MISSES by mode ",miss_modes," times ",miss_spans," max retained target change ",max_target_change," max planted orientation delta ",max_lock_angle," rad")
 print("MEASURED feasible contacts=",lock_samples," max feasible ankle error ",feasible_max," m; unreachable samples ",unreachable," max miss ",max_missed," m; stop prediction ",max_stop_prediction," m; stop root horizontal ",max_stop_root," m; lift ",max_lift," m")
 print("CHECKS ",checks," FAILURES ",failures)
 quit(1 if failures else 0)

