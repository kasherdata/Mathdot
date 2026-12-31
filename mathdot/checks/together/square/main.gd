extends Node3D
## A square by the sea after rain, late in the day: one place that shows all of Mathdot's new
## picture features. Keys, each with what plain Godot does first:
##   sky=godot|atmo  water=plain|new  fire=cards|new  relief=0|1  leaves=0|1  look=0|1  ssao=1|0
##   cam=eye|game|sea (low over the water, toward the lamps)    night=0|1    sdfgi=1|0        out=x.png frames=40 (one picture, then quit)
##   mirror=1|0      the new water's own reflections
##   cloth=0|1       the hero's cape and robe: only on bones, or moving
##   walk=0|1        the hero runs in a circle and swings a sword, and the game camera goes along
## Reflections, bounced light, lamp shadows, haze and motion blur are project settings, see run.py.
## It borrows its parts from the other checks; run.py puts them next to this file.

const Kit = preload("res://kit.gd")
const Fire = preload("res://fire_kit.gd")
const CAMS := {
	"eye": [Vector3(-1.5, 3.3, 12.6), Vector3(1.0, 1.5, 0.0), 52.0],
	"sea": [Vector3(19.0, 0.9, 12.5), Vector3(6.6, 0.9, 0.0), 45.0],
	"game": [Vector3(9.5, 13.0, 11.5), Vector3(0.0, 0.0, 0.3), 40.0],
}

var a := { "sky": "godot", "water": "plain", "fire": "cards", "relief": "0", "leaves": "0", "look": "0", "ssao": "1", "sdfgi": "1", "cam": "eye", "night": "0", "mirror": "1", "cloth": "0", "walk": "0", "clouds": "1500,0" }

var cast: Node3D # The cloth check's script, which makes the hero.
var hero: Dictionary
var sword := Node3D.new()
var camera := Camera3D.new()
var frame := 0


## A test place's script as a box of tools: it never enters the tree, so its _ready() doesn't run.
func borrow(file: String, keys: Dictionary) -> Node3D:
	var node: Node3D = load(file).new()
	node.a = keys
	return node


func take(from: Node3D) -> void:
	for child in from.get_children():
		from.remove_child(child)
		add_child(child)


func plain(color: Color, rough: float, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	m.metallic = metal
	return m


func glow(color: Color, energy: float) -> StandardMaterial3D:
	var m := plain(Color.BLACK, 0.8)
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	return m


func house(stones: Node3D, wall: Material, height_map: Image, corner: Vector3, right: Vector3, tall: float, deep: Vector3) -> void:
	var up := Vector3(0, tall, 0)
	stones.sheet(corner - Vector3(0, 0.1, 0), right, up, wall, height_map, 3.0)
	stones.sheet(corner + right - Vector3(0, 0.1, 0), deep, up, wall, height_map, 3.0)
	stones.sheet(corner + deep - Vector3(0, 0.1, 0), -deep, up, wall, height_map, 3.0)
	# A solid core, for shadows and for the light that bounces.
	var middle := corner + right * 0.5 + deep * 0.5 + up * 0.5
	var size := (right.abs() + deep.abs()) - Vector3(0.2, 0, 0.2) + up
	Kit.box(self, plain(Color(0.4, 0.36, 0.3), 0.9), middle, size)
	var roof := Kit.add(self, Kit.roof(Vector3(deep.length() + 0.9, 2.3, right.length() + 0.7)), roof_tiles(), Transform3D(Basis(Vector3.UP, atan2(right.x, right.z)), corner + right * 0.5 + deep * 0.5 + up + Vector3(0, 1.0, 0)))
	roof.name = "roof"
	var out := right.cross(up).normalized()
	var wood := plain(Color(0.2, 0.12, 0.07), 0.6)
	var count := int(right.length() / 2.6)
	for floor_ in int(tall / 2.6):
		for i in count:
			var at := corner + right * ((i + 0.5) / count) + Vector3(0, 1.6 + floor_ * 2.6, 0)
			var turn := atan2(out.x, out.z)
			Kit.box(self, wood, at, Vector3(1.0, 1.35, 0.16), turn)
			var lit := (i + floor_) % 2 == 0
			Kit.box(self, glow(Color(1.0, 0.62, 0.3), 2.2) if lit else plain(Color(0.03, 0.035, 0.045), 0.08), at + out * 0.05, Vector3(0.76, 1.1, 0.1), turn)


var tiles: StandardMaterial3D
func roof_tiles() -> StandardMaterial3D:
	if tiles == null:
		tiles = Kit.material(Kit.noise_texture(0.04, Color(0.4, 0.15, 0.09), Color(0.7, 0.3, 0.19), FastNoiseLite.TYPE_CELLULAR, 5, 1.2), 1.6)
	return tiles


## One sixtieth of a second further.
func act() -> void:
	var now := frame / 60.0
	frame += 1
	var turn := PI
	if a.walk == "1":
		# 4 meters per second around the middle of the square.
		var way := now * 1.6
		hero.at = Vector3(sin(way) * 2.5, 0, 6.2 + cos(way) * 2.5)
		turn = way + PI / 2
		sword.rotation = Vector3(0, 0.9 - 2.6 * smoothstep(0.0, 0.15, fposmod(now, 0.6)) + 2.6 * smoothstep(0.35, 0.6, fposmod(now, 0.6)), 0)
	cast.time = now
	cast.pose(hero)
	hero.root.transform = Transform3D(Basis(Vector3.UP, turn), hero.at)
	if a.walk == "1" and a.cam == "game":
		camera.look_at_from_position(hero.at + CAMS.game[0] - CAMS.game[1], hero.at)


func _ready() -> void:
	for s in OS.get_cmdline_user_args():
		var kv := s.split("=", true, 1)
		a[kv[0]] = kv[1]

	# --- Light ---
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-17, 128, 0)
	sun.light_energy = 3.0
	sun.shadow_enabled = true
	sun.light_angular_distance = 0.53
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	if a.sky == "atmo":
		var air: Material = ClassDB.instantiate("AtmosphereSkyMaterial")
		air.set("cloud_coverage", 0.4)
		var from: PackedStringArray = a.clouds.split(",")
		air.set("cloud_offset", Vector2(float(from[0]), float(from[1]))) # The sun shines between them.
		air.set("cloud_wind", Vector2.ZERO)
		env.sky.sky_material = air
	else:
		env.sky.sky_material = ProceduralSkyMaterial.new()
		sun.light_color = Color(1.0, 0.8, 0.6)
	if a.night == "1":
		sun.visible = false
		env.background_energy_multiplier = 0.03
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	env.ssao_enabled = a.ssao == "1" # The detailed bounced light makes these shadows by itself.
	env.sdfgi_enabled = a.sdfgi == "1"
	env.ssr_enabled = true
	if a.look == "1":
		env.set("mathdot_look", 2) # Film, for this Environment.
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)

	# --- Ground and houses ---
	var stones := borrow("res://relief.gd", { "mode": "relief" if a.relief == "1" else "flat", "cache": a.get("cache", "user:/") })
	var floor_maps: Array[Image] = stones.stone(11, 4.0, Color(0.5, 0.46, 0.41))
	var wall_maps: Array[Image] = stones.stone(7, 3.0, Color(0.66, 0.59, 0.49))
	var paving: StandardMaterial3D = stones.material(floor_maps, 4.0)
	paving.roughness = 0.55 # Still damp.
	var wall: StandardMaterial3D = stones.material(wall_maps, 3.0)
	stones.sheet(Vector3(-16, 0, 14), Vector3(24, 0, 0), Vector3(0, 0, -30), paving, floor_maps[2], 4.0)
	stones.sheet(Vector3(8, -4, 14), Vector3(0, 0, -30), Vector3(0, 4, 0), wall, wall_maps[2], 3.0)
	house(stones, wall, wall_maps[2], Vector3(-9.5, 0, 9), Vector3(0, 0, -11), 5.4, Vector3(-6, 0, 0))
	house(stones, wall, wall_maps[2], Vector3(-8.5, 0, -7.5), Vector3(9, 0, 0), 6.0, Vector3(0, 0, -7))
	take(stones)
	Kit.box(self, plain(Color(0.4, 0.37, 0.33), 0.9), Vector3(-4, -2.2, -1), Vector3(23.6, 4.2, 29.6))
	Kit.box(self, Kit.material(Kit.noise_texture(0.02, Color(0.3, 0.29, 0.27), Color(0.6, 0.57, 0.52), FastNoiseLite.TYPE_CELLULAR, 4, 1.5), 3.2), Vector3(7.75, 0.12, -1), Vector3(0.5, 0.3, 30))

	# Puddles. Between stones with real depth the water stands in the joints.
	var puddle := plain(Color(0.03, 0.03, 0.03), 0.03)
	for p: Array in [[Vector3(2.6, 0, 6.4), 1.7], [Vector3(-3.4, 0, 5.0), 1.3], [Vector3(4.4, 0, 0.2), 1.5]]:
		var disc := CylinderMesh.new()
		disc.top_radius = p[1]
		disc.bottom_radius = p[1]
		disc.height = 0.004
		Kit.add(self, disc, puddle, Transform3D(Basis.from_scale(Vector3(1.0, 1.0, 0.75)), p[0] + Vector3(0, -0.012 if a.relief == "1" else 0.003, 0)))

	# --- Sea, with hills on the other side ---
	var far_shore := func(x: float, z: float) -> float:
		return 22.0 * smoothstep(120.0, 230.0, Vector2(x - 60.0, z + 10.0).length()) * (0.6 + 0.4 * sin(x * 0.021 + 1.0) * cos(z * 0.027)) - 7.0
	Kit.add(self, Kit.land(far_shore, Rect2(-240, -320, 640, 600), 120), plain(Color(0.2, 0.23, 0.13), 0.95))
	var sea: Node3D
	if a.water == "new":
		sea = ClassDB.instantiate("MathdotWaterBody3D")
		for key: Array in [["wind_speed", 7.0], ["wind_direction", 200.0], ["fetch", 6000.0], ["default_depth", 7.0], ["ground_size", Vector2(60, 60)], ["clarity", 4.0]]:
			sea.set(key[0], key[1])
		if a.mirror == "0":
			sea.set("reflections", 0.0)
		add_child(sea)
	else:
		var sheet := PlaneMesh.new()
		sheet.size = Vector2(900, 900)
		sea = Kit.add(self, sheet, load("res://plain.gd").make(6.0))
		(sea as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sea.position.y = -1.1

	# --- Trees ---
	var plants := borrow("res://leaves.gd", { "mode": "new" if a.leaves == "1" else "plain" })
	plants.rng.seed = 7
	var pictures: Array[Image] = plants.make_pictures()
	pictures[0].generate_mipmaps()
	var green := plain(Color.WHITE, 0.55)
	green.albedo_texture = ImageTexture.create_from_image(pictures[0])
	green.cull_mode = BaseMaterial3D.CULL_DISABLED
	green.set("leaves_enabled", a.leaves == "1")
	plants.tree(Vector3(3.4, 0, -4.4), 5.6, 2.1, 1900)
	plants.tree(Vector3(-6.6, 0, -4.2), 4.6, 1.6, 1200)
	for p: Vector3 in [Vector3(2.5, 0.35, -4.1), Vector3(4.3, 0.35, -4.7), Vector3(3.3, 0.35, -3.6), Vector3(-6.0, 0.35, -3.8)]:
		plants.bush(p, 0.7, 20)
	plants.finish("plants", green)
	take(plants)
	var rim := Kit.material(Kit.noise_texture(0.02, Color(0.35, 0.33, 0.3), Color(0.62, 0.59, 0.53), FastNoiseLite.TYPE_CELLULAR, 6, 1.4), 1.6)
	Kit.box(self, rim, Vector3(3.4, 0.17, -4.3), Vector3(3.2, 0.36, 2.2))
	Kit.box(self, rim, Vector3(-6.4, 0.17, -4.1), Vector3(2.0, 0.36, 1.8))

	# --- Lamps without shadow maps, fire, people and things ---
	var iron := plain(Color(0.05, 0.05, 0.055), 0.45, 0.8)
	for p: Vector3 in [Vector3(-5.6, 0, 6.6), Vector3(6.6, 0, 6.8), Vector3(6.6, 0, -2.4), Vector3(-2.2, 0, -5.9), Vector3(-7.4, 0, 0.6)]:
		Kit.post(self, iron, p, 2.9, 0.05)
		Kit.box(self, glow(Color(1.0, 0.62, 0.28), 14.0), p + Vector3(0, 3.02, 0), Vector3(0.22, 0.3, 0.22)).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var lamp := OmniLight3D.new()
		lamp.position = p + Vector3(0, 3.12, 0) # Well above the top of the post, which would otherwise cast a wide disc.
		lamp.light_color = Color(1.0, 0.66, 0.36)
		lamp.light_energy = 3.0
		lamp.omni_range = 8.0
		add_child(lamp)
	Fire.brazier(self, Vector3(0.2, 0, 1.2))
	var spot := Node3D.new()
	add_child(spot)
	spot.position = Vector3(0.2, 1.05, 1.2)
	if a.fire == "new":
		var gas: Node3D = ClassDB.instantiate("MathdotFire3D")
		gas.call("apply_preset", 0)
		spot.add_child(gas)
	else:
		load("res://cards.gd").make(spot, "brazier")
	Fire.person(self, Vector3(-1.5, 0, 2.3), Color(0.42, 0.08, 0.07), 0.8)
	Fire.person(self, Vector3(1.7, 0, 2.1), Color(0.1, 0.2, 0.36), -0.9)
	Fire.person(self, Vector3(1.2, 0, -0.6), Color(0.36, 0.3, 0.16), 2.6)
	Fire.person(self, Vector3(5.6, 0, 3.6), Color(0.16, 0.26, 0.14), -1.6)
	cast = load("res://cloth.gd").new()
	cast.args = { "mode": "cloth" if a.cloth == "1" else "bones", "move": "run" if a.walk == "1" else "stand", "wind": "0.6" }
	hero = cast.make_figure(Vector3(0.7, 0, 6.6))
	sword.position = Vector3(-0.28, 1.05, 0.25)
	Kit.box(sword, plain(Color(0.8, 0.82, 0.86), 0.25, 0.9), Vector3(0, 0, 0.55), Vector3(0.05, 0.02, 0.95))
	hero.root.add_child(sword)
	take(cast)
	var wood := Kit.material(Kit.noise_texture(0.012, Color(0.22, 0.14, 0.08), Color(0.46, 0.32, 0.2), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 9, 2.0), 1.5)
	for b: Array in [[Vector3(-7.6, 0, 5.2), 0.9, 0.34], [Vector3(-8.2, 0, 4.4), 0.9, 0.34], [Vector3(-7.5, 0, 4.2), 0.9, 0.34], [Vector3(6.4, 0, 1.0), 0.8, 0.3]]:
		Kit.post(self, wood, b[0], b[1], b[2])
	Kit.box(self, wood, Vector3(-5.2, 0.4, -1.6), Vector3(0.9, 0.8, 0.8), 0.3)
	Kit.box(self, wood, Vector3(-4.4, 0.32, -1.1), Vector3(0.64, 0.64, 0.64), -0.2)

	var c: Array = CAMS[a.cam]
	camera.near = 0.1
	camera.far = 4000.0
	camera.fov = c[2]
	add_child(camera)
	camera.look_at_from_position(c[0], c[1])
	camera.make_current()
	act()
	if a.has("out"):
		for i in int(a.get("frames", "40")):
			await RenderingServer.frame_post_draw
			act()
		get_viewport().get_texture().get_image().save_png(a.out)
		get_tree().quit()


func _process(_delta: float) -> void:
	if not a.has("out"):
		act()


func _exit_tree() -> void:
	cast.free()
