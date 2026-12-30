extends RefCounted
## The same effects the usual way: flat pictures that always face the camera, moved by
## Godot's GPUParticles3D, with a lamp of steady strength. Flames play a sheet of 64
## pictures, smoke is lit by the lamps like any other surface. See bake_cards.gd.


static func make(spot: Node3D, fx: String) -> void:
	match fx:
		"brazier": _fire(spot, 4, 0.7, Vector3(0.1, 0, 0.1), 3.0, 7.0)
		"torch": _fire(spot, 2, 0.35, Vector3(0.02, 0, 0.02), 1.8, 6.0)
		"campfire": _fire(spot, 8, 1.2, Vector3(0.25, 0, 0.25), 4.0, 11.0)
		"ground": _fire(spot, 20, 0.75, Vector3(0.95, 0, 0.95), 3.0, 7.0)
		"pillar":
			_flames(spot, 30, 1.6, Vector3(0.45, 0.2, 0.45), 4.5, false)
			_smoke(spot, 14, 1.8, Vector3(0.5, 0, 0.5), Color(0.3, 0.28, 0.27, 0.5), 3.0, 3.0, false)
			_sparks(spot, 110, 4.0, false)
			_lamp(spot, Vector3(0, 1.5, 0), 9.0, 13.0)
		"fireball":
			_flames(spot, 24, 0.75, Vector3(0.05, 0.05, 0.05), 0.3, false, 0.22)
			_sparks(spot, 60, 2.0, false)
			_lamp(spot, Vector3.ZERO, 4.0, 8.0)
		"explosion":
			_flames(spot, 26, 1.7, Vector3(0.3, 0.3, 0.3), 4.0, true, 0.55)
			_smoke(spot, 22, 2.0, Vector3(0.6, 0.4, 0.6), Color(0.36, 0.34, 0.33, 0.8), 2.4, 1.6, true)
			_sparks(spot, 170, 11.0, true)
			_lamp(spot, Vector3(0, 1.4, 0), 14.0, 13.0, 0.9)
		"ring":
			_flames(spot, 48, 1.2, Vector3(0.4, 0.1, 0.4), 9.0, true, 0.6, true)
			_sparks(spot, 200, 5.0, true)
			_lamp(spot, Vector3(0, 1.0, 0), 10.0, 13.0, 0.9)
		"frost":
			_smoke(spot, 34, 1.7, Vector3(0.4, 0.1, 0.4), Color(0.82, 0.9, 1.0, 0.7), 5.0, 1.2, true)
			_sparks(spot, 190, 6.5, true, Color(0.7, 0.9, 1.0))
			_lamp(spot, Vector3(0, 0.8, 0), 6.0, 9.0, 0.5, Color(0.45, 0.8, 1.0))
		"arcane":
			_sparks(spot, 160, 1.6, false, Color(0.6, 0.35, 1.0))
			_flames(spot, 14, 0.9, Vector3(0.6, 0.1, 0.6), 0.6, false, 0.9, false, Color(0.45, 0.5, 6.0))
			_lamp(spot, Vector3(0, 0.8, 0), 3.0, 8.0, 0.0, Color(0.55, 0.3, 1.0))
		"smoke":
			_smoke(spot, 40, 1.2, Vector3(0.15, 0, 0.15), Color(0.5, 0.49, 0.48, 0.5), 1.1, 3.2, false)
		"puff":
			_smoke(spot, 26, 1.9, Vector3(0.5, 0.4, 0.5), Color(0.55, 0.54, 0.55, 0.85), 3.0, 1.4, true)
		"poison":
			_smoke(spot, 26, 1.9, Vector3(1.6, 0.1, 1.6), Color(0.5, 0.72, 0.22, 0.45), 0.2, 2.5, false)
			_sparks(spot, 26, 0.5, false, Color(0.6, 1.0, 0.25))


static func _fire(spot: Node3D, count: int, size: float, spread: Vector3, energy: float, reach: float) -> void:
	_flames(spot, count, size, spread, 0.12, false)
	_sparks(spot, count * 3, 1.0, false)
	_smoke(spot, 5, size * 0.8, spread, Color(0.36, 0.34, 0.33, 0.25), 0.7, 2.5, false)
	_lamp(spot, Vector3(0, size * 0.7, 0), energy, reach)


static func _particles(spot: Node3D, count: int, life: float, burst: bool) -> GPUParticles3D:
	var node := GPUParticles3D.new()
	node.amount = count
	node.lifetime = life
	node.one_shot = burst
	node.explosiveness = 0.92 if burst else 0.0
	node.preprocess = 0.0 if burst else life
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_aabb = AABB(Vector3.ONE * -8.0, Vector3.ONE * 16.0)
	spot.add_child(node)
	return node


static func _motion(spread: Vector3, speed: float, cone: float) -> ParticleProcessMaterial:
	var motion := ParticleProcessMaterial.new()
	motion.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	motion.emission_box_extents = spread
	motion.direction = Vector3.UP
	motion.spread = cone
	motion.initial_velocity_min = speed * 0.6
	motion.initial_velocity_max = speed
	motion.gravity = Vector3.ZERO
	return motion


static func _fade(color: Color, rise: float, fall: float) -> GradientTexture1D:
	var g := Gradient.new()
	g.set_color(0, Color(color, 0.0))
	g.set_color(1, Color(color, 0.0))
	g.add_point(rise, color)
	g.add_point(fall, color)
	var texture := GradientTexture1D.new()
	texture.gradient = g
	return texture


static func _card(picture: String, size: float) -> QuadMesh:
	var card := QuadMesh.new()
	card.size = Vector2.ONE * size
	var look := StandardMaterial3D.new()
	look.albedo_texture = load("res://cards/%s.png" % picture)
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.vertex_color_use_as_albedo = true
	card.material = look
	return card


static func _grow(from: float, to: float) -> CurveTexture:
	var curve := Curve.new()
	curve.max_value = maxf(1.0, to)
	curve.add_point(Vector2(0, from))
	curve.add_point(Vector2(1, to))
	var texture := CurveTexture.new()
	texture.curve = curve
	return texture


static func _flames(spot: Node3D, count: int, size: float, spread: Vector3, speed: float, burst: bool, life: float = 0.9,
		flat: bool = false, tint: Color = Color(2.2, 2.0, 1.8)) -> void:
	var node := _particles(spot, count, life, burst)
	var card := _card("flame", size)
	card.center_offset = Vector3(0, 0.0 if burst else size * 0.42, 0)
	var look := card.material as StandardMaterial3D
	look.particles_anim_h_frames = 8
	look.particles_anim_v_frames = 8
	look.particles_anim_loop = true
	node.draw_pass_1 = card
	var motion := _motion(spread, speed, 180.0 if burst else 10.0)
	if flat:
		motion.direction = Vector3.RIGHT
		motion.flatness = 1.0
		motion.damping_min = 3.0
		motion.damping_max = 6.0
	motion.anim_speed_min = life * 24.0 / 64.0
	motion.anim_speed_max = motion.anim_speed_min
	motion.anim_offset_max = 1.0
	motion.scale_min = 0.8
	motion.scale_max = 1.2
	motion.color_ramp = _fade(tint, 0.15, 0.65)
	node.process_material = motion


static func _smoke(spot: Node3D, count: int, size: float, spread: Vector3, color: Color, speed: float, life: float, burst: bool) -> void:
	var node := _particles(spot, count, life, burst)
	var card := _card("puff", size)
	(card.material as StandardMaterial3D).shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	(card.material as StandardMaterial3D).roughness = 1.0
	(card.material as StandardMaterial3D).metallic_specular = 0.0
	node.draw_pass_1 = card
	var motion := _motion(spread, speed, 90.0 if burst else 14.0)
	motion.angle_max = 360.0
	motion.angular_velocity_min = -30.0
	motion.angular_velocity_max = 30.0
	if burst:
		motion.damping_min = speed * 1.2
		motion.damping_max = speed * 1.6
	motion.scale_curve = _grow(0.45, 1.3)
	motion.color_ramp = _fade(color, 0.12, 0.45)
	node.process_material = motion


static func _sparks(spot: Node3D, count: int, speed: float, burst: bool, color: Color = Color(1.0, 0.58, 0.2)) -> void:
	var node := _particles(spot, count, 1.0, burst)
	var card := _card("spark", 0.05)
	(card.material as StandardMaterial3D).blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	node.draw_pass_1 = card
	var motion := _motion(Vector3(0.15, 0.05, 0.15), speed, 80.0 if burst else 30.0)
	motion.gravity = Vector3(0, -6.0 if burst else 0.3, 0)
	motion.scale_min = 0.5
	motion.scale_max = 1.2
	motion.color_ramp = _fade(color * 5.0, 0.03, 0.4)
	node.process_material = motion


static func _lamp(spot: Node3D, at: Vector3, energy: float, reach: float, fade: float = 0.0, color: Color = Color(1.0, 0.55, 0.2)) -> void:
	var lamp := OmniLight3D.new()
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = reach
	spot.add_child(lamp)
	lamp.position = at
	if fade > 0.0:
		lamp.create_tween().tween_property(lamp, "light_energy", 0.0, fade)
