extends SceneTree
const F=preload("res://fixture.gd")
const B=preload("res://addons/mathdot_hands/baker.gd")
const P=preload("res://addons/mathdot_hands/grip_profile.gd")
var checks:int=0;var failures:int=0
func chk(x:bool,msg:String)->void:
 checks+=1
 if not x:failures+=1;printerr(msg)
func _initialize()->void:call_deferred("run")
func run()->void:
 var frame:=Node3D.new();root.add_child(frame)
 var source:=MeshInstance3D.new();root.add_child(source)
 var data:Dictionary=F.fixtures()[0]
 var mesh:=ArrayMesh.new();var mat:=StandardMaterial3D.new()
 for side in 2:
  var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
  for i in range(0,data.triangles.size(),3):
   if (i/3)%2!=side:continue
   for j in 3:st.add_vertex(F.vec(data.triangles[i+j]))
  st.generate_normals();st.index();var a:=st.commit_to_arrays();var lod:=PackedInt32Array([0,1,2]);mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a,[],{4.0:lod});mesh.surface_set_material(side,mat)
 source.mesh=mesh;source.scale=Vector3(1.2,.8,1.1);source.rotation.y=PI
 var snapshot:=B.snapshot(source,frame)
 chk(snapshot.ok and snapshot.triangles.size()==data.triangles.size(),"actual scaled multisurface snapshot")
 chk(source.mesh==mesh and mesh.surface_get_material(0)==mesh.surface_get_material(1),"source LOD/material unchanged")
 var profile:=P.new()
 for d in 5:
  profile.bases.append(F.vec(data.digits[d].base));profile.forwards.append(Vector3.RIGHT);profile.curls.append(Vector3.UP if d<4 else Vector3.DOWN);profile.lengths.append(F.lengths(d));profile.radii.append(.0045);profile.limits.append(Vector3(1.48,1.83,1.31));profile.angles.append(F.vec(data.digits[d].angles));profile.admitted.append(1)
 var path:="user://hands_test_profile.tres"
 chk(ResourceSaver.save(profile,path)==OK,"resource save")
 var loaded:=ResourceLoader.load(path,"",ResourceLoader.CACHE_MODE_IGNORE)
 chk(loaded!=null and loaded.angles==profile.angles and loaded.bases==profile.bases,"resource roundtrip")
 if ClassDB.class_exists("MathdotHandGeometry"):
  source.scale=Vector3.ONE;source.rotation=Vector3.ZERO
  var bake:=B.bake(source,frame,profile)
  chk(bake.ok,"actual native geometry on multisurface LOD fixture")
  var geom:Object=ClassDB.instantiate("MathdotHandGeometry")
  for height in [.2,.45,.75,1.0]:
   var tris:=PackedVector3Array([Vector3(-.3,height,-.3),Vector3(.3,height,-.3),Vector3(.3,height,.3),Vector3(-.3,height,-.3),Vector3(.3,height,.3),Vector3(-.3,height,.3)])
   var seat:Dictionary=geom.call("seat_point",tris,Vector3(0,height+.1,0),.25)
   chk(seat.ok and absf(seat.position.y-height)<1e-5,"native seat proposal")
 print("baker checks=",checks," failures=",failures," native=",ClassDB.class_exists("MathdotHandGeometry"))
 source.queue_free();frame.queue_free();await process_frame;quit(0 if failures==0 else 1)
