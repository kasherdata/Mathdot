extends RefCounted
## Builds a valley by script: hills, far mountains, trees and a small village. One unit is one meter.

static var noise := FastNoiseLite.new()

static func height(x: float, z: float) -> float:
	var d := Vector2(x, z).length()
	var hills := noise.get_noise_2d(x * 0.12, z * 0.12) * 70.0 + noise.get_noise_2d(x * 0.8 + 90.0, z * 0.8) * 7.0
	var ridge := 1.0 - absf(noise.get_noise_2d(x * 0.032 + 400.0, z * 0.032 - 77.0)) * 2.0
	var rough := 1.0 - absf(noise.get_noise_2d(x * 0.11 - 40.0, z * 0.11 + 13.0)) * 2.0
	var peaks := pow(maxf(ridge, 0.0), 2.2) * 1150.0 + rough * 190.0
	var h := hills * smoothstep(60.0, 420.0, d)
	h += maxf(peaks, 0.0) * smoothstep(1400.0, 5200.0, d)
	h += noise.get_noise_2d(x * 3.0, z * 3.0) * 0.5
	return h

static func ground_color(p: Vector3, up: float) -> Color:
	var n := noise.get_noise_2d(p.x * 1.7, p.z * 1.7) * 0.5 + 0.5
	var grass := Color(0.16, 0.22, 0.07).lerp(Color(0.3, 0.29, 0.12), n)
	var rock := Color(0.27, 0.25, 0.23).lerp(Color(0.36, 0.34, 0.31), n)
	var c := rock.lerp(grass, smoothstep(0.72, 0.86, up - maxf(p.y - 420.0, 0.0) * 0.0006))
	return c.lerp(Color(0.86, 0.88, 0.92), smoothstep(780.0, 900.0, p.y + n * 120.0) * smoothstep(0.55, 0.8, up))

static func patch(root: Node3D, size: float, cells: int, hole: float, mat: Material) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var step := size / cells
	for j in cells + 1:
		for i in cells + 1:
			var x := -size * 0.5 + i * step
			var z := -size * 0.5 + j * step
			var y := height(x, z)
			var e := maxf(step * 0.5, 1.0)
			var n := Vector3(height(x - e, z) - height(x + e, z), 2.0 * e, height(x, z - e) - height(x, z + e)).normalized()
			if hole > 0.0 and maxf(absf(x), absf(z)) < hole + step * 1.5: y -= step * 0.12
			var p := Vector3(x, y, z)
			st.set_normal(n)
			st.set_color(ground_color(p, n.y))
			st.add_vertex(p)
	for j in cells:
		for i in cells:
			var cx := -size * 0.5 + (i + 0.5) * step
			var cz := -size * 0.5 + (j + 0.5) * step
			if maxf(absf(cx), absf(cz)) < hole - step: continue
			var a := j * (cells + 1) + i
			for k: int in [a, a + 1, a + cells + 1, a + 1, a + cells + 2, a + cells + 1]: st.add_index(k)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	root.add_child(mi)

static func color_mat() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 1.0
	m.metallic_specular = 0.0
	return m

## The colors of the points, with patches of earth and blades of grass mixed in so near ground isn't flat.
static func ground_mat() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = "
shader_type spatial;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 world;
void vertex() { world = VERTEX; }
void fragment() {
	float fine = texture(grain, world.xz * 0.55).r;
	float mid = texture(grain, world.xz * 0.071).r;
	float wide = texture(grain, world.xz * 0.0093).r;
	float near = smoothstep(260.0, 20.0, length(VERTEX));
	vec3 c = COLOR.rgb * mix(1.0, 0.55 + 0.9 * fine, 0.75 * near) * (0.7 + 0.6 * wide);
	c = mix(c, vec3(0.2, 0.15, 0.09) * (0.7 + 0.5 * fine), smoothstep(0.56, 0.7, mid) * 0.7 * near);
	ALBEDO = c;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
"
	var n := FastNoiseLite.new()
	n.seed = 3
	n.frequency = 0.035
	n.fractal_octaves = 5
	# Mirrored so it repeats. Mathdot's own get_seamless_image() differs from Godot's, which would spoil the comparison.
	var img := Image.create(512, 512, false, Image.FORMAT_RGB8)
	for y in 256:
		for x in 256:
			var v := clampf(n.get_noise_2d(x, y) * 0.9 + 0.5, 0.0, 1.0)
			for p: Vector2i in [Vector2i(x, y), Vector2i(511 - x, y), Vector2i(x, 511 - y), Vector2i(511 - x, 511 - y)]:
				img.set_pixelv(p, Color(v, v, v))
	img.generate_mipmaps()
	m.set_shader_parameter("grain", ImageTexture.create_from_image(img))
	return m

static func cone(st: SurfaceTool, r: float, y0: float, y1: float, c: Color, sides := 9, jag := 0.18) -> void:
	for i in sides:
		var a := TAU * i / sides
		var b := TAU * (i + 1) / sides
		var ra := r * (1.0 + (jag if i % 2 else -jag))
		var rb := r * (1.0 + (jag if (i + 1) % 2 else -jag))
		var pa := Vector3(cos(a) * ra, y0, sin(a) * ra)
		var pb := Vector3(cos(b) * rb, y0, sin(b) * rb)
		var top := Vector3(0, y1, 0)
		var na := Vector3(cos(a), 0.6, sin(a)).normalized()
		var nb := Vector3(cos(b), 0.6, sin(b)).normalized()
		for q: Array in [[pa, na, 0.7], [top, Vector3.UP, 1.15], [pb, nb, 0.7]]:
			st.set_normal(q[1])
			st.set_color(c * q[2])
			st.add_vertex(q[0])
		for q: Vector3 in [pa, pb, Vector3(0, y0 + 0.2, 0)]:
			st.set_normal(Vector3.DOWN)
			st.set_color(c * 0.4)
			st.add_vertex(q)

static func trees(root: Node3D) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	cone(st, 0.32, 0.0, 9.0, Color(0.16, 0.1, 0.06), 7, 0.0)
	for k in 6: cone(st, 2.5 - k * 0.36, 1.7 + k * 1.5, 4.6 + k * 1.62, Color(0.05, 0.1, 0.035).lerp(Color(0.1, 0.16, 0.05), k / 6.0), 13)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = st.commit()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var list: Array[Transform3D] = []
	while list.size() < 9000:
		var r := 45.0 + pow(rng.randf(), 1.7) * 2300.0
		var a := rng.randf() * TAU
		var x := cos(a) * r
		var z := sin(a) * r
		if noise.get_noise_2d(x * 0.5 + 300.0, z * 0.5) < (0.12 if r < 400.0 else -0.02): continue
		if absf(x) < 9.0 + r * 0.05 and z < 0.0 and r < 500.0: continue
		var s := rng.randf_range(0.7, 1.5)
		list.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * rng.randf_range(0.9, 1.25), s)), Vector3(x, height(x, z) - 0.3, z)))
	mm.instance_count = list.size()
	for i in list.size(): mm.set_instance_transform(i, list[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = color_mat()
	root.add_child(mi)

static func box(root: Node3D, center: Vector3, size: Vector3, c: Color, turn := 0.0, rough := 0.9) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := BoxMesh.new()
	m.size = size
	mi.mesh = m
	var mat := StandardMaterial3D.new()
	mat.albedo_color = c
	mat.roughness = rough
	mi.material_override = mat
	mi.position = center
	mi.rotation.y = turn
	root.add_child(mi)
	return mi

static func house(root: Node3D, at: Vector2, size: Vector3, turn: float, wall: Color, roof: Color) -> void:
	var n := Node3D.new()
	n.position = Vector3(at.x, height(at.x, at.y) - 0.2, at.y)
	n.rotation.y = turn
	root.add_child(n)
	box(n, Vector3(0, size.y * 0.5, 0), size, wall)
	var p := PrismMesh.new()
	p.size = Vector3(size.x + 0.9, size.y * 0.62, size.z + 1.0)
	var mi := MeshInstance3D.new()
	mi.mesh = p
	mi.position.y = size.y + size.y * 0.31
	var mat := StandardMaterial3D.new()
	mat.albedo_color = roof
	mat.roughness = 0.85
	mi.material_override = mat
	n.add_child(mi)
	box(n, Vector3(size.x * 0.22, 1.1, size.z * 0.5 + 0.03), Vector3(1.0, 2.2, 0.12), Color(0.2, 0.12, 0.07))
	for s: float in [-0.28, 0.02]: box(n, Vector3(size.x * s, 1.7, size.z * 0.5 + 0.03), Vector3(0.8, 0.9, 0.1), Color(0.06, 0.08, 0.1), 0.0, 0.15)
	for x: float in [-0.5, 0.5]: box(n, Vector3(size.x * x, size.y * 0.5, size.z * 0.5), Vector3(0.22, size.y, 0.22), Color(0.22, 0.14, 0.08))

static func figure(root: Node3D, at: Vector2) -> void:
	# A simple person, to judge light on a face and on cloth.
	var n := Node3D.new()
	n.position = Vector3(at.x, height(at.x, at.y), at.y)
	root.add_child(n)
	var parts := [
		[SphereMesh.new(), Vector3(0, 1.66, 0), Vector3(0.21, 0.27, 0.23), Color(0.72, 0.5, 0.38), 0.55],
		[SphereMesh.new(), Vector3(0, 1.74, 0.03), Vector3(0.24, 0.2, 0.26), Color(0.08, 0.05, 0.03), 0.5],
		[CylinderMesh.new(), Vector3(0, 1.2, 0), Vector3(0.44, 0.31, 0.28), Color(0.5, 0.07, 0.05), 0.9],
		[CylinderMesh.new(), Vector3(0, 0.62, 0), Vector3(0.5, 0.42, 0.42), Color(0.85, 0.8, 0.7), 0.95],
		[CapsuleMesh.new(), Vector3(0.25, 1.15, 0), Vector3(0.12, 0.34, 0.13), Color(0.46, 0.06, 0.05), 0.9],
		[CapsuleMesh.new(), Vector3(-0.25, 1.15, 0), Vector3(0.12, 0.34, 0.13), Color(0.46, 0.06, 0.05), 0.9],
	]
	for p: Array in parts:
		var mi := MeshInstance3D.new()
		mi.mesh = p[0]
		mi.position = p[1]
		mi.scale = p[2]
		var m := StandardMaterial3D.new()
		m.albedo_color = p[3]
		m.roughness = p[4]
		mi.material_override = m
		n.add_child(mi)

static func build(root: Node3D) -> void:
	noise.seed = 11
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 0.01
	noise.fractal_octaves = 5
	var ground := ground_mat()
	patch(root, 700.0, 230, 0.0, ground)
	patch(root, 5600.0, 220, 350.0, ground)
	patch(root, 44000.0, 260, 2800.0, ground)
	trees(root)
	var walls := [Color(0.78, 0.72, 0.6), Color(0.66, 0.56, 0.44), Color(0.82, 0.78, 0.7)]
	var roofs := [Color(0.42, 0.16, 0.09), Color(0.3, 0.2, 0.13), Color(0.46, 0.22, 0.12)]
	var spots := [[-16, -12, 0.5], [15, -16, -0.4], [-20, 14, 1.3], [22, 8, -1.4], [-4, -34, 0.1], [27, -34, -0.7], [-34, -34, 0.6], [6, 28, 3.0], [-38, 2, 1.5]]
	for i in spots.size():
		var s: Array = spots[i]
		house(root, Vector2(s[0], s[1]), Vector3(8.5 - i % 3, 3.6 + (i % 2) * 0.8, 6.5 + i % 2), s[2], walls[i % 3], roofs[(i + 1) % 3])
	# A well in the middle and a low wall.
	box(root, Vector3(0, height(0, 0) + 0.45, 0), Vector3(1.9, 0.9, 1.9), Color(0.5, 0.48, 0.45))
	box(root, Vector3(0, height(0, 0) + 0.92, 0), Vector3(1.4, 0.06, 1.4), Color(0.02, 0.03, 0.04), 0.0, 0.05)
	for i in 9:
		var z := 6.0 - i * 3.1
		box(root, Vector3(-9.0, height(-9.0, z) + 0.5, z), Vector3(0.5, 1.1, 2.9), Color(0.46, 0.44, 0.4), randf() * 0.0)
	for p: Vector2 in [Vector2(2.4, 1.2), Vector2(-3.2, 4.0), Vector2(5.5, -6.0)]: figure(root, p)
