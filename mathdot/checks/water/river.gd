extends Node3D
## A river in a wooded valley: a fast stretch with boulders, a bend, and a pool under a bridge.

const Kit = preload("res://kit.gd")
const WIDTH := 13.0

const CAMERAS := {
	"bank": [Vector3(6.5, 2.7, 17.5), Vector3(-1.5, -0.3, 2.0), 62.0],
	"rapids": [Vector3(-6.0, 2.1, -10.5), Vector3(1.0, 0.1, -20.0), 60.0],
	"pool": [Vector3(-0.5, 2.5, 33.0), Vector3(3.6, -1.6, 26.5), 60.0],
	"above": [Vector3(21, 21, 28), Vector3(-1, 0, -2), 50.0],
}

var noise := FastNoiseLite.new()
var curve := Curve3D.new()
var points: PackedVector3Array


func middle(z: float) -> Vector2:
	# x of the river's middle, and height of its surface.
	return Vector2(4.0 * sin(z * 0.075) + 1.5 * sin(z * 0.16 + 1.0), 0.9 - 1.8 * smoothstep(-34.0, 6.0, z) * 0.5)


func ground(x: float, z: float) -> float:
	var m := middle(z)
	var side := absf(x - m.x)
	var wide := 4.4 + 0.9 * sin(z * 0.21) + 1.4 * smoothstep(18.0, 32.0, z)
	var deep := 0.55 + 0.25 * sin(z * 0.17 + 2.0) + 1.5 * smoothstep(16.0, 30.0, z) - 0.2 * smoothstep(-8.0, -20.0, z)
	var bed := m.y - deep * (1.0 - pow(minf(side / wide, 1.0), 2.4))
	var bank := m.y + (side - wide) * 0.42 + 0.9 * smoothstep(0.5, 5.0, side - wide) + 3.0 * smoothstep(6.0, 26.0, side - wide)
	var h := bed if side < wide else bank
	return h + noise.get_noise_2d(x * 2.0, z * 2.0) * (0.22 if side < wide else 0.6 * smoothstep(0.0, 3.0, side - wide) + 0.18)


func _ready() -> void:
	noise.seed = 2
	noise.frequency = 0.05
	var z := -48.0
	while z <= 48.0:
		var m := middle(z)
		curve.add_point(Vector3(m.x, m.y, z), Vector3(0, 0, -1.0), Vector3(0, 0, 1.0))
		z += 3.0
	var p := Kit.painted
	var gravel := Kit.noise_texture(0.045, Color(0.34, 0.3, 0.24), Color(0.74, 0.67, 0.55), FastNoiseLite.TYPE_CELLULAR, 4, 1.6)
	var grass := Kit.noise_texture(0.03, Color(0.13, 0.2, 0.07), Color(0.3, 0.37, 0.15), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 6, 1.2)
	if p:
		gravel = Kit.noise_texture(0.03, Color(0.46, 0.4, 0.32), Color(0.76, 0.68, 0.55), FastNoiseLite.TYPE_CELLULAR, 4, 2.2)
		grass = Kit.noise_texture(0.012, Color(0.3, 0.46, 0.17), Color(0.4, 0.56, 0.22), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 6, 2.0)
	var land_shader := Shader.new()
	land_shader.code = """
shader_type spatial;
%s
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying float above;
varying vec3 up;
void vertex() { above = UV2.x; up = NORMAL; }
void fragment() {
	vec3 a = texture(gravel, UV / 1.8).rgb * mix(0.8, 1.1, texture(grass, UV / 9.0).g);
	vec3 b = texture(grass, UV / 3.0).rgb;
	float wet = 1.0 - smoothstep(0.02, 0.14, above);
	ALBEDO = mix(a, b, smoothstep(0.25, 0.55, above + (texture(grass, UV / 5.0).r - 0.25) * 0.5)) * mix(1.0, 0.62, wet);
	ROUGHNESS = mix(0.95, 0.5, wet);
	SPECULAR = 0.3;
}
""" % ("render_mode diffuse_toon, specular_disabled;" if p else "")
	var ground_material := ShaderMaterial.new()
	ground_material.shader = land_shader
	ground_material.set_shader_parameter("gravel", gravel)
	ground_material.set_shader_parameter("grass", grass)
	var tool := MeshDataTool.new()
	tool.create_from_surface(Kit.land(ground, Rect2(-50, -50, 100, 100), 260), 0)
	for i in tool.get_vertex_count():
		var v := tool.get_vertex(i)
		tool.set_vertex_uv2(i, Vector2(v.y - middle(v.z).y, 0))
	var land_mesh := ArrayMesh.new()
	tool.commit_to_surface(land_mesh)
	Kit.add(self, land_mesh, ground_material)

	var rock_texture := Kit.noise_texture(0.02, Color(0.25, 0.25, 0.24), Color(0.6, 0.58, 0.54), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 7, 2.0)
	if p:
		rock_texture = Kit.noise_texture(0.012, Color(0.5, 0.5, 0.55), Color(0.72, 0.71, 0.72), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 7, 3.0)
	var rock_material := Kit.material(rock_texture, 2.0, 0.75)
	var rocks := []
	for i in 6:
		rocks.append(Kit.rock(i + 1, 0.8))
	var random := RandomNumberGenerator.new()
	random.seed = 21
	for spot in [Vector3(1.6, 0, -19), Vector3(-2.2, 0, -16.5), Vector3(-4.3, 0, -21), Vector3(-0.8, 0, -24), Vector3(2.4, 0, -13), Vector3(-0.2, 0, 1.5), Vector3(1.7, 0, 8.5), Vector3(-1.9, 0, 6.8), Vector3(0.2, 0, 13.0)]:
		var size := random.randf_range(0.8, 1.35)
		var m := middle(spot.z)
		Kit.add(self, rocks[random.randi() % 6], rock_material, Transform3D(Basis(Vector3.UP, random.randf() * 6.0).scaled(Vector3.ONE * size), Vector3(m.x + spot.x, m.y + size * random.randf_range(-0.1, 0.12), spot.z)))
	for i in 170:
		var at := random.randf_range(-46, 46)
		var m := middle(at)
		var spot := Vector3(m.x + random.randf_range(-7.0, 7.0), 0, at)
		var size := random.randf_range(0.15, 0.5)
		spot.y = ground(spot.x, spot.z) + size * 0.15
		Kit.add(self, rocks[i % 6], rock_material, Transform3D(Basis(Vector3.UP, i * 1.7).scaled(Vector3.ONE * size), spot))

	var bark := Kit.material(Kit.noise_texture(0.02, Color(0.17, 0.12, 0.08), Color(0.35, 0.26, 0.18)), 1.0)
	var leaves := Kit.material(Kit.noise_texture(0.03, Color(0.07, 0.16, 0.04), Color(0.28, 0.42, 0.12), FastNoiseLite.TYPE_CELLULAR, 3, 1.8), 1.4)
	if p:
		leaves = Kit.material(Kit.noise_texture(0.015, Color(0.2, 0.5, 0.2), Color(0.5, 0.78, 0.3), FastNoiseLite.TYPE_CELLULAR, 3, 2.0), 2.2)
	for i in 95:
		var at := Vector3(random.randf_range(-48, 48), 0, random.randf_range(-48, 48))
		var away := absf(at.x - middle(at.z).x)
		if away < 8.5 or at.distance_to(Vector3(21, 0, 28)) < 12.0:
			continue
		at.y = ground(at.x, at.z)
		var tall := random.randf_range(4.0, 7.5)
		Kit.post(self, bark, at + Vector3(0, -0.4, 0), tall * 0.6, 0.2)
		for k in 5:
			var size := random.randf_range(1.1, 1.9)
			Kit.add(self, rocks[(i + k) % 6], leaves, Transform3D(Basis.from_euler(Vector3(k, i, 0)).scaled(Vector3.ONE * size), at + Vector3(random.randf_range(-1.2, 1.2), tall * random.randf_range(0.6, 1.0), random.randf_range(-1.2, 1.2))))

	# Bridge over the pool.
	var wood := Kit.material(Kit.noise_texture(0.012, Color(0.27, 0.18, 0.11), Color(0.55, 0.4, 0.27), FastNoiseLite.TYPE_SIMPLEX_SMOOTH, 9, 2.0), 1.5)
	var c := middle(22.0)
	for i in 34:
		var t := i / 33.0 * 2.0 - 1.0
		Kit.box(self, wood, Vector3(c.x + t * 8.6, c.y + 2.0 - t * t * 0.5, 22.0), Vector3(0.48, 0.1, 2.4))
	for i in 7:
		var t := i / 6.0 * 2.0 - 1.0
		for s in [-1.1, 1.1]:
			Kit.post(self, wood, Vector3(c.x + t * 8.0, c.y - (2.6 if absi(i - 3) == 1 else 0.6), 22.0 + s), 5.4 if absi(i - 3) == 1 else 3.2, 0.1)
	for s in [-1.1, 1.1]:
		Kit.box(self, wood, Vector3(c.x, c.y + 2.55, 22.0 + s), Vector3(16.4, 0.1, 0.1))


func plain_water() -> void:
	# The same plain material as in the harbor, on a ribbon along the river.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_normal(Vector3.UP)
	for i in 97:
		var at := i - 48.0
		var m := middle(at)
		tool.add_vertex(Vector3(m.x - WIDTH * 0.5, m.y, at))
		tool.add_vertex(Vector3(m.x + WIDTH * 0.5, m.y, at))
	for i in 96:
		for n in [0, 1, 2, 1, 3, 2]:
			tool.add_index(i * 2 + n)
	var node := Kit.add(self, tool.commit(), preload("res://plain.gd").make(3.0))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func new_water(look: int) -> Node3D:
	var water = ClassDB.instantiate("MathdotWaterBody3D")
	water.shape = 2
	water.look = look
	water.curve = curve
	water.river_width = WIDTH
	water.flow_speed = 1.3
	water.wind_speed = 5.0
	water.wind_direction = 90.0
	water.clarity = 4.0
	add_child(water)
	return water
