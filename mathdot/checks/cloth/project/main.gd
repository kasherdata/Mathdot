extends Node3D
## A figure made by this script, with a cape and a long robe, that walks, turns and stops.
##
## mode=bones    the cape and robe only follow the bones, as Godot draws them
## mode=cloth    MathdotCloth3D moves them
## frames=N      frames before the picture (60 are a second), out=FILE saves it
## move=walk     walk (default), stand, turn, run or stop
## cam=back      back (default), side, front, game (from high above, as in an action RPG)
## people=N      this many figures, for timing
## watch=N      which figure to look at
## phase=X      where in a step the first figure starts, 0 to 6.28
## wind=X        wind from the side, in meters per second
## film=FOLDER   saves the last frames, every=N of them, last=N
## check=1       prints how far the cloth stretched and how deep it was in the body
## seconds=N     times the frame for so long
## times=1       with that, also how long one figure's cloth takes next to the frame

const HIP := 0.98
const BONES := {
	"hips": ["", Vector3(0, HIP, 0)],
	"spine": ["hips", Vector3(0, 0.14, 0)],
	"chest": ["spine", Vector3(0, 0.18, 0)],
	"neck": ["chest", Vector3(0, 0.22, 0)],
	"head": ["neck", Vector3(0, 0.09, 0.01)],
	"arm_l": ["chest", Vector3(0.19, 0.16, 0)],
	"fore_l": ["arm_l", Vector3(0.06, -0.29, 0)],
	"hand_l": ["fore_l", Vector3(0.02, -0.26, 0.02)],
	"arm_r": ["chest", Vector3(-0.19, 0.16, 0)],
	"fore_r": ["arm_r", Vector3(-0.06, -0.29, 0)],
	"hand_r": ["fore_r", Vector3(-0.02, -0.26, 0.02)],
	"thigh_l": ["hips", Vector3(0.1, -0.05, 0)],
	"shin_l": ["thigh_l", Vector3(0, -0.44, 0.01)],
	"foot_l": ["shin_l", Vector3(0, -0.42, -0.02)],
	"thigh_r": ["hips", Vector3(-0.1, -0.05, 0)],
	"shin_r": ["thigh_r", Vector3(0, -0.44, 0.01)],
	"foot_r": ["shin_r", Vector3(0, -0.42, -0.02)],
}

var args := {}
var figures: Array[Dictionary] = []
var time := 0.0


func value(key: String, otherwise: String) -> String:
	return args.get(key, otherwise)


func rest_of(bone: String) -> Vector3:
	var at := Vector3.ZERO
	while bone != "":
		at += BONES[bone][1]
		bone = BONES[bone][0]
	return at


class Builder:
	var points := PackedVector3Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var indices := PackedInt32Array()

	func add(at: Vector3, uv: Vector2, loose: float, bind: Dictionary) -> void:
		points.append(at)
		uvs.append(uv)
		colors.append(Color(loose, 0, 0))
		var sum := 0.0
		for w: float in bind.values():
			sum += w
		var keys := bind.keys()
		for i in 4:
			bones.append(keys[i] if i < keys.size() else 0)
			weights.append(bind[keys[i]] / sum if i < keys.size() else 0.0)

	## A grid of points that were added row by row.
	func grid(from: int, columns: int, rows: int, flip := false) -> void:
		for y in rows - 1:
			for x in columns - 1:
				var a := from + y * columns + x
				var quad := [a, a + 1, a + columns, a + 1, a + columns + 1, a + columns]
				if flip:
					quad.reverse()
				indices.append_array(quad)

	func surface(mesh: ArrayMesh, material: Material) -> void:
		var tool := SurfaceTool.new()
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_BONES] = bones
		arrays[Mesh.ARRAY_WEIGHTS] = weights
		arrays[Mesh.ARRAY_INDEX] = indices
		tool.create_from_arrays(arrays)
		tool.generate_normals()
		tool.generate_tangents()
		tool.commit(mesh)
		mesh.surface_set_material(mesh.get_surface_count() - 1, material)


func fabric(color: Color, both := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.85
	m.metallic_specular = 0.35
	if both:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## A round part of the body between two bones.
func limb(to: Builder, names: Array, radii: Array, flat := 1.0) -> void:
	var ids := names.map(func(n: String) -> int: return BONES.keys().find(n))
	var stops := names.map(rest_of)
	var from := to.points.size()
	var rows := 0
	for part in stops.size() - 1:
		for step in 9:
			if step == 0 and part > 0:
				continue
			var t := step / 8.0
			var end_low := part == 0 and step == 0
			var end_high := part == stops.size() - 2 and step == 8
			var at: Vector3 = stops[part].lerp(stops[part + 1], t)
			var radius := lerpf(radii[part], radii[part + 1], t)
			for cap in (4 if end_low or end_high else 1):
				var r := radius
				var push := 0.0
				if end_low or end_high:
					var angle := cap / 3.0 * PI / 2 if end_low else (3 - cap) / 3.0 * PI / 2
					r = radius * maxf(sin(angle), 0.02)
					push = radius * cos(angle) * (-1.0 if end_low else 1.0)
				var axis: Vector3 = (stops[part + 1] - stops[part]).normalized()
				var side := axis.cross(Vector3.BACK).normalized()
				var front := side.cross(axis)
				for i in 25:
					var turn := i / 24.0 * TAU
					var near_joint := clampf((t - 0.75) * 2.0, 0.0, 0.5) if part < stops.size() - 2 else 0.0
					var bind := {ids[part]: 1.0 - near_joint}
					if near_joint > 0.0:
						bind[ids[part + 1]] = near_joint
					to.add(at + axis * push + (side * cos(turn) + front * sin(turn) * flat) * r, Vector2(i / 24.0, 0), 0.0, bind)
				rows += 1
	to.grid(from, 25, rows)


func make_figure(at: Vector3) -> Dictionary:
	var skeleton := Skeleton3D.new()
	for bone: String in BONES:
		var i := skeleton.add_bone(bone)
		if BONES[bone][0] != "":
			skeleton.set_bone_parent(i, skeleton.find_bone(BONES[bone][0]))
		skeleton.set_bone_rest(i, Transform3D(Basis(), BONES[bone][1]))
	skeleton.reset_bone_poses()

	var mesh := ArrayMesh.new()
	var skin := Builder.new()
	limb(skin, ["neck", "head"], [0.055, 0.06])
	var head := rest_of("head") + Vector3(0, 0.11, 0.01)
	var from := skin.points.size()
	for y in 17:
		for x in 25:
			var up := (y / 16.0 - 0.5) * PI
			var turn := x / 24.0 * TAU
			skin.add(head + Vector3(cos(up) * cos(turn) * 0.085, sin(up) * 0.12, cos(up) * sin(turn) * 0.1), Vector2.ZERO, 0.0, {BONES.keys().find("head"): 1.0})
	skin.grid(from, 25, 17, true)
	for side: String in ["l", "r"]:
		limb(skin, ["fore_" + side, "hand_" + side], [0.045, 0.034])
	skin.surface(mesh, fabric(Color(0.62, 0.42, 0.32), false))

	var clothes := Builder.new()
	limb(clothes, ["hips", "spine", "chest", "neck"], [0.15, 0.14, 0.165, 0.09], 0.72)
	for side: String in ["l", "r"]:
		limb(clothes, ["arm_" + side, "fore_" + side], [0.068, 0.055])
		limb(clothes, ["thigh_" + side, "shin_" + side, "foot_" + side], [0.09, 0.065, 0.05])
	clothes.surface(mesh, fabric(Color(0.2, 0.17, 0.15), false))

	# The skirt of the robe: held at the belt, with folds.
	var robe := Builder.new()
	const AROUND := 73
	const DOWN := 34
	for y in DOWN:
		var t := y / (DOWN - 1.0)
		for x in AROUND:
			var turn := x / (AROUND - 1.0) * TAU
			var r := lerpf(0.165, 0.33, pow(t, 0.8)) + sin(turn * 11.0) * 0.022 * t
			var p := Vector3(cos(turn) * r, lerpf(1.06, 0.07, t), sin(turn) * r * lerpf(0.76, 0.95, t))
			# As automatic rigging does it: the skirt follows the legs under it.
			var left := smoothstep(-0.09, 0.09, p.x)
			var low := smoothstep(1.0, 0.8, p.y)
			var knee := smoothstep(0.55, 0.42, p.y)
			var bind := {0: 1.0}
			if low > 0.0:
				bind = {11: left * (1.0 - knee) * low, 12: left * knee * low, 14: (1.0 - left) * (1.0 - knee) * low, 15: (1.0 - left) * knee * low}
				if low < 1.0:
					var weakest: int = 11
					for key: int in bind:
						if bind[key] < bind[weakest]:
							weakest = key
					bind.erase(weakest)
					bind[0] = 1.0 - low
			robe.add(p, Vector2(turn, t), clampf((t - 0.06) / 0.25, 0.0, 1.0), bind)
	robe.grid(0, AROUND, DOWN)
	robe.surface(mesh, fabric(Color(0.36, 0.055, 0.04)))

	# The cape: held over the shoulders.
	var cape := Builder.new()
	const ACROSS := 41
	const LONG := 48
	for y in LONG:
		var t := y / (LONG - 1.0)
		for x in ACROSS:
			var s := x / (ACROSS - 1.0) * 2.0 - 1.0
			var bend := s * lerpf(1.35, 1.05, t)
			var wide := lerpf(0.21, 0.46, pow(t, 0.7))
			var fold := sin(s * 16.0) * 0.022 * smoothstep(0.08, 0.5, t)
			var p := Vector3(sin(bend) * wide, lerpf(1.52, 0.2, t) - absf(s) * absf(s) * 0.05 * (1.0 - t), -cos(bend) * (lerpf(0.14, 0.44, pow(t, 0.8)) + fold))
			cape.add(p, Vector2(s, t), clampf((t - 0.05) / 0.22, 0.0, 1.0), {2: 1.0})
	cape.grid(0, ACROSS, LONG)
	cape.surface(mesh, fabric(Color(0.05, 0.11, 0.2)))

	var body := MeshInstance3D.new()
	body.name = "Body"
	body.mesh = mesh
	var binds := Skin.new()
	for bone: String in BONES:
		binds.add_bind(BONES.keys().find(bone), Transform3D(Basis(), -rest_of(bone)))
	body.skin = binds
	body.skeleton = NodePath("..")
	skeleton.add_child(body)
	var figure := {"root": skeleton, "at": at, "phase": at.x * 1.3 + at.z * 0.7 + float(value("phase", "0"))}
	if value("mode", "cloth") == "cloth" and ClassDB.class_exists("MathdotCloth3D"):
		var cloth: Node3D = ClassDB.instantiate("MathdotCloth3D")
		cloth.set("mesh_instance", NodePath("../Body"))
		cloth.set("wind", Vector3(float(value("wind", "0")), 0, 0))
		for key: String in args:
			if key.begins_with("cloth_"):
				cloth.set(key.trim_prefix("cloth_"), str_to_var(args[key]))
		skeleton.add_child(cloth)
		figure["cloth"] = cloth
	add_child(skeleton)
	return figure


## How far along a figure is, and how fast it goes.
func way(now: float) -> Dictionary:
	# Every figure starts out standing, so that the cloth starts around the legs and not between them.
	var begin := clampf(now, 0.0, 0.5)
	now -= begin * (1.0 - begin)
	match value("move", "walk"):
		"stand":
			return {"x": 0.0, "speed": 0.0, "turn": 0.0}
		"run":
			return {"x": 4.0 * now, "speed": 4.0, "turn": 0.0}
		"turn": # Walks, and turns around in a third of a second, every two seconds.
			var half := floorf(now / 2.0)
			return {"x": 0.0, "speed": 1.6, "turn": PI * (half + smoothstep(0.0, 0.33, now - half * 2.0))}
		"stop": # Walks for two seconds and stops.
			return {"x": 1.6 * minf(now, 2.0), "speed": 1.6 * (1.0 - smoothstep(1.8, 2.1, now)), "turn": 0.0}
	return {"x": 1.6 * now, "speed": 1.6, "turn": 0.0}


func pose(figure: Dictionary) -> void:
	var s: Skeleton3D = figure.root
	var now: float = time
	var go := way(now)
	var fast: float = clampf(go.speed / 4.0, 0.0, 1.0)
	var size: float = go.speed / 1.6 if go.speed < 1.6 else lerpf(1.0, 1.4, fast)
	size *= smoothstep(0.0, 0.6, now)
	var step: float = sin(now * lerpf(6.0, 10.0, fast) + figure.phase)
	var other: float = cos(now * lerpf(6.0, 10.0, fast) + figure.phase)
	s.transform = Transform3D(Basis(Vector3.UP, go.turn), figure.at + Vector3(0, 0, go.x))
	var turns := {
		"thigh_l": Vector3(-step * 0.42 * size, 0, 0),
		"thigh_r": Vector3(step * 0.42 * size, 0, 0),
		"shin_l": Vector3(maxf(0.08, other * 0.9) * size, 0, 0),
		"shin_r": Vector3(maxf(0.08, -other * 0.9) * size, 0, 0),
		"arm_l": Vector3(step * 0.35 * size, 0, 0.1),
		"arm_r": Vector3(-step * 0.35 * size, 0, -0.1),
		"fore_l": Vector3(-0.25 - fast, 0, 0),
		"fore_r": Vector3(-0.25 - fast, 0, 0),
		"hips": Vector3(0, step * 0.08 * size, 0),
		"chest": Vector3(0.03 + fast * 0.15, -step * 0.14 * size, 0),
	}
	for bone: String in turns:
		s.set_bone_pose_rotation(s.find_bone(bone), Quaternion.from_euler(turns[bone]))
	s.set_bone_pose_position(0, Vector3(0, HIP - 0.03 * size + absf(other) * 0.035 * size, 0))


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			args[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color(0.42, 0.45, 0.5)
	world.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.ambient_light_color = Color(0.62, 0.7, 0.85)
	world.ambient_light_energy = 0.55
	world.tonemap_mode = Environment.TONE_MAPPER_AGX
	world.ssao_enabled = true
	var environment := WorldEnvironment.new()
	environment.environment = world
	add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -140 if value("cam", "back") != "front" else 35, 0)
	sun.light_energy = 1.9
	sun.light_color = Color(1, 0.94, 0.84)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 25
	add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	var tiles := Image.create(64, 64, false, Image.FORMAT_RGB8)
	for y in 64:
		for x in 64:
			tiles.set_pixel(x, y, Color(0.3, 0.29, 0.27) if x > 1 and y > 1 else Color(0.16, 0.155, 0.15))
	tiles.generate_mipmaps()
	var ground := StandardMaterial3D.new()
	ground.albedo_texture = ImageTexture.create_from_image(tiles)
	ground.uv1_scale = Vector3(400, 400, 1)
	ground.roughness = 0.9
	plane.material = ground
	floor_mesh.mesh = plane
	add_child(floor_mesh)

	var people := int(value("people", "1"))
	var row := ceili(sqrt(float(people)))
	for i in people:
		figures.append(make_figure(Vector3(float(value("shift", "0")) + (i % row - (row - 1) / 2.0) * 1.7, 0, -floorf(i / float(row)) * 1.7)))
	for f in figures:
		pose(f)
	var camera := Camera3D.new()
	add_child(camera)
	camera.current = true

	var frames := int(value("frames", "120"))
	var last := int(value("last", "60"))
	var every := int(value("every", "1"))
	for i in frames:
		time = i / 60.0
		for f in figures:
			pose(f)
		look(camera, figures[int(value("watch", "0"))].root.position)
		await RenderingServer.frame_post_draw
		if args.has("film") and i >= frames - last and (i - (frames - last)) % every == 0:
			get_viewport().get_texture().get_image().save_png("%s/%03d.png" % [args.film, (i - (frames - last)) / every])
		if args.has("check"):
			check(i)
	if args.has("out"):
		get_viewport().get_texture().get_image().save_png(args.out)
	if args.has("seconds"):
		await measure(float(args.seconds))
	get_tree().quit()


func look(camera: Camera3D, at: Vector3) -> void:
	var from: Vector3 = {
		"back": Vector3(1.4, 1.5, -2.7), "side": Vector3(3.1, 1.2, 0.0), "front": Vector3(-1.2, 1.4, 2.8), "game": Vector3(5.0, 10.0, -9.0),
	}[value("cam", "back")]
	camera.fov = 40 if value("cam", "back") != "game" else 20
	camera.look_at_from_position(at + from, at + Vector3(0, 0.85, 0))


## The body as the script made it, against the points of the cloth.
func check(frame: int) -> void:
	if not figures[0].has("cloth"):
		return
	var points: PackedVector3Array = figures[0].cloth.call("get_points")
	var s: Skeleton3D = figures[0].root
	var deepest := 0.0
	var inside := 0
	var lowest := 9.0
	for part: Array in [["thigh_l", "shin_l", 0.075], ["shin_l", "foot_l", 0.05], ["thigh_r", "shin_r", 0.075], ["shin_r", "foot_r", 0.05]]:
		var a := s.global_transform * s.get_bone_global_pose(s.find_bone(part[0])).origin
		var b := s.global_transform * s.get_bone_global_pose(s.find_bone(part[1])).origin
		for p in points:
			var deep: float = part[2] - p.distance_to(Geometry3D.get_closest_point_to_segment(p, a, b))
			if deep > 0.0:
				inside += 1
				deepest = maxf(deepest, deep)
	for p in points:
		lowest = minf(lowest, p.y)
	print("check frame %d: %d points, %d in the legs, deepest %.1f mm, lowest %.2f m" % [frame, points.size(), inside, deepest * 1000.0, lowest])


## Prints the middle times of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var gpu: Array[float] = []
	var cpu: Array[float] = []
	var times := args.has("times")
	var cloth: Array[float] = []
	var waits: Array[float] = []
	var end := Time.get_ticks_msec() + int((seconds + 1.0) * 1000.0)
	var camera := get_viewport().get_camera_3d()
	while Time.get_ticks_msec() < end:
		time += 1.0 / 60.0
		for f in figures:
			pose(f)
		look(camera, figures[int(value("watch", "0"))].root.position)
		await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() > end - int(seconds * 1000.0):
			gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
			cpu.append(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0)
			if figures[0].has("cloth") and figures[0].cloth.has_method("get_simulation_time"):
				var wait := 0.0
				for f in figures:
					wait += f.cloth.call("get_frame_time")
				waits.append(wait)
				if times:
					cloth.append(figures[0].cloth.call("get_simulation_time")) # Waits until it is done.
	if not waits.is_empty():
		waits.sort()
		print("Cloth of all figures, what the frame waits for: %.3f ms" % waits[waits.size() / 2])
	if not cloth.is_empty():
		cloth.sort()
		print("Cloth of one figure, next to the frame: %.3f ms, %d points move the %d of the mesh" % [cloth[cloth.size() / 2], figures[0].cloth.call("get_simulated_point_count"), figures[0].cloth.call("get_point_count")])
	gpu.sort()
	cpu.sort()
	print("GPU ms per frame: %.3f, CPU ms: %.3f (middle of %d frames), mode %s, %d figures" % [gpu[gpu.size() / 2], cpu[cpu.size() / 2], gpu.size(), value("mode", "cloth"), figures.size()])
