extends SceneTree
func reflect_up(prev_f: Vector3, prior_up: Vector3, step: Vector3, next_f: Vector3)->Vector3:
	var fr=prev_f-step*(2.0*step.dot(prev_f)/step.length_squared())
	var turn=next_f-fr
	var up=prior_up-step*(2.0*step.dot(prior_up)/step.length_squared())
	up-=turn*(2.0*turn.dot(up)/turn.length_squared())
	var right=next_f.cross(up).normalized()
	return right.cross(next_f)
func _initialize():
	var c=Curve3D.new()
	c.bake_interval=2.0
	c.up_vector_enabled=true
	c.add_point(Vector3(0,0,0),Vector3.ZERO,Vector3(1,0,0))
	c.add_point(Vector3(1,0,0),Vector3(1,0,0),Vector3(-1,0,0))
	c.add_point(Vector3(2,1,1),Vector3(0,-1,0),Vector3.ZERO)
	var pts=c.get_baked_points()
	var ups=c.get_baked_up_vectors()
	print("baked points=",pts)
	print("baked up=",ups)
	var stale=reflect_up(Vector3.RIGHT,Vector3.UP,Vector3(1,1,1),Vector3.UP)
	var authored=reflect_up(Vector3.LEFT,Vector3.UP,Vector3(1,1,1),Vector3.UP)
	print("stale=",stale," authored_prior_up_axis=",authored," observed_error_stale=",ups[2].distance_to(stale)," observed_delta_authored=",ups[2].angle_to(authored))
	var old_simple=Basis(Vector3(0,0,1),PI/2)*Vector3.UP
	var authored_simple=Basis(Vector3(0,0,1),-PI/2)*Vector3.UP
	print("simple stale=",old_simple," simple authored=",authored_simple," delta_stale=",ups[2].angle_to(old_simple)," delta_authored=",ups[2].angle_to(authored_simple))
	var posture=c.sample_baked_with_rotation(c.get_baked_length(),false,false)
	print("end posture forward=",-posture.basis.z," up=",posture.basis.y)
	quit()
