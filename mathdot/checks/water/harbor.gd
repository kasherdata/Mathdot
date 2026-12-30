extends Node3D
## A small harbor: a quay with houses, a pier, boats, a breakwater of boulders with the open sea
## behind it, and a beach.

const Kit = preload("res://kit.gd")

const CAMERAS := {
	"quay": [Vector3(-27, 3.4, -24), Vector3(12, 0.2, 12), 62.0],
	"sea": [Vector3(6, 3.6, 51), Vector3(-60, 0.4, 84), 60.0],
	"beach": [Vector3(35.5, 2.7, 50), Vector3(22, -1.2, 70), 64.0],
	"above": [Vector3(-10, 46, 98), Vector3(4, 0, 4), 55.0],
	"clear": [Vector3(25.5, 2.6, -8.0), Vector3(33.0, -1.4, 0.5), 60.0],
}

var noise := FastNoiseLite.new()


func ground(x: float, z: float) -> float:
	var bumps := noise.get_noise_2d(x, z) * 0.5 + noise.get_noise_2d(x * 4.0, z * 4.0) * 0.12
	var deep := lerpf(-3.4, -11.0, smoothstep(30.0, 110.0, z))
	var edge := 33.0 + 9.0 * sin(z * 0.035 + 0.6) + smoothstep(40.0, 120.0, z) * -4.0
	var beach := (x - edge) * 0.105
	if beach > 0.0:
		beach = beach * 0.7 + smoothstep(12.0, 40.0, x - edge) * 4.0
	var h := maxf(deep, beach) if beach > deep + 1.0 else lerpf(deep, beach, smoothstep(-1.0, 1.0, beach - deep))
	h = maxf(h, deep)
	if z < -28.0:
		h = lerpf(h, 1.3, smoothstep(-28.0, -36.0, z))
	return h + bumps * (1.0 if h < 1.0 else 0.6)


func breakwater(t: float) -> Vector3:
	return Vector3(lerpf(-95.0, 16.0, t), 0.0, 46.0 - 16.0 * pow(1.0 - t, 2.0) + 3.0 * sin(t * 5.0))


func _ready() -> void:
	noise.seed = 5
	noise.frequency = 0.03
	var p := Kit.painted
	var sand := Kit.material(Kit.noise_texture(0.03, Color(0.62, 0.5, 0.34), Color(0.9, 0.78, 0.56), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 3, 1.6), 5.0)
	var stone := Kit.material(Kit.noise_texture(0.02, Color(0.3, 0.29, 0.27), Color(0.62, 0.59, 0.53), FastNoiseLite.TYPE_CELLULAR, 4, 1.5), 3.2)
	var rough_rock := Kit.material(Kit.noise_texture(0.02, Color(0.24, 0.23, 0.22), Color(0.58, 0.54, 0.48), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 7, 2.0), 2.5)
	var wood := Kit.material(Kit.noise_texture(0.012, Color(0.25, 0.16, 0.1), Color(0.5, 0.36, 0.24), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 9, 2.0), 1.5)
	var tiles := Kit.material(Kit.noise_texture(0.04, Color(0.45, 0.17, 0.1), Color(0.72, 0.32, 0.2), FastNoiseLite.TYPE_CELLULAR, 5, 1.2), 1.6)
	var dark := Kit.material(Kit.noise_texture(0.02, Color(0.05, 0.06, 0.08), Color(0.1, 0.12, 0.15)), 2.0, 0.3)

	Kit.add(self, Kit.land(ground, Rect2(-140, -110, 280, 280), 220), sand)

	# Quay with a stone wall, steps and houses.
	Kit.box(self, stone, Vector3(-32, -1.7, -58), Vector3(110, 6.6, 56))
	Kit.box(self, stone, Vector3(-32, 1.72, -30.35), Vector3(110, 0.28, 0.9))
	for i in 5:
		Kit.box(self, stone, Vector3(-9, 1.0 - i * 0.42, -29.6 + i * 0.5), Vector3(5, 0.42, 0.6 + i * 0.01))
	var random := RandomNumberGenerator.new()
	random.seed = 8
	var x := -82.0
	while x < 20.0:
		var wide := random.randf_range(8, 13)
		var tall := random.randf_range(6, 11)
		var wall := Kit.material(Kit.noise_texture(0.015, Color(0.7, 0.62, 0.5), Color(0.92, 0.87, 0.78), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 20, 1.2), 4.0, 0.95, Color.from_hsv(random.randf_range(0.04, 0.14), random.randf_range(0.05, 0.4), 1.0))
		Kit.box(self, wall, Vector3(x + wide * 0.5, 1.6 + tall * 0.5, -43), Vector3(wide - 0.4, tall, 10))
		Kit.add(self, Kit.roof(Vector3(wide + 0.6, 3.2, 11)), tiles, Transform3D(Basis(), Vector3(x + wide * 0.5, 1.6 + tall + 1.6, -43)))
		for row in int(tall / 3.0):
			for col in 3:
				Kit.box(self, dark, Vector3(x + wide * (0.22 + col * 0.28), 3.4 + row * 2.9, -37.95), Vector3(1.0, 1.5, 0.12))
		x += wide

	# Pier.
	for i in 34:
		Kit.box(self, wood, Vector3(9, 1.02, -30 + i * 1.0), Vector3(3.4, 0.14, 0.9))
	for i in 9:
		for s in [-1.5, 1.5]:
			Kit.post(self, wood, Vector3(9 + s, -4.6, -28 + i * 4.0), 6.6, 0.2)
	# Mooring posts.
	for i in 6:
		Kit.post(self, wood, Vector3(-22 + i * 5.2, -4.5, -19 + 3.0 * sin(i * 2.0)), 6.3, 0.17)

	# Breakwater.
	var rocks := []
	for i in 6:
		rocks.append(Kit.rock(i + 1))
	for layer in 3:
		for i in 74:
			var t := i / 73.0
			var c := breakwater(t)
			for k in 3:
				var side := random.randf_range(-1.0, 1.0) * (5.4 - layer * 1.7)
				var size := random.randf_range(1.5, 2.6)
				var spot := c + Vector3(random.randf_range(-0.8, 0.8), -3.2 + layer * 1.75 + random.randf_range(-0.3, 0.3), side)
				Kit.add(self, rocks[random.randi() % 6], rough_rock, Transform3D(Basis.from_euler(Vector3(random.randf() * 6, random.randf() * 6, random.randf() * 6)).scaled(Vector3.ONE * size), spot))
	# Lighthouse.
	var white := Kit.material(Kit.noise_texture(0.01, Color(0.82, 0.8, 0.76), Color(0.97, 0.96, 0.93)), 5.0)
	var red := Kit.material(Kit.noise_texture(0.01, Color(0.6, 0.12, 0.09), Color(0.75, 0.2, 0.15)), 5.0)
	var end := breakwater(0.97)
	Kit.post(self, stone, end + Vector3(0, -4, 0), 6.6, 3.4)
	for i in 5:
		Kit.post(self, white if i % 2 == 0 else red, end + Vector3(0, 2.5 + i * 2.2, 0), 2.2, 1.7 - i * 0.12)
	Kit.post(self, dark, end + Vector3(0, 13.5, 0), 1.6, 0.8)
	Kit.post(self, red, end + Vector3(0, 15.1, 0), 0.5, 1.3)

	# A few rocks on the beach and in the shallows.
	for i in 26:
		var spot := Vector3(random.randf_range(20, 44), 0, random.randf_range(-24, 90))
		var size := random.randf_range(0.4, 1.5)
		spot.y = ground(spot.x, spot.z) + size * 0.1
		Kit.add(self, rocks[i % 6], rough_rock, Transform3D(Basis(Vector3.UP, i * 1.3).scaled(Vector3.ONE * size), spot))

	boat(Vector3(4.2, -0.42, -14), 0.06, 7.5, Color(0.16, 0.33, 0.48), wood, true)
	boat(Vector3(-13, -0.4, -10), 2.1, 6.2, Color(0.62, 0.17, 0.12), wood, false)
	boat(Vector3(14.6, -0.42, -8), -0.1, 8.2, Color(0.86, 0.84, 0.78), wood, true)
	boat(Vector3(-24, -0.4, 6), 0.9, 7.0, Color(0.2, 0.42, 0.3), wood, true)
	if p:
		pass


func boat(at: Vector3, turn: float, length: float, color: Color, wood: Material, mast: bool) -> void:
	var node := Node3D.new()
	node.transform = Transform3D(Basis(Vector3.UP, turn), at)
	add_child(node)
	var paint := Kit.material(Kit.noise_texture(0.02, Color(0.8, 0.8, 0.8), Color.WHITE), 2.0, 0.55, color)
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	paint.uv1_world_triplanar = false
	Kit.add(node, Kit.hull(length, length * 0.34, length * 0.17), paint)
	Kit.box(node, wood, Vector3(0, length * 0.105, length * 0.04), Vector3(length * 0.27, 0.06, length * 0.8))
	Kit.box(node, wood, Vector3(0, length * 0.17, length * 0.2), Vector3(length * 0.29, 0.07, 0.4))
	if mast:
		Kit.box(node, Kit.material(Kit.noise_texture(0.01, Color(0.8, 0.78, 0.7), Color(0.95, 0.93, 0.88)), 3.0), Vector3(0, length * 0.2, length * 0.22), Vector3(length * 0.2, length * 0.2, length * 0.24))
		Kit.post(node, wood, Vector3(0, 0.6, -length * 0.08), length * 0.95, 0.07)


func plain_water() -> void:
	# What the engine offers without this module: a flat plane with a see-through material and two
	# layers of moving bumps.
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(3000, 3000)
	var node := Kit.add(self, mesh, preload("res://plain.gd").make(6.0))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func new_water(look: int) -> Node3D:
	var water = ClassDB.instantiate("MathdotWaterBody3D")
	water.look = look
	water.wind_speed = 11.0
	water.wind_direction = -62.0
	water.fetch = 30000.0
	water.default_depth = 11.0
	water.ground_size = Vector2(270, 270)
	water.surf_height = 0.55
	water.surf_period = 6.0
	water.clarity = 4.5
	add_child(water)
	return water
