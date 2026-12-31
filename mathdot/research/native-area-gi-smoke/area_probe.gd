extends SceneTree
const W = 640
const H = 360
var scene: Node3D
var environment: Environment
var light: AreaLight3D
var images: Dictionary = {}
func _initialize():
	call_deferred("run")
func fail(message: String):
	printerr("AREA_GI_FAILED: ", message)
	quit(1)
func frames(n: int):
	for i in range(n):
		await process_frame
		await RenderingServer.frame_post_draw
func material(color: Color, roughness: float, metallic: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	m.metallic = metallic
	return m
func mesh_node(mesh: Mesh, pos: Vector3, surface: StandardMaterial3D) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = surface
	n.position = pos
	n.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	scene.add_child(n)
	return n
func box(pos: Vector3, size: Vector3, surface: StandardMaterial3D):
	var b := BoxMesh.new()
	b.size = size
	mesh_node(b, pos, surface)
func capture(name: String, wait: int) -> bool:
	await frames(wait)
	var im: Image = root.get_texture().get_image()
	if im == null or im.is_empty() or im.get_width() != W or im.get_height() != H:
		fail("empty/incorrect image: " + name)
		return false
	if im.save_png("res://" + name + ".png") != OK:
		fail("save failed: " + name)
		return false
	images[name] = im
	return true
func compare(a: String, b: String) -> Dictionary:
	var im0: Image = images[a]
	var im1: Image = images[b]
	var sum_sq: float = 0.0
	var count: int = 0
	var max_abs: float = 0.0
	var mean_luma0: float = 0.0
	var mean_luma1: float = 0.0
	for y in range(8,H-8,4):
		for x in range(8,W-8,4):
			var c0: Color = im0.get_pixel(x,y)
			var c1: Color = im1.get_pixel(x,y)
			var delta: Color = c1-c0
			sum_sq += (delta.r*delta.r + delta.g*delta.g + delta.b*delta.b)/3.0
			max_abs = maxf(max_abs,maxf(absf(delta.r),maxf(absf(delta.g),absf(delta.b))))
			mean_luma0 += .2126*c0.r+.7152*c0.g+.0722*c0.b
			mean_luma1 += .2126*c1.r+.7152*c1.g+.0722*c1.b
			count += 1
	return {"rms":sqrt(sum_sq/count),"max_abs":max_abs,"samples":count,"mean_luma_before":mean_luma0/count,"mean_luma_after":mean_luma1/count}
func run():
	var adapter: String = RenderingServer.get_video_adapter_name()
	var label: String = adapter.to_lower()
	if adapter.is_empty() or "llvmpipe" in label or "lavapipe" in label or "swiftshader" in label or "basic render" in label or "software" in label or DisplayServer.get_name().to_lower()=="headless" or RenderingServer.get_current_rendering_method()!="forward_plus" or RenderingServer.get_current_rendering_driver_name()!="vulkan":
		fail("actual Forward+ Vulkan physical device required")
		return
	root.size = Vector2i(W,H)
	scene = Node3D.new()
	root.add_child(scene)
	var world := WorldEnvironment.new()
	environment = Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(.09,.10,.12)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(.6,.65,.75)
	environment.ambient_light_energy = .16
	environment.sdfgi_enabled = false
	environment.sdfgi_cascades = 2
	environment.sdfgi_min_cell_size = .20
	environment.sdfgi_read_sky_light = false
	environment.volumetric_fog_enabled = false
	environment.volumetric_fog_density = .14
	environment.volumetric_fog_albedo = Color(.8,.85,.9)
	environment.volumetric_fog_length = 20.0
	environment.volumetric_fog_temporal_reprojection_enabled = false
	world.environment = environment
	scene.add_child(world)
	var gray := material(Color(.5,.5,.5),.75,0.0)
	box(Vector3(0,-.15,0),Vector3(8,.3,8),gray)
	box(Vector3(0,2,-2.15),Vector3(8,4,.3),gray)
	box(Vector3(-3.85,2,-.5),Vector3(.3,4,4),material(Color(.65,.18,.10),.85,0.0))
	var s1 := SphereMesh.new()
	s1.radius = .6
	s1.height = 1.2
	mesh_node(s1,Vector3(-.95,.6,0),material(Color(.75,.42,.22),.23,.7))
	var s2 := SphereMesh.new()
	s2.radius = .6
	s2.height = 1.2
	mesh_node(s2,Vector3(.95,.6,0),material(Color(.5,.65,.8),.63,0.0))
	box(Vector3(0,.28,-1.0),Vector3(.55,.56,.55),gray)
	var cam := Camera3D.new()
	cam.position = Vector3(0,1.65,5.3)
	cam.fov = 55.0
	cam.far = 40.0
	scene.add_child(cam)
	cam.look_at(Vector3(0,.8,0),Vector3.UP)
	cam.current = true
	light = AreaLight3D.new()
	light.position = Vector3(0,2.9,2.0)
	light.area_size = Vector2(1.6,.9)
	light.area_range = 10.0
	light.area_attenuation = 1.0
	light.area_normalize_energy = true
	light.light_energy = 4.0
	light.light_color = Color(1,.95,.85)
	light.light_volumetric_fog_energy = 2.0
	light.light_bake_mode = Light3D.BAKE_DYNAMIC
	light.shadow_enabled = false
	scene.add_child(light)
	light.look_at(Vector3(0,.45,0),Vector3.UP)
	light.visible = false
	if not await capture("01_area_off",24): return
	light.visible = true
	if not await capture("02_area_on",24): return
	environment.volumetric_fog_enabled = true
	if not await capture("03_area_fog",24): return
	environment.volumetric_fog_enabled = false
	environment.sdfgi_enabled = true
	if not await capture("04_area_sdfgi",96): return
	environment.sdfgi_enabled = false
	await frames(12)
	var voxel := VoxelGI.new()
	voxel.size = Vector3(8,5,8)
	voxel.position = Vector3(0,1.5,0)
	voxel.subdiv = VoxelGI.SUBDIV_64
	scene.add_child(voxel)
	await frames(4)
	voxel.bake(scene)
	if voxel.data == null or voxel.data.get_octree_cells().is_empty() or voxel.data.get_data_cells().is_empty():
		fail("no real voxel GI cells baked")
		return
	if not await capture("05_area_voxelgi",64): return
	var area_delta: Dictionary = compare("01_area_off","02_area_on")
	var fog_delta: Dictionary = compare("02_area_on","03_area_fog")
	var sdfgi_delta: Dictionary = compare("02_area_on","04_area_sdfgi")
	var voxel_delta: Dictionary = compare("02_area_on","05_area_voxelgi")
	if area_delta.rms < .002 or fog_delta.rms < .002:
		fail("area/fog did not alter pixels enough")
		return
	print("AREA_GI_RESULT=",JSON.stringify({"adapter":adapter,"renderer":RenderingServer.get_current_rendering_method(),"driver":RenderingServer.get_current_rendering_driver_name(),"api":RenderingServer.get_video_adapter_api_version(),"size":[W,H],"captures":5,"area_delta":area_delta,"fog_delta":fog_delta,"sdfgi_delta":sdfgi_delta,"voxel_delta":voxel_delta,"voxel_octree_bytes":voxel.data.get_octree_cells().size(),"voxel_cell_bytes":voxel.data.get_data_cells().size(),"scope":"render smoke and observed toggle pixel differences, no independent radiometric or performance reference"}))
	quit(0)
