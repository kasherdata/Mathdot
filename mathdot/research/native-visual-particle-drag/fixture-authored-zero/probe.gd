extends SceneTree
# Fixed synthetic native RD visual particle test. No arbitrary inputs, no user project.
const MODE := "particle_flag_mathdot_exact_quadratic_drag"
const ORIGIN := Vector3(0.0, 0.125, 0.0)
# Independent source reference: set_gravity submits this exact float vector only for authored zero.
const GRAVITY_DIRECTION_SENTINEL := Vector3(0.0, -0.000001, 0.0)
var failures := 0
var checks := 0
var rows: Array[Dictionary] = []

func _initialize() -> void:
	call_deferred("_run")

func check(ok: bool, what: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error("DRAG_FIXTURE_FAIL " + what)

func draw_step(p: RID, dt: float) -> void:
	RenderingServer.particles_request_process_time(p, dt, 0.0)
	RenderingServer.particles_request_process(p)
	RenderingServer.force_draw(false, 0.0)
	RenderingServer.force_sync()

func ref_step(v: Vector3, damping: float, dt: float, friction: bool, exact: bool, force: Vector3) -> Vector3:
	v += force * dt
	var s: float = v.length()
	if damping <= 0.0 or s <= 0.0:
		return v
	if friction:
		if s <= 0.001:
			return v
		if exact:
			return v * (maxf(0.001, s / (1.0 + 0.05 * damping * s * dt)) / s)
		return v * (maxf(0.0, s - s * s * damping * 0.05 * dt) / s)
	return v * (maxf(0.0, s - damping * dt) / s)

func run_case(label: String, initial: Vector3, damp: float, fps: int, count: int, friction: bool, opt: bool, force: Vector3, expected_exact: bool, eps: float, linear_accel: float = 0.0, radial_control: float = 0.0) -> Array[Vector3]:
	var mat := ParticleProcessMaterial.new()
	mat.gravity = force
	mat.attractor_interaction_enabled = false
	mat.turbulence_enabled = false
	mat.collision_mode = ParticleProcessMaterial.COLLISION_DISABLED
	mat.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DISABLE_Z, true)
	mat.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DAMPING_AS_FRICTION, friction)
	mat.set_param_max(ParticleProcessMaterial.PARAM_DAMPING, damp)
	mat.set_param_min(ParticleProcessMaterial.PARAM_DAMPING, damp)
	mat.set_param_max(ParticleProcessMaterial.PARAM_LINEAR_ACCEL,linear_accel)
	mat.set_param_min(ParticleProcessMaterial.PARAM_LINEAR_ACCEL,linear_accel)
	mat.set_param_max(ParticleProcessMaterial.PARAM_RADIAL_VELOCITY,radial_control)
	mat.set_param_min(ParticleProcessMaterial.PARAM_RADIAL_VELOCITY,radial_control)
	mat.set(MODE, opt)
	check(bool(mat.get(MODE)) == opt, label + " explicit mode")
	var p: RID = RenderingServer.particles_create()
	RenderingServer.particles_set_mode(p, RenderingServer.PARTICLES_MODE_2D)
	RenderingServer.particles_set_amount(p, 1)
	RenderingServer.particles_set_amount_ratio(p, 1.0)
	RenderingServer.particles_set_emitting(p, false)
	RenderingServer.particles_set_lifetime(p, 100.0)
	RenderingServer.particles_set_speed_scale(p, 0.0)
	RenderingServer.particles_set_fixed_fps(p, fps)
	RenderingServer.particles_set_fractional_delta(p, false)
	RenderingServer.particles_set_interpolate(p, false)
	RenderingServer.particles_set_use_local_coordinates(p, true)
	RenderingServer.particles_set_draw_passes(p, 0)
	RenderingServer.particles_set_emission_transform(p, Transform3D.IDENTITY)
	RenderingServer.particles_set_process_material(p, mat.get_rid())
	# Allocate buffers without an active particle. Manual emit sets inactive=false.
	draw_step(p, 0.0)
	var flags: int = RenderingServer.PARTICLES_EMIT_FLAG_POSITION | RenderingServer.PARTICLES_EMIT_FLAG_ROTATION_SCALE | RenderingServer.PARTICLES_EMIT_FLAG_VELOCITY
	RenderingServer.particles_emit(p, Transform3D(Basis.IDENTITY, ORIGIN), initial, Color.WHITE, Color(0, 0, 0, 0), flags)
	var dt: float = 1.0 / float(fps)
	var expected_position: Vector3 = ORIGIN
	var expected_velocity: Vector3 = initial
	var previous: Vector3 = ORIGIN
	var max_pos_error: float = 0.0
	var max_velocity_error: float = 0.0
	var trace: Array[Vector3] = []
	var reference_exact_steps := 0
	for step in range(count):
		draw_step(p, dt)
		var box: AABB = RenderingServer.particles_get_current_aabb(p)
		var actual: Vector3 = box.get_center()
		var controlled:=expected_position.normalized()*radial_control
		var acceleration:=expected_velocity.normalized()*linear_accel
		# Independently choose the declared model per step using authored inputs
		# and pre-force reference velocity, never measured GPU observations.
		# This fixture has no other enabled static features or accelerations.
		var bounded:=expected_velocity.is_finite() and expected_velocity.abs().x<=4096.0 and expected_velocity.abs().y<=4096.0 and expected_velocity.abs().z<=4096.0
		var step_exact:=opt and friction and force==Vector3.ZERO and linear_accel==0.0 and radial_control==0.0 and controlled==Vector3.ZERO and damp>0.0 and damp<=100.0 and dt>=0.0 and dt<=0.25 and bounded
		if step_exact:
			reference_exact_steps+=1
		# The legacy branch retains the submitted direction sentinel as force.
		# An explicitly authored identical nonzero vector is also real force.
		var effective_gravity:=force if force!=Vector3.ZERO else (Vector3.ZERO if step_exact else GRAVITY_DIRECTION_SENTINEL)
		expected_velocity = ref_step(expected_velocity, damp, dt, friction, step_exact, effective_gravity+acceleration)
		var expected_motion:=expected_velocity+controlled
		expected_position += expected_motion * dt
		var measured_velocity: Vector3 = (actual - previous) / dt
		var pos_error: float = actual.distance_to(expected_position)
		var velocity_error: float = measured_velocity.distance_to(expected_motion)
		check(actual.is_finite() and box.size == Vector3.ZERO and pos_error <= eps, label + " position " + str(step))
		check(measured_velocity.is_finite() and velocity_error <= (2.0 * eps / dt + 1e-6), label + " inferred velocity " + str(step))
		max_pos_error = maxf(max_pos_error, pos_error)
		max_velocity_error = maxf(max_velocity_error, velocity_error)
		previous = actual
		trace.append(actual)
	check(reference_exact_steps==(count if expected_exact else 0),label+" reference branch expectation")
	# Pause/no requested time must not advance the actual GPU particle.
	draw_step(p, 0.0)
	var frozen: Vector3 = RenderingServer.particles_get_current_aabb(p).get_center()
	check(frozen == previous, label + " no implicit render step")
	rows.append({"label": label, "samples": count, "reference_exact_steps": reference_exact_steps, "max_position_error": max_pos_error, "max_inferred_velocity_error": max_velocity_error, "final_position": [previous.x, previous.y, previous.z], "expected_final": [expected_position.x, expected_position.y, expected_position.z]})
	RenderingServer.free_rid(p)
	RenderingServer.force_sync()
	return trace

func compare_trace(a: Array[Vector3], b: Array[Vector3], eps: float, label: String) -> void:
	check(a.size() == b.size(), label + " length")
	for i in range(mini(a.size(), b.size())):
		check(a[i].distance_to(b[i]) <= eps, label + " parity " + str(i))

func check_uniform_lifecycle():
	var m:=ParticleProcessMaterial.new()
	m.gravity=Vector3.ZERO
	m.attractor_interaction_enabled=false
	m.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_DAMPING_AS_FRICTION,true)
	var rid:=m.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==null,"disabled material no authored-zero param")
	m.set(MODE,true)
	rid=m.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==true,"enabled authored-zero uniform")
	m.gravity=Vector3(0,-0.000001,0)
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==false,"authored sentinel does not activate")
	m.gravity=Vector3.ZERO
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==true,"gravity setter updates while eligible without get_rid")
	m.attractor_interaction_enabled=true
	rid=m.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==null,"ineligible removes candidate uniform")
	m.gravity=Vector3(0,-0.000002,0)
	m.attractor_interaction_enabled=false
	rid=m.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==false,"reenable captures latest truly authored force")
	m.set(MODE,false)
	rid=m.get_rid()
	RenderingServer.force_sync()
	check(RenderingServer.material_get_param(rid,"mathdot_authored_zero_gravity")==null,"disable clears candidate uniform")
func _run() -> void:
	if RenderingServer.get_rendering_device() == null:
		push_error("Actual RenderingDevice required; run visual Forward+ or Mobile, not headless")
		quit(2)
		return
	RenderingServer.set_render_loop_enabled(false)
	var probe := ParticleProcessMaterial.new()
	var has_mode := false
	for property in probe.get_property_list():
		if property.name == MODE:
			has_mode = true
	if not has_mode:
		push_error("Exact review engine mode not present")
		quit(2)
		return
	check(probe.get(MODE) == false, "default remains off")
	check_uniform_lifecycle()
	var legacy := run_case("stiff_legacy", Vector3(20, 0, 0), 100.0, 8, 8, true, false, Vector3.ZERO, false, 0.00005)
	var exact := run_case("stiff_opt", Vector3(20, 0, 0), 100.0, 8, 8, true, true, Vector3.ZERO, true, 0.00005)
	check(legacy[-1].distance_to(ORIGIN) < 0.00005 and exact[-1].x > 0.1, "legacy stops but authored opt-in retains movement")
	run_case("mild_legacy", Vector3(3, 1, 0), 10.0, 16, 16, true, false, Vector3.ZERO, false, 0.00005)
	run_case("mild_opt", Vector3(3, 1, 0), 10.0, 16, 16, true, true, Vector3.ZERO, true, 0.00005)
	var cutoff_legacy := run_case("cutoff_legacy", Vector3(0.0010001, 0, 0), 100.0, 4, 8, true, false, Vector3.ZERO, false, 0.00000003)
	var cutoff_exact := run_case("cutoff_opt", Vector3(0.0010001, 0, 0), 100.0, 4, 8, true, true, Vector3.ZERO, true, 0.00000003)
	check(cutoff_exact[-1].x > cutoff_legacy[-1].x + 0.0000001, "new cutoff differs intentionally")
	run_case("below_cutoff_opt", Vector3(0.0005, 0, 0), 100.0, 4, 4, true, true, Vector3.ZERO, true, 0.00000003)
	run_case("zero_opt", Vector3.ZERO, 100.0, 4, 4, true, true, Vector3.ZERO, true, 0.00000003)
	var linear_0 := run_case("linear_default", Vector3(5, 1, 0), 2.0, 16, 8, false, false, Vector3.ZERO, false, 0.00005)
	var linear_1 := run_case("linear_opt_flag_inert", Vector3(5, 1, 0), 2.0, 16, 8, false, true, Vector3.ZERO, false, 0.00005)
	compare_trace(linear_0, linear_1, 0.0, "nonfriction remains unchanged")
	var force_0 := run_case("force_default", Vector3(3, 1, 0), 10.0, 16, 8, true, false, Vector3(1, 0, 0), false, 0.00005)
	var force_1 := run_case("force_opt_fallback", Vector3(3, 1, 0), 10.0, 16, 8, true, true, Vector3(1, 0, 0), false, 0.00005)
	compare_trace(force_0, force_1, 0.0, "force fallback")
	var accel_0:=run_case("linear_acceleration_default",Vector3(3,1,0),10.0,16,8,true,false,Vector3.ZERO,false,0.00005,.5)
	var accel_1:=run_case("linear_acceleration_opt",Vector3(3,1,0),10.0,16,8,true,true,Vector3.ZERO,false,0.00005,.5)
	compare_trace(accel_0,accel_1,0.0,"nonzero acceleration fallback")
	var control_0:=run_case("radial_control_default",Vector3(3,1,0),10.0,16,8,true,false,Vector3.ZERO,false,0.00005,0.0,.5)
	var control_1:=run_case("radial_control_opt",Vector3(3,1,0),10.0,16,8,true,true,Vector3.ZERO,false,0.00005,0.0,.5)
	compare_trace(control_0,control_1,0.0,"nonzero controlled displacement fallback")
	var sentinel:=Vector3(0,-0.000001,0)
	var sentinel_0:=run_case("authored_sentinel_default",Vector3(3,1,0),10.0,16,8,true,false,sentinel,false,0.00005)
	var sentinel_1:=run_case("authored_sentinel_opt",Vector3(3,1,0),10.0,16,8,true,true,sentinel,false,0.00005)
	compare_trace(sentinel_0,sentinel_1,0.0,"authored sentinel force fallback")
	var tiny:=Vector3(0,-0.000002,0)
	var tiny_0:=run_case("tiny_real_force_default",Vector3(3,1,0),10.0,16,8,true,false,tiny,false,0.00005)
	var tiny_1:=run_case("tiny_real_force_opt",Vector3(3,1,0),10.0,16,8,true,true,tiny,false,0.00005)
	compare_trace(tiny_0,tiny_1,0.0,"tiny real force fallback")
	var cap_0 := run_case("overcap_default", Vector3(3, 1, 0), 101.0, 16, 8, true, false, Vector3.ZERO, false, 0.00005)
	var cap_1 := run_case("overcap_opt_fallback", Vector3(3, 1, 0), 101.0, 16, 8, true, true, Vector3.ZERO, false, 0.00005)
	compare_trace(cap_0, cap_1, 0.0, "damping cap fallback")
	var dt_0 := run_case("delta_default", Vector3(3, 1, 0), 10.0, 2, 4, true, false, Vector3.ZERO, false, 0.00005)
	var dt_1 := run_case("delta_opt_fallback", Vector3(3, 1, 0), 10.0, 2, 4, true, true, Vector3.ZERO, false, 0.00005)
	compare_trace(dt_0, dt_1, 0.0, "delta cap fallback")
	RenderingServer.force_draw(false, 0.0)
	RenderingServer.force_sync()
	print("NATIVE_VISUAL_PARTICLE_DRAG=" + JSON.stringify({"ok": failures == 0, "checks": checks, "failures": failures, "rows": rows}))
	quit(0 if failures == 0 else 1)
