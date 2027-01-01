extends Node3D
## A clothed figure that shakes an arm, gestures, stomps, stops, leans on a table, presses a forearm and sits down.
##
## clip=NAME      shake, gesture, stomp, stop, lean, press or sit
## figure=woman_fitted  the same figure in a fitted shirt, seen from head to hips, with clip=walk, run, stomp, stop, fold, bow, rest (the chest on a table), curl (two weights of 10 kg) or squat
## show=both      both (stiff on the left, soft on the right), soft, stiff, or off (the node is there, but not active)
## third=softer   a third picture beside them: softer (softness 1.7, give soft=1 to the other) or fine (cells of half the size)
## cam=NAME       auto (default), body, arm, belly, legs, face, press2 (the hand from the other side)
## film=FOLDER    saves every frame. every=N, from=SECONDS, to=SECONDS
## speed=X        plays slower or faster
## cell=X         size of the cage's cells in meters (0 is automatic). steps=X more steps
## fine=X         size of the cells where something touches, for example 0.0084. awake=1 prints how many of them work
## skin=X         longest edge of the skin with fine cells, 0.005 if left out. 0 leaves it as it is
## muscles=X      how far muscles bulge, 1 is true to life. Off if left out. say=1 prints their tension, length and thickness
## soft=X         softness, 1.7 if left out. gravity=X, damping=X
## moves=FILE     writes how far the cage has moved in each frame
## hop=SECONDS    the figure is moved 3 m aside at that time. pause=SECONDS stops the tree for a second
## people=N       this many soft figures, for timing. seconds=N prints the frame times
## taa=1          with TAA. sum=1 prints how far the motion vectors say that things have moved

var args := {}
var figures: Array[Dictionary] = []
var camera := Camera3D.new()
var time := 0.0
var waited := 0.0
var frame := 0
var velocity: CompositorEffect
var saved := 0
var moves: FileAccess
var gpu := 0.0
var cpu := 0.0
var timed := 0
var clip := "shake"

const TABLE := 0.93
const STOOL := 0.44
const DESK := 0.772
const VIEWS := {
	"body": [Vector3(0.9, 1.15, 3.3), Vector3(0, 0.84, 0), 32.0],
	"shake": [Vector3(0.75, 1.5, 1.6), Vector3(0.38, 1.23, 0.05), 19.0],
	"gesture": [Vector3(0.35, 1.35, 2.3), Vector3(0, 1.17, 0.1), 21.0],
	"stomp": [Vector3(-1.0, 0.95, 2.3), Vector3(-0.03, 0.66, 0.05), 20.0],
	"stop": [Vector3(1.9, 1.05, 1.7), Vector3(0, 0.78, 0.03), 22.0],
	"lean": [Vector3(1.05, 1.0, 1.05), Vector3(0.1, 0.98, 0.36), 32.0],
	"press": [Vector3(0.62, 1.40, 0.80), Vector3(0.150, 1.068, 0.265), 9.6],
	"press2": [Vector3(0.10, 1.22, 1.10), Vector3(0.165, 1.068, 0.26), 8.8],
	"upper": [Vector3(0.95, 1.30, 1.95), Vector3(0, 1.17, 0.04), 25.0],
	"bow": [Vector3(2.75, 1.22, 0.85), Vector3(0, 1.12, 0.20), 25.0],
	"rest": [Vector3(2.1, 1.12, 0.62), Vector3(0, 0.98, 0.20), 23.0],
	"sit": [Vector3(1.8, 0.75, 0.9), Vector3(0, 0.58, -0.12), 34.0],
	"curl": [Vector3(1.9, 1.35, 1.0), Vector3(0.2, 1.15, 0.08), 20.0],
	"squat": [Vector3(1.9, 0.9, 2.2), Vector3(0, 0.62, 0.0), 30.0],
	"arm": [Vector3(0.6, 1.33, 1.7), Vector3(0.33, 1.26, 0.05), 11.5],
	"face": [Vector3(0.25, 1.5, 0.75), Vector3(0, 1.47, 0.05), 28.0],
}


func value(key: String, otherwise: String) -> String:
	return args.get(key, otherwise)


func paint(node: MeshInstance3D) -> void:
	var material := StandardMaterial3D.new()
	var from := node.mesh.surface_get_material(0) as BaseMaterial3D
	material.albedo_color = from.albedo_color
	material.roughness = from.roughness
	material.cull_mode = from.cull_mode
	if node.name == "Skin":
		material.albedo_color = Color(0.70, 0.45, 0.34)
		material.roughness = 0.48
		if value("grid", "0") == "1":
			var image := Image.create(512, 512, false, Image.FORMAT_RGB8)
			for y in 512:
				for x in 512:
					image.set_pixel(x, y, Color.WHITE if (x / 8 + y / 8) % 2 else Color(0.6, 0.6, 0.6))
			material.albedo_texture = ImageTexture.create_from_image(image)
	node.set_surface_override_material(0, material)


func add_box(at: Vector3, size: Vector3, color: Color, parent: Node3D) -> CollisionShape3D:
	var mesh := MeshInstance3D.new()
	mesh.mesh = BoxMesh.new()
	mesh.mesh.size = size
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.7
	mesh.material_override = material
	mesh.position = at
	parent.add_child(mesh)
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = size
	body.add_child(shape)
	body.position = at
	parent.add_child(body)
	return shape


func add_figure(at: Vector3, soft: bool, label := "", file := value("figure", "woman")) -> void:
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	document.append_from_file("res://%s.glb" % file, state)
	var root := document.generate_scene(state) as Node3D
	root.position = at
	root.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(root)
	var player := root.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.play(clip)
	player.advance(0)
	var skeleton := root.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
	for node: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		paint(node)
	var things: Array[NodePath] = []
	var flesh: Node
	if soft:
		flesh = ClassDB.instantiate("MathdotFlesh3D")
		flesh.name = "Flesh"
		flesh.cell_size = float(value("cell", "0"))
		flesh.touch_cell_size = float(value("fine", "0"))
		flesh.touch_skin_size = float(value("skin", "0.005"))
		flesh.steps_scale = float(value("steps", "1"))
		flesh.active = value("show", "both") != "off"
		flesh.softness = float(value("soft", "1.7"))
		flesh.gravity = float(value("gravity", "1"))
		flesh.damping = float(value("damping", "1"))
		flesh.set("body_fat", float(value("fat", "-1")))
		if value("show", "both") == "builds":
			flesh.body_fat = 0.0 if file == "woman_lean" else 1.0
		if label == "Softer":
			flesh.softness = 1.7
		elif label == "Finer cage":
			flesh.cell_size = 0.0126
			flesh.steps_scale = 1.2
		flesh.touch_itself = value("touch", "1") == "1"
		flesh.muscles = float(value("muscles", "0"))
		if clip == "curl":
			flesh.load_left = 10.0
			flesh.load_right = 10.0
		flesh.set_saving(args.has("moves") or args.has("awake"))
	var shape: CollisionShape3D
	if clip == "lean":
		shape = add_box(at + Vector3(0, TABLE - 0.02, 0.62), Vector3(0.95, 0.04, 0.62), Color(0.36, 0.23, 0.13), self)
	elif clip == "rest":
		shape = add_box(at + Vector3(0, DESK - 0.02, 0.47), Vector3(1.1, 0.04, 0.68), Color(0.36, 0.23, 0.13), self)
	elif clip == "sit":
		shape = add_box(at + Vector3(0, STOOL * 0.5, -0.36), Vector3(0.52, STOOL, 0.42), Color(0.36, 0.23, 0.13), self)
	if soft:
		skeleton.add_child(flesh)
		if shape:
			things.append(flesh.get_path_to(shape))
			flesh.colliders = things
	figures.append({"root": root, "player": player, "flesh": flesh, "home": at, "label": label})


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for one in OS.get_cmdline_user_args():
		var pair := one.split("=", true, 1)
		args[pair[0]] = pair[1] if pair.size() > 1 else "1"
	if value("figure", "woman") == "ball":
		var ball := Node3D.new()
		ball.set_script(load("res://ball.gd"))
		add_child(ball)
		set_process(false)
		return
	clip = value("clip", "shake")
	var show := value("show", "both")
	var wide := {"shake": 1.35, "gesture": 1.5, "stomp": 1.15, "stop": 1.3, "lean": 1.25, "press": 0.85, "sit": 1.2}
	var people := int(value("people", "0"))
	if people > 0:
		for i in people:
			add_figure(Vector3((i % 3 - 1) * 1.2, 0, -(i / 3) * 1.2), show != "stiff")
	elif show == "builds": # A lean and a heavy body, set by hand.
		add_figure(Vector3(-20, 0, 0), true, "Lean and muscular", "woman_lean")
		add_figure(Vector3(20, 0, 0), true, "Heavy", "woman_heavy")
	elif show == "both":
		# Two pictures, each with the same camera. Labels are added later.
		add_figure(Vector3(-20, 0, 0), false, "Stiff")
		add_figure(Vector3(20, 0, 0), true, "Softer" if float(value("soft", "1.7")) == 1.7 and not args.has("third") else "Soft")
		if args.has("third"):
			add_figure(Vector3(60, 0, 0), true, "Softer" if args.third == "softer" else "Finer cage")
	else:
		add_figure(Vector3.ZERO, show != "stiff")

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 62, 0)
	if clip == "press":
		sun.rotation_degrees = Vector3(-24, 88, 0) # Light along the arm shows the dents.
	sun.light_energy = 1.25
	sun.light_color = Color(1.0, 0.95, 0.88)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 8.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, -140, 0)
	rim.light_energy = 0.7
	rim.light_color = Color(0.75, 0.85, 1.0)
	add_child(rim)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color(0.13, 0.145, 0.17)
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color(0.55, 0.62, 0.72)
	world.environment.ambient_light_energy = 0.75 if clip != "press" else 0.5
	world.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(world)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(200, 30)
	var gray := StandardMaterial3D.new()
	gray.albedo_color = Color(0.22, 0.23, 0.25)
	ground.material_override = gray
	add_child(ground)

	if show in ["both", "builds"] and people == 0:
		var row := HBoxContainer.new()
		row.set_anchors_preset(Control.PRESET_FULL_RECT)
		row.add_theme_constant_override("separation", 0)
		add_child(row)
		for figure in figures:
			var box := SubViewportContainer.new()
			box.stretch = true
			box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			box.size_flags_vertical = Control.SIZE_EXPAND_FILL
			row.add_child(box)
			var view := SubViewport.new()
			view.msaa_3d = Viewport.MSAA_2X
			view.use_taa = value("taa", "0") == "1"
			view.world_3d = get_viewport().world_3d
			box.add_child(view)
			var eye := Camera3D.new()
			view.add_child(eye)
			figure["eye"] = eye
			var label := Label.new()
			label.text = figure.label
			label.position = Vector2(20, 14)
			label.add_theme_font_size_override("font_size", 28)
			view.add_child(label)
		get_viewport().disable_3d = true
	else:
		add_child(camera)
		camera.make_current()
		figures[0]["eye"] = camera
		get_viewport().use_taa = value("taa", "0") == "1"
		if value("sum", "0") == "1":
			velocity = load("res://velocity.gd").new()
			camera.compositor = Compositor.new()
			camera.compositor.compositor_effects = [velocity]
	place_eyes()
	if args.has("moves"):
		moves = FileAccess.open(args.moves, FileAccess.WRITE)
	if args.has("film"):
		DirAccess.make_dir_recursive_absolute(args.film)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


func place_eyes() -> void:
	var cam := value("cam", "auto")
	var view: Array = VIEWS[("upper" if value("figure", "woman") == "woman_fitted" and clip not in ["rest", "bow", "curl", "squat"] else clip) if cam == "auto" else cam]
	for figure in figures:
		if not figure.has("eye"):
			continue
		var home: Vector3 = figure.home
		if clip == "stop":
			# The camera travels along.
			var hips: Node3D = figure.root.find_children("*", "Skeleton3D", true, false)[0]
			home.z += (hips as Skeleton3D).get_bone_global_pose(0).origin.z
		figure.eye.fov = view[2] * (1.35 if value("show", "both") in ["both", "builds"] else 1.0)
		figure.eye.position = home + view[0]
		figure.eye.look_at(home + view[1])


func _process(delta: float) -> void:
	var step := delta * float(value("speed", "1"))
	if args.has("pause"):
		# The figures stop, the pictures go on.
		waited += delta
		var from := float(args.pause)
		get_tree().paused = waited >= from and waited < from + 1.0
		if get_tree().paused:
			step = 0.0
	time += step
	frame += 1
	for figure in figures:
		var player: AnimationPlayer = figure.player
		if player.current_animation != "" and time < player.current_animation_length:
			player.advance(step)
		if args.has("hop") and time >= float(args.hop) and time - step < float(args.hop):
			figure.home += Vector3(3, 0, 0)
			figure.root.position += Vector3(3, 0, 0)
	place_eyes()
	if frame == 3:
		for figure in figures:
			if figure.flesh:
				var info: Dictionary = figure.flesh.get_info()
				info.erase("limbs")
				print(info)
				if value("limbs", "0") == "1":
					for limb: Dictionary in figure.flesh.get_info().limbs:
						print(limb)
	if velocity and time >= float(value("from", "0")):
		print("%.3f s: %.1f pixels in all, at most %.2f" % [time, velocity.last.x, velocity.last.y])
	if value("say", "0") == "1" and frame % 15 == 0:
		var tensions: Dictionary = figures[-1].flesh.get_muscle_tensions()
		var shapes: Dictionary = figures[-1].flesh.get_muscle_shapes()
		var line := "%.2f s:" % time
		for muscle: String in tensions:
			if muscle.ends_with("_left"):
				line += " %s %.2f %.2f %+.2f," % [muscle.trim_suffix("_left"), tensions[muscle], shapes[muscle].x, shapes[muscle].y]
		print(line)
	if value("awake", "0") == "1" and frame % 6 == 0:
		print("%.2f s: %d fine cells work" % [time, figures[-1].flesh.get_info().touch_cells_awake])
	if moves and frame > 1:
		var flesh: Object = figures[-1].flesh
		var now: PackedVector3Array = flesh.get_saved_moves()
		if frame == 4:
			var at: PackedVector3Array = flesh.get_cage_points()
			moves.store_32(at.size())
			moves.store_buffer(at.to_byte_array())
		if frame >= 4 and now.size() > 0:
			moves.store_buffer(now.to_byte_array())
	if args.has("film"):
		save_picture.call_deferred(time)
	if args.has("seconds") and frame > 30:
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid())
		timed += 1
		if time > float(args.seconds):
			print("%d frames, graphics card %.3f ms, processor %.3f ms, frame %.2f ms, one body on the processor %.3f ms" % [timed, gpu / timed, cpu / timed, 1000.0 / Engine.get_frames_per_second(),
				figures[-1].flesh.get_info().frame_msec if figures[-1].flesh else 0.0])
			get_tree().quit()
	elif time > float(value("to", "4")):
		get_tree().quit()


func save_picture(at: float) -> void:
	await RenderingServer.frame_post_draw
	if at < float(value("from", "0")) or frame % int(value("every", "1")) != 0:
		return
	get_viewport().get_texture().get_image().save_jpg("%s/%04d.jpg" % [args.film, saved], 0.93)
	saved += 1
