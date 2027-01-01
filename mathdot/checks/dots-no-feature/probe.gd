extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func snapshot() -> Dictionary:
	return {"static_bytes":Performance.get_monitor(Performance.MEMORY_STATIC),
		"static_peak_bytes":Performance.get_monitor(Performance.MEMORY_STATIC_MAX),
		"objects":Performance.get_monitor(Performance.OBJECT_COUNT),
		"resources":Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT),
		"nodes":Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		"orphans":Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)}

func make_material(color: Color, roughness: float, metallic: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color=color
	m.roughness=roughness
	m.metallic=metallic
	return m

func put(parent: Node3D, mesh: Mesh, p: Vector3, material: Material) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh=mesh
	mi.material_override=material
	mi.position=p
	parent.add_child(mi)

func build_simple(world: Node3D) -> void:
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.15,0.20,0.28)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.76,0.84,0.94)
	env.ambient_light_energy=0.65
	var we:=WorldEnvironment.new()
	we.environment=env
	world.add_child(we)
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-50,-35,0)
	sun.light_energy=1.8
	sun.shadow_enabled=true
	world.add_child(sun)
	var floor:=BoxMesh.new()
	floor.size=Vector3(12.0,.2,12.0)
	put(world,floor,Vector3(0,-.1,0),make_material(Color(0.30,0.32,0.35),.9,0.0))
	for i in range(3):
		var ball:=SphereMesh.new()
		ball.radius=.55
		ball.height=1.1
		ball.radial_segments=32
		ball.rings=16
		var colors: Array[Color]=[Color(.72,.24,.17),Color(.20,.52,.72),Color(.62,.52,.28)]
		put(world,ball,Vector3(float(i-1)*1.3,.55,0),make_material(colors[i],.3+.2*i,.25*i))
	var camera:=Camera3D.new()
	camera.fov=40.0
	camera.position=Vector3(2.0,2.4,6.4)
	world.add_child(camera)
	camera.look_at(Vector3(0,.6,0),Vector3.UP)
	camera.current=true

func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()<2 or args[0] not in ["empty","simple"] or args[1] not in ["cpu","pixels"]:
		printerr("Usage: empty|simple cpu|pixels [absolute_output_png]")
		quit(2)
		return
	var headless:=DisplayServer.get_name()=="headless"
	if (args[1]=="cpu" and not headless) or (args[1]=="pixels" and (headless or RenderingServer.get_current_rendering_method()!="forward_plus" or args.size()!=3 or not args[2].is_absolute_path())):
		printerr("Wrong runtime backend or pixel path")
		quit(2)
		return
	Engine.max_fps=0
	OS.low_processor_usage_mode=false
	var before:=snapshot()
	var world:=Node3D.new()
	root.add_child(world)
	if args[0]=="simple":
		build_simple(world)
	if args[1]=="pixels":
		if root.msaa_3d!=Viewport.MSAA_DISABLED or root.screen_space_aa!=Viewport.SCREEN_SPACE_AA_DISABLED or root.use_taa or not is_equal_approx(root.scaling_3d_scale,1.0):
			printerr("Unexpected default AA/scale")
			quit(1)
			return
		for i in range(40):
			await process_frame
			await RenderingServer.frame_post_draw
		var image:=root.get_texture().get_image()
		if image==null or image.is_empty() or image.get_width()!=960 or image.get_height()!=540 or image.save_png(args[2])!=OK:
			printerr("No valid actual 960x540 capture")
			quit(1)
			return
		print("NO_FEATURE_PIXELS ",JSON.stringify({"scene":args[0],"width":image.get_width(),"height":image.get_height(),"method":RenderingServer.get_current_rendering_method()}))
		quit(0)
		return
	var frames_per_block := 600
	if args.size()==3:
		frames_per_block=int(args[2])
		if frames_per_block not in [600,6000]:
			quit(2)
			return
	for i in range(600):
		await process_frame
	var warmed:=snapshot()
	var block_usec:=PackedInt64Array()
	for b in range(5):
		var t:=Time.get_ticks_usec()
		for i in range(frames_per_block):
			await process_frame
		block_usec.append(Time.get_ticks_usec()-t)
	var ended:=snapshot()
	print("NO_FEATURE_CPU ",JSON.stringify({"scene":args[0],"warmup_frames":600,"frames_per_block":frames_per_block,"block_usec":Array(block_usec),"before":before,"warm":warmed,"end":ended}))
	quit(0)
