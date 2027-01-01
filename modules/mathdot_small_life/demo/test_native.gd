extends SceneTree
const ANIMALS=preload("res://animals.gd")
const EDGE=preload("res://perch_edges.gd")
var checks=0
func check(value:bool,why:String):
 checks+=1
 if not value:push_error(why);quit(1);assert(value,why)
func _initialize():call_deferred("run")
func run():
 # Real scaled-node edge extraction can run in stock Godot without native module.
 var holder=Node3D.new();root.add_child(holder);holder.scale=Vector3(2,1.5,.8)
 var ledge=MeshInstance3D.new();var box=BoxMesh.new();box.size=Vector3(1,.2,.4);ledge.mesh=box;holder.add_child(ledge)
 var edges=EDGE.extract(ledge,holder,false,.04)
 check(edges.size()==8,"actual box top four boundary edges")
 for v in edges:check(absf(v.y-.1)<.00001,"actual local top geometry")
 check(EDGE.extract(ledge,holder,true,.04).size()==8,"actual underside edges")
 var shared=ArrayMesh.new()
 var arrays=[];arrays.resize(Mesh.ARRAY_MAX);arrays[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3.ZERO,Vector3.RIGHT,Vector3.BACK,Vector3(1,0,1)]);arrays[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,1,3,2])
 for j in 2:shared.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays,[],{2.0:PackedInt32Array([0,1,2])})
 var mm=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=shared;mm.instance_count=2
 mm.set_instance_transform(0,Transform3D(Basis.IDENTITY,Vector3.ZERO));mm.set_instance_transform(1,Transform3D(Basis.IDENTITY,Vector3.RIGHT))
 check(mm.mesh==shared and shared.get_surface_count()==2,"stock shared multi-surface mesh")
 check(shared.surface_get_array_len(0)==4,"stock shared geometry preserved after LOD construction")
 if "--edge-only" in OS.get_cmdline_user_args():print(checks," stock edge/shared mesh checks passed");quit(0);return
 var n=ClassDB.instantiate("MathdotSmallLife3D")
 check(n!=null,"Native module not available");root.add_child(n);n.automatic=false
 check(n.get_agent_count()==0 and n.get_child_count(true)==0,"off empty")
 var bounds=AABB(Vector3(-8,0,-8),Vector3(16,5,16))
 
 for k in 8:
  var id=n.add_habitat(k,25,bounds,shared)
  check(id==k,"birth habitat")
  check(n.set_perch_edges(id,PackedVector3Array([Vector3(1,1,1),Vector3(2,1,1)])),"edge")
 check(n.get_agent_count()==200,"200 agents")
 check(n.add_habitat(9,10,bounds,shared)==-1,"invalid species")
 check(not n.set_attachment_pivots(-1,Vector3.ZERO,Vector3.ZERO),"invalid attachment")
 check(not n.set_perch_edges(0,PackedVector3Array([Vector3.ZERO,Vector3(100,100,100)])),"invalid edge")
 check(n.stimulate(Vector3.ZERO,-1,1,1)==-1,"invalid radius")
 check(n.stimulate(Vector3.ZERO,100,.9,1)>0,"nearby response")
 for i in 3600:
  check(n.advance(1./30),"advance")
  if i%300==0:
   for k in 8:
    for a in n.inspect_agents(k):
     check(a.position.x>=bounds.position.x and a.position.x<=bounds.end.x and a.position.y>=bounds.position.y and a.position.y<=bounds.end.y and a.position.z>=bounds.position.z and a.position.z<=bounds.end.z,"bounded")
 n.enabled=false;var pose=n.inspect_agents(0)[0].position;check(n.advance(.1),"disabled advance");check(n.inspect_agents(0)[0].position==pose,"disabled stable")
 n.enabled=true;check(n.advance(.5),"bounded catchup");check(n.get_dropped_time()>.39,"reported discarded time")
 n.clear_habitats();check(n.get_agent_count()==0,"clear")
 print(checks," native checks passed.");quit(0)
