extends SceneTree
func probe(p0:Vector3,p1:Vector3,p2:Vector3,p3:Vector3,label:String)->Dictionary:
	var curve=Curve3D.new()
	curve.bake_interval=.2
	curve.add_point(p0,Vector3.ZERO,p1-p0)
	curve.add_point(p3,p2-p3,Vector3.ZERO)
	var prev=curve.sample(0,0.0)
	var length=0.0
	for i in range(1,65537):
		var pos=curve.sample(0,float(i)/65536.0)
		length+=prev.distance_to(pos)
		prev=pos
	var b=curve.get_baked_points()
	return {"label":label,"baked_length":curve.get_baked_length(),"baked_points":b.size(),"dense_sample_length":length}
func _initialize():
	var rows=[]
	rows.append(probe(Vector3.ZERO,Vector3(1,1,0),Vector3(-1,1,0),Vector3.ZERO,"coincident_loop"))
	rows.append(probe(Vector3.ZERO,Vector3(1,0,0),Vector3(-1,0,0),Vector3.ZERO,"collinear_reversal"))
	rows.append(probe(Vector3.ZERO,Vector3(1,1,0),Vector3(-1,1,0),Vector3(0.0000001,0,0),"near_coincident"))
	rows.append(probe(Vector3.ZERO,Vector3(1.0/3,0,0),Vector3(2.0/3,0,0),Vector3(1,0,0),"line_control"))
	rows.append(probe(Vector3.ZERO,Vector3(0,1,0),Vector3(1,1,0),Vector3(1,0,0),"ordinary_arch"))
	print("NATIVE_CURVE3D ",JSON.stringify(rows))
	quit()
