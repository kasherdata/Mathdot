extends SceneTree
var opts={}
var cam:Camera3D
var content:Node3D
var count=0
func _initialize():call_deferred("run")
func args():
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			var p=a.substr(2).split("=",true,1);opts[p[0]]=p[1]
func val(k:String,d:String)->String:return str(opts.get(k,d))
func fail(s:String):push_error(s);quit(2)
func setup(name:String,tier:String,filter:String,grid:int,rough:float):
	content=Node3D.new();root.add_child(content)
	var path="res://assets/"+name+"/"+tier
	var b=FileAccess.get_file_as_bytes(path);var fmt=Image.FORMAT_RG8 if tier.ends_with(".rg8") else Image.FORMAT_RGTC_RG
	var im=Image.create_from_data(128,128,true,fmt,b)
	if im.is_empty() or im.get_mipmap_count()!=7:return false
	var mat=StandardMaterial3D.new()
	mat.albedo_color=Color(.53,.48,.42);mat.metallic=.15;mat.roughness=rough
	mat.normal_enabled=true;mat.normal_scale=1.0;mat.normal_texture=ImageTexture.create_from_image(im);mat.texture_repeat=true
	if filter=="aniso":mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	else:mat.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var mesh=PlaneMesh.new();mesh.size=Vector2(1,1);mesh.material=mat
	for y in range(grid):
		for x in range(grid):
			var mi=MeshInstance3D.new();mi.mesh=mesh;mi.position=Vector3((x-(grid-1)*.5)*1.015,0,(y-(grid-1)*.5)*1.015);mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;content.add_child(mi);count+=1
	var env=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.02,.025,.032);env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.85,.9,1);env.ambient_light_energy=.22
	var we=WorldEnvironment.new();we.environment=env;content.add_child(we)
	var sun=DirectionalLight3D.new();sun.rotation_degrees=Vector3(-25,-34,0);sun.light_energy=1.6;sun.shadow_enabled=false;content.add_child(sun)
	cam=Camera3D.new();cam.fov=47;cam.near=.03;cam.far=160;content.add_child(cam);cam.current=true
	return true
func pose(t:float,grid:int):
	var p=t*TAU;var e=deg_to_rad(35.0+27.0*cos(p));var az=.55+.7*sin(p);var d=2.1 if grid==1 else float(grid)*1.02
	var target=Vector3(.07*sin(p*2.0),0,.05*cos(p*3.0));var r=cos(e)*d
	cam.position=target+Vector3(cos(az)*r,sin(e)*d,sin(az)*r);cam.look_at(target,Vector3.UP)
func run():
	args();var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"));var name=val("case","rock_04")
	var tiers=["source.rg8","godot_cpu.bc5","exhaustive.bc5"]
	if val("betsy-verified","0")=="1":tiers.append("betsy_requested.bc5")
	var tier=val("tier","exhaustive.bc5");var filter=val("filter","aniso");var grid=int(val("grid","24"));var rough=float(val("roughness",".25"));var frames=int(val("frames","240"));var warmup=int(val("warmup","120"))
	if not manifest is Dictionary or not manifest.has(name) or not tiers.has(tier) or filter not in ["aniso","linear"] or grid<1 or grid>48 or rough<.1 or rough>1.0 or frames<30 or frames>3600 or warmup<2 or warmup>3600:fail("Unsupported options");return
	if not setup(name,tier,filter,grid,rough):fail("Scene resources");return
	pose(0,grid)
	if val("scene-check","0")=="1":
		print("HEADLESS SCENE ",name," ",tier," ",filter," rough=",rough," instances=",count,"; no renderer execution");content.free();quit();return
	if DisplayServer.get_name()=="headless":fail("No GPU timing in headless mode");return
	Engine.max_fps=0;DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED);root.use_taa=false;root.msaa_3d=Viewport.MSAA_DISABLED;root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED;root.mesh_lod_threshold=0.0
	var vp=root.get_viewport_rid();RenderingServer.viewport_set_measure_render_time(vp,true)
	for f in range(warmup):
		pose(float(f)/warmup,grid);await RenderingServer.frame_post_draw
	var rows=[];var nonzero=0;var last=Time.get_ticks_usec()
	for f in range(frames):
		pose(float(f)/frames,grid);await RenderingServer.frame_post_draw
		var now=Time.get_ticks_usec();var gpu=RenderingServer.viewport_get_measured_render_time_gpu(vp)
		if gpu>0:nonzero+=1
		rows.append({"frame":f,"phase":float(f)/frames,"cpu_ms":RenderingServer.viewport_get_measured_render_time_cpu(vp),"gpu_ms":gpu,"wall_ms":float(now-last)/1000.0,"visible_primitives":RenderingServer.viewport_get_render_info(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),"visible_draws":RenderingServer.viewport_get_render_info(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)});last=now
	var out=ProjectSettings.globalize_path(val("out","user://bc5-scene"));DirAccess.make_dir_recursive_absolute(out)
	var receipt={"case":name,"tier":tier,"filter":filter,"roughness":rough,"grid":grid,"instances":count,"resolution":[root.size.x,root.size.y],"adapter":RenderingServer.get_video_adapter_name(),"driver":RenderingServer.get_current_rendering_driver_name(),"method":RenderingServer.get_current_rendering_method(),"engine":Engine.get_version_info(),"gpu_timing_available":nonzero>=frames*.9,"gpu_nonzero":nonzero,"rows":rows}
	var f=FileAccess.open(out+"/frames.json",FileAccess.WRITE)
	if not f:fail("Output failed");return
	f.store_string(JSON.stringify(receipt,"\t"));f.close()
	if val("screens","0")=="1":
		for p in [["overhead",0.0],["ordinary",.25],["grazing",.5],["grazing_next",.5017]]:
			pose(float(p[1]),grid)
			for j in range(8):await RenderingServer.frame_post_draw
			var im=root.get_texture().get_image()
			if not im or im.is_empty() or im.save_png(out+"/"+str(p[0])+".png")!=OK:fail("Screenshot failed");return
	print("SCENE RESULT ",out," GPU nonzero ",nonzero,"/",frames);content.free();quit()
