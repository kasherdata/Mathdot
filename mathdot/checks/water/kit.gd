extends RefCounted
## Small building kit for the test scenes: textures from noise and meshes from formulas.

static var painted := false


static func noise_texture(frequency: float, dark: Color, light: Color, kind := FastNoiseLite.TYPE_SIMPLEX_SMOOTH, seed_value := 1, contrast := 1.0) -> ImageTexture:
	var noise := FastNoiseLite.new()
	noise.noise_type = kind
	noise.frequency = frequency
	noise.seed = seed_value
	noise.fractal_octaves = 5
	if kind == FastNoiseLite.TYPE_CELLULAR:
		noise.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
		noise.fractal_type = FastNoiseLite.FRACTAL_NONE
	var size := 512
	var image := noise.get_seamless_image(size, size)
	image.convert(Image.FORMAT_RGB8)
	for y in size:
		for x in size:
			var v := clampf((image.get_pixel(x, y).r - 0.5) * contrast + 0.5, 0.0, 1.0)
			image.set_pixel(x, y, dark.lerp(light, v))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


static func material(texture: Texture2D, meters: float, roughness := 0.9, tint := Color.WHITE) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_texture = texture
	m.albedo_color = tint
	m.roughness = roughness
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE / meters
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	if painted:
		m.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	return m


static func add(parent: Node3D, mesh: Mesh, m: Material, xf := Transform3D()) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	node.transform = xf
	parent.add_child(node)
	return node


static func box(parent: Node3D, m: Material, center: Vector3, size: Vector3, turn := 0.0) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return add(parent, mesh, m, Transform3D(Basis(Vector3.UP, turn), center))


static func post(parent: Node3D, m: Material, foot: Vector3, height: float, radius: float) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius * 0.92
	mesh.bottom_radius = radius
	mesh.height = height
	mesh.radial_segments = 12
	return add(parent, mesh, m, Transform3D(Basis(), foot + Vector3.UP * height * 0.5))


static func land(height: Callable, area: Rect2, cells: int) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in cells + 1:
		for x in cells + 1:
			var p := area.position + area.size * Vector2(x, y) / cells
			tool.set_uv(p)
			tool.add_vertex(Vector3(p.x, height.call(p.x, p.y), p.y))
	for y in cells:
		for x in cells:
			var i := y * (cells + 1) + x
			for n in [i, i + 1, i + cells + 1, i + 1, i + cells + 2, i + cells + 1]:
				tool.add_index(n)
	tool.generate_normals()
	return tool.commit()


static func rock(seed_value: int, flat := 0.7) -> ArrayMesh:
	var noise := FastNoiseLite.new()
	noise.seed = seed_value
	noise.frequency = 0.55
	noise.fractal_octaves = 3
	var sphere := SphereMesh.new()
	sphere.radial_segments = 20
	sphere.rings = 11
	var arrays := sphere.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for i in points.size():
		var p := points[i] * 2.0
		p *= 1.0 + 0.55 * noise.get_noise_3dv(p * 1.3)
		# Cut some flat faces into it.
		for j in 5:
			var n := Vector3(sin(seed_value * 3.1 + j * 2.4), cos(seed_value * 1.7 + j * 1.9) * 0.8, sin(seed_value * 0.7 + j * 4.2)).normalized()
			var over := p.dot(n) - 0.72
			if over > 0.0:
				p -= n * over * 0.85
		points[i] = Vector3(p.x, p.y * flat, p.z)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = null
	arrays[Mesh.ARRAY_TANGENT] = null
	var tool := SurfaceTool.new()
	tool.create_from_arrays(arrays)
	tool.generate_normals()
	return tool.commit()


static func hull(length: float, width: float, height: float) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rows := 18
	var cols := 10
	for r in rows + 1:
		var t := r / float(rows) # 0 stern, 1 bow
		var wide := width * 0.5 * (1.0 - pow(maxf(t - 0.35, 0.0) / 0.65, 2.2)) * lerpf(0.82, 1.0, minf(t * 3.0, 1.0))
		var rim := height * (1.0 + 0.35 * pow(t, 3.0) + 0.08 * (1.0 - t))
		var keel := height * 0.45 * pow(t, 5.0)
		for c in cols + 1:
			var a := (c / float(cols) * 2.0 - 1.0) * PI * 0.5
			var x := sin(a) * wide
			var y := lerpf(rim, keel, pow(cos(a), 0.65))
			tool.set_uv(Vector2(t, c / float(cols)))
			tool.add_vertex(Vector3(x, y, (0.5 - t) * length))
	for r in rows:
		for c in cols:
			var i := r * (cols + 1) + c
			for n in [i, i + cols + 1, i + 1, i + 1, i + cols + 1, i + cols + 2]:
				tool.add_index(n)
	tool.generate_normals()
	return tool.commit()


static func roof(size: Vector3) -> ArrayMesh:
	var prism := PrismMesh.new()
	prism.size = size
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, prism.get_mesh_arrays())
	return m
