extends Node3D
## Procedural original demo assets, not game assets. Choose -- --flat or --distance-fallback.
const Baker = preload("res://addons/mathdot_masonry/masonry_baker.gd")
var export_rows: Array = []
var flat_view := false
var use_fallback := false
var export_mode := false
func material(color: Color, seed_value: int) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.frequency = 0.22
	var img := Image.create_empty(128,128,false,Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var n := noise.get_noise_2d(x,y)*0.24+0.90
			img.set_pixel(x,y,Color(color.r*n,color.g*n,color.b*n))
	img.generate_mipmaps()
	mat.albedo_texture = ImageTexture.create_from_image(img)
	mat.roughness = 0.9
	return mat
func mesh_row(m: MeshInstance3D, kind: String, name_id: String, albedo: Image, normal_map: Image = null) -> void:
	if not export_mode: return
	var a := m.mesh.surface_get_arrays(0)
	var verts := []
	var uv := []
	for p: Vector3 in a[Mesh.ARRAY_VERTEX]:
		p = m.global_transform * p
		verts.append([p.x,p.y,p.z])
	for p: Vector2 in a[Mesh.ARRAY_TEX_UV]:
		uv.append([p.x,p.y])
	var idx = a[Mesh.ARRAY_INDEX]
	if idx == null or idx.is_empty():
		idx = range(verts.size())
	var path := ProjectSettings.globalize_path("res://visual_data/")
	albedo.save_png(path+name_id+"_albedo.png")
	if normal_map: normal_map.save_png(path+name_id+"_normal.png")
	export_rows.append({"name":name_id,"kind":kind,"vertices":verts,"uv":uv,"indices":Array(idx),"albedo":name_id+"_albedo.png","normal":name_id+"_normal.png" if normal_map else ""})
func patch(name_id: String, size: Vector2, pos: Vector3, rot: Vector3, style: int, width: float, height: float, depth: float, color: Color, seed_value: int) -> void:
	var m := MeshInstance3D.new()
	m.name = name_id
	var p := PlaneMesh.new()
	p.size = size
	var mat := material(color,seed_value)
	p.material = mat
	m.mesh = p
	m.position = pos
	m.rotation_degrees = rot
	add_child(m)
	var settings := {"style":style,"surface":0,"width":width,"height":height,"depth":depth,"gap":0.018,"missing":0.025,"wear":0.25,"seed":seed_value,"grain":0.0,"triangle_limit":80000,"memory_limit":32*1048576,"res":256}
	var result := Baker.generate(m, settings)
	if not result.ok:
		push_error(name_id + ": " + result.error)
		return
	print(name_id, " ",result.stats)
	var base := m.duplicate() as MeshInstance3D
	base.name = name_id + "_base"
	add_child(base)
	mesh_row(base,"base",name_id+"_base",mat.albedo_texture.get_image())
	var high := MeshInstance3D.new()
	high.mesh = result.detail
	m.add_child(high)
	mesh_row(high,"high",name_id+"_high",mat.albedo_texture.get_image())
	var flat := MeshInstance3D.new()
	flat.mesh = result.flat
	m.add_child(flat)
	mesh_row(flat,"flat",name_id+"_flat",result.albedo_image,result.normal_image)
	if flat_view: high.hide()
	elif use_fallback:
		high.queue_free()
		flat.queue_free()
		Baker.install(m,result,true,32.0)
	else: flat.hide()
	base.hide() # baseline base is for export only; m is smooth backing
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	flat_view = "--flat" in args
	use_fallback = "--distance-fallback" in args
	export_mode = "--export" in args
	if export_mode: DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://visual_data"))
	patch("street",Vector2(8,7),Vector3(0,0,0),Vector3.ZERO,0,0.42,0.33,0.055,Color(0.44,0.39,0.32),41)
	patch("pavement",Vector2(8,1.6),Vector3(0,0.035,-4.15),Vector3.ZERO,1,0.54,0.44,0.05,Color(0.63,0.56,0.42),44)
	for i in 2:
		var x := -1.9 + i*3.8
		var c := Color(0.68,0.48,0.31) if i==0 else Color(0.53,0.46,0.39)
		# facade with door opening using three authored planar patches.
		patch("wall_left_%d"%i,Vector2(1.1,3.2),Vector3(x-1.22,1.6,-5),Vector3(90,0,0),3 if i==0 else 4,0.35,0.24,0.055,c,51+i)
		patch("wall_right_%d"%i,Vector2(1.1,3.2),Vector3(x+1.22,1.6,-5),Vector3(90,0,0),3 if i==0 else 4,0.35,0.24,0.055,c,61+i)
		patch("lintel_%d"%i,Vector2(1.34,1.0),Vector3(x,2.7,-5),Vector3(90,0,0),3,0.35,0.24,0.045,c,71+i)
		patch("door_%d"%i,Vector2(1.34,2.2),Vector3(x,1.1,-5.04),Vector3(90,0,0),5,0.18,0.65,0.027,Color(0.25,0.14,0.08),81+i)
		patch("roof_%d"%i,Vector2(3.9,2),Vector3(x,3.68,-5.8),Vector3(30,0,0),2,0.38,0.46,0.048,Color(0.49,0.19,0.11),91+i)
		patch("step_%d"%i,Vector2(1.5,0.7),Vector3(x,0.12,-4.55),Vector3.ZERO,6,0.45,0.34,0.025,Color(0.52,0.47,0.37),101+i)
	var cam := Camera3D.new()
	add_child(cam)
	cam.position = Vector3(5.7,7.5,9.7)
	cam.look_at(Vector3(0,1,-1.5))
	cam.fov = 49
	cam.current = true
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.12,0.16,0.22)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.45,0.54,0.7)
	env.environment.ambient_light_energy = 0.43
	add_child(env)
	if "--night" in args:
		for x in [-2.5,2.5]:
			var l := OmniLight3D.new()
			l.position=Vector3(x,2.2,-3.8)
			l.light_color=Color(1,0.62,0.29)
			l.light_energy=8
			l.omni_range=13
			l.shadow_enabled=true
			add_child(l)
	else:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees=Vector3(-21,-50,0)
		sun.light_color=Color(1,0.82,0.62)
		sun.shadow_enabled=true
		add_child(sun)
	if export_mode:
		var file := FileAccess.open("res://visual_data/mesh.json",FileAccess.WRITE)
		file.store_string(JSON.stringify(export_rows))
		file.close()
		print("EXPORTED ",export_rows.size()," actual mesh surfaces")
		get_tree().quit()
