extends SceneTree
const SIZE=128
const WIDTH=32
const MATERIALS=[
	{"c0":[0.12,0.24,0.48],"c1":[0.8,0.35,0.10],"m0":0.0,"m1":1.0,"r0":0.45,"r1":0.45,"label":"equal-bright"},
	{"c0":[0.035,0.06,0.09],"c1":[0.70,0.21,0.08],"m0":0.0,"m1":1.0,"r0":0.32,"r1":0.78,"label":"distinct-roughness"},
	{"c0":[0.015,0.024,0.033],"c1":[0.08,0.03,0.01],"m0":0.0,"m1":1.0,"r0":0.55,"r1":0.55,"label":"equal-dark"},
	{"c0":[0.25,0.4,0.12],"c1":[0.25,0.4,0.12],"m0":0.0,"m1":0.0,"r0":0.55,"r1":0.55,"label":"constant"}
]
const CONDITIONS=[Vector2(0.09375,2.35),Vector2(0.107,4.6)]
const LAMPS=["direct"]
func _initialize():
	call_deferred("run")
func fail(msg: String):
	push_error(msg)
	quit(2)
func write_data(path: String, data: PackedByteArray) -> bool:
	var f:=FileAccess.open(path,FileAccess.WRITE)
	if f==null:
		return false
	f.store_buffer(data)
	f.close()
	return true
func color_v(a: Array) -> Vector3:
	return Vector3(a[0],a[1],a[2])
func frames(n: int):
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func run():
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1 or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		fail("requires actual Vulkan Forward+ context and fixture output directory")
		return
	if not ClassDB.class_exists("MathdotCoverageMask"):
		fail("exact scalar mask helper missing")
		return
	var out:=args[0]
	root.use_hdr_2d=true
	root.use_taa=false
	root.use_debanding=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	DisplayServer.window_set_size(Vector2i(SIZE,SIZE))
	RenderingServer.screen_space_roughness_limiter_set_active(false,.25,.18)
	var e:=Environment.new()
	e.background_color=Color.BLACK
	e.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	e.glow_enabled=false
	e.ssao_enabled=false
	e.ssil_enabled=false
	e.ssr_enabled=false
	var sky:=Sky.new()
	sky.radiance_size=Sky.RADIANCE_SIZE_128
	var sky_mat:=ShaderMaterial.new()
	sky_mat.shader=preload("res://sky.gdshader")
	sky.sky_material=sky_mat
	e.sky=sky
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
	var standard:=ShaderMaterial.new()
	standard.shader=preload("res://standard.gdshader")
	var unlit:=ShaderMaterial.new()
	unlit.shader=preload("res://unlit.gdshader")
	var authored:=ShaderMaterial.new()
	authored.shader=preload("res://candidate.gdshader")
	var authored_ambient:=ShaderMaterial.new()
	authored_ambient.shader=preload("res://candidate_ambient.gdshader")
	var authored_alpha:=ShaderMaterial.new()
	authored_alpha.shader=preload("res://candidate_alpha.gdshader")
	quad.material_override=standard
	root.add_child(quad)
	var local_light:=OmniLight3D.new()
	local_light.position=Vector3(0,0,1.5)
	local_light.omni_range=4.0
	local_light.light_energy=.35
	local_light.shadow_enabled=false
	local_light.visible=false
	root.add_child(local_light)
	var base:=PackedByteArray()
	base.resize(WIDTH*WIDTH)
	for y in range(WIDTH):
		for x in range(WIDTH):
			base[y*WIDTH+x]=255 if ((x*7+y*3)%16)<6 else 0
	var mask: Image=MathdotCoverageMask.prepare_linear(base,WIDTH,WIDTH)
	if mask==null or not write_data(out.path_join("mask.bin"),mask.get_data()):
		fail("coverage image failed")
		return
	var tex:=ImageTexture.create_from_image(mask)
	for sm in [standard,unlit,authored,authored_ambient,authored_alpha]:
		sm.set_shader_parameter("mask_tex",tex)
	var vp:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	var records:Array=[]
	for lamp in LAMPS:
		sun.visible=lamp!="sky"
		if lamp=="direct":
			e.background_mode=Environment.BG_COLOR
			e.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
			e.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
		else:
			e.background_mode=Environment.BG_SKY
			e.background_energy_multiplier=0.6
			e.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
			e.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
		await frames(120)
		for k in range(MATERIALS.size()):
			var params:Dictionary=MATERIALS[k]
			for sm in [standard,authored,authored_ambient,authored_alpha]:
				for label in ["c0","c1","m0","m1","r0","r1"]:
					sm.set_shader_parameter(label,color_v(params[label]) if label.begins_with("c") else params[label])
			for j in range(CONDITIONS.size()):
				var condition:Vector2=CONDITIONS[j]
				for sm in [standard,unlit,authored,authored_ambient,authored_alpha]:
					sm.set_shader_parameter("phase",condition.x)
					sm.set_shader_parameter("lod",condition.y)
				var modes:=14 if k!=0 or j!=0 else 24
				for mode in range(modes):
					var sm:=unlit if mode in [0,4] else standard
					if mode>=6:
						sm=authored_ambient if mode in [16,17] else authored_alpha if mode in [18,19] else authored
						var marker:=0.0 if mode in [6,14,16,18,20,22] else 2.0 if mode==8 else 1.0
						var invalid_kind:=1 if mode==9 else 2 if mode==10 else 3 if mode==13 else 0
						sm.set_shader_parameter("marker",marker)
						sm.set_shader_parameter("invalid_kind",invalid_kind)
						sm.set_shader_parameter("r0",0.1 if mode in [20,21] else params.r0)
						sm.set_shader_parameter("r1",0.1 if mode in [20,21] else params.r1)
					local_light.visible=mode in [14,15]
					e.ssao_enabled=mode in [22,23]
					if e.ssao_enabled != (mode in [22,23]):
						fail("SSAO toggle refused")
						return
					quad.material_override=sm
					sm.set_shader_parameter("mode",1 if mode==11 else 2 if mode==12 else mode)
					await frames(8)
					var timings:Array=[]
					if mode in [3,6,7]:
						for i in range(8):
							await frames(1)
							timings.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
					var im:=root.get_texture().get_image()
					if im==null or im.get_size()!=Vector2i(SIZE,SIZE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
						fail("Requires actual 128x128 HDR linear half readback")
						return
					var channels:=3 if im.get_format()==Image.FORMAT_RGBH else 4
					var name:="%s-%d-%d-%d.bin" % [lamp,k,j,mode]
					if not write_data(out.path_join(name),im.get_data()):
						fail("readback output write failed")
						return
					records.append({"lamp":lamp,"material":k,"condition":j,"mode":mode,"channels":channels,"name":name,"gpu_ms":timings,"ssao_enabled":e.ssao_enabled})
	var f:=FileAccess.open(out.path_join("meta.json"),FileAccess.WRITE)
	if f==null:
		fail("metadata output write failed")
		return
	f.store_string(JSON.stringify({"device":RenderingServer.get_video_adapter_name(),"records":records}))
	f.close()
	print("JOINT_DIRECT_NATIVE_CANDIDATE ",records.size()," actual HDR captures")
	quit(0)
