extends SceneTree
# Controlled one-sampler synthetic scene; not a native engine lighting feature.
func _initialize()->void:
	call_deferred("run")
func run()->void:
	var main_rd:=RenderingServer.get_rendering_device()
	if main_rd==null:
		print("BMAP_BENCH no rendering device")
		quit(2)
		return
	var low:=main_rd.get_device_name().to_lower()
	if low.contains("llvmpipe") or low.contains("lavapipe") or low.contains("swiftshader") or low.contains("software") or low.contains("basic render"):
		print("BMAP_BENCH software device refused")
		quit(2)
		return
	print("BMAP_BENCH_DEVICE ",main_rd.get_device_name())
	var args:=OS.get_cmdline_user_args()
	var use_b:=args.has("bmap")
	var layer:=0
	if args.has("boundary"): layer=1
	if args.has("smooth"): layer=2
	var name:="B" if use_b else "r"
	var path:="res://"+name+".bc7"
	var data:=FileAccess.get_file_as_bytes(path)
	const PER_LAYER=21872
	if data.size()!=PER_LAYER*3:
		print("BMAP_BENCH missing compressed texture")
		quit(2)
		return
	var img:=Image.create_from_data(128,128,true,Image.FORMAT_BPTC_RGBA,data.slice(layer*PER_LAYER,(layer+1)*PER_LAYER))
	if img==null or img.get_data().size()!=PER_LAYER:
		print("BMAP_BENCH compressed Image mip size mismatch")
		quit(2)
		return
	var tex:=ImageTexture.create_from_image(img)
	if tex.get_format()!=Image.FORMAT_BPTC_RGBA:
		print("BMAP_BENCH texture format not retained")
		quit(2)
		return
	var mat:=ShaderMaterial.new()
	mat.shader=load("res://"+("bmap_material.gdshader" if use_b else "raw_material.gdshader"))
	mat.set_shader_parameter("scalar_map",tex)
	mat.set_shader_parameter("pigment",Vector3(0.85,0.85,0.85))
	mat.set_shader_parameter("repetitions",8.0)
	root.size=Vector2i(1280,720)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var scene:=Node3D.new()
	root.add_child(scene)
	var mesh:=SphereMesh.new()
	mesh.radius=0.48
	mesh.height=0.96
	mesh.radial_segments=48
	mesh.rings=24
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	mm.mesh=mesh
	mm.instance_count=160
	for y in range(10):
		for x in range(16):
			var tr:=Transform3D(Basis.IDENTITY,Vector3((x-7.5)*1.04,(y-4.5)*1.04,0.0))
			mm.set_instance_transform(y*16+x,tr)
	var nodes:=MultiMeshInstance3D.new()
	nodes.multimesh=mm
	nodes.material_override=mat
	scene.add_child(nodes)
	var camera:=Camera3D.new()
	scene.add_child(camera)
	camera.position=Vector3(0,0,13.0)
	camera.look_at(Vector3.ZERO)
	camera.current=true
	var rid:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var times: Array[float]=[]
	for i in range(300):
		var t:=float(i)*0.035
		camera.position=Vector3(0.5*sin(t),0.25*cos(t),12.5+2.0*sin(t*0.47))
		camera.look_at(Vector3.ZERO)
		await process_frame
		await RenderingServer.frame_post_draw
		if i>=60:
			var ms:=RenderingServer.viewport_get_measured_render_time_gpu(rid)
			times.append(ms)
	times.sort()
	if times.is_empty() or times[times.size()/2]<=0.0:
		print("BMAP_BENCH GPU timestamp unavailable")
		quit(2)
		return
	print("BMAP_BENCH ",name," layer ",layer," count ",times.size()," GPU median_ms ",times[times.size()/2]," p95_ms ",times[int(times.size()*0.95)])
	var out:=FileAccess.open("user://bmap_bench_"+name+"_"+str(layer)+".json",FileAccess.WRITE)
	if out: out.store_string(JSON.stringify(times))
	quit(0)
