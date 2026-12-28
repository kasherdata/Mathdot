extends SceneTree
func _initialize():
	call_deferred("run")
func v3(x:Array)->Vector3:return Vector3(x[0],x[1],x[2])
func run():
	var cases=JSON.parse_string(FileAccess.get_file_as_string("res://cases.json"))
	if not cases is Array:
		printerr("invalid case input");quit(2);return
	var result:Array=[]
	for c in cases:
		var map:=NavigationServer3D.map_create()
		NavigationServer3D.map_set_active(map,true)
		NavigationServer3D.map_set_use_async_iterations(map,false)
		NavigationServer3D.map_set_cell_size(map,0.25)
		NavigationServer3D.map_set_cell_height(map,0.25)
		var region:=NavigationServer3D.region_create()
		NavigationServer3D.region_set_use_async_iterations(region,false)
		var nav:=NavigationMesh.new()
		nav.set_vertices(PackedVector3Array([v3(c.v[0]),v3(c.v[1]),v3(c.v[2])]))
		nav.add_polygon(PackedInt32Array([0,1,2]))
		NavigationServer3D.region_set_navigation_mesh(region,nav)
		NavigationServer3D.region_set_map(region,map)
		NavigationServer3D.map_force_update(map)
		var sync_id:=NavigationServer3D.map_get_iteration_id(map)
		if sync_id==0:
			await process_frame
			NavigationServer3D.map_force_update(map)
			sync_id=NavigationServer3D.map_get_iteration_id(map)
		var p:=v3(c.p)
		var q:=NavigationServer3D.map_get_closest_point(map,p) if sync_id>0 else Vector3.ZERO
		var owner:=NavigationServer3D.map_get_closest_point_owner(map,p) if sync_id>0 else RID()
		var local:=NavigationServer3D.region_get_closest_point(region,p)
		var ok:=owner==region and q.is_finite() and local.is_finite()
		result.append({"family":c.g,"iteration":sync_id,"owner":owner==region,"same_map_region":q==local,"finite":q.is_finite(),"q":[q.x,q.y,q.z],"native_distance":float(q.distance_to(p)),"ref_distance":c.reference_distance,"ref_point":c.reference_point,"ok":ok})
		NavigationServer3D.free_rid(region);NavigationServer3D.free_rid(map)
	var f:=FileAccess.open("res://out-sync.json",FileAccess.WRITE)
	f.store_string(JSON.stringify(result,"",false,true));f.close()
	print("NAV_TRIANGLE_PROBE=",result.size())
	quit(0)
