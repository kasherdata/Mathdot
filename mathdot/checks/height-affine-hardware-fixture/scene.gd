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
func img(case_name:String,n:String,fmt:int,w:int=128,h:int=128,mips:bool=true)->ImageTexture:
	var b=FileAccess.get_file_as_bytes("res://assets/"+case_name+"/"+n)
	var im=Image.create_from_data(w,h,mips,fmt,b)
	if im.is_empty():return null
	return ImageTexture.create_from_image(im)
func panel()->ArrayMesh:
	var a=[];a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX]=PackedVector3Array([Vector3(0,0,0),Vector3(1,0,0),Vector3(1,0,-1),Vector3(0,0,-1)])
	a[Mesh.ARRAY_NORMAL]=PackedVector3Array([Vector3.UP,Vector3.UP,Vector3.UP,Vector3.UP])
	a[Mesh.ARRAY_TEX_UV]=PackedVector2Array([Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,1)])
	a[Mesh.ARRAY_INDEX]=PackedInt32Array([0,2,1,0,3,2])
	var m=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a);return m
func setup(case_name:String,m:Dictionary,mode:int,op:int,grid:int):
	content=Node3D.new();root.add_child(content)
	var mat=ShaderMaterial.new();var sh=Shader.new();sh.code=FileAccess.get_file_as_string("res://scene.gdshader").replace("#define HEIGHT_MODE 0","#define HEIGHT_MODE "+str(mode)).replace("#define OPERATION 1","#define OPERATION "+str(op));mat.shader=sh
	var names={"code_tex":["code.r8",Image.FORMAT_R8],"source_tex":["source.r16",Image.FORMAT_R16],"decoded_tex":["decoded.r16",Image.FORMAT_R16],"bc4_tex":["bc4.bin",Image.FORMAT_RGTC_R],"opt_tex":["bc4_opt.bin",Image.FORMAT_RGTC_R],"bc5_tex":["bc5.bin",Image.FORMAT_RGTC_RG]}
	for k in names:
		var x=names[k];var t=img(case_name,x[0],x[1])
		if not t:return false
		mat.set_shader_parameter(k,t)
	var mt=img(case_name,"meta.bin",Image.FORMAT_RGBA8,int(m.metadata_words),1,false)
	if not mt:return false
	mat.set_shader_parameter("meta_tex",mt);mat.set_shader_parameter("amplitude",float(m.amplitude))
	var bases=PackedInt32Array();var routes=PackedInt32Array()
	for i in range(8):bases.append(int(m.mip_base[i]));routes.append(int(m.routes[i]))
	mat.set_shader_parameter("meta_base",bases);mat.set_shader_parameter("route",routes)
	var mesh=panel()
	for y in range(grid):
		for x in range(grid):
			var mi=MeshInstance3D.new();mi.mesh=mesh;mi.material_override=mat;mi.position=Vector3((float(x)-grid*.5)*1.03,0,(-float(y)+grid*.5)*1.03);mi.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF;content.add_child(mi);count+=1
	var env=Environment.new();env.background_mode=Environment.BG_COLOR;env.background_color=Color(.05,.065,.08);env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR;env.ambient_light_color=Color(.9,.92,1);env.ambient_light_energy=.45
	var we=WorldEnvironment.new();we.environment=env;content.add_child(we)
	var light=DirectionalLight3D.new();light.rotation_degrees=Vector3(-37,-24,0);light.light_energy=1.4;light.shadow_enabled=false;content.add_child(light)
	cam=Camera3D.new();cam.fov=48;cam.near=.03;cam.far=150;content.add_child(cam);cam.current=true
	return true
func pose(t:float,grid:int):
	var p=t*TAU;var e=deg_to_rad(35.0+27.0*cos(p));var az=.55+.7*sin(p);var d=2.1 if grid==1 else grid*1.02
	var target=Vector3(0,0.0,0);var r=cos(e)*d
	cam.position=target+Vector3(cos(az)*r,sin(e)*d,sin(az)*r);cam.look_at(target,Vector3.UP)
func run():
	args();var manifest=JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"));var case_name=val("case","rock")
	var modes={"native":0,"affine":1,"decoded":2,"bc4":3,"opt":4,"bc5":5,"fallback":6};var ops={"height":0,"normal":1,"pom":2,"aniso":3}
	var tier=val("tier","affine");var op=val("operation","pom");var grid=int(val("grid","24"));var frames=int(val("frames","240"));var warmup=int(val("warmup","120"))
	if not manifest is Dictionary or not manifest.has(case_name) or not modes.has(tier) or not ops.has(op) or grid<1 or grid>48 or frames<30 or frames>3600 or warmup<2 or warmup>3600 or val("address","repeat")!="repeat":fail("Unsupported fixture options");return
	if not setup(case_name,manifest[case_name],modes[tier],ops[op],grid):fail("Scene resources");return
	pose(0,grid)
	if val("scene-check","0")=="1":
		print("HEADLESS SCENE ",case_name," ",tier," ",op," ",count," panels; no renderer execution");content.free();quit();return
	if DisplayServer.get_name()=="headless":fail("No GPU timing in headless mode");return
	Engine.max_fps=0;DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	root.use_taa=false;root.msaa_3d=Viewport.MSAA_DISABLED;root.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED;root.mesh_lod_threshold=0.0
	var vp=root.get_viewport_rid();RenderingServer.viewport_set_measure_render_time(vp,true)
	for f in range(warmup):
		pose(float(f)/warmup,grid);await RenderingServer.frame_post_draw
	var rows=[];var nonzero=0;var last=Time.get_ticks_usec()
	for f in range(frames):
		pose(float(f)/frames,grid);await RenderingServer.frame_post_draw
		var now=Time.get_ticks_usec();var gpu=RenderingServer.viewport_get_measured_render_time_gpu(vp)
		if gpu>0:nonzero+=1
		rows.append({"frame":f,"phase":float(f)/frames,"cpu_ms":RenderingServer.viewport_get_measured_render_time_cpu(vp),"gpu_ms":gpu,"wall_ms":float(now-last)/1000.0,"visible_primitives":RenderingServer.viewport_get_render_info(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME),"visible_draws":RenderingServer.viewport_get_render_info(vp,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)});last=now
	var out=ProjectSettings.globalize_path(val("out","user://height-scene"));DirAccess.make_dir_recursive_absolute(out)
	var receipt={"case":case_name,"tier":tier,"op":op,"grid":grid,"instances":count,"resolution":[root.size.x,root.size.y],"adapter":RenderingServer.get_video_adapter_name(),"driver":RenderingServer.get_current_rendering_driver_name(),"method":RenderingServer.get_current_rendering_method(),"engine":Engine.get_version_info(),"gpu_timing_available":nonzero>=frames*.9,"gpu_nonzero":nonzero,"rows":rows}
	var file=FileAccess.open(out+"/frames.json",FileAccess.WRITE)
	if not file:fail("Cannot write scene result");return
	file.store_string(JSON.stringify(receipt,"\t"));file.close()
	if val("screens","0")=="1":
		for p in [["overhead",0.0],["ordinary",.25],["grazing",.5]]:
			pose(float(p[1]),grid)
			for j in range(8):await RenderingServer.frame_post_draw
			var im=root.get_texture().get_image()
			if not im or im.is_empty() or im.save_png(out+"/"+str(p[0])+".png")!=OK:fail("Screenshot failed");return
	print("SCENE RESULT ",out," GPU nonzero ",nonzero,"/",frames)
	content.free();quit()
