extends SceneTree
const KEY="rendering/reflections/sky_reflections/mathdot_warped_dfg"
const XS=[0,4,16,53,96,127]
const YS=[127,126,125,123,119,111,95,63,31,0]
var cam:Camera3D
func _initialize():
	call_deferred("run")
func sample(img:Image,p:Vector3)->Array:
	var pt:=cam.unproject_position(p)*(Vector2(img.get_size())/root.get_visible_rect().size)
	var c=[[],[],[]]
	for dx in range(-2,3):
		for dy in range(-2,3):
			var v:=img.get_pixel(roundi(pt.x)+dx,roundi(pt.y)+dy)
			c[0].append(v.r);c[1].append(v.g);c[2].append(v.b)
	var out:Array=[]
	for v in c:
		v.sort();out.append(v[12])
	return out
func tile(p:Vector3,sh:Shader,params:Dictionary,wh:Vector2)->void:
	var node:=MeshInstance3D.new()
	var q:=QuadMesh.new()
	q.size=wh;node.mesh=q
	node.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	var m:=ShaderMaterial.new()
	m.shader=sh
	for k in params:m.set_shader_parameter(k,params[k])
	node.material_override=m
	node.position=p
	root.add_child(node)
func run():
	var args=OS.get_cmdline_user_args()
	if args.size()!=2 or not args[0] in ["metal","dielectric","white","toon","unlit","f82-metal","f82-mixed"] or DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		push_error("fixed Forward+ Vulkan DFG matrix requires mode and output path");quit(2);return
	var mode:String=args[0];var out_dir:String=args[1]
	if not DirAccess.dir_exists_absolute(out_dir) and DirAccess.make_dir_recursive_absolute(out_dir)!=OK:
		quit(2);return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps=0
	root.use_taa=false;root.use_debanding=false;root.msaa_3d=Viewport.MSAA_DISABLED;root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	RenderingServer.screen_space_roughness_limiter_set_active(false,.25,.18)
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.background_energy_multiplier=.5
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	var sky:=Sky.new()
	var sm:=ShaderMaterial.new()
	var ss:=Shader.new()
	ss.code="shader_type sky; void sky(){ COLOR=vec3(1.0); }"
	sm.shader=ss;sky.sky_material=sm;env.sky=sky
	var we:=WorldEnvironment.new()
	we.environment=env;root.add_child(we)
	cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL;cam.keep_aspect=Camera3D.KEEP_HEIGHT;cam.size=7.5;cam.position=Vector3(0,0,5);root.add_child(cam);cam.make_current()
	var sh:=Shader.new()
	var color:=Vector3(.2,.5,.8)
	if mode=="white":color=Vector3.ONE
	if mode=="dielectric":color=Vector3.ZERO
	if mode=="unlit":
		sh.code="shader_type spatial;render_mode unshaded,cull_disabled;uniform vec3 al;void fragment(){ALBEDO=al;}"
	else:
		sh.code="shader_type spatial;render_mode cull_disabled,"+("diffuse_toon" if mode=="toon" else "diffuse_lambert")+";uniform float nv;uniform float r;uniform float mt;uniform vec3 al;void fragment(){vec3 v=normalize(VIEW);vec3 t=normalize(cross(v,vec3(0.,1.,0.)));NORMAL=normalize(v*nv+t*sqrt(max(0.,1.-nv*nv)));ALBEDO=al;METALLIC=mt;SPECULAR=.5;ROUGHNESS=r;"+("METAL_F82=vec3(.75,.85,.9);" if mode.begins_with("f82") else "")+"}"
	var coords:Array=[]
	for yi in range(YS.size()):
		for xi in range(XS.size()):
			var p:=Vector3(float(yi)-4.5,float(xi)-2.5,0)
			var param:Dictionary={"al":color}
			if mode!="unlit":
				param.merge({"nv":(XS[xi]+.5)/128.0,"r":(127.5-YS[yi])/128.0,"mt":0.0 if mode=="dielectric" else (.5 if mode=="f82-mixed" else 1.0)})
			tile(p,sh,param,Vector2(.8,.8))
			coords.append({"p":p,"x":XS[xi],"y":YS[yi]})
	var unlit:=Shader.new()
	unlit.code="shader_type spatial;render_mode unshaded,cull_disabled;uniform vec3 al;void fragment(){ALBEDO=al;}"
	var ramp:Array=[]
	for i in range(65):
		var p:=Vector3(-5.8+11.6*float(i)/64.0,-3.2,0)
		ramp.append(p);tile(p,unlit,{"al":Vector3.ONE*float(i)/64.0},Vector2(.16,.25))
	var rid:=root.get_viewport_rid();RenderingServer.viewport_set_measure_render_time(rid,true)
	var times:Array=[]
	for i in range(200):
		await process_frame;await RenderingServer.frame_post_draw
		if i>=120:times.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	var img:=root.get_texture().get_image()
	var records:Array=[];var samples:Array=[]
	for c in coords:records.append({"x":c.x,"y":c.y,"rgb":sample(img,c.p)})
	for p in ramp:samples.append(sample(img,p))
	img.save_png(out_dir.path_join("matrix.png"))
	print("DFG_MAT="+JSON.stringify({"mode":mode,"enabled":ProjectSettings.get_setting(KEY,false),"safe":ProjectSettings.get_setting("rendering/reflections/sky_reflections/mathdot_safe_dfg_radial",false),"records":records,"ramp":samples,"gpu_ms":times,"size":[img.get_width(),img.get_height()],"format":img.get_format(),"adapter":RenderingServer.get_video_adapter_name()}))
	quit(0)
