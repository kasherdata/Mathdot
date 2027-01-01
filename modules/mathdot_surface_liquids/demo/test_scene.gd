extends SceneTree
const Graph=preload("res://surface_graph.gd")
const Fixture=preload("res://fixture.gd")
const Ref=preload("res://liquid_reference.gd")
var checks:=0
var failures:=0
func check(v:bool,label:String):
	checks+=1
	if not v:failures+=1;printerr(label)
func _initialize():
	call_deferred("run")
func close_ledger(node):
	var a:PackedFloat64Array=node.get_ledger()
	for k in 5:
		var q=k*5
		check(absf(a[q]-a[q+1]-a[q+2]-a[q+3]-a[q+4])<1e-9,"ledger")
func run():
	var scene=Node3D.new();root.add_child(scene)
	var src=MeshInstance3D.new();src.mesh=Fixture.new().make_geometry();scene.add_child(src)
	var graph=Graph.new()
	check(graph.from_scene(scene,[src],1,true),"fixture")
	var node=Ref.new() if OS.get_cmdline_user_args().has("--reference") else ClassDB.instantiate("MathdotSurfaceLiquids3D") if ClassDB.class_exists("MathdotSurfaceLiquids3D") else null
	if node==null:printerr("native module unavailable");quit(2);return
	scene.add_child(node);node.automatic=false;node.evaporation_scale=0.
	var baked=graph.bake_resource()
	check(baked!=null and baked.configure(node),"baked graph")
	var top:int=graph.nearest_cell(Vector3(0,Fixture.STEPS*Fixture.RISE,Fixture.TOP_Z+.11))
	check(node.pour(top,2,9.),"pour")
	for i in 3600:
		node.advance(1)
		if i%30==0:close_ledger(node)
	var v:PackedFloat64Array=node.get_volumes()
	var pool:=0.
	for i in graph.centers.size():
		if graph.centers[i].y<.09:pool+=v[i*5+2]
	print("120-second actual fixture pool fraction=",pool/.009)
	check(pool/.009>.90,"bottom pool")
	node.evaporation_scale=1.
	for k in 5:check(node.pour(graph.nearest_cell(Vector3(.5,0,2)),k,.3),"all fluid types")
	for i in 180:
		for foot in 100:
			var p:=Vector3(-.65+float(foot%10)*.13,0.,1.0+float((i+foot)%15)*.09)
			var cell:int=graph.nearest_cell(p)
			if cell>=0:check(node.foot_contact(foot,cell,.2,.5),"foot sample")
		node.advance(1);close_ledger(node)
	check(node.get_vertex_rgba8().size()==ceili(graph.points.size()/256.)*256*4,"atlas")
	# Actual multilateral source: shared mesh+material, signed/scaled transforms, authored LOD.
	var mesh=ArrayMesh.new()
	var mat=StandardMaterial3D.new()
	for surf in 2:
		var arr:Array=[];arr.resize(Mesh.ARRAY_MAX)
		var x=float(surf)
		arr[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(x,0,0),Vector3(x+1,0,0),Vector3(x+1,0,1),Vector3(x,0,1)])
		arr[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.UP,Vector3.UP,Vector3.UP,Vector3.UP])
		arr[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{2.0:PackedInt32Array([0,1,2])});mesh.surface_set_material(surf,mat)
	var a=MeshInstance3D.new();var b=MeshInstance3D.new()
	a.mesh=mesh;b.mesh=mesh;a.scale=Vector3(-2,.5,3);b.scale=Vector3(2,.5,-3);b.position.x=8
	scene.add_child(a);scene.add_child(b)
	var g=Graph.new();check(g.from_scene(scene,[a,b],1,false),"scaled shared LOD mesh")
	var total:=0.
	for area in g.areas:total+=area
	check(absf(total-24.)<1e-4,"true scaled area")
	check(g.centers.size()==8 and g.points.size()==12,"all authored base surfaces, no duplicate shared vertices")
	check(a.mesh==b.mesh and mesh.surface_get_material(0)==mesh.surface_get_material(1),"original assets unchanged")
	print("scene checks=",checks," failures=",failures," 50 walkers, actual signed/scaled LOD sources")
	scene.free();quit(0 if failures==0 else 1)
