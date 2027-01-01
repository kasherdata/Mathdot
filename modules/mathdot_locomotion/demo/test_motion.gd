extends SceneTree
const F=preload("res://fixture.gd")
const P=preload("res://path_fixture.gd")
const M=preload("res://motion_fixture.gd")
const B=preload("res://motion_baker.gd")
var checks:=0
var failed:=0
var measured_cost:=0.0
var max_feature_error:=0.0
var switches:=0
var blocked:=0
var raw_queries:=0
var records:Dictionary={}
var matched_contact_samples:=0
var max_match_drift:=0.0
var matched_unreachable:=0
var max_match_miss:=0.0
func _initialize()->void:call_deferred("run")
func check(ok:bool,label:String)->void:
 checks+=1
 if not ok:
  failed+=1
  if failed<=25:printerr("FAIL ",label)
func capture(a:Dictionary,slot:int)->void:
 var sk:Skeleton3D=a.sk
 records[slot]={"mask":a.mod.call("get_locked_mask"),"bad":a.mod.call("get_unreachable_mask"),"ankles":[sk.global_transform*sk.get_bone_global_pose(9).origin,sk.global_transform*sk.get_bone_global_pose(12).origin],"targets":[a.mod.call("get_lock_target",0),a.mod.call("get_lock_target",1)]}
func wait_cycle()->void:
 await process_frame
 await process_frame
func await_result(m:SkeletonModifier3D,now:float,generation:int,clip:String,time:float,allow:bool=true,finished:bool=false)->Dictionary:
 for f in 500:
  var r:Dictionary=m.call("poll_motion_match",now,generation,clip,time,allow,finished)
  if r.status!="pending":return r
  await process_frame
 return {"status":"timeout"}
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args()
 var lib:=M.library()
 var actor:=M.create_actor(root,reference,false,lib)
 if actor.is_empty():
  printerr("Build native module or select --reference.")
  quit(2)
  return
 var table:=M.table(actor.sk,lib)
 if table==null:
  printerr("Motion feature bake failed.")
  quit(2)
  return
 print("TABLE rows=",table.row_count()," features=",table.features.size()," scales=",table.scales)
 check(table.row_count()>100 and table.features.size()==table.row_count()*24,"actual authored table")
 var file:="user://mathdot_motion_table_test.tres"
 check(ResourceSaver.save(table,file)==OK,"save table")
 var saved:=ResourceLoader.load(file,"",ResourceLoader.CACHE_MODE_IGNORE)
 check(saved!=null and saved.features==table.features and saved.flags==table.flags and saved.clips==table.clips and saved.times==table.times and saved.scales==table.scales,"resource saved/reloaded exact")
 # Validate source extraction against actual ordinary AnimationPlayer bone FK samples.
 for row in range(0,table.row_count(),7):
  var name_value:String=table.clips[row]
  if not table.flags[row]&1:continue
  P.seek_sample(actor,name_value,table.times[row])
  var hip:Vector3=actor.sk.get_bone_global_pose(0).origin
  var positions:=[hip-actor.sk.get_bone_global_rest(0).origin,actor.sk.get_bone_global_pose(9).origin-hip,actor.sk.get_bone_global_pose(12).origin-hip]
  var raw:PackedFloat32Array=table.row_features(row)
  for i in 3:
   var expected:Vector3=positions[i]
   var actual:=Vector3(raw[i*3],raw[i*3+1],raw[i*3+2])
   var error:=expected.distance_to(actual)
   max_feature_error=maxf(max_feature_error,error)
   check(error<0.0005,"baked row matches actual source FK")
  var speed:float=0.0 if name_value=="idle" else 1.3 if name_value=="walk" else 1.4 if name_value=="walk_140" else 1.2 if name_value=="walk_120" else 2.7 if name_value=="run" else 4.6
  for i in 3:
   check(absf(raw[18+i*2])<0.0001 and absf(raw[19+i*2]+speed*table.horizons[i])<0.0001,"in-place future root feature")
 # Explicit authored root-motion stop row: end displacement clamps at clip end.
 var stop_row:=-1
 for i in table.clips.size():
  if table.clips[i]=="stop_l" and table.times[i]==0:stop_row=i;break
 check(stop_row>=0,"authored stop rows retained as ineligible")
 if stop_row>=0:
  var raw:PackedFloat32Array=table.row_features(stop_row)
  check(raw[19]<0 and raw[23]<raw[19],"authored stop trajectory samples")
 var native_table:RefCounted=table if reference else table.make_native()
 check(native_table!=null,"runtime shared table")
 if native_table==null:quit(2);return
 actor.mod.call("set_path_enabled",false)
 actor.mod.call("set_motion_table",native_table)
 actor.mod.call("set_motion_matching_enabled",true)
 check(actor.mod.call("is_motion_matching_enabled"),"enable")
 var rng:=RandomNumberGenerator.new()
 rng.seed=34211
 var now:=1.0
 for qn in 90:
  var q:PackedFloat32Array=table.row_features(rng.randi_range(0,table.row_count()-1))
  for j in q.size():q[j]+=rng.randf_range(-0.025,0.025)
  var w:=Vector3(rng.randf_range(0.1,4),rng.randf_range(0.1,4),rng.randf_range(0.1,8))
  if qn%13==0:w=Vector3.ZERO
  elif qn%5==0:w.x=0
  var direct:=M.search_direct(table,q,w)
  check(actor.mod.call("request_motion_match",q,w,"external",now,qn,true,false,1e9),"async request")
  if qn==0:check(not actor.mod.call("request_motion_match",q,w,"external",now,qn,true,false,1e9),"busy request refused")
  var res:=await await_result(actor.mod,now+0.02,qn,"external",0)
  check(res.get("row",-2)==direct.row,"complete-search row identity")
  if res.has("cost"):
   var error:=absf(res.cost-direct.cost)
   measured_cost=maxf(measured_cost,error)
   check(error<1e-5*(1+direct.cost),"complete-search score")
  raw_queries+=1
  now+=0.2
 var q:PackedFloat32Array=table.row_features(0)
 check(not actor.mod.call("request_motion_match",q,Vector3.ONE,"attack",now,100,true,false,1e9),"protected clip blocked")
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"attack",now,100,true,true,1e9),"completed protected clip eligible")
 var res:=await await_result(actor.mod,now+0.02,100,"attack",0,true,true)
 check(res.status=="switch","completed clip returns switch")
 now+=0.2
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"idle",now,101,true,false,1e9),"stale query submit")
 res=await await_result(actor.mod,now+0.02,102,"idle",0)
 check(res.status=="stale","generation stale rejected")
 now+=0.2
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"idle",now,103,true,false,1e9),"age query submit")
 res=await await_result(actor.mod,now+0.4,103,"idle",0)
 check(res.status=="stale","age stale rejected")
 now+=0.5
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"idle",now,104,true,false,1e9),"protected transition query submit")
 res=await await_result(actor.mod,now+0.02,104,"idle",0,false)
 check(res.status=="protected","newly protected state rejected")
 now+=0.2
 var first_run:=-1
 for row in table.clips.size():
  if table.clips[row]=="run" and table.times[row]>0.2:first_run=row;break
 check(first_run>=0,"test run row")
 q=table.row_features(first_run)
 actor.mod.call("invalidate_motion_match")
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"idle",now,105,true,false,1e9),"switch target")
 res=await await_result(actor.mod,now+0.02,105,"idle",0)
 check(res.status=="switch" and res.clip=="run","actual selected run")
 now+=0.2
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"run",now,106,true,false,1e9),"same target query")
 res=await await_result(actor.mod,now+0.02,106,"run",0)
 check(res.status=="continue","same selected row does not retrigger")
 now+=0.2
 for i in q.size():q[i]+=20.0
 check(actor.mod.call("request_motion_match",q,Vector3.ONE,"run",now,107,true,false,0.0),"infeasible query submit")
 res=await await_result(actor.mod,now+0.02,107,"run",0)
 check(res.status=="infeasible","poor fit uses fallback without seek")
 # Actual pose history features from ordinary source and actual movement input.
 P.seek_sample(actor,"walk",0.2)
 actor.mod.call("set_gait_motion",Vector3(0,0,-1.3),1.3,false,false)
 actor.sk.advance(1.0/60)
 await wait_cycle()
 P.seek_sample(actor,"walk",0.21667)
 actor.sk.advance(1.0/60)
 await wait_cycle()
 var actual_q:PackedFloat32Array=actor.mod.call("build_motion_query",Vector3(0,0,-1.3),PackedVector3Array([Vector3(0,0,-0.26),Vector3(0,0,-0.52),Vector3(0,0,-0.78)]))
 check(actual_q.size()==24 and absf(actual_q[23]+0.78)<0.0001,"actual scene pose and future query")
 # Explicit contact-constrained exact search and stale-contact guard.
 P.seek_sample(actor,"idle",0.0)
 actor.mod.call("set_gait_motion",Vector3.ZERO,0.0,true,true)
 actor.sk.advance(1.0/60)
 await wait_cycle()
 check(actor.mod.call("get_locked_mask")==3,"actual both planted before filtered query")
 for qn in 20:
  var cq:PackedFloat32Array=table.row_features(rng.randi_range(0,table.row_count()-1))
  var direct:=M.search_direct(table,cq,Vector3(1,2,3),3)
  now+=0.2
  check(actor.mod.call("request_motion_match",cq,Vector3(1,2,3),"external",now,200+qn,true,false,1e9,3),"contact-filtered worker request")
  var rr:=await await_result(actor.mod,now+0.02,200+qn,"external",0)
  check(rr.get("row",-2)==direct.row,"contact-filtered complete search exact")
  if rr.has("row") and rr.row>=0:check((table.flags[rr.row]&32)!=0 and ((table.flags[rr.row]>>3)&3)==3,"only compatible contact row considered")
  raw_queries+=1
 now+=0.2
 check(actor.mod.call("request_motion_match",table.row_features(0),Vector3.ONE,"external",now,230,true,false,1e9,0),"stale contact query submit")
 res=await await_result(actor.mod,now+0.02,230,"external",0)
 check(res.status=="stale","mismatched current contact rejects old result")
 # A fully excluded table must produce no-match, not an arbitrary ineligible row.
 var excluded:Resource=table.duplicate(true)
 for i in excluded.flags.size():excluded.flags[i]&=~1
 var excluded_native:RefCounted=excluded if reference else excluded.make_native()
 actor.mod.call("set_motion_table",excluded_native)
 actor.mod.call("set_motion_matching_enabled",true)
 now+=0.2
 check(actor.mod.call("request_motion_match",table.row_features(0),Vector3.ONE,"external",now,231,true,false,1e9),"all-excluded query")
 res=await await_result(actor.mod,now+0.02,231,"external",0)
 check(res.status=="no_match","no eligible rows returns no-match")
 actor.mod.call("set_motion_table",native_table)
 actor.mod.call("set_motion_matching_enabled",true)
 # Run deterministic side-by-side full path with/without matching, no authoritative edits.
 var metas:=M.contact_metadata(actor.sk,lib)
 var pair:Array[Dictionary]=[]
 var st:Array[Dictionary]=[]
 for i in 2:
  var a:=M.create_actor(root,reference,i==1,lib,actor.mesh.mesh,actor.mesh.skin)
  a.mod.call("set_motion_table",native_table)
  a.mod.call("set_motion_matching_enabled",i==1)
  a.mod.call("set_path_phase_hints",metas.walk.free_phase(0),metas.walk.free_phase(1),metas.walk.land_phase(0),metas.walk.land_phase(1))
  a.mod.modification_processed.connect(capture.bind(a,i))
  pair.append(a)
  st.append(M.new_state())
 var last_mask:=0
 var prior_anchors:=[Vector3.ZERO,Vector3.ZERO]
 var prior_targets:=[Vector3.ZERO,Vector3.ZERO]
 for frame in 264:
  var t:=frame/60.0
  records.clear()
  var game:=P.trajectory(t,0)
  for i in 2:
   var a:=pair[i]
   a.actor.position=game.p+Vector3(i*3,0,0)
   a.actor.rotation.y=game.yaw
   var original:Transform3D=a.actor.transform
   var r:=M.driver(a,st[i],lib,metas,game,1.0/60,63,t,i==1)
   check(r.ok and a.actor.transform==original,"actual path unchanged by motion matching")
  await wait_cycle()
  if records.has(1):
   var data:Dictionary=records[1]
   for leg in 2:
    if data.mask&(1<<leg):
     var actual:Vector3=data.ankles[leg]
     var target:Vector3=data.targets[leg]
     if data.bad&(1<<leg):
      matched_unreachable+=1
      max_match_miss=maxf(max_match_miss,actual.distance_to(target))
     else:
      check(actual.distance_to(target)<0.01,"match path feasible foot target")
      max_match_drift=maxf(max_match_drift,actual.distance_to(target))
     if last_mask&(1<<leg):
      check(prior_targets[leg].distance_to(target)<1e-7,"match did not silently rebase contact")
      if not(data.bad&(1<<leg)) and prior_anchors[leg].distance_to(target)<0.01:
       matched_contact_samples+=1
       var drift:=actual.distance_to(prior_anchors[leg])
       max_match_drift=maxf(max_match_drift,drift)
       check(drift<0.01,"matching feasible planted foot continuity")
     else:
      prior_anchors[leg]=actual
      prior_targets[leg]=target
   last_mask=data.mask
 check(st[1].queries>0,"periodic queries sent during cruise")
 check(st[1].accepted>0,"matching demo actually selected a different pose")
 check(st[0].queries==0,"disabled matching uses only fallback")
 print("MATCH CONTACTS ",matched_contact_samples," max feasible drift ",max_match_drift," m; unreachable ",matched_unreachable," max miss ",max_match_miss," m")
 print("PATH matching queries=",st[1].queries," accepted=",st[1].accepted," fallback results=",st[1].fallbacks," statuses=",st[1].statuses," chosen=",st[1].chosen)
 for a in pair:
  a.mesh.mesh=null
  a.actor.queue_free()
 await wait_cycle()
 # Crowds share one table. Measure true stock-worker scheduling and completion latency.
 for count in [1,10,50]:
  var crowd:Array[Dictionary]=[]
  for i in count:
   var a:=M.create_actor(root,reference,false,lib,actor.mesh.mesh,actor.mesh.skin)
   a.mod.call("set_path_enabled",false);a.mod.call("set_motion_table",native_table);a.mod.call("set_motion_matching_enabled",true)
   crowd.append(a)
  var begin:=Time.get_ticks_usec()
  var origin:=begin/1000000.0
  for a in crowd:check(a.mod.call("request_motion_match",table.row_features(first_run),Vector3.ONE,"idle",origin,700,true,false,1e9),"crowd worker enqueue")
  var submit:=Time.get_ticks_usec()-begin
  var completed:=0
  var stale:=0
  var done:Dictionary={}
  for f in 500:
   for i in crowd.size():
    if done.has(i):continue
    var r:Dictionary=crowd[i].mod.call("poll_motion_match",Time.get_ticks_usec()/1000000.0,700,"idle",0,true,false)
    if r.status!="pending":
     done[i]=true;completed+=1
     if r.status=="stale":stale+=1
     else:check(r.get("row",-1)==first_run,"crowd selected exact row")
   if completed==count:break
   await process_frame
  print("CROWD ",count," submit ms=",submit/1000.0," last completion ms=",float(Time.get_ticks_usec()-begin)/1000.0," stale=",stale)
  check(completed==count,"crowd workers drained")
  if count==50:
   for i in range(10,50):
    crowd[i].mod.call("set_motion_matching_enabled",false)
    check(not crowd[i].mod.call("is_motion_matching_enabled"),"far motion matching disabled")
  for a in crowd:
   a.mesh.mesh=null;a.actor.queue_free()
  await wait_cycle()
 actor.mesh.mesh=null
 actor.actor.queue_free()
 await wait_cycle()
 print("EXACT actual table queries=",raw_queries," max relative score discrepancy absolute=",measured_cost," source FK max ",max_feature_error)
 print("CHECKS ",checks," FAILURES ",failed)
 quit(1 if failed else 0)

