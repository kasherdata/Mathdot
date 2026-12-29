extends SceneTree
func _initialize():
	var b=AABB(Vector3(1,-1,-1),Vector3(1,2,2))
	for s in [1.0,1e-10,1e-19,1e-20,1e-21,1e-25,1e-35,1e30]:
		print("scale=",s," forward=",b.intersects_ray(Vector3.ZERO,Vector3(s,0,0))," backward=",b.intersects_ray(Vector3(3,0,0),Vector3(-s,0,0))," wrong_way=",b.intersects_ray(Vector3.ZERO,Vector3(-s,0,0))," inside=",b.intersects_ray(Vector3(1.5,0,0),Vector3(s,0,0)))
	print("zero_inside=",b.intersects_ray(Vector3(1.5,0,0),Vector3.ZERO)," zero_outside=",b.intersects_ray(Vector3.ZERO,Vector3.ZERO))
	print("parallel_outside=",b.intersects_ray(Vector3(0,2,0),Vector3.RIGHT)," tangent=",b.intersects_ray(Vector3(0,1,0),Vector3.RIGHT))
	var diag=AABB(Vector3(1,1,1),Vector3(1,1,1))
	print("diag ordinary=",diag.intersects_ray(Vector3.ZERO,Vector3.ONE)," diag scaled=",diag.intersects_ray(Vector3.ZERO,Vector3.ONE*1e-21))
	var far=pow(2.0,60.0)
	var disjoint=AABB(Vector3(1,3,-1),Vector3(1,1,2))
	var overlap=AABB(Vector3(1,1,-1),Vector3(1,1,2))
	print("far disjoint exact miss actual=",disjoint.intersects_ray(Vector3(far,far,0),Vector3(-1,-1,0))," far overlapping exact hit (2,2,0) actual=",overlap.intersects_ray(Vector3(far,far,0),Vector3(-1,-1,0)))
	quit()
