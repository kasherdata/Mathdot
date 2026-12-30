extends SceneTree

var opts: Dictionary = {}
var manifest: Dictionary = {}
var cam: Camera3D
var content_root: Node3D
var count := 0
var panel_triangles := 0

func _initialize():
	call_deferred("run")

func arguments():
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			var p = a.substr(2).split("=",true,1)
			opts[p[0]] = p[1]

func val(k: String, fallback: String) -> String:
	return str(opts.get(k,fallback))

func fail(s: String):
	push_error(s)
	quit(2)

func mesh_at(name: String) -> ArrayMesh:
	return ResourceLoader.load("res://assets/"+name+".res","ArrayMesh") as ArrayMesh

func validate() -> bool:
	var checked := 0
	for k in manifest.meshes:
		var m := mesh_at(k)
		if not m or m.get_surface_count()!=1:
			push_error("Bad mesh "+k)
			return false
		var a := m.surface_get_arrays(0)
		var p: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var ids: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var e: Dictionary = manifest.meshes[k]
		if p.size()!=int(e.vertices) or ids.size()!=int(e.triangles)*3 or n.size()!=p.size() or uv.size()!=p.size():
			push_error("Mesh sizes differ "+k)
			return false
		if ImporterMesh.from_mesh(m).get_surface_lod_count(0) != 0:
			push_error("Unexpected auto LOD "+k)
			return false
		for i in range(0,ids.size(),3):
			var a0 := p[ids[i]]
			var b := p[ids[i+1]]
			var c := p[ids[i+2]]
			if (b-a0).cross(c-a0).y >= 0.0: # Clockwise Godot front faces above panel
				push_error("Incorrect winding "+k)
				return false
		checked+=1
	for k in manifest.heightmaps:
		var im := ResourceLoader.load("res://assets/"+k+"-height.res","Image") as Image
		if not im or im.get_format()!=Image.FORMAT_RF or im.get_width()!=33 or im.get_height()!=33:
			push_error("Height resource invalid "+k)
			return false
		for y in range(33):
			for x in range(33):
				var h := im.get_pixel(x,y).r
				if not is_finite(h) or h < -0.000001 or h > .125001:
					push_error("Height non-finite")
					return false
		checked+=1
	for path in ["res://relief.gdshader","res://pom.gdshader"]:
		var sh := load(path) as Shader
		if not sh or sh.code.is_empty():
			push_error("Shader resource invalid "+path)
			return false
		checked+=1
	print("VALIDATED ",checked," resources: meshes, winding, no auto LOD, finite source heights, shader resource load; no render compile")
	return true

func setup(c: Dictionary, tier: String, scene: String, shadows: bool, grid: int):
	content_root = Node3D.new()
	root.add_child(content_root)
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(0.06,0.075,0.09)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(0.82,0.88,1.0)
	env.ambient_light_energy=0.55
	var world_env := WorldEnvironment.new()
	world_env.environment=env
	content_root.add_child(world_env)
	var l := DirectionalLight3D.new()
	l.rotation_degrees=Vector3(-38.0, -36.0, 0.0)
	l.light_energy=1.4
	l.shadow_enabled=shadows
	l.directional_shadow_max_distance=100.0
	content_root.add_child(l)
	cam=Camera3D.new()
	cam.fov=48.0
	cam.near=0.04
	cam.far=150.0
	content_root.add_child(cam)
	cam.current=true
	var asset: String=c.asset
	var image := load("res://assets/"+asset+"-height.res") as Image
	var tex := ImageTexture.create_from_image(image)
	var mat := ShaderMaterial.new()
	mat.shader=load("res://pom.gdshader" if tier=="pom" else "res://relief.gdshader")
	mat.set_shader_parameter("height_tex",tex)
	if tier=="pom":
		mat.set_shader_parameter("h_min",float(manifest.heightmaps[asset].min))
		mat.set_shader_parameter("h_max",float(manifest.heightmaps[asset].max))
	var m := mesh_at(str(c[tier]))
	panel_triangles=int(manifest.meshes[str(c[tier])].triangles)
	var side := grid if scene=="dense" else 1
	var gap := 1.12
	for y in range(side):
		for x in range(side):
			var mi := MeshInstance3D.new()
			mi.mesh=m
			mi.material_override=mat
			mi.position=Vector3((float(x)-float(side)/2.0)*gap,0.0,(-float(y)+float(side)/2.0)*gap)
			# No invisible default LOD changes; mesh resources themselves contain none.
			mi.lod_bias=1.0
			mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			content_root.add_child(mi)
			count+=1
	# Non-displaced contrasting receiver, fixed across all tiers.
	var floor_m := PlaneMesh.new()
	floor_m.size=Vector2(float(side)*gap+3.0,float(side)*gap+3.0)
	var floor_mi := MeshInstance3D.new()
	floor_mi.mesh=floor_m
	floor_mi.position=Vector3(0.0,-0.035,0.0)
	floor_mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var fm := StandardMaterial3D.new()
	fm.albedo_color=Color(0.15,0.17,0.18)
	fm.roughness=0.85
	floor_mi.material_override=fm
	content_root.add_child(floor_mi)

func pose(t: float, scene: String, grid: int):
	# Deterministic cycle: grazing (~8°), ordinary (35°), and oblique overhead (62°).
	var phase := t*TAU
	var elevation := deg_to_rad(35.0+27.0*cos(phase))
	var azimuth := 0.55+0.65*sin(phase)
	var distance := float(grid)*1.02 if scene=="dense" else 2.05
	var target := Vector3(0.0,0.025,0.0)
	var horizontal := cos(elevation)*distance
	cam.position=target+Vector3(cos(azimuth)*horizontal,sin(elevation)*distance,sin(azimuth)*horizontal)
	cam.look_at(target,Vector3.UP)

func counters(vp: RID, typ: RenderingServer.ViewportRenderInfoType) -> Array:
	return [RenderingServer.viewport_get_render_info(vp,typ,RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME),RenderingServer.viewport_get_render_info(vp,typ,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),RenderingServer.viewport_get_render_info(vp,typ,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)]

func run():
	arguments()
	var read = JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	if not read is Dictionary:
		fail("Missing fixture manifest")
		return
	manifest=read
	if not validate():
		fail("Resource validation failed")
		return
	var case_name := val("case","wave1")
	var tier := val("tier","native")
	var scene := val("scene","dense")
	var shadows := val("shadows","1")=="1"
	var grid := int(val("grid","24"))
	var frames := int(val("frames","240"))
	var warmup := int(val("warmup","120"))
	if not manifest.cases.has(case_name) or not tier in ["full","native","adaptive","normal","pom"] or not scene in ["close","dense"] or grid<1 or grid>64 or frames<30 or frames>3600 or warmup<2 or warmup>3600:
		fail("Unsupported fixture arguments")
		return
	if val("validate-only","0")=="1":
		quit()
		return
	setup(manifest.cases[case_name],tier,scene,shadows,grid)
	pose(0.0,scene,grid)
	if val("scene-check","0")=="1":
		if count != (grid*grid if scene=="dense" else 1):
			fail("Scene instance count mismatch")
			return
		print("SCENE CHECK ",case_name," ",tier," ",count," instances; expected submitted panel triangles before culling ",count*panel_triangles)
		content_root.free()
		quit()
		return
	if DisplayServer.get_name()=="headless":
		fail("Refusing GPU benchmark in headless environment; use validate-only or scene-check")
		return
	Engine.max_fps=0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.mesh_lod_threshold=0.0
	root.use_taa=false
	root.msaa_3d=Viewport.MSAA_DISABLED
	root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	var vp:=root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp,true)
	for f in range(warmup):
		pose(float(f)/float(warmup),scene,grid)
		await RenderingServer.frame_post_draw
	var data:= []
	var gpu_nonzero:=0
	var last:=Time.get_ticks_usec()
	for f in range(frames):
		pose(float(f)/float(frames),scene,grid)
		await RenderingServer.frame_post_draw
		var now:=Time.get_ticks_usec()
		var gpu:=RenderingServer.viewport_get_measured_render_time_gpu(vp)
		if gpu>0.0:gpu_nonzero+=1
		data.append({"frame":f,"phase":float(f)/frames,"wall_ms":float(now-last)/1000.0,"viewport_cpu_ms":RenderingServer.viewport_get_measured_render_time_cpu(vp),"viewport_gpu_ms":gpu,"visible":counters(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE),"shadow":counters(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW)})
		last=now
	var out:=val("out","user://relief-result")
	var path:=ProjectSettings.globalize_path(out)
	DirAccess.make_dir_recursive_absolute(path)
	var result:={"case":case_name,"tier":tier,"scene":scene,"shadows":shadows,"instances":count,"triangles_per_panel":panel_triangles,"unculled_panel_triangles":count*panel_triangles,"resolution":[root.size.x,root.size.y],"engine":Engine.get_version_info(),"adapter":RenderingServer.get_video_adapter_name(),"driver":RenderingServer.get_current_rendering_driver_name(),"method":RenderingServer.get_current_rendering_method(),"warmup":warmup,"frames":frames,"gpu_nonzero":gpu_nonzero,"gpu_timing_available":gpu_nonzero>=frames*0.9,"rows":data}
	var file:=FileAccess.open(path+"/frames.json",FileAccess.WRITE)
	if not file:
		fail("Cannot write result")
		return
	file.store_string(JSON.stringify(result,"\t"))
	file.close()
	# Separate screenshot pass, intentionally outside all timing rows.
	if val("screens","0")=="1":
		for pair in [["overhead",0.0],["ordinary",0.25],["grazing",0.5]]:
			pose(float(pair[1]),scene,grid)
			for settle in range(8):await RenderingServer.frame_post_draw
			var im:=root.get_texture().get_image()
			if not im or im.is_empty() or im.save_png(path+"/"+str(pair[0])+".png")!=OK:
				push_error("Screenshot failure "+str(pair[0]))
				quit(3)
				return
	print("RESULT ",path," rendered ",frames," frames; valid GPU timing rows ",gpu_nonzero)
	content_root.free()
	quit()
