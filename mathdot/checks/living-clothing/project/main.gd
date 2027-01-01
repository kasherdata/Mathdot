extends Node3D
## A figure made by this script, in clothes on which plants and bark grow.
##
## show=gown     a robe of leaves and flowers (default)
## show=warrior  bark on a plain suit, and a club that strikes
## show=modeled  a robe whose leaves, flowers and thorns are modeled into it already
## model=FILE    your own clothes, a .glb, with leaves=, petals= and thorns= to name their surfaces, such as leaves=2,4
## cells=N       cuts leaves out of its cards, with N by N of them in a texture
## face=N        turns your own clothes by so many degrees
## gloom=X       how gloomy the wearer is, 0 to 1, from second gloom_at=N until gloom_end=N
## vines=0       leaves the robe as cloth, instead of woven vines
## mood=X        1 pleased, -1 angry, from second mood_at=N on
## move=stand    stand (default), walk, turn, run or stop
## cam=front     front (default), side, back, close, game (from high above)
## grown=N       seconds of growth before the first frame (0 starts bare)
## bare=1        takes the leaves off clothes with modeled leaves first
## wither=N      from second N on, the sap runs out
## water=N       from second N on, it comes back
## sun=X         where the sun stands: degrees around the figure. sun_to=X lets it wander there
## wind=X        wind from the side, in meters per second. gust=N lets it start at second N
## shake=N       the figure shakes itself at second N
## cloth=1       MathdotCloth3D moves the robe, if the engine has it
## set_NAME=X    sets a property of MathdotLivingClothing3D
## fps=N         frames in a second, 60 by default. Start shot.sh with the same FPS=N
## frames=N      frames before the picture, out=FILE saves it
## quick=1       draws only the last frames, for a picture
## film=FOLDER   saves every=N of the last=N frames
## seconds=N     times the frame for so long. people=N figures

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
var sun: DirectionalLight3D
var club: Node3D

const STRIKES := [1.2, 3.6]
const WARNING := 0.45 # Seconds between the start of the swing and the hit.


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


## A leaf cut out of its card, for models that came without their pictures. cells: how many of them the texture coordinates count.
func cut_out(color: Color, cells: Vector2i) -> StandardMaterial3D:
	var picture := Image.create(128, 128, true, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var along := y / 127.0
			var half := 0.48 * sin(PI * pow(1.0 - along, 0.75))
			picture.set_pixel(x, y, Color(1, 1, 1, 1.0 if absf(x / 127.0 - 0.5) < half else 0.0) * Color(1, 1, 1) * (1.0 if absf(x - 64) > 1 else 0.8))
	picture.generate_mipmaps()
	var m := fabric(color)
	m.albedo_texture = ImageTexture.create_from_image(picture)
	m.uv1_scale = Vector3(cells.x, cells.y, 1)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	return m


func fabric(color: Color, both := true) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.85
	m.metallic_specular = 0.35
	if both:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## A round part of the body between two bones.
func limb(to: Builder, names: Array, radii: Array, flat := 1.0, open := false) -> void:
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
			var end_high := not open and part == stops.size() - 2 and step == 8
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


## Leaves, flowers and thorns as somebody would model them: part of the mesh, bound to the same bones as the robe.
func sew_leaves(robe: Builder, mesh: ArrayMesh) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var sewn := [Builder.new(), Builder.new(), Builder.new()]
	var middle := Vector3(0, 0.6, 0)
	for i in 900:
		var kind := 0 if i < 560 else (1 if i < 620 else 2)
		var corner := dice.randi() % (robe.indices.size() / 3) * 3
		var ids := [robe.indices[corner], robe.indices[corner + 1], robe.indices[corner + 2]]
		var a := robe.points[ids[0]]
		var out := (robe.points[ids[2]] - a).cross(robe.points[ids[1]] - a).normalized()
		if out == Vector3.ZERO:
			continue
		var at := a.lerp(robe.points[ids[1]], dice.randf() * 0.5).lerp(robe.points[ids[2]], dice.randf() * 0.5)
		var bind := {}
		for j in 4:
			if robe.weights[ids[0] * 4 + j] > 0.0:
				bind[robe.bones[ids[0] * 4 + j]] = robe.weights[ids[0] * 4 + j]
		var along := (Vector3.DOWN + Vector3(dice.randf_range(-0.7, 0.7), 0, dice.randf_range(-0.7, 0.7))).slide(out).normalized()
		var to: Builder = sewn[kind]
		for part in (10 if kind == 1 else 1):
			var way := along
			var rise := 0.3
			var length := 0.055
			var wide := 0.019
			if kind == 1:
				way = along.rotated(out, part * 2.4)
				rise = 1.5 - part * 0.12
				length = 0.02 + part * 0.0016
				wide = 0.012
			elif kind == 2:
				rise = 0.9
				length = 0.016
				wide = 0.0025
			way = (way + out * rise).normalized()
			var side := way.cross(out).normalized()
			var up := side.cross(way)
			var first := to.points.size()
			for y in 6:
				var t := y / 5.0
				var half: float = wide * ([0.12, 0.75, 1.0, 0.85, 0.5, 0.03][y] if kind < 2 else 1.0 - t * 0.95)
				for x in 3:
					to.add(at + out * 0.004 + way * length * t + side * half * (x - 1.0) + up * (absf(x - 1.0) * half * 0.35 - t * t * length * 0.15), Vector2(x / 2.0, t), 0.0, bind)
			to.grid(first, 3, 6)
	for kind in 3:
		sewn[kind].surface(mesh, fabric([Color(0.16, 0.27, 0.08), Color(0.62, 0.1, 0.17), Color(0.2, 0.08, 0.04)][kind]))


## Your own clothes, to look at how their leaves move. Nothing of them is kept.
func load_clothes(at: Vector3) -> Dictionary:
	var state := GLTFState.new()
	var document := GLTFDocument.new()
	document.append_from_file(args.model, state)
	var clothes: Node3D = document.generate_scene(state)
	add_child(clothes)
	clothes.position = at
	var garment: MeshInstance3D
	for node: MeshInstance3D in clothes.find_children("*", "MeshInstance3D", true, false):
		if garment == null or node.mesh.get_surface_count() > garment.mesh.get_surface_count():
			garment = node
	# A model without textures gets plain colors, so that the kinds can be told apart.
	for i in garment.mesh.get_surface_count():
		var plain := garment.mesh.surface_get_material(i) as StandardMaterial3D
		if plain == null or plain.albedo_texture == null:
			var color := Color(0.12, 0.1, 0.07)
			for kind: String in ["leaves", "petals", "thorns"]:
				if str(i) in value(kind, "").split(","):
					color = {"leaves": Color(0.16, 0.27, 0.08), "petals": Color(0.62, 0.1, 0.17), "thorns": Color(0.25, 0.1, 0.05)}[kind]
			var cells := value("cells", "0")
			var is_card := cells != "0" and (str(i) in value("leaves", "").split(",") or str(i) in value("petals", "").split(","))
			garment.mesh.surface_set_material(i, cut_out(color, Vector2i.ONE * int(cells)) if is_card else fabric(color))
	clothes.rotation_degrees.y = float(value("face", "0"))
	var living := MathdotLivingClothing3D.new()
	living.garment = NodePath("..")
	living.plants = false
	for kind: String in ["leaves", "petals", "thorns"]:
		if args.has(kind):
			var numbers := PackedInt32Array()
			for number in value(kind, "").split(","):
				numbers.append(int(number))
			living.set({"leaves": "leaf_surfaces", "petals": "petal_surfaces", "thorns": "thorn_surfaces"}[kind], numbers)
	for key: String in args:
		if key.begins_with("set_"):
			living.set(key.trim_prefix("set_"), str_to_var(args[key]))
	var figure := {"root": clothes, "at": at, "phase": 0.0, "model": true, "warrior": false}
	if value("living", "1") == "1":
		garment.add_child(living)
		figure["living"] = living
	return figure


func make_figure(at: Vector3) -> Dictionary:
	if args.has("model"):
		return load_clothes(at)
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

	var warrior := value("show", "gown") == "warrior"
	var suit := Builder.new()
	if warrior:
		limb(suit, ["hips", "spine", "chest", "neck"], [0.15, 0.14, 0.165, 0.09], 0.72)
	for side: String in ["l", "r"]:
		limb(suit, ["arm_" + side, "fore_" + side], [0.068, 0.055])
		limb(suit, ["thigh_" + side, "shin_" + side, "foot_" + side], [0.09, 0.065, 0.05])
	# Under a robe of plants the arms are bare, so that nothing there looks like cloth.
	suit.surface(mesh, fabric(Color(0.2, 0.17, 0.15) if warrior else Color(0.62, 0.42, 0.32), false))

	if not warrior:
		var robe := Builder.new()
		# Open at the top. Plants would also grow on a part that ends inside the neck, and come out through the skin.
		limb(robe, ["hips", "spine", "chest", "neck"], [0.155, 0.142, 0.168, 0.075], 0.74, true)
		var first := robe.points.size()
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
		robe.grid(first, AROUND, DOWN, true) # Its outside has to face outward, or the plants grow inside.
		# Not much darker than leaves in the shade, or every gap looks like a hole.
		robe.surface(mesh, fabric(Color(0.23, 0.25, 0.13)))
		if value("show", "gown") == "modeled":
			sew_leaves(robe, mesh)

	var body := MeshInstance3D.new()
	body.name = "Body"
	body.mesh = mesh
	var binds := Skin.new()
	for bone: String in BONES:
		binds.add_bind(BONES.keys().find(bone), Transform3D(Basis(), -rest_of(bone)))
	body.skin = binds
	body.skeleton = NodePath("..")
	skeleton.add_child(body)
	var figure := {"root": skeleton, "at": at, "phase": at.x * 1.3 + at.z * 0.7, "warrior": warrior}
	if value("cloth", "0") == "1" and ClassDB.class_exists("MathdotCloth3D"):
		var cloth: Node3D = ClassDB.instantiate("MathdotCloth3D")
		cloth.name = "Cloth"
		cloth.set("mesh_instance", NodePath("../Body"))
		cloth.set("surface", 2)
		cloth.set("wind", Vector3(float(value("wind", "0")), 0, 0))
		skeleton.add_child(cloth)
	if value("living", "1") == "1":
		var living := MathdotLivingClothing3D.new()
		living.garment = NodePath("..")
		living.surface = 1 if warrior else 2
		if warrior:
			living.plants = false
			living.bark = true
		if value("show", "gown") == "modeled":
			living.plants = false
			living.leaf_surfaces = PackedInt32Array([3])
			living.petal_surfaces = PackedInt32Array([4])
			living.thorn_surfaces = PackedInt32Array([5])
		if value("cloth", "0") == "1":
			living.cloth = NodePath("../../Cloth")
		if value("vines", "1") == "1" and not warrior:
			living.vine_surfaces = PackedInt32Array([2])
		for key: String in args:
			if key.begins_with("set_"):
				living.set(key.trim_prefix("set_"), str_to_var(args[key]))
		body.add_child(living)
		figure["living"] = living
	add_child(skeleton)
	return figure


## How far along a figure is, and how fast it goes.
func way(now: float) -> Dictionary:
	# Every figure starts out standing, so that the cloth starts around the legs and not between them.
	var begin := clampf(now, 0.0, 0.5)
	now -= begin * (1.0 - begin)
	match value("move", "stand"):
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
	if figure.has("model"):
		return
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


	if value("move", "stand") == "stand" and args.has("shake"):
		var since: float = now - float(args.shake)
		if since > 0.0 and since < 0.8:
			s.transform.basis = Basis(Vector3.UP, sin(since * 26.0) * 0.22 * (1.0 - since / 0.8))


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if "=" in a:
			args[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.32, 0.47, 0.68)
	sky.sky_horizon_color = Color(0.68, 0.75, 0.8)
	sky.ground_horizon_color = Color(0.6, 0.62, 0.6)
	sky.ground_bottom_color = Color(0.3, 0.28, 0.24)
	var world := Environment.new()
	world.sky = Sky.new()
	world.sky.sky_material = sky
	world.background_mode = Environment.BG_SKY
	world.ambient_light_energy = 0.8
	world.tonemap_mode = int(value("tone", str(Environment.TONE_MAPPER_AGX))) as Environment.ToneMapper
	world.ssao_enabled = true
	world.ssao_radius = 0.15
	var environment := WorldEnvironment.new()
	environment.environment = world
	add_child(environment)
	sun = DirectionalLight3D.new()
	sun.light_energy = 2.4
	sun.light_color = Color(1, 0.94, 0.84)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 12
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 0.5
	add_child(sun)
	var floor_mesh := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	var tiles := Image.create(64, 64, false, Image.FORMAT_RGB8)
	for y in 64:
		for x in 64:
			tiles.set_pixel(x, y, Color(0.44, 0.42, 0.38) if x > 1 and y > 1 else Color(0.26, 0.25, 0.23))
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
		figures.append(make_figure(Vector3((i % row - (row - 1) / 2.0) * 1.3, 0, -floorf(i / float(row)) * 1.3)))
	if value("show", "gown") == "warrior":
		make_club()
	place(0.0)
	var camera := Camera3D.new()
	add_child(camera)
	camera.current = true
	look(camera, figures[0].root.position)
	for f in figures:
		if f.has("living"):
			if value("bare", "0") == "1":
				f.living.restart()
			f.living.grow(float(value("grown", "40")))

	var frames := int(value("frames", "60"))
	var last := int(value("last", "60"))
	var every := int(value("every", "1"))
	var rate := float(value("fps", "60"))
	for i in (0 if DisplayServer.get_name() == "headless" else frames):
		place(i / rate)
		if value("quick", "0") == "1" and i < frames - 4: # For one picture: live through the time without drawing it.
			look(camera, figures[0].root.position)
			for f in figures:
				if f.has("living"):
					f.living.advance(1.0 / rate)
			continue
		look(camera, figures[0].root.position)
		await RenderingServer.frame_post_draw
		if args.has("film") and i >= frames - last and (i - (frames - last)) % every == 0:
			get_viewport().get_texture().get_image().save_png("%s/%04d.png" % [args.film, (i - (frames - last)) / every])
		if args.has("report") and i % int(args.report) == 0 and figures[0].has("living"):
			var living: Node = figures[0].living
			print("%5.2f s: %d leaves, %d flowers, sap %.2f, covered %.2f, leaves toward the sun %.3f, %.2f ms" % [time, living.get_leaf_count(), living.get_flower_count(), living.sap, living.get_coverage(), living.get_sun_alignment(), living.get_frame_time()])
	if args.has("out"):
		get_viewport().get_texture().get_image().save_png(args.out)
	if args.has("seconds"):
		await measure(float(args.seconds))
	get_tree().quit()


## Everything as it is at this second.
func place(now: float) -> void:
	var before := time if now > 0.0 else -1.0
	time = now
	for f in figures:
		pose(f)
	var around := float(value("sun", "35"))
	if args.has("sun_to"):
		around = lerpf(around, float(args.sun_to), smoothstep(0.5, 3.0, now))
	sun.rotation_degrees = Vector3(-float(value("sun_height", "42")), around, 0)
	for f in figures:
		if not f.has("living"):
			continue
		var living: Node = f.living
		living.wind = Vector3(float(value("wind", "0")) * smoothstep(0.0, 0.5, now - float(value("gust", "-9"))), 0, 0)
		if args.has("wither") and before < float(args.wither) and now >= float(args.wither):
			living.sap_rate = -0.35
		if args.has("water") and before < float(args.water) and now >= float(args.water):
			living.sap_rate = 0.5
		if args.has("gloom") and before < float(value("gloom_at", "0")) and now >= float(value("gloom_at", "0")):
			living.gloom = float(args.gloom)
		if args.has("gloom_end") and before < float(args.gloom_end) and now >= float(args.gloom_end):
			living.gloom = 0.0
		if args.has("shake") and before < float(args.shake) and now >= float(args.shake):
			living.shake(0.6)
		if args.has("mood") and before < float(value("mood_at", "0")) and now >= float(value("mood_at", "0")):
			living.joy = maxf(float(args.mood), 0.0)
			living.guard = maxf(-float(args.mood), 0.0)
		if f.warrior:
			for strike: float in STRIKES:
				if before < strike - WARNING and now >= strike - WARNING:
					living.brace(club_hits(f, strike), WARNING)
				if before < strike and now >= strike:
					print("The bark took %.2f of the hit at %.2f s." % [living.hit(club_hits(f, strike), 1.0), now])
	if club:
		var nearest := 9.0
		for strike: float in STRIKES:
			if absf(now - strike) < absf(nearest):
				nearest = now - strike
		# Raised slowly, down fast, and thrown back by the bark.
		var angle := -1.9
		if nearest > -WARNING - 0.6 and nearest <= -0.14:
			angle = -1.9 - 0.35 * smoothstep(-WARNING - 0.6, -0.2, nearest)
		elif nearest > -0.14 and nearest <= 0.0:
			angle = lerpf(-2.25, 0.0, pow((nearest + 0.14) / 0.14, 1.6))
		elif nearest > 0.0 and nearest < 0.9:
			angle = -1.9 * smoothstep(0.0, 0.9, nearest) - 0.3 * sin(minf(nearest * 6.0, PI))
		var side := -1.0 if now < (STRIKES[0] + STRIKES[1]) * 0.5 else 1.0
		var at := club_hits(figures[0], STRIKES[0] if side < 0.0 else STRIKES[1])
		club.transform = Transform3D(Basis(Vector3.UP, -0.9 if side < 0.0 else 0.6), at) * Transform3D(Basis(), Vector3(0, -0.15, 1.05)) * Transform3D(Basis(Vector3.RIGHT, angle), Vector3.ZERO)


func club_hits(figure: Dictionary, strike: float) -> Vector3:
	var s: Skeleton3D = figure.root
	if strike == STRIKES[0]:
		return s.global_transform * (s.get_bone_global_pose(2) * Vector3(-0.09, 0.02, 0.12))
	return s.global_transform * (s.get_bone_global_pose(2) * Vector3(0.1, -0.12, 0.11))


func make_club() -> void:
	club = Node3D.new()
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.3, 0.3, 0.33)
	material.metallic = 0.9
	material.roughness = 0.4
	for part: Array in [[0.018, 0.018, 1.0, 0.5], [0.05, 0.04, 0.3, 0.98]]:
		var cylinder := CylinderMesh.new()
		cylinder.top_radius = part[0]
		cylinder.bottom_radius = part[1]
		cylinder.height = part[2]
		cylinder.material = material
		var piece := MeshInstance3D.new()
		piece.mesh = cylinder
		piece.transform = Transform3D(Basis(Vector3.RIGHT, -PI / 2), Vector3(0, 0, -part[3]))
		club.add_child(piece)
	add_child(club)


func look(camera: Camera3D, at: Vector3) -> void:
	var kind := value("cam", "front")
	var from: Vector3 = {
		"front": Vector3(-0.9, 1.35, 3.0), "side": Vector3(3.1, 1.2, 0.4), "back": Vector3(1.4, 1.5, -2.7), "close": Vector3(-0.35, 1.3, 1.15), "game": Vector3(5.0, 10.0, 9.0), "chest": Vector3(-0.75, 1.5, 1.7), "neck": Vector3(-0.2, 1.6, 0.9),
	}[kind]
	camera.fov = {"game": 20.0, "close": 32.0, "chest": 34.0, "neck": 26.0}.get(kind, 38.0)
	var to: Vector3 = {"close": Vector3(0, 0.98, 0), "chest": Vector3(0, 1.17, 0), "neck": Vector3(0, 1.42, 0)}.get(kind, Vector3(0, 0.86, 0))
	camera.look_at_from_position(at + from, at + to, Vector3.UP)


## Prints the middle times of a frame.
func measure(seconds: float) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var gpu: Array[float] = []
	var living: Array[float] = []
	var start := Time.get_ticks_msec()
	while Time.get_ticks_msec() < start + int((seconds + 1.0) * 1000.0):
		place(time + 1.0 / 60.0)
		if DisplayServer.get_name() == "headless": # Nothing is drawn, so only the processor's part is timed.
			await get_tree().process_frame
			RenderingServer.emit_signal("frame_pre_draw")
		else:
			look(get_viewport().get_camera_3d(), figures[0].root.position)
			await RenderingServer.frame_post_draw
		if Time.get_ticks_msec() < start + 1000:
			continue
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(view))
		var sum := 0.0
		for f in figures:
			if f.has("living"):
				sum += f.living.get_frame_time()
		living.append(sum)
	gpu.sort()
	living.sort()
	print("GPU ms per frame: %.3f, living clothes on the processor: %.3f ms (middle of %d frames), %d figures" % [gpu[gpu.size() / 2], living[living.size() / 2], gpu.size(), figures.size()])
