extends SceneTree
const Ref=preload("res://reference.gd")
const View=preload("res://impact_view.gd")
var checks:=0
var fails:=0
func ck(ok:bool,msg:String)->void:
 checks+=1
 if not ok:fails+=1;if fails<20:printerr("FAIL ",msg)
func _initialize()->void:call_deferred("run")
func run()->void:
 var reference:bool="--reference" in OS.get_cmdline_user_args()
 var manager:Node3D
 if reference:manager=Ref.new()
 elif ClassDB.class_exists("MathdotImpacts3D"):manager=ClassDB.instantiate("MathdotImpacts3D") as Node3D
 else:printerr("Linked native class unavailable; use --reference for stock verification.");quit(2);return
 root.add_child(manager)
 var view:=View.new();root.add_child(view);view.setup(manager,true)
 var nodes:Array[Node3D]=[]
 for i in 50:
  var node:=StaticBody3D.new();root.add_child(node);node.position=Vector3(i%10*2,1,i/10*2);node.rotation.y=(PI if i%2 else .25)
  if i%3==0:node.scale=Vector3(1.3,.8,1.1)
  var material:=PhysicsMaterial.new();material.set_meta("mathdot_impact_material",i%5);node.physics_material_override=material
  ck(manager.call("resolve_material",node)==i%5,"physics material classification")
  var mesh:=ArrayMesh.new();var box:=BoxMesh.new();box.size=Vector3(.8,.8,.8);var a:=box.get_mesh_arrays();var shared:=StandardMaterial3D.new();mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{5.0:PackedInt32Array([0,1,2])});mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{5.0:PackedInt32Array([0,1,2])});mesh.surface_set_material(0,shared);mesh.surface_set_material(1,shared);var mi:=MeshInstance3D.new();node.add_child(mi);mi.mesh=mesh;nodes.append(node)
 var unknown:=Node3D.new();root.add_child(unknown);ck(not manager.call("emit_impact",unknown,Vector3.ZERO,Vector3.UP,Vector3.RIGHT).ok,"unknown refuses");unknown.queue_free()
 var records:Array=[];var limited:=0;var emitted:=0
 for i in 200:
  var node:Node3D=nodes[i%50];var p:Vector3=node.global_transform*Vector3((i/50-1.5)*.12,0,.4)
  var n:Vector3=(node.global_transform.basis.inverse().transposed()*Vector3.BACK).normalized()
  var r:Dictionary=manager.call("emit_impact",node,p,n,Vector3.RIGHT,.75)
  ck(r.ok and r.kind==i%50%5,"mark accepted")
  limited+=1 if r.particle_budget_limited else 0;emitted+=r.particles
  var m:Dictionary=manager.call("get_mark",r.slot)
  records.append({"node":node,"slot":r.slot,"local":node.global_transform.affine_inverse()*m.transform,"kind":m.kind})
 ck(manager.call("get_mark_count")==200,"200 simultaneous marks")
 ck(limited==168 and emitted>0,"explicit transient burst budget")
 var max_drift:=0.0
 var sum_us:=0
 var peak_us:=0
 for frame in 60:
  for i in nodes.size():
   nodes[i].rotation.y+=.021;nodes[i].position.z+=.006*(i%3)
  var before_us:=Time.get_ticks_usec()
  ck(view.tick(1./60),"advance")
  var cost_us:=Time.get_ticks_usec()-before_us
  sum_us+=cost_us;peak_us=maxi(peak_us,cost_us)
  for r in records:
   var m:Dictionary=manager.call("get_mark",r.slot)
   ck(m.ok and m.kind==r.kind,"mark persists")
   var expected:Transform3D=r.node.global_transform*r.local
   var drift:float=(m.transform.origin-expected.origin).length();max_drift=maxf(max_drift,drift)
   ck(drift<.0001 and m.transform.basis.is_equal_approx(expected.basis),"rigid affine local lock")
  if frame%2:for k in range(5,10):ck(view.batches[k].multimesh.visible_instance_count==40,"actual multimesh mark groups")
  await process_frame
 # Force 256 capacity; only the oldest mark replaced.
 for i in 57:
  var n:Node3D=nodes[i%50];manager.call("emit_impact",n,n.global_position,Vector3.UP,Vector3.RIGHT,.5)
 ck(manager.call("get_mark_count")==256 and manager.call("get_mark_evictions")==1,"mark budget eviction")
 ck(manager.call("get_particle_count")<=1024,"particle pool bounded")
 nodes[0].queue_free();await process_frame
 ck(manager.call("get_mark_count")<256,"weak target deletion clears marks")
 manager.set("mark_lifetime",.1)
 for i in 10:manager.call("advance",.02)
 ck(manager.call("get_mark_count")==0,"lifetime expiry")
 var dim:Dictionary=manager.call("emit_impact",null,Vector3(0,1,0),Vector3.UP,Vector3.RIGHT,1.0,0,0.0)
 ck(dim.ok and dim.particles==0 and not dim.particle_budget_limited and manager.call("get_mark_count")==1,"detail zero mark still present")
 ck(not manager.call("advance",1.0),"invalid large dt refused")
 for s in view.sounds:ck(s.data.size()>1000 and s.mix_rate==22050,"original audio sample allocated")
 print("reference=",reference," checks=",checks," failures=",fails," marks=200 transient limited=",limited," emitted=",emitted," max drift m=",max_drift," audio buffers=",view.sounds.size()," reference tick mean ms=",sum_us/60.0/1000," peak ms=",peak_us/1000.0)
 view.queue_free();manager.queue_free();for node in nodes:if is_instance_valid(node):node.queue_free()
 await process_frame;quit(0 if fails==0 else 1)
