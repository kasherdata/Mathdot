extends SceneTree
const Drift = preload("res://drift_surface.gd")
var checks:=0
var failures:=0
func check(v:bool,msg:String)->void:
	checks+=1
	if not v:
		failures+=1;push_error(msg)
func _initialize()->void:call_deferred("run")
func _vec(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func run()->void:
	var fixture:Dictionary=preload("res://fixture_loader.gd").read_fixture()
	if fixture.is_empty():quit(1);return
	var reference:bool="--reference" in OS.get_cmdline_user_args()
	if not reference and not ClassDB.class_exists("MathdotDriftField"):
		check(false,"Native module unavailable; use explicit --reference for stock geometry test.")
		quit(1);return
	var fields:Array[Dictionary]=[]
	var tri:=PackedVector3Array()
	for v in fixture.boxes:
		var a:=_vec(v.position);var s:=_vec(v.size)
		var x:=a.x-s.x/2;var xx:=a.x+s.x/2
		var z:=a.z-s.z/2;var zz:=a.z+s.z/2
		var y:=a.y+s.y/2
		for p in [Vector3(x,y,z),Vector3(xx,y,z),Vector3(xx,y,zz),Vector3(x,y,z),Vector3(xx,y,zz),Vector3(x,y,zz)]:tri.append(p)
	var solver=ClassDB.instantiate("MathdotDriftField") if not reference else null
	for i in fixture.fields.size():
		var f:Dictionary=fixture.fields[i]
		f.ok=true;f.base=PackedFloat64Array(f.base);f.catchment=PackedFloat64Array(f.catchment);f.present=PackedByteArray(f.present);f.exposed=PackedByteArray(f.exposed)
		if solver!=null:
			var nb:Dictionary=solver.bake(96,80,.125,-.01 if i==0 else 1.1,.95 if i==0 else 3.,tri)
			check(nb.ok,"native bake")
			for j in f.exposed.size():
				check(nb.exposed[j]==f.exposed[j] and nb.present[j]==f.present[j],"native coverage parity")
				check(absf(nb.base[j]-f.base[j])<.00001,"native height parity")
			fields.append(nb)
		else:fields.append(f)
	var nodes:Array[Node3D]=[]
	for f in fields:
		var node:=Drift.new();root.add_child(node);check(node.install_baked(f),"mesh install")
		var arrays:Array=node.mesh_node.mesh.surface_get_arrays(0)
		var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var uv:PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV]
		var colors:PackedColorArray=arrays[Mesh.ARRAY_COLOR]
		for j in vertices.size():
			var x:=floori(uv[j].x*f.nx);var z:=floori(uv[j].y*f.nz);var k:int=z*f.nx+x
			check(k>=0 and k<f.exposed.size() and f.exposed[k]!=0,"geometry only on exposed receivers")
			check(absf(vertices[j].y-f.base[k]-.0006)<.0001,"mesh base is baked support")
			check(colors[j].r==0.0 or colors[j].r==1.0,"vertex displacement flag")
		check(node.mesh_node.custom_aabb.size.y>=2.0,"displacement culling bound")
		check(node.next_tex.get_image().get_format()==Image.FORMAT_RF,"linear float thickness texture")
		nodes.append(node)
	var accumulated_peak:=0.0
	for frame in fixture.frames:
		var total:=0.0
		for i in fields.size():
			var f:=fields[i];var d:=PackedFloat64Array(frame.depth[i]);var node:=nodes[i]
			for j in d.size():
				check(d[j]>=0 and d[j]<=.6500001,"bounded depth")
				check(f.exposed[j]!=0 or d[j]==0,"bare shelter")
				total+=d[j]*f.spacing*f.spacing
			check(node.apply_depth(d),"texture upload from solver fixture")
			node.set_blend(.5);check(absf(float(node.material.get_shader_parameter("interpolation"))-.5)<.0001,"continuous midpoint uniform")
			node.set_blend(1.0)
			var sample:float=node.upload_image.get_pixel(10,10).r
			check(absf(sample-d[10+10*f.nx])<.000001,"actual CPU RF upload image parity")
		accumulated_peak=maxf(accumulated_peak,total)
	check(accumulated_peak>25,"deep snow volume")
	var pub_start:=Time.get_ticks_usec()
	var pub_peak:=0
	var n0:Node3D=nodes[0]
	var rf:=PackedFloat32Array(Array(n0.depth)).to_byte_array()
	for i in range(50):
		var now:=Time.get_ticks_usec()
		check(n0._upload_verified(n0.depth,rf),"reference upload publication")
		n0.set_blend(1.0)
		pub_peak=maxi(pub_peak,Time.get_ticks_usec()-now)
	print("CPU dummy publication mean ms=",(Time.get_ticks_usec()-pub_start)/50000.0," peak ms=",pub_peak/1000.0,"; not GPU upload timing")
	for node in nodes:
		check(node.depth.count(0)==node.depth.size(),"back to bare")
		check(not node.queue_trench(Vector3.ONE,.3,.1),"disabled command refuses")
	# A real transformed multi-surface indexed mesh with LOD and shared material.
	var holder:=Node3D.new();root.add_child(holder)
	var instance:=MeshInstance3D.new();holder.add_child(instance)
	var mesh:=ArrayMesh.new();var arr:=[];arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(0,0,0),Vector3(1,0,0),Vector3(1,0,1),Vector3(0,0,1)])
	arr[Mesh.ARRAY_INDEX]=PackedInt32Array([0,1,2,0,2,3])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr,[],{2.0:PackedInt32Array([0,1,2])})
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
	var mat:=StandardMaterial3D.new();mesh.surface_set_material(0,mat);mesh.surface_set_material(1,mat)
	instance.mesh=mesh;holder.scale=Vector3(2,1,3);holder.position=Vector3(1,.5,2)
	var st:PackedVector3Array=nodes[0]._scan(holder,PackedVector3Array())
	check(st.size()==12,"actual LOD0 multi-surface capture")
	check(st[0].is_equal_approx(Vector3(1,.5,2)) and st[2].is_equal_approx(Vector3(3,.5,5)),"actual scaled transform capture")
	check(mesh.surface_get_material(0)==mat and mesh.surface_get_material(1)==mat and mesh.get_surface_count()==2,"source untouched")
	if solver!=null:
		# Actual worker and linked ClassDB test (deliberately not claimed for stock).
		var n:Node3D=nodes[0];n.precipitation=.03;n.tick=.1;check(n.start_simulation(),"native worker starts")
		for frame in 30:await process_frame
		var timeout:=Time.get_ticks_msec()+4000
		while n.last_result.is_empty() and Time.get_ticks_msec()<timeout:
			await create_timer(.05).timeout
		check(n.last_result.get("ok",false),"native worker result")
		n.enabled=false
	for node in nodes:node.queue_free()
	holder.queue_free()
	print("DRIFT ",checks," checks, ",failures," failures, reference=",reference," peak volume=",accumulated_peak)
	quit(0 if failures==0 else 1)
