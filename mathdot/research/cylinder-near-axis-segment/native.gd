extends SceneTree
func _initialize():call_deferred("_run")
func y_axis(v:Vector3)->Vector3:return Vector3(v.y,v.z,v.x)
func _run():
 var shape=CylinderShape3D.new();shape.radius=1.;shape.height=2.
 var body=StaticBody3D.new()
 var cs=CollisionShape3D.new();cs.shape=shape;body.add_child(cs);root.add_child(body)
 await physics_frame
 await physics_frame
 var cases=[
 ["ordinary_cap",Vector3(.5,.6,-2),Vector3(.55,.6,2)],
 ["ordinary_side",Vector3(2,.3,0),Vector3(0,.3,0)],
 ["exact_parallel_inside",Vector3(.79,.6,-2000),Vector3(.79,.6,2000)],
 ["exact_parallel_outside",Vector3(.81,.6,-2000),Vector3(.81,.6,2000)],
 ["near_axis_false_positive",Vector3(.795,.6,-2000),Vector3(.815,.6,2000)],
 ["near_axis_false_negative",Vector3(.805,.6,-2000),Vector3(.785,.6,2000)],
 ["near_axis_false_positive_rev",Vector3(.815,.6,2000),Vector3(.795,.6,-2000)],
 ["near_axis_false_negative_rev",Vector3(.785,.6,2000),Vector3(.805,.6,-2000)],
 ["short_false_positive",Vector3(.79999,.6,-5),Vector3(.80003,.6,5)],
 ["short_false_negative",Vector3(.80002,.6,-5),Vector3(.79994,.6,5)],
 ["short_side_entry",Vector3(.80002,.6,-5),Vector3(.79998,.6,5)],
 ["cap_side_tie",Vector3(1.+pow(2.,-20),0,-2),Vector3(1.-3.*pow(2.,-20),0,2)],
 ["above_angle_false_positive_control",Vector3(.785,.6,-1000),Vector3(.825,.6,1000)],
 ["above_angle_true_control",Vector3(.815,.6,-1000),Vector3(.775,.6,1000)],
 ["exact_tangent",Vector3(1,0,-2),Vector3(1,0,2)],
 ["inside_start",Vector3(.5,0,0),Vector3(.5,0,2)],
 ["zero_length",Vector3(.5,0,0),Vector3(.5,0,0)],
 ]
 for c in cases:
  var a:Vector3=c[1];var b:Vector3=c[2]
  var geo=Geometry3D.segment_intersects_cylinder(a,b,2.,1.)
  var q=PhysicsRayQueryParameters3D.create(y_axis(a),y_axis(b))
  var ray=root.world_3d.direct_space_state.intersect_ray(q)
  var raw=[var_to_bytes(a).hex_encode(),var_to_bytes(b).hex_encode()]
  print(c[0]," A=",a," B=",b," direct=",geo," ray_hit=",not ray.is_empty()," ray_position=",ray.get("position",Vector3.ZERO)," ray_normal=",ray.get("normal",Vector3.ZERO)," raw=",raw)
 var capsule=CapsuleShape3D.new();capsule.radius=1.;capsule.height=4.
 cs.shape=capsule
 await physics_frame
 await physics_frame
 for c in cases:
  if not ("near_axis" in c[0] or "short_" in c[0]):continue
  var q=PhysicsRayQueryParameters3D.create(y_axis(c[1]),y_axis(c[2]))
  var ray=root.world_3d.direct_space_state.intersect_ray(q)
  print("capsule ",c[0]," hit=",not ray.is_empty()," position=",ray.get("position",Vector3.ZERO)," normal=",ray.get("normal",Vector3.ZERO))
 quit()
