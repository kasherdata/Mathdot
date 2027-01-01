extends SceneTree
const Air=preload("res://living_air.gd")
const Ref=preload("res://reference.gd")
const Motes=preload("res://air_motes.gd")
var checks:=0
var failures:=0
func ck(p:bool,msg:String)->void:checks+=1;if_bad(p,msg)
func if_bad(p:bool,msg:String)->void:
 if not p:failures+=1;printerr(msg)
func _initialize()->void:call_deferred("run")
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args();var air:=Air.new();air.automatic=false;air.span=16.;air.grid_side=32;air.closed_areas=[Rect2(Vector2(2,-4),Vector2(3,3))];air.wind=Vector2.ZERO;air.replenish_rate=.7;add_node(air);ck(air.initialize(reference),"init")
 var free:=0;for_check(air)
 for i in air.solid.size():
  if not air.solid[i]:free+=1
 ck(free>0 and free<air.solid.size(),"blocked partition")
 var origin:=Vector3(-2,0,1);var center_index:=int((origin.z+8.)/.5)*32+int((origin.x+8.)/.5);var initial:=air.q[center_index]
 for k in range(12):
  ck(air.disturb(origin,Vector3(2,0,0),1.5,1.),"wake input");ck(air.request_step(),"worker submit");ck(not air.request_step(),"one inflight")
  while not air.poll_step():await process_frame
  ck(absf(air.last_result.transported-air.last_result.before)<.00015,"transport conserved");ck(absf(air.last_result.after-air.last_result.transported-air.last_result.source_net)<.00015,"budget source")
  ck(air.last_result.max_speed<=2.50001,"velocity cap")
  for_check(air)
 var disturbed:=air.q[center_index];ck(disturbed<initial*.75,"visible wake")
 for k in 45:
  air.request_step()
  while not air.poll_step():await process_frame
  for_check(air)
 ck(air.q[center_index]>initial*.90,"wake closes")
 for k in 50:ck(air.disturb(Vector3(-6+fmod(k*1.3,12.),0,-6+fmod(k*2.1,12.)),Vector3(1,0,-2),.75,.8),"50 actors queued")
 ck(air.request_step(),"crowd worker")
 while not air.poll_step():await process_frame
 for_check(air);ck(not air.is_processing(),"explicit dormant controller")
 # Actual scaled node, independent materials/textures, no shared edits.
 var other:=Air.new();other.automatic=false;other.grid_side=8;other.span=8.;other.scale=Vector3(1.3,1.,.75);add_node(other);ck(other.initialize(reference),"scaled field");ck(other.get_node("LocalMist").material!=air.get_node("LocalMist").material,"scene unique materials");ck(other.disturb(Vector3.ZERO,Vector3(1,0,1),1.),"scaled wake")
 var pre:=0
 for k in 5:
  var mote:=Motes.new();mote.kind=k as MathdotAirMotes.Kind;add_node(mote);ck(mote.particles!=null and mote.particles.amount==80,"GPU particle resources")
  if k==4:ck(mote.puff(),"breath emits")
 print("checks=",checks," failures=",failures," initial=",initial," wake=",disturbed," recovered=",air.q[center_index]," blocked=",air.solid.size()-free," crowd speed=",air.last_result.max_speed);quit(1 if failures else 0)
func add_node(n:Node)->void:get_root().add_child(n)
func for_check(air:MathdotLivingAir)->void:
 for i in air.q.size():
  ck(is_finite(air.q[i]) and air.q[i]>=0.,"nonnegative")
  if air.solid[i]:ck(air.q[i]==0.,"sealed room exactly empty")
