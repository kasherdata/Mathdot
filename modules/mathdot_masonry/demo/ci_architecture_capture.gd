extends SceneTree
## Real linked engine fixture, original procedural materials. No user game assets.
const Arch = preload("res://addons/mathdot_masonry/masonry_architecture.gd")
var scene := Node3D.new()
var failures := 0
var stats: Dictionary = {}
func _initialize() -> void:
	call_deferred("_run")
func material(color: Color, seed_value: int) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.frequency = .12
	var img := Image.create_empty(128,128,false,Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var n := .92 + .22 * noise.get_noise_2d(x,y)
			img.set_pixel(x,y,Color(color.r*n,color.g*n,color.b*n))
	img.generate_mipmaps()
	mat.albedo_texture=ImageTexture.create_from_image(img)
	mat.roughness=.88
	return mat
func assembly(result: Dictionary, label: String, pos: Vector3) -> Node3D:
	if not result.ok:
		push_error(label+": "+str(result.error))
		failures+=1
		return null
	stats[label]=result.triangles
	return Arch.add_to(scene,result,label,Transform3D(Basis.IDENTITY,pos))
func box(label: String,pos: Vector3,size: Vector3,mat: Material) -> void:
	var n := MeshInstance3D.new()
	n.name=label
	var b := BoxMesh.new()
	b.size=size
	b.material=mat
	n.mesh=b
	n.position=pos
	scene.add_child(n)
func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var validation := "--validate" in args
	var relief := "--relief" in args
	var night := "--night" in args
	if not validation and RenderingServer.get_current_rendering_method()!="forward_plus":
		push_error("Forward+ required")
		quit(2)
		return
	root.add_child(scene)
	var stone := material(Color(.56,.51,.42),17)
	var plaster := material(Color(.69,.61,.48),21)
	var roof := material(Color(.44,.18,.115),31)
	var trim := material(Color(.30,.21,.13),37)
	var floor_mat := material(Color(.39,.41,.36),39)
	box("Ground",Vector3(0,-.15,-4),Vector3(36,.30,36),floor_mat)
	var opening := Rect2(-.8,0,1.6,2.3)
	var lower:=assembly(Arch.walls(8,7,2.8,.45,opening,stone,stone,stone),"Lower",Vector3(0,0,-6))
	assembly(Arch.walls(8,7,2.35,.4,Rect2(),plaster,plaster,plaster),"Upper",Vector3(0,2.8,-6))
	assembly(Arch.roof(8,7,5.15,32,.2,.35,.4,roof,plaster,roof,17),"Roof",Vector3(0,0,-6))
	assembly(Arch.door_frame(opening,3.5,.22,.34,.08,.018,trim,21),"Frame",Vector3(0,0,-6))
	assembly(Arch.corner_quoins(8,7,2.8,.33,.075,.018,stone,23),"Quoins",Vector3(0,0,-6))
	assembly(Arch.arch(1.3,2.05,.65,.72,13,.02,stone,stone,17),"Arch",Vector3(7,1.7,-8))
	assembly(Arch.staircase(2.4,5.2,1.7,8,.8,stone),"Stairs",Vector3(7,0,-2))
	box("Landing",Vector3(7,.85,-9.5),Vector3(5,1.7,3),stone)
	# Ordinary painted-window dressing. Separate from roof/door geometry.
	for x in [-2.25,2.25]:
		box("Window",Vector3(x,3.9,-2.475),Vector3(.95,1.05,.055),trim)
		box("Sill",Vector3(x,3.34,-2.40),Vector3(1.18,.10,.22),stone)
	if relief and lower != null:
		var settings := {"wall":{"style":0,"width":.48,"height":.30,"depth":.07,"gap":.025,"missing":.02,"wear":.28,"seed":34,"grain":0.0,"res":64}}
		var fitted := Arch.bake_relief(lower,settings,60000,96*1048576)
		if not fitted.ok:
			push_error("relief refused: "+str(fitted.error))
			failures+=1
		else:
			stats["Relief"]=fitted
	if failures>0 or lower==null:
		quit(1)
		return
	var env := WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.10,.13,.19) if night else Color(.37,.5,.67)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.34,.45,.65) if night else Color(.75,.84,1.0)
	env.environment.ambient_light_energy=.42 if night else .48
	scene.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-32,-28,0) if night else Vector3(-35,-42,0)
	sun.light_color=Color(.60,.73,1.0) if night else Color(1,.86,.68)
	sun.light_energy=.24 if night else 1.25
	sun.shadow_enabled=true
	scene.add_child(sun)
	if night:
		var lamp := OmniLight3D.new()
		lamp.position=Vector3(0,2.5,-1.7)
		lamp.light_color=Color(1,.64,.31)
		lamp.light_energy=4.0
		lamp.omni_range=8
		lamp.shadow_enabled=true
		scene.add_child(lamp)
	var cam := Camera3D.new()
	scene.add_child(cam)
	cam.current=true
	cam.fov=49
	print("ARCHITECTURE_FIXTURE ",JSON.stringify(stats))
	if validation:
		quit()
		return
	var out := OS.get_environment("DOTS_ARTIFACT_DIR")
	if out.is_empty():
		quit(2)
		return
	DirAccess.make_dir_recursive_absolute(out)
	var tag := ("relief" if relief else "ordinary")+("_night" if night else "_day")
	var target := Vector3(1.8,2.0,-5.0)
	var dir := Vector3(0.19,.32,1).normalized()
	var shots := [
		["14m",target+14*dir,target],
		["close",Vector3(3.8,2.4,2.3),Vector3(0,2,-2.5)],
		["arch",Vector3(9.0,3.2,-.3),Vector3(7,2.5,-7.2)],
		["motion_1",target+14*dir.rotated(Vector3.UP,.08),target],
		["motion_2",target+14*dir.rotated(Vector3.UP,.16),target]]
	for shot in shots:
		cam.position=shot[1]
		cam.look_at(shot[2])
		for i in range(5):
			await process_frame
			await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img==null or img.is_empty() or img.get_size()!=Vector2i(960,540):
			push_error("Missing real buffer")
			quit(2)
			return
		var path := "%s/%s_%s.png"%[out,tag,shot[0]]
		if img.save_png(path)!=OK:
			quit(2)
			return
		print("FORWARD_PLUS_CAPTURE ",path)
	quit()
