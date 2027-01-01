extends SceneTree
const Guide=preload("res://addons/mathdot_hair_motion/hair_guide.gd")
var checks:=0
var errors:=0
func check(ok:bool,label:String)->void:
	checks+=1
	if not ok: errors+=1; printerr("FAIL ",label)
func _initialize()->void: call_deferred("run")
func run()->void:
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(4):
		var y0:=float(i)*-.1
		var y1:=float(i+1)*-.1
		var v0:=float(i)/4
		var v1:=float(i+1)/4
		var verts:=[Vector3(-.03,y0,.2),Vector3(.03,y0,.2),Vector3(.03,y1,.2),Vector3(-.03,y0,.2),Vector3(.03,y1,.2),Vector3(-.03,y1,.2)]
		var uv:=[Vector2(0,v0),Vector2(1,v0),Vector2(1,v1),Vector2(0,v0),Vector2(1,v1),Vector2(0,v1)]
		for k in 6:st.set_uv(uv[k]);st.add_vertex(verts[k])
	st.generate_normals()
	var src:=MeshInstance3D.new()
	src.mesh=st.commit()
	root.add_child(src)
	var original:=src.mesh
	var picked:PackedVector3Array=Guide.extract_uv_card(original,0)
	check(picked.size()==5,"duplicate-safe UV rows")
	for i in picked.size():check(picked[i].distance_to(Vector3(0,i*-.1,.2))<1e-6,"UV row centroid")
	var disabled=Guide.new()
	src.add_child(disabled)
	check(disabled.display==null and disabled.solver.ticks==0,"disabled creates no animated geometry")
	var path:=Path3D.new()
	path.curve=Curve3D.new()
	path.curve.add_point(Vector3(0,.22,.13))
	path.curve.add_point(Vector3(0,-.1,.24))
	path.curve.add_point(Vector3(0,-.5,.27))
	root.add_child(path)
	var guide=Guide.new()
	guide.enabled=true
	path.add_child(guide)
	check(guide.display!=null and guide.guide_points.size()==14,"curve extraction creates display")
	check(guide.display.mesh.get_surface_count()==1,"actual ribbon")
	check(guide.display.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size()==78,"mesh triangle cardinality")
	guide.round_strand=true
	guide._update_mesh()
	check(guide.display.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX].size()==468,"tube geometry cardinality")
	check(src.mesh==original,"source unchanged")
	path.position=Vector3(.1,0,0)
	guide._process(1.0/30.0)
	check(guide.solver.ticks==4,"four fixed ticks")
	check(guide.solver.x[0].distance_to(guide.global_transform*guide.guide_points[0])<1e-5,"actual guide anchored")
	var camera:=Camera3D.new()
	root.add_child(camera)
	camera.current=true
	camera.position=Vector3(100,0,0)
	guide.simulation_distance=2
	var before:int=guide.solver.ticks
	guide._process(1.0/30)
	guide._process(1.0/30)
	check(guide.solver.ticks==before and guide.distant,"distance opt-in stops simulation")
	print("GUIDE CHECKS ",checks," FAILURES ",errors)
	quit(1 if errors else 0)
