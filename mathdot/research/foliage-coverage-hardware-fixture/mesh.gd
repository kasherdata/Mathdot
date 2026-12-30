extends SceneTree
func _initialize()->void:
	call_deferred("run")
func mesh_for(data:Dictionary,f:Dictionary,material:ShaderMaterial)->MeshInstance3D:
	var verts:=PackedVector3Array()
	var colors:=PackedColorArray()
	var indices:=PackedInt32Array()
	for j in range(int(f["leafCount"])):
		var l:Dictionary=data["leaves"][int(f["leafOffset"])+j]
		var a:int=verts.size()
		var z:Array=l["z"]
		var c:Array=l["c"]
		for p in l["P"]:
			var x:float=float(p[0])
			var y:float=float(p[1])
			verts.append(Vector3(x,20.0-y,float(z[0])*x+float(z[1])*y+float(z[2])))
			colors.append(Color(c[0],c[1],c[2],1))
		for k in range(1,7):
			indices.append_array(PackedInt32Array([a,a+k,a+k+1]))
	var b:int=verts.size()
	for p in [Vector3(0,0,-1),Vector3(20,0,-1),Vector3(20,20,-1),Vector3(0,20,-1)]:
		verts.append(p)
		colors.append(Color(.06,.05,.04,1))
	indices.append_array(PackedInt32Array([b,b+1,b+2,b,b+2,b+3]))
	var arrays:Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_COLOR]=colors
	arrays[Mesh.ARRAY_INDEX]=indices
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var instance:=MeshInstance3D.new()
	instance.mesh=mesh
	instance.material_override=material
	return instance
func run()->void:
	var data:Variant=JSON.parse_string(FileAccess.get_file_as_string("res://data.json"))
	if not data is Dictionary:
		printerr("Generate data.json with Node first")
		quit(1)
		return
	var material:=ShaderMaterial.new()
	var shader:=Shader.new()
	shader.code="shader_type spatial; render_mode unshaded,cull_disabled,shadows_disabled; void fragment(){ ALBEDO=COLOR.rgb; }"
	material.shader=shader
	var viewport:=SubViewport.new()
	viewport.size=Vector2i(20,20)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	root.add_child(viewport)
	var camera:=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=20
	camera.position=Vector3(10,10,12)
	camera.near=.1
	camera.far=100
	viewport.add_child(camera)
	camera.current=true
	var e:=Environment.new()
	e.background_mode=Environment.BG_COLOR
	e.background_color=Color.BLACK
	e.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	camera.environment=e
	var report:Array=[]
	for mode in [0,1,2,3]:
		viewport.size=Vector2i(160,160) if mode==3 else Vector2i(20,20)
		viewport.msaa_3d=[Viewport.MSAA_DISABLED,Viewport.MSAA_4X,Viewport.MSAA_8X,Viewport.MSAA_DISABLED][mode]
		for f in data["frames"]:
			var instance:=mesh_for(data,f,material)
			viewport.add_child(instance)
			viewport.render_target_update_mode=SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			var image:=viewport.get_texture().get_image()
			var file:="res://mesh-%d-%d-%d.png"%[mode,int(f["k"]),int(f["f"])]
			var code:=image.save_png(file)
			report.append({"mode":mode,"scene":f["k"],"pose":f["f"],"triangles":int(f["leafCount"])*6+2,"size":[image.get_width(),image.get_height()],"file":file,"save_status":code})
			viewport.remove_child(instance)
			instance.queue_free()
	var out:=FileAccess.open("res://mesh-results.json",FileAccess.WRITE)
	if out!=null:
		out.store_string(JSON.stringify(report))
	print(JSON.stringify(report))
	quit()
