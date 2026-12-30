extends RefCounted
## A courtyard made by script, to look at fire, smoke and spells from a game
## camera: 17 m away, 45 degrees down, 40 degrees wide. Nothing in it comes from a game.


static func stone(color: Color, size: float, seed_: int, joints: bool = true) -> StandardMaterial3D:
	var noise := FastNoiseLite.new()
	noise.seed = seed_
	noise.frequency = 0.02
	noise.fractal_octaves = 5
	var side := 256
	var tiles := 4
	var picture := Image.create(side, side, false, Image.FORMAT_RGB8)
	var bumps := Image.create(side, side, false, Image.FORMAT_RGB8)
	var random := RandomNumberGenerator.new()
	random.seed = seed_
	var shades: Array[float] = []
	for i in tiles * tiles:
		shades.append(random.randf_range(0.8, 1.12))
	for y in side:
		for x in side:
			var n: float = noise.get_noise_2d(x * 1.7, y * 1.7)
			var row: int = y * tiles / side
			var shift: int = (row % 2) * side / tiles / 2
			var column: int = ((x + shift) % side) * tiles / side
			var fx: float = fposmod(float((x + shift) * tiles) / side, 1.0)
			var fy: float = fposmod(float(y * tiles) / side, 1.0)
			var edge: float = minf(minf(fx, 1.0 - fx), minf(fy, 1.0 - fy))
			var joint: float = smoothstep(0.015, 0.05, edge) if joints else 1.0
			var shade: float = (0.8 + n * 0.45) * shades[row * tiles + column] * lerpf(0.35, 1.0, joint)
			picture.set_pixel(x, y, Color(color.r * shade, color.g * shade, color.b * shade))
			bumps.set_pixel(x, y, Color.WHITE * clampf(joint * 0.7 + n * 0.3, 0.0, 1.0))
	bumps.bump_map_to_normal_map(5.0)
	picture.generate_mipmaps()
	bumps.generate_mipmaps()
	var material := StandardMaterial3D.new()
	material.albedo_texture = ImageTexture.create_from_image(picture)
	material.normal_enabled = true
	material.normal_texture = ImageTexture.create_from_image(bumps)
	material.uv1_triplanar = true
	material.uv1_world_triplanar = true
	material.uv1_scale = Vector3.ONE / (size * tiles)
	material.roughness = 0.75
	return material


static func part(parent: Node3D, mesh: Mesh, material: Material, at: Vector3, turn: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	parent.add_child(node)
	node.position = at
	node.rotation = turn
	return node


## Gives a mesh a body, so that things, and gas, bump into it. `how`: plain shapes,
## "mesh" for its triangles or "hull" for a convex body, as imported levels have them.
static func solid(node: MeshInstance3D, how: String = "plain") -> void:
	var shape: Shape3D
	if how == "mesh":
		shape = node.mesh.create_trimesh_shape()
	elif how == "hull":
		shape = node.mesh.create_convex_shape()
	elif node.mesh is BoxMesh:
		shape = BoxShape3D.new()
		(shape as BoxShape3D).size = (node.mesh as BoxMesh).size
	else:
		shape = CylinderShape3D.new()
		(shape as CylinderShape3D).radius = (node.mesh as CylinderMesh).bottom_radius
		(shape as CylinderShape3D).height = (node.mesh as CylinderMesh).height
	var body := StaticBody3D.new()
	var form := CollisionShape3D.new()
	form.shape = shape
	body.add_child(form)
	node.add_child(body)


static func box(size: Vector3) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = size
	return mesh


static func cylinder(top: float, bottom: float, height: float, sides: int = 24) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	mesh.radial_segments = sides
	return mesh


static func person(parent: Node3D, at: Vector3, color: Color, turn: float = 0.0) -> Node3D:
	var body := Node3D.new()
	parent.add_child(body)
	body.position = at
	body.rotation.y = turn
	var cloth := StandardMaterial3D.new()
	cloth.albedo_color = color
	cloth.roughness = 0.85
	var skin := StandardMaterial3D.new()
	skin.albedo_color = Color(0.62, 0.42, 0.3)
	skin.roughness = 0.6
	var solid_body := AnimatableBody3D.new()
	solid_body.sync_to_physics = false
	var form := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.28
	capsule.height = 1.8
	form.shape = capsule
	form.position.y = 0.9
	solid_body.add_child(form)
	body.add_child(solid_body)
	part(body, cylinder(0.17, 0.3, 1.0), cloth, Vector3(0, 0.5, 0))
	part(body, cylinder(0.2, 0.17, 0.5), cloth, Vector3(0, 1.22, 0))
	var head := SphereMesh.new()
	head.radius = 0.13
	head.height = 0.28
	part(body, head, skin, Vector3(0, 1.66, 0))
	for side: float in [-1.0, 1.0]:
		var arm := CapsuleMesh.new()
		arm.radius = 0.06
		arm.height = 0.65
		part(body, arm, cloth, Vector3(0.25 * side, 1.18, -0.05), Vector3(0.25, 0, 0.18 * side))
	return body


## A stone stand with a bronze bowl. The fire goes 1.05 m above its foot.
static func brazier(parent: Node3D, at: Vector3) -> Node3D:
	var node := Node3D.new()
	parent.add_child(node)
	node.position = at
	var bronze := StandardMaterial3D.new()
	bronze.albedo_color = Color(0.42, 0.26, 0.12)
	bronze.metallic = 0.9
	bronze.roughness = 0.4
	part(node, cylinder(0.1, 0.22, 0.85), bronze, Vector3(0, 0.42, 0))
	part(node, cylinder(0.34, 0.14, 0.24), bronze, Vector3(0, 0.95, 0))
	var coal := StandardMaterial3D.new()
	coal.albedo_color = Color(0.05, 0.03, 0.03)
	coal.emission_enabled = true
	coal.emission = Color(1.0, 0.25, 0.04)
	coal.emission_energy_multiplier = 1.2
	part(node, cylinder(0.29, 0.29, 0.02), coal, Vector3(0, 1.05, 0))
	return node


## Things in the way of the fire: a free wall and a pillar, a roof on two posts, or a shut room.
static func obstacles(root: Node3D, what: String, how: String) -> void:
	var wall := stone(Color(0.52, 0.45, 0.37), 0.5, 8)
	if what == "roof":
		solid(part(root, box(Vector3(2.6, 0.16, 2.2)), wall, Vector3(0, 2.0, 0)), how)
		for x: float in [-1.15, 1.15]:
			solid(part(root, box(Vector3(0.2, 1.92, 0.2)), wall, Vector3(x, 0.96, -0.9)), how)
		return
	if what == "room":
		# Shut on all sides and turned, with walls thinner than a cell. Nothing may get out.
		var room := Node3D.new()
		root.add_child(room)
		room.rotation = Vector3(0, 0.5, 0)
		for side: float in [-1.0, 1.0]:
			solid(part(room, box(Vector3(1.64, 1.6, 0.04)), wall, Vector3(0, 0.8, 0.8 * side)), how)
			solid(part(room, box(Vector3(0.04, 1.6, 1.64)), wall, Vector3(0.8 * side, 0.8, 0)), how)
		solid(part(room, box(Vector3(1.64, 0.04, 1.64)), wall, Vector3(0, 1.6, 0)), how)
		return
	solid(part(root, box(Vector3(3.2, 1.5, 0.3)), wall, Vector3(0.2, 0.75, -1.0), Vector3(0, 0.25, 0)), how)
	solid(part(root, cylinder(0.3, 0.3, 2.4), wall, Vector3(1.25, 1.2, 0.75)), how)


static func build(root: Node3D, day: bool) -> void:
	var ground := stone(Color(0.46, 0.42, 0.37), 0.75, 3)
	var wall := stone(Color(0.52, 0.45, 0.37), 0.5, 8)
	var wood := stone(Color(0.3, 0.19, 0.11), 0.3, 5, false)
	solid(part(root, box(Vector3(40, 0.4, 40)), ground, Vector3(0, -0.2, 0)))
	part(root, box(Vector3(24, 3.4, 0.8)), wall, Vector3(0, 1.7, -7.5))
	part(root, box(Vector3(0.8, 2.2, 14)), wall, Vector3(-9.5, 1.1, -1.0))
	for x: float in [-6.0, -2.0, 2.0, 6.0]:
		part(root, cylinder(0.36, 0.42, 3.8), wall, Vector3(x, 1.9, -5.6))
		part(root, box(Vector3(1.1, 0.3, 1.1)), wall, Vector3(x, 3.95, -5.6))
	for spot: Vector3 in [Vector3(6.4, 0.45, -3.4), Vector3(7.4, 0.45, -3.0), Vector3(6.8, 1.35, -3.3)]:
		part(root, box(Vector3.ONE * 0.9), wood, spot, Vector3(0, spot.x * 1.3, 0))
	part(root, cylinder(0.4, 0.4, 1.0), wood, Vector3(-7.6, 0.5, -3.2))

	var sun := DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 45.0
	sun.light_angular_distance = 0.5
	sun.rotation_degrees = Vector3(-48, 35, 0) if day else Vector3(-55, -40, 0)
	sun.light_color = Color(1.0, 0.93, 0.82) if day else Color(0.55, 0.68, 1.0)
	sun.light_energy = 2.2 if day else 0.22
	root.add_child(sun)

	var world := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.02, 0.025, 0.04)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.6, 0.7, 0.9) if day else Color(0.3, 0.38, 0.6)
	e.ambient_light_energy = 0.55 if day else 0.22
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.ssao_enabled = true
	e.ssao_intensity = 3.0
	e.glow_enabled = true
	e.glow_intensity = 0.6
	e.glow_bloom = 0.03
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	world.environment = e
	root.add_child(world)


static func camera(root: Node3D, target: Vector3, distance: float) -> Camera3D:
	var view := Camera3D.new()
	view.fov = 40.0
	root.add_child(view)
	view.position = target + Vector3(0, 1, 1).normalized() * distance
	view.look_at(target)
	return view
