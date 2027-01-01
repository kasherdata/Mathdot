extends SceneTree
# Ordinary single-particle emission, no manual emit; actual renderer AABB readback.
const MODE := "particle_flag_mathdot_exact_quadratic_drag"
const EPS := 0.00012
var failures := 0
var checks := 0
var rows: Array[Dictionary] = []
func _initialize() -> void:
	call_deferred("_run")
func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("DRAG_3D_FAIL " + label)
func draw_step(p: RID, dt: float) -> void:
	RenderingServer.particles_request_process_time(p, dt, 0.0)
	RenderingServer.particles_request_process(p)
	RenderingServer.force_draw(false, 0.0)
	RenderingServer.force_sync()
func set_fixed(mat: ParticleProcessMaterial, param: int, value: float) -> void:
	mat.set_param_max(param, value)
	mat.set_param_min(param, value)
func reference(v: float, damp: float, dt: float, exact: bool, force: float, friction: bool) -> float:
	v += force * dt
	if damp <= 0:
		return v
	if not friction:
		return maxf(0.0, v - damp * dt)
	if v <= 0.001:
		return v
	if exact:
		return maxf(0.001, v / (1.0 + 0.05 * damp * v * dt))
	return maxf(0.0, v - 0.05 * damp * v * v * dt)
func case_run(label: String, speed: float, damp: float, fps: int, force: float, opt: bool, expected_exact: bool, collision: bool = false, friction: bool = true) -> Array[Vector3]:
	var mat := ParticleProcessMaterial.new()
	mat.gravity = Vector3(0, 0, force)
	mat.direction = Vector3(0, 0, 1)
	mat.spread = 0.0
	mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE_SURFACE
	mat.emission_sphere_radius = 2.0
	mat.attractor_interaction_enabled = false
	mat.turbulence_enabled = false
	mat.collision_mode = ParticleProcessMaterial.COLLISION_RIGID if collision else ParticleProcessMaterial.COLLISION_DISABLED
	mat.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DISABLE_Z, false)
	mat.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DAMPING_AS_FRICTION, friction)
	set_fixed(mat, ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, speed)
	set_fixed(mat, ParticleProcessMaterial.PARAM_DAMPING, damp)
	mat.set(MODE, opt)
	check(bool(mat.get(MODE)) == opt, label + " mode")
	var p := RenderingServer.particles_create()
	RenderingServer.particles_set_mode(p, RenderingServer.PARTICLES_MODE_3D)
	RenderingServer.particles_set_amount(p, 1)
	RenderingServer.particles_set_amount_ratio(p, 1.0)
	RenderingServer.particles_set_lifetime(p, 100.0)
	RenderingServer.particles_set_speed_scale(p, 0.0)
	RenderingServer.particles_set_fixed_fps(p, fps)
	RenderingServer.particles_set_fractional_delta(p, false)
	RenderingServer.particles_set_interpolate(p, false)
	RenderingServer.particles_set_use_local_coordinates(p, true)
	RenderingServer.particles_set_draw_passes(p, 0)
	RenderingServer.particles_set_emission_transform(p, Transform3D.IDENTITY)
	RenderingServer.particles_set_process_material(p, mat.get_rid())
	RenderingServer.particles_set_emitting(p, true)
	var dt := 1.0 / float(fps)
	var velocity := speed
	var expected := Vector3.ZERO
	var spawn := Vector3.ZERO
	var previous := Vector3.ZERO
	var trace: Array[Vector3] = []
	var max_error := 0.0
	for i in range(8):
		draw_step(p, dt)
		RenderingServer.particles_set_emitting(p, false)
		var box := RenderingServer.particles_get_current_aabb(p)
		var actual := box.get_center()
		velocity = reference(velocity, damp, dt, expected_exact, force, friction)
		expected.z += velocity * dt
		if i == 0:
			spawn = actual - expected
			# Independent sphere invariant rejects missing/inactive emission and wrong initial position.
			check(absf(spawn.length() - 2.0) <= EPS, label + " authored spawn radius")
		else:
			var observed_velocity := (actual - previous) / dt
			check(observed_velocity.distance_to(Vector3(0, 0, velocity)) <= 2.0 * EPS / dt, label + " inferred velocity " + str(i))
		var error := (actual - spawn).distance_to(expected)
		check(actual.is_finite() and box.size == Vector3.ZERO and error <= EPS, label + " step " + str(i))
		max_error = maxf(max_error, error)
		previous = actual
		trace.append(actual - spawn)
	draw_step(p, 0.0)
	check(RenderingServer.particles_get_current_aabb(p).get_center() == previous, label + " frozen")
	rows.append({"label": label, "max_relative_position_error": max_error, "end_z": trace[-1].z, "expected_z": expected.z})
	RenderingServer.free_rid(p)
	RenderingServer.force_sync()
	return trace
func compare(a: Array[Vector3], b: Array[Vector3], label: String) -> void:
	for i in range(a.size()):
		check(a[i].distance_to(b[i]) <= 2.0 * EPS, label + " " + str(i))
func _run() -> void:
	var backend := RenderingServer.get_current_rendering_method()
	if backend not in ["gl_compatibility", "mobile", "forward_plus"] or DisplayServer.get_name() == "headless":
		push_error("Visual renderer required; no headless fallback")
		quit(2)
		return
	RenderingServer.set_render_loop_enabled(false)
	var mat := ParticleProcessMaterial.new()
	var has_mode := false
	for property in mat.get_property_list():
		if property.name == MODE:
			has_mode = true
	if not has_mode:
		push_error("Review engine property absent")
		quit(2)
		return
	check(mat.get(MODE) == false, "default off")
	var legacy := case_run("pure_legacy", 4.0, 10.0, 16, 0.0, false, false)
	var exact := case_run("pure_opt", 4.0, 10.0, 16, 0.0, true, true)
	check(exact[-1].z > legacy[-1].z + 0.02, "authored exact mode retains more travel")
	compare(case_run("force_off", 4.0, 10.0, 16, 1.0, false, false), case_run("force_opt_refused", 4.0, 10.0, 16, 1.0, true, false), "force refusal")
	# No collider attached: tests compile-time collision-mode exclusion, not contact response.
	compare(case_run("rigid_off", 4.0, 10.0, 16, 0.0, false, false, true), case_run("rigid_opt_refused", 4.0, 10.0, 16, 0.0, true, false, true), "collision mode refusal")
	compare(case_run("cap_off", 1.0, 101.0, 16, 0.0, false, false), case_run("cap_refused", 1.0, 101.0, 16, 0.0, true, false), "damping cap refusal")
	compare(case_run("delta_off", 1.0, 10.0, 2, 0.0, false, false), case_run("delta_refused", 1.0, 10.0, 2, 0.0, true, false), "delta cap refusal")
	compare(case_run("linear_off", 4.0, 2.0, 16, 0.0, false, false, false, false), case_run("linear_inert", 4.0, 2.0, 16, 0.0, true, false, false, false), "linear inert")
	print("NATIVE_VISUAL_PARTICLE_DRAG_3D=" + JSON.stringify({"backend": backend, "ok": failures == 0, "checks": checks, "failures": failures, "rows": rows}))
	quit(0 if failures == 0 else 1)
