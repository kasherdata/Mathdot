extends SceneTree
func _initialize():
	call_deferred("run")
func wait_frames(n: int):
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func run():
	var method:=RenderingServer.get_current_rendering_method()
	if DisplayServer.get_name()=="headless" or method not in ["mobile","gl_compatibility"]:
		push_error("Actual Mobile or GL Compatibility context required")
		quit(2)
		return
	DisplayServer.window_set_size(Vector2i(128,128))
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.glow_enabled=false
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	var world:=WorldEnvironment.new()
	world.environment=env
	root.add_child(world)
	var cam:=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.size=2.0
	cam.position=Vector3(0,0,5)
	root.add_child(cam)
	cam.make_current()
	var light:=DirectionalLight3D.new()
	light.shadow_enabled=false
	light.light_energy=.3
	root.add_child(light)
	var q:=MeshInstance3D.new()
	var quad:=QuadMesh.new()
	quad.size=Vector2(2.2,2.2)
	q.mesh=quad
	root.add_child(q)
	var ordinary:=ShaderMaterial.new()
	ordinary.shader=preload("res://standard.gdshader")
	var authored:=ShaderMaterial.new()
	authored.shader=preload("res://candidate.gdshader")
	var pixels:=PackedByteArray()
	pixels.resize(32*32)
	pixels.fill(96)
	var im:=Image.create_from_data(32,32,false,Image.FORMAT_R8,pixels)
	im.generate_mipmaps()
	var tex:=ImageTexture.create_from_image(im)
	for sm in [ordinary,authored]:
		sm.set_shader_parameter("c0",Vector3(.12,.24,.48))
		sm.set_shader_parameter("c1",Vector3(.8,.35,.1))
		sm.set_shader_parameter("m0",0.0)
		sm.set_shader_parameter("m1",1.0)
		sm.set_shader_parameter("r0",.45)
		sm.set_shader_parameter("r1",.45)
		sm.set_shader_parameter("phase",.03)
		sm.set_shader_parameter("lod",2.35)
		sm.set_shader_parameter("mode",3)
		sm.set_shader_parameter("mask_tex",tex)
	var captures:Array[PackedByteArray]=[]
	for mode in range(3):
		q.material_override=ordinary if mode==0 else authored
		authored.set_shader_parameter("marker",1.0 if mode==2 else 0.0)
		await wait_frames(24)
		var cap:=root.get_texture().get_image()
		if cap==null or cap.get_size()!=Vector2i(128,128):
			push_error("Invalid fallback capture")
			quit(2)
			return
		var c:=cap.get_pixel(64,64)
		if max(c.r,max(c.g,c.b))<.015:
			push_error("Unlit/failed material fallback control")
			quit(2)
			return
		captures.append(cap.get_data())
	if captures[0]!=captures[1] or captures[1]!=captures[2]:
		push_error("Unsupported backend must use exact ordinary fallback")
		quit(2)
		return
	print("JOINT_DIRECT_BACKEND_FALLBACK_PASS ",method," raw identity 3 captures")
	quit(0)
