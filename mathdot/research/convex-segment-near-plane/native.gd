extends SceneTree
func _initialize():call_deferred("_run")
func _run():
 var planes:Array[Plane]=[Plane(Vector3.RIGHT,1),Plane(Vector3.LEFT,1),Plane(Vector3.UP,1),Plane(Vector3.DOWN,1),Plane(Vector3.BACK,1),Plane(Vector3.FORWARD,1)]
 var vertices=PackedVector3Array()
 for x in [-1.,1.]:
  for y in [-1.,1.]:
   for z in [-1.,1.]:vertices.append(Vector3(x,y,z))
 var shape=ConvexPolygonShape3D.new();shape.points=vertices
 var body=StaticBody3D.new()
 var cs=CollisionShape3D.new();cs.shape=shape;body.add_child(cs);root.add_child(body)
 await physics_frame
 await physics_frame
 var cases=[
 ["ordinary_hit",Vector3(.9,0,-5),Vector3(.9,0,5)],
 ["ordinary_miss",Vector3(1.1,0,-5),Vector3(1.1,0,5)],
 ["short_false_positive",Vector3(.99999,0,-5),Vector3(1.00003,0,5)],
 ["short_false_negative",Vector3(1.00002,0,-5),Vector3(.99994,0,5)],
 ["short_side_entry",Vector3(1.00002,0,-5),Vector3(.99998,0,5)],
 ["reverse_false_positive",Vector3(1.00003,0,5),Vector3(.99999,0,-5)],
 ["reverse_false_negative",Vector3(.99994,0,5),Vector3(1.00002,0,-5)],
 ["above_eps_control",Vector3(.9999,0,-5),Vector3(1.0002,0,5)],
 ["parallel_face_boundary",Vector3(1,0,-5),Vector3(1,0,5)],
 ["inside_start",Vector3(0,0,0),Vector3(0,0,5)],
 ["boundary_inward",Vector3(0,0,-1),Vector3(0,0,5)],
 ["boundary_outward",Vector3(0,0,-1),Vector3(0,0,-5)],
 ["end_entry",Vector3(0,0,-5),Vector3(0,0,-1)],
 ["corner_entry",Vector3(2,0,-2),Vector3(0,0,0)],
 ["ordinary_side_entry",Vector3(2,0,-2),Vector3(-2,0,6)],
 ["exact_point_tangent",Vector3(2,0,0),Vector3(0,0,2)],
 ["near_boundary_inward",Vector3(1,0,0),Vector3(.99998,0,5)],
 ["zero_length",Vector3(0,0,0),Vector3(0,0,0)]
 ]
 for c in cases:
  var a:Vector3=c[1];var b:Vector3=c[2]
  var got=Geometry3D.segment_intersects_convex(a,b,planes)
  var q=PhysicsRayQueryParameters3D.create(a,b)
  var ray=root.world_3d.direct_space_state.intersect_ray(q)
  print(c[0]," a=",a," b=",b," helper=",got," actual_convex_shape_ray_hit=",not ray.is_empty()," ray_pos=",ray.get("position",Vector3.ZERO)," ray_normal=",ray.get("normal",Vector3.ZERO)," raw=",var_to_bytes(a).hex_encode(),"/",var_to_bytes(b).hex_encode())
 quit()
