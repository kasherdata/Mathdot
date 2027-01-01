extends Node3D
const Fixture = preload("res://fixture.gd")
var actor := {}
var control := {}
var time := 0.0
var next_hit := 0
var stage := -1
var hit_count := 0
var shot_index := 0
var shots := ""
var label: Label
var reference := false
var stop_after := false
var camera: Camera3D
var finished := false

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	reference = "--reference" in args
	stop_after = "--once" in args
	for arg in args:
		if arg.begins_with("--shots="): shots = arg.substr(8)
	actor = Fixture.add_rig(self,reference)
	control = Fixture.add_rig(self,reference)
	if actor.is_empty() or control.is_empty():
		push_error("Native module absent; stock-only demo requires --reference")
		get_tree().quit(2)
		return
	control.mod.active = false
	actor.rig.position = Vector3(1.1,0,0)
	control.rig.position = Vector3(-1.1,0,0)
	var plane := MeshInstance3D.new()
	plane.mesh = PlaneMesh.new()
	plane.mesh.size = Vector2(22,22)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.28,0.35,0.31)
	plane.material_override = mat
	add_child(plane)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55,-25,0)
	light.shadow_enabled = true
	add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.18,0.23,0.29)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.75,0.81,0.94)
	env.environment.ambient_light_energy = 0.7
	add_child(env)
	camera = Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0,7.9,11.6) if not "--close" in args else Vector3(0,2.4,4.3)
	camera.look_at(Vector3(0,1,0))
	camera.fov = 40
	camera.current = true
	var canvas := CanvasLayer.new()
	add_child(canvas)
	label = Label.new()
	canvas.add_child(label)
	label.position = Vector2(20,16)
	label.add_theme_font_size_override("font_size",22)

func _process(delta: float) -> void:
	if actor.is_empty() or finished: return
	time += minf(delta,0.05)
	var mode := mini(2,int(time/2.2))
	var phase := fmod(time,2.2)
	if stage != mode:
		stage = mode
		next_hit = 0
		actor.mod.call("clear_reactions")
	Fixture.pose(actor,time,mode)
	Fixture.pose(control,time,mode)
	var turn := 0.35*sin(time*2.1) if mode==1 else 0.0
	actor.rig.rotation.y = turn
	control.rig.rotation.y = turn
	actor.mod.call("set_motion",Vector3(0,0,-3) if mode==1 else Vector3.ZERO,Vector3(4*cos(time*2.1),0,0) if mode==1 else Vector3.ZERO,0.75*cos(time*2.1) if mode==1 else 0.0)
	if next_hit < 4 and phase >= 0.2+next_hit*0.45:
		var dirs := [Vector3.RIGHT,Vector3.LEFT,Vector3.FORWARD,Vector3.BACK]
		var d: Vector3 = dirs[next_hit]
		var p: Vector3 = actor.rig.global_transform * Vector3(0,1.48,0)
		if not actor.mod.call("add_hit",p-d*0.28,d,1.0,0.8):
			push_error(actor.mod.call("get_last_error"))
		else:
			hit_count += 1
		next_hit += 1
	actor.sk.advance(delta)
	control.sk.advance(delta)
	label.text = "LEFT: same animation + planted feet   RIGHT: additive body reactions\n%s | hits %d" % [["standing","running and leaning","attacking"][mode],hit_count]
	if not shots.is_empty() and shot_index < 3 and time > [1.55,3.75,5.95][shot_index]:
		shot_index += 1
		capture(shot_index)
	if time > 6.55:
		finished = true
		print("DEMO reference=",reference," accepted_hits=",hit_count," modes=3 shots=",shot_index)
		if stop_after:
			get_tree().quit(0 if hit_count == 12 else 1)

func capture(index: int) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if img == null or img.is_empty():
		push_error("No viewport image")
	else:
		var code := img.save_png(shots.path_join("stage_%d.png" % index))
		if code != OK: push_error("Unable to save actual viewport")
