extends RefCounted
## Builds the test place: a sunny yard with an arcade, and a hall behind it that only gets light through the arches.

const SKY_CODE := "
shader_type sky;
uniform vec3 horizon = vec3(0.675, 0.765, 0.9);
uniform vec3 zenith = vec3(0.162, 0.324, 0.72);
uniform vec3 ground = vec3(0.27, 0.243, 0.216);
void sky() {
	vec3 c = mix(horizon, zenith, pow(max(EYEDIR.y, 0.0), 0.5));
	COLOR = EYEDIR.y >= 0.0 ? c : ground;
}
"

static func tex(name: String) -> ImageTexture:
	var img := Image.load_from_file(ProjectSettings.globalize_path("res://tex/" + name))
	img.generate_mipmaps(name.contains("_n"))
	return ImageTexture.create_from_image(img)

static func mat(color: Color, c := "", n := "", r := "", scale := 0.5, rough := 0.9) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = rough
	if c: m.albedo_texture = tex(c)
	if n:
		m.normal_enabled = true
		m.normal_texture = tex(n)
	if r:
		m.roughness_texture = tex(r)
		m.roughness = 1.0
	m.uv1_scale = Vector3(scale, scale, 1)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	return m

static func quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	# a b c d go around clockwise as seen from the front. UVs are in metres.
	var n := (d - a).cross(b - a).normalized()
	var ax := Vector3.UP.cross(n)
	if ax.length() < 0.1: ax = Vector3.RIGHT
	ax = ax.normalized()
	var ay := n.cross(ax).normalized()
	for p: Vector3 in [a, b, c, a, c, d]:
		st.set_normal(n)
		st.set_tangent(Plane(ax, -1.0))
		st.set_uv(Vector2(p.dot(ax), -p.dot(ay)))
		st.add_vertex(p)

static func box(st: SurfaceTool, lo: Vector3, hi: Vector3) -> void:
	var v := func(x: int, y: int, z: int) -> Vector3: return Vector3(hi.x if x else lo.x, hi.y if y else lo.y, hi.z if z else lo.z)
	quad(st, v.call(0,1,1), v.call(1,1,1), v.call(1,0,1), v.call(0,0,1))
	quad(st, v.call(1,1,0), v.call(0,1,0), v.call(0,0,0), v.call(1,0,0))
	quad(st, v.call(1,1,1), v.call(1,1,0), v.call(1,0,0), v.call(1,0,1))
	quad(st, v.call(0,1,0), v.call(0,1,1), v.call(0,0,1), v.call(0,0,0))
	quad(st, v.call(0,1,0), v.call(1,1,0), v.call(1,1,1), v.call(0,1,1))
	quad(st, v.call(0,0,1), v.call(1,0,1), v.call(1,0,0), v.call(0,0,0))

## A wall along x with round arches, made of the arch strips and the pillars.
static func arcade(st: SurfaceTool, x0: float, x1: float, z0: float, z1: float, h: float, count: int, open_w: float, spring: float) -> void:
	var step := (x1 - x0) / count
	var r := open_w * 0.5
	for i in count:
		var cx := x0 + step * (i + 0.5)
		box(st, Vector3(cx - step * 0.5, 0, z0), Vector3(cx - r, h, z1))
		box(st, Vector3(cx + r, 0, z0), Vector3(cx + step * 0.5, h, z1))
		# A plain capital on each side.
		box(st, Vector3(cx - r - 0.02, spring - 0.18, z0 - 0.06), Vector3(cx - r + 0.07, spring, z1 + 0.06))
		box(st, Vector3(cx + r - 0.07, spring - 0.18, z0 - 0.06), Vector3(cx + r + 0.02, spring, z1 + 0.06))
		var seg := 20
		for s in seg:
			var a := PI - PI * s / seg
			var b := PI - PI * (s + 1) / seg
			var ax := cx + cos(a) * r
			var bx := cx + cos(b) * r
			var ay := spring + sin(a) * r
			var by := spring + sin(b) * r
			quad(st, Vector3(ax, h, z1), Vector3(bx, h, z1), Vector3(bx, by, z1), Vector3(ax, ay, z1))
			quad(st, Vector3(bx, h, z0), Vector3(ax, h, z0), Vector3(ax, ay, z0), Vector3(bx, by, z0))
			quad(st, Vector3(ax, ay, z1), Vector3(bx, by, z1), Vector3(bx, by, z0), Vector3(ax, ay, z0))

static func add(root: Node3D, st: SurfaceTool, m: Material, name: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.mesh.surface_set_material(0, m)
	mi.name = name
	mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	root.add_child(mi)
	return mi

static func new_st() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st

static func model(root: Node3D, name: String, pos: Vector3, height: float, turn := 0.0, hide: Array = []) -> Node3D:
	var path := ProjectSettings.globalize_path("res://assets/%s/%s.gltf" % [name, name])
	if not FileAccess.file_exists(path): # The place also works without the downloaded models, for measuring speed.
		return null
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(path, state)
	assert(err == OK)
	var n: Node3D = doc.generate_scene(state)
	root.add_child(n)
	# Some of the models bring lamps and cameras along.
	for extra: Node in n.find_children("*", "Light3D", true, false) + n.find_children("*", "Camera3D", true, false):
		extra.free()
	var bb := AABB()
	var first := true
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if hide.any(func(h: String) -> bool: return String(mi.name).contains(h)):
			mi.free()
			continue
		mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
		var b: AABB = (n.global_transform.affine_inverse() * mi.global_transform) * mi.get_aabb()
		bb = b if first else bb.merge(b)
		first = false
	var s := height / bb.size.y
	n.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(Vector3.ONE * s), pos)
	n.position -= n.basis * Vector3(bb.get_center().x, bb.position.y, bb.get_center().z)
	return n

static func cloth(root: Node3D, a: Vector3, b: Vector3, drop: float, color: Color, waves: int, depth: float, name: String) -> void:
	var st := new_st()
	var u := (b - a)
	var side := u.cross(Vector3.UP).normalized()
	var nx := 96
	var ny := 24
	for y in ny + 1:
		for x in nx + 1:
			var fx := float(x) / nx
			var fy := float(y) / ny
			var amp := depth * (0.35 + 0.65 * fy)
			var p := a + u * fx + side * sin(fx * TAU * waves + sin(fy * 2.0) * 0.8) * amp - Vector3.UP * drop * fy
			p.y -= sin(fx * PI) * 0.12 * fy
			st.set_uv(Vector2(fx * u.length() * 2.0, fy * drop * 2.0))
			st.add_vertex(p)
	for y in ny:
		for x in nx:
			var i := y * (nx + 1) + x
			for k: int in [i, i + 1, i + nx + 2, i, i + nx + 2, i + nx + 1]:
				st.add_index(k)
	st.generate_normals()
	st.generate_tangents()
	var m := mat(color, "", "cloth_n.png", "", 1.5, 0.95)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	add(root, st, m, name)

static func grass(root: Node3D, center: Vector3, half: Vector2, count: int) -> void:
	# One mesh with all the blades, so that every renderer sees the same thing.
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var st := new_st()
	for i in count:
		var p := center + Vector3(rng.randf_range(-half.x, half.x), 0, rng.randf_range(-half.y, half.y))
		var h := rng.randf_range(0.10, 0.28)
		var a := rng.randf() * TAU
		var lean := Vector3(cos(a), 0, sin(a)) * h * rng.randf_range(0.2, 0.7)
		var w := Vector3(-sin(a), 0, cos(a)) * 0.006
		var mid := p + Vector3.UP * h * 0.6 + lean * 0.35
		var tip := p + Vector3.UP * h + lean
		var n := (mid - p).cross(w).normalized()
		if n.y < 0: n = -n
		n = (n + Vector3.UP * 0.6).normalized()
		for v: Vector3 in [p - w, p + w, mid + w * 0.8, p - w, mid + w * 0.8, mid - w * 0.8, mid - w * 0.8, mid + w * 0.8, tip]:
			st.set_normal(n)
			st.set_uv(Vector2.ZERO)
			st.add_vertex(v)
	var m := mat(Color(0.17, 0.30, 0.06), "", "", "", 1.0, 0.7)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	add(root, st, m, "Grass")

static func sphere(root: Node3D, pos: Vector3, r: float, color: Color, metal: float, rough: float) -> void:
	var mi := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 64
	s.rings = 32
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metal
	m.roughness = rough
	s.material = m
	mi.mesh = s
	mi.position = pos
	mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	mi.name = "Ball"
	root.add_child(mi)

static func build(root: Node3D) -> void:
	var plaster := mat(Color.WHITE, "plaster_c.png", "plaster_n.png", "", 0.4, 0.92)
	var tile := mat(Color.WHITE, "tile_c.png", "tile_n.png", "tile_r.png", 0.35)
	var wood := mat(Color(0.16, 0.085, 0.045), "", "plaster_n.png", "", 0.7, 0.55)

	var st := new_st()
	arcade(st, -6.4, 6.4, -6.5, -6.0, 5.2, 4, 2.1, 2.3) # Yard side of the hall.
	box(st, Vector3(-6.9, 0, -14.4), Vector3(-6.4, 5.2, -6.0)) # Hall, west.
	box(st, Vector3(6.4, 0, -14.4), Vector3(6.9, 5.2, -6.0)) # Hall, east.
	box(st, Vector3(-6.9, 0, -14.9), Vector3(6.9, 5.2, -14.4)) # Hall, back.
	box(st, Vector3(-6.9, 4.6, -14.9), Vector3(6.9, 5.2, -6.5)) # Hall, ceiling.
	box(st, Vector3(-6.9, 0, -6.0), Vector3(-6.4, 4.2, 7.0)) # Yard, west.
	box(st, Vector3(6.4, 0, -6.0), Vector3(6.9, 4.2, 7.0)) # Yard, east.
	add(root, st, plaster, "Walls")

	st = new_st()
	box(st, Vector3(-9, -0.5, -17), Vector3(9, 0, 9))
	add(root, st, tile, "Floor")

	st = new_st()
	for i in 6:
		var x := -5.6 + i * 2.24
		box(st, Vector3(x - 0.11, 4.28, -14.4), Vector3(x + 0.11, 4.6, -6.5))
	box(st, Vector3(-1.3, 0.62, -9.2), Vector3(0.7, 0.70, -8.0)) # Table.
	for c: Vector2 in [Vector2(-1.22, -9.12), Vector2(0.62, -9.12), Vector2(-1.22, -8.08), Vector2(0.62, -8.08)]:
		box(st, Vector3(c.x - 0.045, 0, c.y - 0.045), Vector3(c.x + 0.045, 0.62, c.y + 0.045))
	add(root, st, wood, "Wood")

	st = new_st()
	box(st, Vector3(-3.4, 0, -11.6), Vector3(3.0, 0.02, -7.6))
	add(root, st, mat(Color(0.42, 0.045, 0.03), "", "cloth_n.png", "", 2.0, 1.0), "Carpet")

	cloth(root, Vector3(-6.3, 4.1, -13.6), Vector3(-6.3, 4.1, -8.2), 3.7, Color(0.62, 0.06, 0.035), 9, 0.07, "RedCurtain")
	cloth(root, Vector3(6.28, 4.1, -8.2), Vector3(6.28, 4.1, -13.6), 3.7, Color(0.05, 0.34, 0.30), 9, 0.07, "TealCurtain")
	cloth(root, Vector3(-6.3, 3.6, -4.2), Vector3(-6.3, 3.6, -0.6), 2.9, Color(0.70, 0.30, 0.03), 6, 0.06, "SaffronCloth")

	# Planter in the yard.
	st = new_st()
	box(st, Vector3(-5.6, 0, -4.9), Vector3(-1.9, 0.42, -4.8))
	box(st, Vector3(-5.6, 0, -3.0), Vector3(-1.9, 0.42, -2.9))
	box(st, Vector3(-5.6, 0, -4.8), Vector3(-5.5, 0.42, -3.0))
	box(st, Vector3(-2.0, 0, -4.8), Vector3(-1.9, 0.42, -3.0))
	add(root, st, plaster, "Planter")
	st = new_st()
	box(st, Vector3(-5.5, 0, -4.8), Vector3(-2.0, 0.34, -3.0))
	add(root, st, mat(Color(0.09, 0.06, 0.04), "", "plaster_n.png", "", 2.0, 1.0), "Soil")
	grass(root, Vector3(-3.75, 0.34, -3.9), Vector2(1.7, 0.86), 9000)
	for p: Array in [[-4.9, -4.2, 1.15, 0.0], [-4.0, -3.7, 0.85, 80.0], [-3.1, -4.2, 1.05, 200.0], [-2.5, -3.5, 0.75, 130.0], [-4.6, -3.4, 0.6, 300.0]]:
		model(root, "DiffuseTransmissionPlant", Vector3(p[0], 0.34, p[1]), p[2], p[3], ["pot", "Pot"])

	model(root, "GlamVelvetSofa", Vector3(2.6, 0.02, -11.4), 0.86, -20.0)
	model(root, "SheenChair", Vector3(-2.7, 0.02, -9.6), 0.95, 60.0)
	model(root, "FlightHelmet", Vector3(-0.95, 0.70, -8.62), 0.42, 25.0)
	model(root, "ScatteringSkull", Vector3(0.28, 0.70, -8.62), 0.27, 10.0)
	model(root, "Lantern", Vector3(4.4, 0, -3.6), 2.6, 200.0)
	for i in 5:
		sphere(root, Vector3(-0.52 + i * 0.145, 0.76, -8.22), 0.06, Color(1.0, 0.77, 0.34), 1.0, [0.05, 0.2, 0.35, 0.5, 0.7][i])
	for i in 3:
		sphere(root, Vector3(2.2 + i * 0.95, 0.4, -2.2), 0.4, [Color(0.95, 0.93, 0.88), Color(0.75, 0.75, 0.75), Color(0.62, 0.05, 0.04)][i], [1.0, 0.0, 0.0][i], [0.15, 0.6, 0.25][i])
