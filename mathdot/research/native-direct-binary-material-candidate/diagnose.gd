extends SceneTree
func _initialize():
	call_deferred("run")
func frames(n: int):
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func run():
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("Diagnostic requires actual native Forward+ Vulkan")
		quit(2)
		return
	root.use_hdr_2d=true
	root.use_taa=false
	root.use_debanding=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	DisplayServer.window_set_size(Vector2i(128,128))
	RenderingServer.screen_space_roughness_limiter_set_active(false,.25,.18)
	var e:=Environment.new()
	e.background_mode=Environment.BG_COLOR
	e.background_color=Color.BLACK
	e.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	e.glow_enabled=false
	e.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	var we:=WorldEnvironment.new()
	we.environment=e
	root.add_child(we)
	var sun:=DirectionalLight3D.new()
	sun.shadow_enabled=false
	sun.light_specular=1.0
	sun.light_energy=.12
	sun.basis=Basis.looking_at(-Vector3(.3,.1,1).normalized(),Vector3.UP)
	root.add_child(sun)
	var cam:=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect=Camera3D.KEEP_HEIGHT
	cam.size=2.0
	cam.position=Vector3(0,0,5)
	root.add_child(cam)
	cam.make_current()
	var quad:=MeshInstance3D.new()
	var mesh:=QuadMesh.new()
	mesh.size=Vector2(2.2,2.2)
	quad.mesh=mesh
	quad.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://diagnostic.gdshader")
	quad.material_override=mat
	root.add_child(quad)
	var base:=PackedByteArray()
	base.resize(1024)
	for y in range(32):
		for x in range(32):
			base[y*32+x]=255 if ((x*7+y*3)%16)<6 else 0
	var mask: Image=MathdotCoverageMask.prepare_linear(base,32,32)
	mat.set_shader_parameter("mask_tex",ImageTexture.create_from_image(mask))
	mat.set_shader_parameter("marker",1.0)
	mat.set_shader_parameter("m0",0.0)
	mat.set_shader_parameter("m1",1.0)
	mat.set_shader_parameter("c0",Vector3(.12,.24,.48))
	mat.set_shader_parameter("c1",Vector3(.8,.35,.1))
	mat.set_shader_parameter("r0",.45)
	mat.set_shader_parameter("r1",.45)
	mat.set_shader_parameter("phase",.09375)
	mat.set_shader_parameter("lod",2.35)
	await frames(120)
	for stage in range(3):
		mat.set_shader_parameter("mode",stage)
		await frames(12)
		var im:=root.get_texture().get_image()
		if im==null or im.get_size()!=Vector2i(128,128) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
			push_error("Expected HDR readback")
			quit(2)
			return
		var raw:=im.get_pixel(64,64)
		print("BINARY_DIAG ",stage," ",Vector3i(roundi(raw.r*1024),roundi(raw.g*1024),roundi(raw.b*1024))," raw=",raw)
	quit(0)
