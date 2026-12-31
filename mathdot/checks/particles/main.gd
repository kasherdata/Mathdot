extends Node3D
# Measures on the graphics card how evenly particles are spread. Every particle paints its own position into one pixel.
# Run it once as it is, and once with "-- even" to turn on the option.
const SIZE := 128
const PAINT := "
shader_type spatial;
render_mode unshaded, cull_disabled, depth_test_disabled, depth_draw_never, fog_disabled;
varying flat vec3 at;
void vertex() {
	at = MODEL_MATRIX[3].xyz;
	vec2 pixel = vec2(float(INSTANCE_ID % 128), float(INSTANCE_ID / 128)) + 0.5 + VERTEX.xy * 0.98;
	POSITION = vec4(pixel / 128.0 * 2.0 - 1.0, 0.5, 1.0);
}
void fragment() {
	ALBEDO = at * 0.25 + 0.5;
}
"

func measure(shape: int, speed: float, spread: float, flat: bool, flatness := 0.0) -> PackedVector3Array:
	var view := SubViewport.new()
	view.size = Vector2i(SIZE, SIZE)
	view.use_hdr_2d = true
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var cam := Camera3D.new()
	cam.position.z = 10
	view.add_child(cam)
	var process := ParticleProcessMaterial.new()
	process.emission_shape = shape
	process.emission_sphere_radius = 1.0
	process.gravity = Vector3.ZERO
	process.direction = Vector3(1, 0, 0)
	process.spread = spread
	process.flatness = flatness
	process.initial_velocity_min = speed
	process.initial_velocity_max = speed
	process.particle_flag_disable_z = flat
	var particles := GPUParticles3D.new()
	particles.amount = SIZE * SIZE
	particles.lifetime = 100.0
	particles.explosiveness = 1.0
	particles.fixed_fps = 60
	particles.interpolate = false
	particles.process_material = process
	particles.custom_aabb = AABB(Vector3.ONE * -50, Vector3.ONE * 100)
	var quad := QuadMesh.new()
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = PAINT
	quad.material = paint
	particles.draw_pass_1 = quad
	view.add_child(particles)
	await get_tree().create_timer(1.0).timeout
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	var result := PackedVector3Array()
	for y in SIZE:
		for x in SIZE:
			var c := image.get_pixel(x, y)
			result.push_back((Vector3(c.r, c.g, c.b) - Vector3.ONE * 0.5) * 4.0)
	view.queue_free()
	return result

# CPUParticles2D, measured by how bright the inside of the circle is.
func measure_2d() -> float:
	var view := SubViewport.new()
	view.size = Vector2i(256, 256)
	view.transparent_bg = true
	view.use_hdr_2d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	var particles := CPUParticles2D.new()
	particles.amount = 20000
	particles.lifetime = 100.0
	particles.explosiveness = 1.0
	particles.gravity = Vector2.ZERO
	particles.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
	particles.emission_sphere_radius = 120.0
	particles.position = Vector2(128, 128)
	particles.modulate = Color(0.2, 0.2, 0.2)
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	particles.material = mat
	view.add_child(particles)
	await get_tree().create_timer(0.5).timeout
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	var inside := 0.0
	var total := 0.0
	for y in 256:
		for x in 256:
			var light := image.get_pixel(x, y).r
			total += light
			if Vector2(x - 127.5, y - 127.5).length() < 60.0:
				inside += light
	view.queue_free()
	return 100.0 * inside / total

func share(points: PackedVector3Array, test: Callable) -> float:
	var count := 0
	for p in points:
		count += int(test.call(p))
	return 100.0 * count / points.size()

func _ready() -> void:
	if "even" in OS.get_cmdline_user_args():
		ProjectSettings.set_setting("rendering/particles/even_distribution", true)
	print(RenderingServer.get_video_adapter_name(), ", ", RenderingServer.get_current_rendering_method())
	var sphere := ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	var point := ParticleProcessMaterial.EMISSION_SHAPE_POINT
	var p := await measure(sphere, 0, 0, false)
	print("sphere, inner half of the radius: %.1f%% (even: 12.5%%), outside: %.1f%%" % [share(p, func(v: Vector3) -> bool: return v.length() < 0.5), share(p, func(v: Vector3) -> bool: return v.length() > 1.01)])
	p = await measure(sphere, 0, 0, true)
	print("2D circle, inner half of the radius: %.1f%% (even: 25%%)" % share(p, func(v: Vector3) -> bool: return v.length() < 0.5))
	for flatness: float in [0.0, 1.0]:
		p = await measure(point, 1.0, 45.0, false, flatness)
		var widest := 0.0
		var height := 0.0
		for v in p:
			widest = maxf(widest, rad_to_deg(v.angle_to(Vector3(1, 0, 0))))
			height = maxf(height, absf(v.normalized().y))
		print("45 degree spread, flatness %.0f: widest %.1f degrees, outside %.1f%%, highest %.2f" % [flatness, widest, share(p, func(v: Vector3) -> bool: return v.angle_to(Vector3(1, 0, 0)) > deg_to_rad(45.5)), height])
	p = await measure(point, 1.0, 180.0, false)
	print("180 degree spread, near the poles: %.1f%% (even: 6.0%%)" % share(p, func(v: Vector3) -> bool: return absf(v.normalized().y) > cos(deg_to_rad(20.0))))
	print("CPUParticles2D circle, inner half of the radius: %.1f%% (even: 25%%)" % await measure_2d())
	get_tree().quit()
