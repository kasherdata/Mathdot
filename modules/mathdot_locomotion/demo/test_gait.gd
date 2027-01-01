extends SceneTree
const F=preload("res://fixture.gd")
const G=preload("res://gait_fixture.gd")
const Baker=preload("res://contact_baker.gd")
const Ref=preload("res://reference.gd")
var checks:=0
var failures:=0
var measured:=0
var max_drift:=0.0
var max_target_error:=0.0
var max_upper_angle:=0.0
var max_ordinary:=0.0
var missed:=0
var records:Dictionary={}
func _initialize()->void:call_deferred("run")
func check(ok:bool,msg:String)->void:
 checks+=1
 if not ok:
  failures+=1
  if failures<=24:printerr("FAIL ",msg)
func capture(r:Dictionary,id:int)->void:
 var sk:Skeleton3D=r.sk
 records[id]={"p":[sk.global_transform*sk.get_bone_global_pose(9).origin,sk.global_transform*sk.get_bone_global_pose(12).origin],"upper":sk.get_bone_global_pose(1).basis.orthonormalized().get_rotation_quaternion(),"mask":r.mod.call("get_locked_mask"),"bad":r.mod.call("get_unreachable_mask"),"target":[r.mod.call("get_lock_target",0),r.mod.call("get_lock_target",1)]}
func wait_cycle()->void:
 await process_frame
 await process_frame
func drive(r:Dictionary,dt:float,velocity:Vector3,contacts:Resource,c:int,time:float)->Dictionary:
 # Input authoritative position is advanced before the animation modifier.
 r.actor.position+=velocity*dt
 var expected:Transform3D=r.actor.transform
 var rate:float=r.mod.call("get_playback_rate")
 var next_time:=time+dt*rate
 var mask:int=contacts.contact_mask(next_time)
 check(r.mod.call("set_gait_motion",velocity,G.SPEEDS[c],(mask&1)!=0,(mask&2)!=0),"motion input")
 if r.tree_mode:r.tree.advance(dt*rate)
 else:r.player.advance(dt*rate)
 var sk:Skeleton3D=r.sk
 var raw:=[sk.global_transform*sk.get_bone_global_pose(9).origin,sk.global_transform*sk.get_bone_global_pose(12).origin]
 var upper:=sk.get_bone_global_pose(1).basis.orthonormalized().get_rotation_quaternion()
 sk.advance(dt)
 check(r.actor.transform==expected,"authoritative position unchanged")
 return {"time":next_time,"mask":mask,"raw":raw,"upper":upper}
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args()
 var lib:=G.library()
 var shared:=G.add_actor(root,reference,false,lib)
 if shared.is_empty():
  printerr("Native class unavailable; use explicit --reference on stock Godot.")
  quit(2)
  return
 var metas:Array[Resource]=[]
 for c in 4:
  var meta:=G.metadata(shared.sk,lib,c)
  if meta==null:
   printerr("Contact extraction failed")
   quit(2)
   return
  metas.append(meta)
  var count:=Vector2i.ZERO
  for mask in meta.flags:
   if mask&1:count.x+=1
   if mask&2:count.y+=1
  print("BAKED clip=",F.CLIPS[c]," samples=",meta.flags.size()," left/right=",count)
  check(count.x>0 and count.y>0,"nonempty contact extraction")
  if c==0:check(count.x==meta.flags.size() and count.y==meta.flags.size(),"idle both planted")
  else:
   var expected:float=G.STANCES[c]/G.PERIODS[c]*meta.flags.size()
   check(absf(count.x-expected)<=5 and absf(count.y-expected)<=5,"contact extraction matches independent authored stance duration")
 var save_path:="user://locomotion_contacts_test.tres"
 check(Baker.bake_and_save(shared.sk,lib.get_animation("walk"),"Skeleton",PackedStringArray(["foot_l","foot_r"]),1.3,save_path)==OK,"editor-style save")
 var loaded:=ResourceLoader.load(save_path,"",ResourceLoader.CACHE_MODE_IGNORE)
 check(loaded!=null and loaded.flags==metas[1].flags,"saved resource reload exact")
 for speed in [0.0,0.45,0.9,1.3,1.8,2.7,3.4,4.6,5.0]:
  var c:=0 if speed==0 else 1 if speed<2.0 else 2 if speed<3.6 else 3
  var roster:Array[Dictionary]=[]
  var times:Array[float]=[]
  var states:Array[Dictionary]=[]
  for side in 16:
   var r:=G.add_actor(root,reference,side%2==1,lib,shared.mesh.mesh,shared.mesh.skin)
   r.actor.position=Vector3((side%4)*4,0,(side/4)*4)
   if side%4==1:r.actor.scale=Vector3(1.05,0.95,1.0)
   r.mod.modification_processed.connect(capture.bind(r,side))
   F.start(r,F.CLIPS[c],0.0)
   var angle:=TAU*side/16.0
   var v:Vector3=Vector3(sin(angle),0,-cos(angle))*speed
   r.mod.call("set_gait_motion",v,G.SPEEDS[c],false,false)
   roster.append(r)
   times.append(0)
   states.append({"velocity":v,"anchors":[Vector3.ZERO,Vector3.ZERO],"raw_anchors":[Vector3.ZERO,Vector3.ZERO],"previous":0})
  for f in 100:
   var frames:Array[Dictionary]=[]
   records.clear()
   for side in roster.size():
    var out:=drive(roster[side],1.0/60,states[side].velocity,metas[c],c,times[side])
    times[side]=out.time
    frames.append(out)
   await wait_cycle()
   for side in roster.size():
    if not records.has(side):
     check(false,"actual callback")
     continue
    var out:Dictionary=records[side]
    var state:=states[side]
    var mask:int=frames[side].mask
    check(out.mask==mask,"contact flags match baked metadata")
    if out.bad:
     missed+=1
     check(false,"reachable fixture lock refused speed %.2f angle %d mask %d"%[speed,side,out.bad])
    var upper_error:=Ref.qlog(out.upper*frames[side].upper.inverse()).length()
    max_upper_angle=maxf(max_upper_angle,upper_error)
    check(upper_error<0.002,"upper body heading preserved")
    for leg in 2:
     if mask&(1<<leg):
      var endpoint:Vector3=out.p[leg]
      var target:Vector3=out.target[leg]
      var error:=endpoint.distance_to(target)
      max_target_error=maxf(max_target_error,error)
      check(error<0.01,"measured ankle FK to retained target")
      if not state.previous&(1<<leg):
       state.anchors[leg]=endpoint
       state.raw_anchors[leg]=frames[side].raw[leg]
      else:
       var drift:=endpoint.distance_to(state.anchors[leg])
       max_drift=maxf(max_drift,drift)
       max_ordinary=maxf(max_ordinary,frames[side].raw[leg].distance_to(state.raw_anchors[leg]))
       measured+=1
       check(drift<0.01,"actual posed ankle stays planted")
    state.previous=mask
  for r in roster:
   r.mesh.mesh=null
   r.actor.queue_free()
  await wait_cycle()
 # Continuous turning and variable speed within one authored walk clip.
 var moving:=G.add_actor(root,reference,false,lib,shared.mesh.mesh,shared.mesh.skin)
 moving.mod.modification_processed.connect(capture.bind(moving,0))
 F.start(moving,"walk",0.0)
 var time:=0.0
 var prior_mask:=0
 var anchors:=[Vector3.ZERO,Vector3.ZERO]
 var prior_yaw:=0.0
 var max_yaw_step:=0.0
 for frame in 240:
  var direction_angle:=TAU*frame/240.0
  var v:=Vector3(sin(direction_angle),0,-cos(direction_angle))*(1.3+0.35*sin(direction_angle))
  moving.mod.call("set_gait_motion",v,1.3,false,false)
  var out:=drive(moving,1.0/60,v,metas[1],1,time)
  time=out.time
  await wait_cycle()
  var pose:Dictionary=records[0]
  var yaw:float=moving.mod.call("get_pelvis_yaw")
  max_yaw_step=maxf(max_yaw_step,absf(yaw-prior_yaw))
  prior_yaw=yaw
  check(pose.bad==0,"continuously turned contact reachable")
  check(absf(yaw)<=1.14,"bounded pelvis yaw")
  for leg in 2:
   if out.mask&(1<<leg):
    if not prior_mask&(1<<leg):anchors[leg]=pose.p[leg]
    else:check(anchors[leg].distance_to(pose.p[leg])<0.01,"continuously turning planted foot")
  prior_mask=out.mask
 print("CONTINUOUS TURN max yaw step ",max_yaw_step," rad")
 moving.mesh.mesh=null
 moving.actor.queue_free()
 await wait_cycle()
 # Crowded actual scene and script callback CPU measurements, with optional distant gait bypass.
 for count in [1,10,50]:
  var batch:Array[Dictionary]=[]
  var total_usec:=0
  var total_wall:=0
  for i in count:
   var r:=G.add_actor(root,reference,false,lib,shared.mesh.mesh,shared.mesh.skin)
   F.start(r,"walk",0.0)
   r.mod.call("set_gait_motion",Vector3(0,0,-1.3),1.3,false,false)
   batch.append(r)
  for frame in 40:
   var start:=Time.get_ticks_usec()
   for r in batch:
    var mask:int=metas[1].contact_mask((frame+1)/60.0)
    r.actor.position.z-=1.3/60
    r.mod.call("set_gait_motion",Vector3(0,0,-1.3),1.3,bool(mask&1),bool(mask&2))
    F.advance(r,1.0/60)
   await wait_cycle()
   total_wall+=Time.get_ticks_usec()-start
   for r in batch:
    if reference:total_usec+=int(r.mod.get("last_gait_usec"))
    check(r.mod.call("get_unreachable_mask")==0,"crowd contact reachable")
  print("CROWD ",count," reference gait callback ms/frame ",total_usec/40000.0," wall ",total_wall/40000.0)
  if count==50:
   for i in range(10,50):
    batch[i].mod.call("set_gait_enabled",false)
    check(not batch[i].mod.call("is_gait_enabled"),"distant gait bypass")
  for r in batch:
   r.mesh.mesh=null
   r.actor.queue_free()
  await wait_cycle()
 # Intentionally impossible locked target remains the same, with reported refusal.
 F.start(shared,"idle",0.0)
 shared.mod.modification_processed.connect(capture.bind(shared,0))
 shared.mod.call("set_gait_motion",Vector3.ZERO,0.0,true,true)
 F.advance(shared,1.0/60)
 await wait_cycle()
 var lock:Vector3=shared.mod.call("get_lock_target",0)
 shared.actor.position.x+=4.0
 F.advance(shared,1.0/60)
 await wait_cycle()
 check(shared.mod.call("get_locked_mask")==3 and shared.mod.call("get_unreachable_mask")!=0 and shared.mod.call("get_lock_target",0)==lock,"impossible retained lock explicitly reported")
 shared.mod.call("reset_gait")
 check(shared.mod.call("get_locked_mask")==0,"explicit reset")
 shared.mesh.mesh=null
 shared.actor.queue_free()
 await wait_cycle()
 print("MEASURED ",measured," max actual drift ",max_drift," m, target error ",max_target_error," m; ordinary max drift ",max_ordinary," m; upper angle ",max_upper_angle," rad; unreachable fixture count ",missed)
 print("CHECKS ",checks," FAILURES ",failures)
 quit(1 if failures else 0)

