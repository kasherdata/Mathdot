extends SceneTree
const W:int=256
const H:int=192
const U:float=.005
const SEG:int=64
const RINGS:int=12
const DIST:float=100.0
var v:SubViewport
var root3:Node3D
var camera:Camera3D
var pendant:Node3D
var sun:DirectionalLight3D
var patches:Array[MeshInstance3D]=[]
var shader_mats:Array[ShaderMaterial]=[]
var detailed_triangles:int=0
var max_gradient:float=0.0
var mode:String="native_limiter"
var dest:String=""
var scale:int=1
var frames:int=2
var negative:String=""
var bench:bool=false
var authored_orthographic:bool=true
var authored_directional:bool=true
var authored_normal_map:bool=false
var layer_manifest:Array[Dictionary]=[]

func _initialize()->void:
	call_deferred("run")

func point_pos(dx:float,dy:float,c:Vector3,t:Vector2)->Vector3:
	return Vector3(dx*U,dy*U,-U*(.5*(c.x*dx*dx+2.*c.y*dx*dy+c.z*dy*dy)+t.x*dx+t.y*dy))

func point_normal(dx:float,dy:float,c:Vector3,t:Vector2)->Vector3:
	return Vector3(c.x*dx+c.y*dy+t.x,c.y*dx+c.z*dy+t.y,1.).normalized()

func coord(rad:float,a:float,rx:float,ry:float,axis:Vector2)->Vector2:
	return rad*(axis*rx*cos(a)+Vector2(-axis.y,axis.x)*ry*sin(a))

func emit(st:SurfaceTool,p:Vector2,c:Vector3,t:Vector2)->void:
	st.set_normal(point_normal(p.x,p.y,c,t))
	st.add_vertex(point_pos(p.x,p.y,c,t))

func tri_gradient(a:Vector2,b:Vector2,c:Vector2,cv:Vector3,t:Vector2)->float:
	var A:=point_pos(a.x,a.y,cv,t)
	var B:=point_pos(b.x,b.y,cv,t)
	var C:=point_pos(c.x,c.y,cv,t)
	var n:Vector3=(B-A).cross(C-A)
	if abs(n.z)<1e-16:
		return INF
	return Vector2(n.x,n.y).length()/abs(n.z)

func mesh_patch(rx:float,ry:float,axis:Vector2,c:Vector3,t:Vector2)->Dictionary:
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var gm:float=0.
	for j in range(RINGS):
		var r0:float=float(j)/RINGS
		var r1:float=float(j+1)/RINGS
		for i in range(SEG):
			var a:float=TAU*float(i)/SEG
			var b:float=TAU*float(i+1)/SEG
			var p0:=coord(r0,a,rx,ry,axis)
			var p1:=coord(r1,b,rx,ry,axis)
			var p2:=coord(r1,a,rx,ry,axis)
			var p3:=coord(r0,b,rx,ry,axis)
			emit(st,p0,c,t);emit(st,p1,c,t);emit(st,p2,c,t)
			gm=maxf(gm,tri_gradient(p0,p1,p2,c,t))
			detailed_triangles+=1
			if j>0:
				emit(st,p0,c,t);emit(st,p3,c,t);emit(st,p1,c,t)
				gm=maxf(gm,tri_gradient(p0,p3,p1,c,t))
				detailed_triangles+=1
	return {"mesh":st.commit(),"max_gradient":gm}

func linear_to_srgb(c:Vector3)->Color:
	return Color(c.x,c.y,c.z,1.).linear_to_srgb()

func standard_mat(f:Vector3,b:Vector3,rough:float)->StandardMaterial3D:
	var m:=StandardMaterial3D.new()
	m.albedo_color=linear_to_srgb(f)
	m.metallic=1.
	m.roughness=rough
	m.metallic_specular=.5
	m.emission_enabled=true
	m.emission=linear_to_srgb(b)
	m.emission_energy_multiplier=1.
	m.disable_ambient_light=true
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	return m

func direct_material(cv:Vector3,t:Vector2,f:Vector3,b:Vector3,rough:float,rx:float,ry:float,axis:Vector2,g:float,tag:bool)->Material:
	if mode.begins_with("standard"):
		return standard_mat(f,b,rough)
	var sh:=ShaderMaterial.new()
	if mode.begins_with("native"):
		sh.shader=load("res://native_pbr.gdshader")
	else:
		sh.shader=load("res://specialist.gdshader")
		sh.set_shader_parameter("ellipse_radii",Vector2(rx,ry))
		sh.set_shader_parameter("ellipse_axis",axis)
		sh.set_shader_parameter("inscribed_factor",cos(PI/SEG)-.00025)
		sh.set_shader_parameter("mesh_max_gradient",g)
		sh.set_shader_parameter("pixel_step",1.0/scale)
		sh.set_shader_parameter("expected_size",Vector2(W*scale,H*scale))
		sh.set_shader_parameter("eligible_scene",tag && authored_orthographic && authored_directional && not authored_normal_map)
		sh.set_shader_parameter("enable_specialist",mode in ["specialist","mask","bound"])
		sh.set_shader_parameter("diagnostic",1 if mode=="mask" else (2 if mode=="bound" else 0))
	sh.set_shader_parameter("curve",cv)
	sh.set_shader_parameter("tilt",t)
	sh.set_shader_parameter("world_per_pixel",U)
	sh.set_shader_parameter("f0",f)
	sh.set_shader_parameter("base_color",b)
	sh.set_shader_parameter("roughness_value",rough)
	shader_mats.append(sh)
	return sh

func add_patch(center:Vector2,rx:float,ry:float,axis:Vector2,cv:Vector3,t:Vector2,rough:float,f:Vector3,b:Vector3,tag:bool,height:float)->void:
	var g:=mesh_patch(rx,ry,axis,cv,t)
	var m:=MeshInstance3D.new()
	m.mesh=g["mesh"]
	var grad:float=float(g["max_gradient"])+.001
	max_gradient=maxf(max_gradient,grad)
	m.material_override=direct_material(cv,t,f,b,rough,rx,ry,axis,grad,tag)
	pendant.add_child(m)
	m.position=Vector3(center.x*U,center.y*U,height)
	m.set_meta("authored_radius",maxf(rx,ry))
	m.set_meta("patch_gradient",grad)
	m.set_meta("tag",tag)
	patches.append(m)
	if tag:
		layer_manifest.append({"center":[center.x,center.y],"radii":[rx,ry],"axis":[axis.x,axis.y],"inscribed":cos(PI/SEG)-.00025})

func bg()->void:
	var q:=QuadMesh.new()
	q.size=Vector2(W*U*1.4,H*U*1.4)
	var m:=StandardMaterial3D.new()
	m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color=Color(0.019,0.025,0.032).linear_to_srgb() if mode not in ["mask","bound"] else Color.BLACK
	var i:=MeshInstance3D.new()
	i.mesh=q;i.material_override=m
	root3.add_child(i)
	i.position=Vector3(0,0,-.4)

func scene_guard()->bool:
	# Explicit fixture ownership, not arbitrary scene scan or native primitive ID.
	for n in patches:
		if n.material_override is StandardMaterial3D and (n.material_override as StandardMaterial3D).normal_enabled:
			return false
	if not authored_orthographic or not authored_directional or authored_normal_map:
		return false
	if camera.projection!=Camera3D.PROJECTION_ORTHOGONAL or not is_instance_valid(sun) or not is_equal_approx(camera.size,H*U) or not camera.position.is_equal_approx(Vector3(0,0,DIST)):
		return false
	if camera.transform.basis!=Basis.IDENTITY or pendant.transform.basis!=Basis.IDENTITY:
		return false
	var tagged:Array[MeshInstance3D]=[]
	for n in patches:
		if n.transform.basis!=Basis.IDENTITY or not is_finite(float(n.get_meta("patch_gradient"))):
			return false
		if bool(n.get_meta("tag")):
			var xy:=Vector2(n.position.x,n.position.y)/U
			if xy.length()<=13.0+float(n.get_meta("authored_radius"))+.1 or n.position.z+n.mesh.get_aabb().position.z<=0.0:
				return false
			tagged.append(n)
	for i in range(tagged.size()):
		for j in range(i+1,tagged.size()):
			var a:=tagged[i];var b:=tagged[j]
			var p:=Vector2(a.position.x-b.position.x,a.position.y-b.position.y).length()/U
			if p<float(a.get_meta("authored_radius"))+float(b.get_meta("authored_radius"))+.1:
				return false
	return true

func build()->void:
	v=SubViewport.new();v.own_world_3d=true
	v.size=Vector2i(W*scale,H*scale)
	v.use_hdr_2d=true
	v.render_target_update_mode=SubViewport.UPDATE_DISABLED
	v.use_taa=mode=="native_taa"
	v.msaa_3d=Viewport.MSAA_8X if mode=="native_msaa8" else Viewport.MSAA_DISABLED
	v.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	v.scaling_3d_scale=1.
	v.use_debanding=false
	root.add_child(v)
	root3=Node3D.new();v.add_child(root3)
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure=1.
	env.glow_enabled=false
	var world:=WorldEnvironment.new();world.environment=env;root3.add_child(world)
	camera=Camera3D.new();camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.keep_aspect=Camera3D.KEEP_HEIGHT;camera.size=H*U
	camera.near=90.;camera.far=110.
	root3.add_child(camera);camera.position=Vector3(0,0,DIST);camera.current=true
	if negative=="perspective":
		authored_orthographic=false;camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	elif negative=="normal_map":
		# Explicit incompatible pipeline flag; deliberately don't render fake normals.
		authored_normal_map=true
	elif negative=="point":
		authored_directional=false
		var point:=OmniLight3D.new()
		root3.add_child(point);point.position=Vector3(.2,.1,10.)
	else:
		sun=DirectionalLight3D.new();sun.light_energy=.045/PI
		sun.light_specular=1.;sun.light_angular_distance=0.;sun.shadow_enabled=false
		root3.add_child(sun)
	pendant=Node3D.new();root3.add_child(pendant)
	bg()
	# Base geometry never owns the specialist. Actual shallow metal disk and center gem.
	add_patch(Vector2.ZERO,75.,75.,Vector2.RIGHT,Vector3(.003,0.,.003),Vector2.ZERO,.32,Vector3(.78,.42,.14),Vector3(.20,.085,.022),false,0.)
	add_patch(Vector2.ZERO,13.,13.,Vector2.RIGHT,Vector3(.022,0.,.022),Vector2.ZERO,.16,Vector3(.74,.19,.20),Vector3(.20,.013,.035),false,.06)
	var radii:Array[float]=[61.,43.,24.]
	var count:Array[int]=[24,15,9]
	var rx:Array[float]=[5.4,4.9,4.8]
	var ry:Array[float]=[4.1,3.7,3.9]
	for ring in range(3):
		var N:int=count[ring]
		for i in range(N):
			var a:float=TAU*float(i)/N+.11*ring
			var axis:=Vector2(cos(a),sin(a))
			var c1:float=.075+.024*(.5+.5*sin(3.*a))
			var c2:float=.125+.036*(.5+.5*cos(5.*a+ring))
			var cv:=Vector3(c1*axis.x*axis.x+c2*axis.y*axis.y,(c1-c2)*axis.x*axis.y,c1*axis.y*axis.y+c2*axis.x*axis.x)
			var tilt:=Vector2(.035*cos(3.*a),.041*sin(5.*a))
			var rough:float=.065+.04*(.5+.5*sin(7.*a+ring))
			var f:=Vector3(.87,.49,.13) if ring!=1 else Vector3(.73,.84,.93)
			var b:=Vector3(.10,.045,.008) if ring!=1 else Vector3(.044,.064,.080)
			add_patch(axis*radii[ring],rx[ring],ry[ring],axis,cv,tilt,rough,f,b,true,.04)
	if negative=="normal_map":
		var mm:=standard_mat(Vector3(.87,.49,.13),Vector3(.10,.045,.008),.08)
		var im:=Image.create_empty(2,2,false,Image.FORMAT_RGBA8)
		im.set_pixel(0,0,Color(.5,.5,1.));im.set_pixel(1,0,Color(.8,.5,.9))
		im.set_pixel(0,1,Color(.2,.5,.9));im.set_pixel(1,1,Color(.5,.8,.9))
		mm.normal_enabled=true;mm.normal_texture=ImageTexture.create_from_image(im)
		patches[2].material_override=mm
	# Actual native derivative limiter, default source parameters.
	RenderingServer.screen_space_roughness_limiter_set_active(mode in ["native_limiter","native_taa","native_msaa8","standard_limiter"],.25,.18)

func pose(t:int)->void:
	pendant.position=Vector3(.32*t*U,.19*t*U,0.)
	var L:=Vector3(.23+.06*sin(t*.55),.12+.115*cos(t*.43),1.).normalized()
	if is_instance_valid(sun):
		sun.look_at(-L,Vector3.UP)
	if not mode.begins_with("native") && not mode.begins_with("standard"):
		for m in shader_mats:
			m.set_shader_parameter("direction_to_light",L)

func projection_guard()->bool:
	var mid:=Vector2(v.size)*.5
	var c:=camera.project_position(mid,100.)
	var p:=camera.project_position(mid+Vector2(scale,scale),100.)
	return c.length()<.00002 && p.distance_to(Vector3(U,-U,0.))<.00002

func draw_frame()->void:
	v.render_target_update_mode=SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw

func run()->void:
	for arg in OS.get_cmdline_user_args():
		var kv:=arg.split("=",false,1)
		if kv.size()!=2:continue
		match kv[0]:
			"mode":mode=kv[1]
			"out":dest=kv[1]
			"scale":scale=int(kv[1])
			"frames":frames=int(kv[1])
			"negative":negative=kv[1]
			"bench":bench=kv[1]=="1"
	if mode not in ["native_limiter","native_off","native_taa","native_msaa8","standard_limiter","standard_off","custom_point","specialist","mask","bound"] or scale not in [1,2,4,8,16,32] or frames<2 or frames>8 or dest.is_empty():
		push_error("Bad fixture arguments");quit(2);return
	if RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Forward+ required");quit(2);return
	if not negative.is_empty() and negative not in ["perspective","normal_map","point"]:
		push_error("Unknown negative");quit(2);return
	build()
	var ok:bool=scene_guard()
	if not ok:
		print("GLINT_REFUSED ",negative);quit(4);return
	if not negative.is_empty():
		push_error("Unsupported scene admitted");quit(5);return
	if DirAccess.make_dir_recursive_absolute(dest)!=OK:
		push_error("Create output failed");quit(2);return
	pose(0)
	if bench:RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(),true)
	for i in range(24):
		await draw_frame()
	if not projection_guard():
		push_error("Projection guard failed");quit(6);return
	print("GLINT_RECEIPT ",JSON.stringify({"mode":mode,"scale":scale,"size":[v.size.x,v.size.y],"driver":RenderingServer.get_current_rendering_driver_name(),"renderer":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"version":Engine.get_version_info(),"patches":patches.size(),"triangles":detailed_triangles,"mesh_max_gradient":max_gradient,"camera_z":DIST,"authored_guard":ok,"limiter_requested":mode in ["native_limiter","native_taa","native_msaa8","standard_limiter"],"taa":v.use_taa,"msaa":v.msaa_3d,"patch_manifest":layer_manifest}))
	if bench:
		for j in range(160):
			pose(j%frames);await draw_frame()
			print("GLINT_BENCH ",j," ",RenderingServer.viewport_get_measured_render_time_gpu(v.get_viewport_rid())," ",RenderingServer.viewport_get_measured_render_time_cpu(v.get_viewport_rid()))
		print("GLINT_DONE ",frames);quit();return
	for j in range(frames):
		pose(j);await draw_frame()
		var img:=v.get_texture().get_image()
		if img==null or img.is_empty() or img.get_size()!=v.size or img.get_format() not in [Image.FORMAT_RGBAH,Image.FORMAT_RGBAF]:
			push_error("Expected valid actual linear HDR RGBA capture");quit(3);return
		var file:=FileAccess.open(dest.path_join("%03d.raw"%j),FileAccess.WRITE)
		if file==null:push_error("Write failed");quit(3);return
		var bytes:=img.get_data()
		file.store_buffer(bytes);file.close()
		print("GLINT_FRAME ",JSON.stringify({"frame":j,"format":"rgba16f" if img.get_format()==Image.FORMAT_RGBAH else "rgba32f","bytes":bytes.size(),"size":[img.get_width(),img.get_height()]}))
	print("GLINT_DONE ",frames);quit()
