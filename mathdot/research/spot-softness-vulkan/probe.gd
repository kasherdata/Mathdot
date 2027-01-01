extends SceneTree
const W=1024
const H=512
const D=8.0
const KEY="rendering/lights_and_shadows/positional_shadow/correct_spot_softness"
var vp: SubViewport
var spot: SpotLight3D
var blocker: MeshInstance3D
var out_dir="user://"
func _initialize() -> void:
	_run.call_deferred()
func _frames(n: int) -> void:
	for i in n:
		await RenderingServer.frame_post_draw
func _luma(c: Color) -> float:
	var q:=c.srgb_to_linear()
	return 0.2126*q.r+0.7152*q.g+0.0722*q.b
func _cross(xs: Array, ys: Array, t: float) -> Array:
	var roots: Array=[]
	for i in range(1,ys.size()):
		var a:float=ys[i-1]; var b:float=ys[i]
		if a<t and b>=t:
			roots.append(lerpf(float(xs[i-1]),float(xs[i]),(t-a)/(b-a)))
	var best:float=999.0
	for z in roots:
		if absf(float(z))<absf(best): best=float(z)
	return [best,roots.size()]
func _capture_case(r:float,b:float,s:float,blur:float) -> void:
	spot.spot_range=r
	spot.light_size=s
	spot.shadow_blur=blur
	blocker.position.z=-b
	blocker.visible=false
	await _frames(24)
	var cal:=vp.get_texture().get_image()
	blocker.visible=true
	await _frames(32)
	var gpu: Array=[]
	for i in 64:
		await RenderingServer.frame_post_draw
		var t:=RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
		if t>0: gpu.append(t)
	var im:=vp.get_texture().get_image()
	var label:="R%d_B%d_S%03d_blur%d"%[int(r),int(b),int(s*100),int(blur)]
	im.save_png(out_dir.path_join(label+"_shadow.png"))
	cal.save_png(out_dir.path_join(label+"_unblocked.png"))
	var xs:Array=[]; var ys:Array=[]; var min_cal:=1.0; var max_cal:=0.0; var bad:=0
	for x in range(212,812):
		var sum:=0.0; var count:=0
		for y in range(232,281):
			var ref:=_luma(cal.get_pixel(x,y)); var light:=_luma(im.get_pixel(x,y))
			min_cal=minf(min_cal,ref); max_cal=maxf(max_cal,ref)
			if ref>0.015 and ref<0.95:
				sum+=light/ref; count+=1
			else: bad+=1
		xs.append((float(x)+0.5-W*0.5)*12.0/W)
		ys.append(sum/maxi(count,1))
	var c10:=_cross(xs,ys,0.1); var c50:=_cross(xs,ys,0.5); var c90:=_cross(xs,ys,0.9)
	var span:float=float(c90[0])-float(c10[0]) if c10[1]>0 and c90[1]>0 else -1.0
	gpu.sort()
	print("SPOT ",JSON.stringify({"enabled":ProjectSettings.get_setting(KEY),"R":r,"B":b,"size":s,"blur":blur,"expected_span":1.37409765*s*(D-b)/b*blur,"span":span,"crossings":[c10,c50,c90],"left":ys[0],"right":ys[-1],"cal_min":min_cal,"cal_max":max_cal,"cal_bad":bad,"gpu_n":gpu.size(),"gpu_ms_median":gpu[floori(float(gpu.size())/2.0)] if gpu.size()>0 else -1.0,"xs":xs,"profile":ys}))
func _run() -> void:
	if DisplayServer.get_name()=="headless" or not ProjectSettings.has_setting(KEY):
		push_error("actual GPU and #141 candidate required"); quit(2); return
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("out="): out_dir=arg.trim_prefix("out=")
	if not DirAccess.dir_exists_absolute(out_dir) and DirAccess.make_dir_recursive_absolute(out_dir)!=OK:
		push_error("output directory unavailable"); quit(2); return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps=0
	vp=SubViewport.new()
	vp.size=Vector2i(W,H)
	vp.own_world_3d=true
	vp.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	vp.msaa_3d=Viewport.MSAA_DISABLED
	vp.use_taa=false
	vp.use_debanding=false
	vp.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	vp.scaling_3d_scale=1.0
	vp.positional_shadow_atlas_size=4096
	vp.positional_shadow_atlas_16_bits=false
	vp.positional_shadow_atlas_quad_0=Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1
	vp.positional_shadow_atlas_quad_1=Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1
	vp.positional_shadow_atlas_quad_2=Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1
	vp.positional_shadow_atlas_quad_3=Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_1
	root.add_child(vp)
	RenderingServer.positional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_ULTRA)
	var we:=WorldEnvironment.new(); var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	we.environment=env; vp.add_child(we)
	var cam:=Camera3D.new(); cam.projection=Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect=Camera3D.KEEP_HEIGHT; cam.size=6.0
	cam.position=Vector3(0,0,2); vp.add_child(cam); cam.make_current()
	var mat:=StandardMaterial3D.new(); mat.albedo_color=Color(.6,.6,.6)
	mat.diffuse_mode=BaseMaterial3D.DIFFUSE_LAMBERT
	mat.specular_mode=BaseMaterial3D.SPECULAR_DISABLED
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	var plate:=MeshInstance3D.new(); var box:=BoxMesh.new()
	box.size=Vector3(14,8,.02); plate.mesh=box; plate.material_override=mat
	plate.position=Vector3(0,0,-D-.01)
	plate.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	vp.add_child(plate)
	blocker=MeshInstance3D.new(); var blade:=BoxMesh.new()
	blade.size=Vector3(10,24,.002); blocker.mesh=blade; blocker.material_override=mat
	blocker.position=Vector3(-5,0,-2)
	blocker.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	vp.add_child(blocker)
	spot=SpotLight3D.new()
	spot.spot_angle=45.0; spot.spot_attenuation=0.0
	spot.spot_angle_attenuation=1.0; spot.light_energy=1.2
	spot.shadow_enabled=true; spot.shadow_bias=0.0; spot.shadow_normal_bias=0.0
	vp.add_child(spot)
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(),true)
	for r in [12.0,30.0]:
		for s in [0.25,0.5]:
			for b in [2.0,4.0,6.0]: await _capture_case(r,b,s,1.0)
		await _capture_case(r,2.0,0.0,1.0)
	await _capture_case(12.0,2.0,0.5,0.0)
	quit()