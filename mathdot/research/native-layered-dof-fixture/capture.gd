extends SceneTree
const W: int = 256
const H: int = 192
const PAD: int = 25
const U: float = 0.005
const DEPTHS: Array[float] = [2.65,4.0,9.0]
var viewport: SubViewport
var stage: Node3D
var camera: Camera3D
var planes: Array[MeshInstance3D] = []
var mats: Array[ShaderMaterial] = []
var mode: String = "native"
var dest: String = ""
var frames: int = 2
var scale: int = 4
var negative: String = ""

func _initialize() -> void:
	call_deferred("run")

func build() -> void:
	var expanded: bool = mode in ["near","focus","far"]
	viewport=SubViewport.new()
	viewport.own_world_3d=true
	viewport.size=Vector2i((W+2*PAD)*scale,(H+2*PAD)*scale) if expanded else Vector2i(W,H)
	viewport.transparent_bg=expanded
	viewport.use_hdr_2d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	viewport.scaling_3d_scale=1.0
	viewport.use_taa=false
	viewport.msaa_3d=Viewport.MSAA_DISABLED
	viewport.screen_space_aa=Viewport.SCREEN_SPACE_AA_DISABLED
	viewport.use_debanding=false
	root.add_child(viewport)
	stage=Node3D.new()
	viewport.add_child(stage)
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.ambient_light_source=Environment.AMBIENT_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure=1.0
	env.glow_enabled=false
	world.environment=env
	stage.add_child(world)
	camera=Camera3D.new()
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	camera.keep_aspect=Camera3D.KEEP_HEIGHT
	camera.fov=rad_to_deg(2.0*atan((H+2*PAD if expanded else H)*U/8.0))
	camera.near=0.05
	camera.far=15.0
	camera.cull_mask=7
	var attr:=CameraAttributesPractical.new()
	attr.dof_blur_near_enabled=false
	attr.dof_blur_far_enabled=false
	match mode:
		"near": camera.cull_mask=1
		"focus": camera.cull_mask=2
		"far": camera.cull_mask=4
		"native":
			attr.dof_blur_near_enabled=true
			attr.dof_blur_far_enabled=true
			attr.dof_blur_near_distance=4.0
			attr.dof_blur_far_distance=4.0
			# Negative transition selects physically-based depth-scaling in native.
			attr.dof_blur_near_transition=-1.0
			attr.dof_blur_far_transition=-1.0
			attr.dof_blur_amount=38.0/64.0
	camera.attributes=attr
	stage.add_child(camera)
	camera.current=true
	var sh: Shader = load("res://planes.gdshader")
	for i in range(3):
		var z:float=DEPTHS[i]
		var unit:float=U*z/4.0
		var mesh:=QuadMesh.new()
		# Actual guard-band planar geometry covers all captures. Margin is real source.
		mesh.size=Vector2((W+2*PAD+4)*unit,(H+2*PAD+4)*unit)
		var m:=ShaderMaterial.new()
		m.shader=sh
		m.set_shader_parameter("layer_id",i)
		m.set_shader_parameter("world_per_film_pixel",unit)
		var node:=MeshInstance3D.new()
		node.mesh=mesh
		node.material_override=m
		node.layers=1<<i
		stage.add_child(node)
		node.position=Vector3(0,0,-z)
		planes.append(node)
		mats.append(m)

func eligible() -> bool:
	# Deliberately strict authored plane ownership. Not an arbitrary scene detector.
	if planes.size()!=3:
		return false
	for i in range(3):
		var node:MeshInstance3D=planes[i]
		if node.layers!=(1<<i) or node.transform.basis!=Basis.IDENTITY or node.position.x!=0.0 or node.position.y!=0.0:
			return false
		if not is_equal_approx(node.position.z,-DEPTHS[i]) or not (node.mesh is QuadMesh):
			return false
		if node.mesh.get_aabb().size.z!=0.0:
			return false
		if node.material_override!=mats[i] or int(mats[i].get_shader_parameter("layer_id"))!=i:
			return false
	return true

func projection_check() -> bool:
	var expanded: bool = mode in ["near","focus","far"]
	var logical_scale: float = float(scale) if expanded else 1.0
	var half_size:=Vector2(viewport.size)*0.5
	for z in DEPTHS:
		for pixel in [half_size,Vector2(0.5,0.5),Vector2(viewport.size)-Vector2(0.5,0.5)]:
			var q:Vector2=(pixel-half_size)/logical_scale
			var expect:=Vector3(q.x*U*z/4.0,-q.y*U*z/4.0,-z)
			var observed:Vector3=camera.project_position(pixel,z)
			if expect.distance_to(observed)>0.00002:
				print("DOF_PROJECTION_MISMATCH ",expect," ",observed)
				return false
	return true

func draw_one() -> void:
	viewport.render_target_update_mode=SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw

func run() -> void:
	for arg in OS.get_cmdline_user_args():
		var kv:=arg.split("=",false,1)
		if kv.size()!=2: continue
		match kv[0]:
			"mode": mode=kv[1]
			"out": dest=kv[1]
			"frames": frames=int(kv[1])
			"scale": scale=int(kv[1])
			"negative": negative=kv[1]
	if mode not in ["pin","native","near","focus","far"] or scale not in [2,4,8] or frames<2 or frames>8 or dest.is_empty():
		push_error("Bad fixture arguments");quit(2);return
	if RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Forward+ explicitly required");quit(2);return
	build()
	if negative=="interpenetrating":
		planes[0].position.z=-4.0
		planes[0].rotation.y=0.5
	elif negative=="duplicate_layer":
		planes[0].layers=2
	if not eligible():
		print("DOF_FIXTURE_REFUSED ",negative)
		quit(4);return
	if not negative.is_empty():
		push_error("Negative control admitted");quit(5);return
	if DirAccess.make_dir_recursive_absolute(dest)!=OK:
		push_error("Unable to create output");quit(2);return
	for j in range(8):
		await draw_one()
	if not projection_check():
		push_error("Native camera projection guard failed");quit(6);return
	print("DOF_RECEIPT ",JSON.stringify({"mode":mode,"scale":scale,"size":[viewport.size.x,viewport.size.y],"driver":RenderingServer.get_current_rendering_driver_name(),"renderer":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"version":Engine.get_version_info(),"mask":camera.cull_mask,"transparent":viewport.transparent_bg,"hdr_2d":viewport.use_hdr_2d,"fov":camera.fov,"depths":DEPTHS,"ownership":"three fixed XY cards only","native_dof":mode=="native","dof_quality":ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_quality"),"dof_shape":ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_shape"),"dof_jitter":ProjectSettings.get_setting("rendering/camera/depth_of_field/depth_of_field_use_jitter")}))
	for j in range(frames):
		for m in mats:
			m.set_shader_parameter("time_index",float(j))
		await draw_one()
		var img:=viewport.get_texture().get_image()
		if img==null or img.is_empty() or img.get_size()!=viewport.size:
			push_error("Bad viewport capture");quit(3);return
		if img.get_format() not in [Image.FORMAT_RGBAH,Image.FORMAT_RGBAF]:
			push_error("Expected linear RGBAH/RGBAF. Refusing unknown color representation.");quit(3);return
		var fmt:String="rgba16f" if img.get_format()==Image.FORMAT_RGBAH else "rgba32f"
		var path:=dest.path_join("%03d.raw"%j)
		var f:=FileAccess.open(path,FileAccess.WRITE)
		if f==null:
			push_error("Write failed");quit(3);return
		f.store_buffer(img.get_data())
		f.close()
		print("DOF_FRAME ",JSON.stringify({"frame":j,"format":fmt,"bytes":img.get_data().size(),"width":img.get_width(),"height":img.get_height()}))
	print("DOF_DONE ",frames)
	quit()
