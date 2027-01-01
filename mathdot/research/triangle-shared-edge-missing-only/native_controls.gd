extends SceneTree
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func _initialize():call_deferred("_run")
func _run():
 var j=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
 var body=StaticBody3D.new();var cs=CollisionShape3D.new();body.add_child(cs);root.add_child(body)
 var out=[]
 for i in range(j.size()):
  var r=j[i]
  var tr=PackedVector3Array()
  for x in r.tris:tr.append(v(x))
  var s=ConcavePolygonShape3D.new();s.backface_collision=true;s.set_faces(tr);cs.shape=s
  await physics_frame
  await physics_frame
  var W=tr[0]-tr[1]
  for k in [-.25,.25,-2.,2.]:
   var a=v(r.a)+W*k;var b=v(r.b)+W*k
   var h0=Geometry3D.segment_intersects_triangle(a,b,tr[0],tr[1],tr[2])
   var h1=Geometry3D.segment_intersects_triangle(a,b,tr[3],tr[4],tr[5])
   var ray=root.world_3d.direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a,b))
   out.append({"id":i,"offset":k,"hit0":h0!=null,"hit1":h1!=null,"physics":not ray.is_empty()})
 print(JSON.stringify(out))
 quit()
