extends SceneTree
func _initialize():
	var rows=[]
	for L in [1.,10.,100.,1000.,10000.,100000.,1000000.]:
		for z in [0.,1.]:
			var p=Geometry3D.get_closest_points_between_segments(Vector3.ZERO,Vector3(L,0,0),Vector3(0,-1,z),Vector3(L,1,z))
			rows.append({"length":L,"z":z,"native_distance":p[0].distance_to(p[1]),"expected":z,"points":[[p[0].x,p[0].y,p[0].z],[p[1].x,p[1].y,p[1].z]]})
	print("SEGMENT_WITNESS ",JSON.stringify(rows,"",true,true))
	quit()
