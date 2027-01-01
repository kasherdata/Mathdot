extends Node3D
const Drift = preload("res://drift_surface.gd")
var fields: Array[Node3D] = []
var fixture: Dictionary
var t:=0.0
var cursor:=0
var boxes: Array[Dictionary]=[]
var playing:=true
func _vector(v:Array)->Vector3:
	return Vector3(v[0],v[1],v[2])
func _ready()->void:
	fixture=preload("res://fixture_loader.gd").read_fixture()
	if fixture.is_empty():
		set_process(false);get_tree().quit(1);return
	var palette={"stone":Color("#7e817c"),"wall":Color("#a38b72"),"roof":Color("#51463b"),"step":Color("#c1b7a1"),"statue":Color("#a6a398"),"post":Color("#775537")}
	for b in fixture.boxes:
		var m:=MeshInstance3D.new()
		var mesh:=BoxMesh.new();mesh.size=_vector(b.size)
		var mat:=StandardMaterial3D.new();mat.albedo_color=palette[b.kind];mat.roughness=.88
		m.mesh=mesh;m.material_override=mat;add_child(m);m.position=_vector(b.position)
		boxes.append({"position":[m.global_position.x,m.global_position.y,m.global_position.z],"size":[mesh.size.x,mesh.size.y,mesh.size.z],"color":[mat.albedo_color.r,mat.albedo_color.g,mat.albedo_color.b]})
	for f in fixture.fields:
		var node:=Drift.new();add_child(node)
		f.ok=true
		f.base=PackedFloat64Array(f.base);f.catchment=PackedFloat64Array(f.catchment);f.exposed=PackedByteArray(f.exposed);f.present=PackedByteArray(f.present)
		node.install_baked(f)
		fields.append(node)
	var sun:=DirectionalLight3D.new();add_child(sun);sun.rotation_degrees=Vector3(-48,-20,0)
	var cam:=Camera3D.new();add_child(cam)
	var args:=OS.get_cmdline_user_args()
	cam.position=Vector3(11,7,-1) if "--close" in args else Vector3(6,10.4,-5.2)
	cam.look_at(Vector3(6,.45,5));cam.fov=40
	for a in args:
		if a.begins_with("--record="):
			_record(a.trim_prefix("--record="))
			get_tree().quit()
			return
	if "--native" in args:
		for i in fields.size():
			var node=fields[i];node.precipitation=.065;node.wind=Vector2(3,.6)
			if not node.start_simulation():push_error(node.last_error)
		playing=false
	else:
		for i in fields.size():fields[i].apply_depth(PackedFloat64Array(fixture.frames[1].depth[i]))
	if "--once" in args:
		# automatic reference cycles faster than the 44s physical simulation
		t=0
	else:
		print("Reference seasonal playback; --native runs the actual worker if linked.")
func _record(out:String)->void:
	var meshes: Array=[]
	for node in fields:
		var arr:Array=node.mesh_node.mesh.surface_get_arrays(0)
		var vertices: Array=[];var normal: Array=[];var uv:Array=[];var uv2:Array=[];var tops:Array=[]
		for i in arr[Mesh.ARRAY_VERTEX].size():
			var v:Vector3=arr[Mesh.ARRAY_VERTEX][i];vertices.append([v.x,v.y,v.z])
			var n:Vector3=arr[Mesh.ARRAY_NORMAL][i];normal.append([n.x,n.y,n.z])
			var a:Vector2=arr[Mesh.ARRAY_TEX_UV][i];uv.append([a.x,a.y])
			var b:Vector2=arr[Mesh.ARRAY_TEX_UV2][i];uv2.append([b.x,b.y])
			tops.append(arr[Mesh.ARRAY_COLOR][i].r)
		var grid:Dictionary=node.baked.duplicate(true)
		grid.exposed=Array(grid.exposed);grid.present=Array(grid.present)
		meshes.append({"vertices":vertices,"normal":normal,"uv":uv,"uv2":uv2,"top":tops,"indices":Array(arr[Mesh.ARRAY_INDEX]),"grid":grid})
	var data:FileAccess=FileAccess.open(out,FileAccess.WRITE)
	data.store_string(JSON.stringify({"boxes":boxes,"meshes":meshes,"frames":fixture.frames}))
	print("Recorded ",boxes.size()," actual mesh instances and ",meshes.size()," drift meshes, ",fixture.frames.size()," exact solver snapshots.")
func _process(delta:float)->void:
	if not playing:return
	t+=delta*4
	var frames: Array=fixture.frames
	var frame_tick:=t/.2
	while cursor+1<frames.size() and frame_tick>=frames[cursor+1].tick:
		cursor+=1
		for i in fields.size():
			fields[i].set_blend(1.0)
			if cursor+1<frames.size():fields[i].apply_depth(PackedFloat64Array(frames[cursor+1].depth[i]))
	if cursor>=frames.size()-1:
		for node in fields:node.set_blend(1.0)
		if "--once" in OS.get_cmdline_user_args():
			print("Season reference playback complete: ",cursor+1," snapshots")
			get_tree().quit()
		else:
			cursor=0;t=0
			for i in fields.size():fields[i].apply_depth(PackedFloat64Array(frames[1].depth[i]))
		return
	var step:float=frames[cursor+1].tick-frames[cursor].tick
	for node in fields:node.set_blend(clampf((frame_tick-frames[cursor].tick)/step,0,1))
