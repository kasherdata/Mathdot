extends SceneTree
const KEY="rendering/global_illumination/sdfgi/mathdot_correct_directions"
const P = [Vector3(-2.4,0,0),Vector3(-1.2,0,0),Vector3(0,0,0),Vector3(1.2,0,0),Vector3(2.4,0,0)]
const N = [Vector3(0,0,1),Vector3(0,.8,.6),Vector3(.8,0,.6),Vector3(0,-.8,.6),Vector3(-.8,0,.6)]
const C = [Vector3(.25,.25,.25),Vector3(.6,.22,.10),Vector3(.48,.48,.48),Vector3(.18,.58,.30),Vector3(.70,.3,.5)]
const V = [.7671375275,.3046588898,.7076339722,.9858665466,.6887912750]
var cam:Camera3D
func _initialize():
	call_deferred("run")
func material(c:Vector3, unlit:bool, transparent:bool)->ShaderMaterial:
	var sh:=Shader.new()
	if unlit:
		sh.code="shader_type spatial; render_mode unshaded,cull_disabled; uniform vec3 val; void fragment(){ALBEDO=val;}"
	else:
		sh.code="shader_type spatial; render_mode diffuse_lambert,specular_disabled,cull_disabled; uniform vec3 val; void fragment(){ALBEDO=val;SPECULAR=0.;METALLIC=0.;ROUGHNESS=1.;"+("ALPHA=1.;" if transparent else "")+"}"
	var m:=ShaderMaterial.new()
	m.shader=sh
	m.set_shader_parameter("val",c)
	return m
func panel(p:Vector3,n:Vector3,c:Vector3,wh:Vector2,unlit:bool,transparent:bool)->MeshInstance3D:
	var m:=MeshInstance3D.new()
	var q:=QuadMesh.new()
	q.size=wh
	m.mesh=q
	m.material_override=material(c,unlit,transparent)
	m.gi_mode=GeometryInstance3D.GI_MODE_DISABLED
	m.position=p
	m.basis=Basis(Quaternion(Vector3(0,0,1),n))
	root.add_child(m)
	return m
func sample(img:Image,p:Vector3)->Array:
	var pt:=cam.unproject_position(p)*(Vector2(img.get_size())/root.get_visible_rect().size)
	var channels=[[],[],[]]
	for dx in range(-2,3):
		for dy in range(-2,3):
			var v:=img.get_pixel(roundi(pt.x)+dx,roundi(pt.y)+dy)
			channels[0].append(v.r)
			channels[1].append(v.g)
			channels[2].append(v.b)
	var out:Array=[]
	for ch in channels:
		ch.sort()
		out.append(ch[12])
	return out
func run():
	var args=OS.get_cmdline_user_args()
	if DisplayServer.get_name()=="headless" or RenderingServer.get_current_rendering_driver_name()!="vulkan" or RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("real Vulkan Forward+ required");quit(2);return
	if args.size()!=5 or not args[0] in ["ambient","uniform","blocked","dark","uniform_transparent","blocked_transparent","fog0","fog1","directional","constant_sky"] or not args[1] in ["0","1","2"] or not args[2] in ["0","1"]:
		push_error("usage: case y-scale occlusion output-dir");quit(2);return
	var mode:String=args[0]
	var ys:=int(args[1])
	var occ:bool=args[2]=="1"
	var out_dir:String=args[3]
	var energy:=float(args[4])
	if energy<0.0 or energy>1.5:
		quit(2);return
	if not DirAccess.dir_exists_absolute(out_dir) and DirAccess.make_dir_recursive_absolute(out_dir)!=OK:
		push_error("output unavailable");quit(2);return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps=0
	root.use_taa=false
	root.use_debanding=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.WHITE
	env.background_energy_multiplier=energy
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR if mode=="ambient" else Environment.AMBIENT_SOURCE_DISABLED
	env.ambient_light_color=Color.WHITE
	env.ambient_light_energy=energy
	env.ambient_light_sky_contribution=0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.sdfgi_enabled=mode!="ambient"
	env.sdfgi_read_sky_light=mode!="dark"
	env.sdfgi_bounce_feedback=0.
	env.sdfgi_energy=1.
	env.sdfgi_y_scale=ys
	env.sdfgi_cascades=3
	env.sdfgi_min_cell_size=.1
	env.sdfgi_use_occlusion=occ
	if mode.begins_with("fog"):
		env.volumetric_fog_enabled=true
		env.volumetric_fog_density=.02
		env.volumetric_fog_albedo=Color.WHITE
		env.volumetric_fog_gi_inject=1.0 if mode=="fog1" else 0.0
	if mode in ["directional","constant_sky"]:
		var sky:=Sky.new()
		var sm:=ShaderMaterial.new()
		var sh:=Shader.new()
		sh.code="shader_type sky; void sky(){COLOR=vec3(.5);}" if mode=="constant_sky" else "shader_type sky; void sky(){COLOR=vec3(.5+.25*dot(EYEDIR,normalize(vec3(.55,.8,-.24))));}"
		sm.shader=sh
		sky.sky_material=sm
		env.sky=sky
		env.background_mode=Environment.BG_SKY
	var we:=WorldEnvironment.new()
	we.environment=env
	root.add_child(we)
	cam=Camera3D.new()
	cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect=Camera3D.KEEP_HEIGHT
	cam.size=4.8
	cam.position=Vector3(0,0,5)
	root.add_child(cam)
	cam.make_current()
	for i in range(5):
		panel(P[i],N[i],C[i],Vector2(.7,.7),false,mode.ends_with("transparent"))
	var calib:Array=[]
	for i in range(65):
		var p:=Vector3(-3.7+7.4*float(i)/64.0,-2.02,0)
		calib.append(p)
		panel(p,Vector3(0,0,1),Vector3.ONE*(float(i)/64.0),Vector2(.105,.22),true,false)
	var refs:Array=[]
	for i in range(5):
		var vis:float=V[i] if mode.begins_with("blocked") else 1.0
		if mode=="constant_sky":vis=.5
		if mode=="directional":
			vis=.5+.25*(2.0/3.0)*N[i].dot(Vector3(.55,.8,-.24).normalized())
		for b in [0.99,1.0,1.01]:
			var p:=Vector3(P[i].x,-1.0-(b-0.99)*35.0,0)
			refs.append(p)
			panel(p,Vector3(0,0,1),C[i]*energy*vis*b,Vector2(.7,.26),true,false)
	if mode.begins_with("blocked"):
		var mesh:=BoxMesh.new()
		mesh.size=Vector3(6,.7,2.8)
		var b:=MeshInstance3D.new()
		b.mesh=mesh
		b.position=Vector3(0,1.25,.8)
		b.gi_mode=GeometryInstance3D.GI_MODE_STATIC
		b.material_override=material(Vector3.ZERO,false,false)
		root.add_child(b)
	var rid:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid,true)
	var records:Array=[]
	var tim:Array=[]
	for frame in range(480):
		if frame==120:env.background_energy_multiplier=1.0
		if frame==240:env.background_energy_multiplier=.25
		if frame==360:env.background_energy_multiplier=1.0
		await process_frame
		await RenderingServer.frame_post_draw
		if frame>=150:
			tim.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		if frame in [119,239,359,479]:
			var img:=root.get_texture().get_image()
			var panels:Array=[]
			var ramp:Array=[]
			var samples:Array=[]
			for p in P:panels.append(sample(img,p))
			for p in calib:ramp.append(sample(img,p))
			for p in refs:samples.append(sample(img,p))
			records.append({"frame":frame,"current_energy":env.background_energy_multiplier,"panels":panels,"ramp":ramp,"ref_swatches":samples,"format":img.get_format(),"size":[img.get_width(),img.get_height()]})
			if frame==479:
				img.save_png(out_dir.path_join("final.png"))
	print("SDFGI_PROBE="+JSON.stringify({"case":mode,"energy":energy,"y_scale":ys,"occlusion":occ,"enabled":ProjectSettings.get_setting(KEY,false),"adapter":RenderingServer.get_video_adapter_name(),"driver":RenderingServer.get_current_rendering_driver_name(),"renderer":RenderingServer.get_current_rendering_method(),"gpu_ms":tim,"records":records}))
	quit(0)
