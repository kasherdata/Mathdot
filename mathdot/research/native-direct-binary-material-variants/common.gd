extends SceneTree
var failures:=0
var records:Array=[]
var camera:Camera3D
var sun:DirectionalLight3D
var env:Environment
var tex:ImageTexture
func _initialize():
	call_deferred("run")
func check(ok:bool,name:String,data:Variant=null):
	if not ok:
		failures+=1
		push_error("BINARY_VARIANT_FAIL "+name+" "+str(data))
	records.append({"name":name,"pass":ok,"data":data})
func finish():
	print("BINARY_VARIANT_RESULT="+JSON.stringify({"failures":failures,"records":records,"device":RenderingServer.get_video_adapter_name()}))
	quit(1 if failures else 0)
func frames(n:int):
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func setup_scene(size:=Vector2i(128,128),ortho:=2.0):
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		check(false,"requires actual Forward+ Vulkan")
		return false
	root.use_hdr_2d=true
	root.use_taa=false
	root.use_debanding=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	DisplayServer.window_set_size(size)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps=0
	RenderingServer.screen_space_roughness_limiter_set_active(false,.25,.18)
	env=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.glow_enabled=false
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.ssao_enabled=false
	env.ssil_enabled=false
	env.ssr_enabled=false
	var we:=WorldEnvironment.new()
	we.environment=env
	root.add_child(we)
	sun=DirectionalLight3D.new()
	sun.shadow_enabled=false
	sun.light_specular=1.0
	sun.light_energy=.12
	sun.basis=Basis.looking_at(-Vector3(.3,.1,1).normalized(),Vector3.UP)
	root.add_child(sun)
	camera=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.size=ortho
	camera.position=Vector3(0,0,5)
	root.add_child(camera)
	camera.make_current()
	var base:=PackedByteArray()
	base.resize(1024)
	for y in range(32):
		for x in range(32):
			base[y*32+x]=255 if ((x*7+y*3)%16)<6 else 0
	var mask:Image=MathdotCoverageMask.prepare_linear(base,32,32)
	if mask==null:
		check(false,"mask helper")
		return false
	tex=ImageTexture.create_from_image(mask)
	return true
func mat_config(shader:Shader,marker:=0.0) -> ShaderMaterial:
	var mat:=ShaderMaterial.new()
	mat.shader=shader
	mat.set_shader_parameter("mask_tex",tex)
	mat.set_shader_parameter("m0",0.0)
	mat.set_shader_parameter("m1",1.0)
	mat.set_shader_parameter("c0",Vector3(.12,.24,.48))
	mat.set_shader_parameter("c1",Vector3(.8,.35,.1))
	mat.set_shader_parameter("r0",.45)
	mat.set_shader_parameter("r1",.45)
	mat.set_shader_parameter("phase",.09375)
	mat.set_shader_parameter("lod",2.35)
	mat.set_shader_parameter("mode",3)
	if shader==preload("res://candidate.gdshader") or shader.resource_path=="":
		mat.set_shader_parameter("marker",marker)
	return mat
func quad(mat:Material,pos:Vector3,size:=Vector2(2.2,2.2))->MeshInstance3D:
	var node:=MeshInstance3D.new()
	var qm:=QuadMesh.new()
	qm.size=size
	node.mesh=qm
	node.material_override=mat
	node.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	node.position=pos
	root.add_child(node)
	return node
func capture(size:=Vector2i(128,128),n:=12)->Image:
	await frames(n)
	var im:=root.get_texture().get_image()
	if im==null or im.get_size()!=size or im.get_format() not in [Image.FORMAT_RGBH,Image.FORMAT_RGBAH]:
		check(false,"native HDR image format/size")
		return null
	return im
func max_delta(a:Image,b:Image)->float:
	if a==null or b==null or a.get_size()!=b.get_size():
		return -1.0
	var m:=0.0
	for y in range(a.get_height()):
		for x in range(a.get_width()):
			var c:=a.get_pixel(x,y)
			var d:=b.get_pixel(x,y)
			m=maxf(m,maxf(absf(c.r-d.r),maxf(absf(c.g-d.g),absf(c.b-d.b))))
	return m
func exact(a:Image,b:Image)->bool:
	return a!=null and b!=null and a.get_size()==b.get_size() and a.get_format()==b.get_format() and a.get_data()==b.get_data()
func main_positive(node:MeshInstance3D,mat:ShaderMaterial):
	var ordinary:=mat_config(preload("res://standard.gdshader"))
	node.material_override=ordinary
	var plain:=await capture()
	node.material_override=mat
	mat.set_shader_parameter("marker",0.0)
	var off:=await capture()
	mat.set_shader_parameter("marker",1.0)
	var on:=await capture()
	check(exact(plain,off),"ordinary vs marker0 raw identity")
	check(max_delta(off,on)>.003,"main eligible activation",max_delta(off,on))
func run():
	finish()
