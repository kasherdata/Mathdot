extends SceneTree
const SIZE=128
const WIDTH=32
const MATERIALS=[
	{"c0":[0.12,0.24,0.48],"c1":[0.8,0.35,0.10],"m0":0.0,"m1":1.0,"r0":0.45,"r1":0.45},
	{"c0":[0.035,0.06,0.09],"c1":[0.70,0.21,0.08],"m0":0.0,"m1":1.0,"r0":0.32,"r1":0.78},
	{"c0":[0.015,0.024,0.033],"c1":[0.08,0.03,0.01],"m0":0.0,"m1":1.0,"r0":0.55,"r1":0.55}
]
const CONDITIONS=[Vector2(0.03125,0.0),Vector2(0.09375,2.35),Vector2(0.107,4.6)]
const ENV_COLORS=[Vector3(.5,.125,.0625),Vector3(.375,.1875,.125),Vector3(.1875,.3125,.25),Vector3(.0625,.375,.5)]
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
	mat.shader=preload("res://surface.gdshader")
	quad.material_override=mat
	root.add_child(quad)
	var base:=PackedByteArray()
	base.resize(WIDTH*WIDTH)
	for y in range(WIDTH):
		for x in range(WIDTH):
			base[y*WIDTH+x]=255 if ((x*7+y*3)%16)<6 else 0
	var mask: Image=MathdotCoverageMask.prepare_linear(base,WIDTH,WIDTH)
	if mask==null:
		fail("coverage image failed")
		return
	var wrong:=mask.duplicate() as Image
	wrong.convert(Image.FORMAT_RGBA8)
	if not write_data(out.path_join("mask.bin"),mask.get_data()) or not write_data(out.path_join("wrong.bin"),wrong.get_data()):
		fail("mask output write failed")
		return
	mat.set_shader_parameter("mask_tex",ImageTexture.create_from_image(mask))
	mat.set_shader_parameter("wrong_mask",ImageTexture.create_from_image(wrong))
	var arr:=PackedFloat32Array()
	for l in range(4):
		var n:=8>>l
		var c: Vector3=ENV_COLORS[l]
		for j in range(n*n):
			arr.append_array(PackedFloat32Array([c.x,c.y,c.z,1.0]))
	var env_image:=Image.create_from_data(8,8,true,Image.FORMAT_RGBAF,arr.to_byte_array())
	mat.set_shader_parameter("env_tex",ImageTexture.create_from_image(env_image))
	var records:Array=[]
	for k in range(MATERIALS.size()):
		var params:Dictionary=MATERIALS[k]
		for label in ["c0","c1","m0","m1","r0","r1"]:
			mat.set_shader_parameter(label,color_v(params[label]) if label.begins_with("c") else params[label])
		for j in range(CONDITIONS.size()):
			var condition:Vector2=CONDITIONS[j]
			mat.set_shader_parameter("phase",condition.x)
			mat.set_shader_parameter("lod",condition.y)
			for mode in range(8):
				mat.set_shader_parameter("mode",mode)
				await frames(5)
				var im:=root.get_texture().get_image()
				if im==null or im.get_size()!=Vector2i(SIZE,SIZE) or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
					fail("Requires actual 128x128 HDR linear half readback")
					return
				var channels:=3 if im.get_format()==Image.FORMAT_RGBH else 4
				var name:="case%d-%d-%d.bin" % [k,j,mode]
				if not write_data(out.path_join(name),im.get_data()):
					fail("readback output write failed")
					return
				records.append({"material":k,"condition":j,"mode":mode,"channels":channels,"name":name})
	var f:=FileAccess.open(out.path_join("meta.json"),FileAccess.WRITE)
	if f==null:
		fail("metadata output write failed")
		return
	f.store_string(JSON.stringify({"device":RenderingServer.get_video_adapter_name(),"records":records}))
	f.close()
	print("JOINT_SURFACE_FIXTURE ",records.size()," actual HDR captures")
	quit(0)
