extends "res://showcase.gd"
## Opt-in repaired native SpellFX3D in pinned ordinary harbor.
## The blue Arcane orb (kind 3) is the closest EXISTING preset to future fire.
const Spell = preload("res://spell_baseline/spell_fx.gd")
const KINDS := [3, 8, 10, 0]
const LABELS := ["arcane_orb_fire_slot", "ice_bloom", "holy_light", "shockwave"]
const PHASE_TIMES := [0.20, 0.46, 0.63]
const PHASE_NAMES := ["gather", "release", "hit"]
const CENTER := Vector3(0.30, 0.65, 1.0)
const SPELL_ORIGIN := Vector3(1.15, 0.0, 1.0)
const VIEW_DIR := Vector3(0.14, 0.26, 1.0)
const DISTANCES := [14.0, 3.2]
const VIEW_NAMES := ["gameplay14m", "close3p2m"]
const LIGHTING := ["low_sun", "night"]

var native_spells: Array = []
var records: Array = []
var check_count := 0
var out_dir := ""

func require_true(ok: bool, reason: String) -> bool:
	check_count += 1
	if not ok:
		push_error("SPELL_HARBOR_REFUSED " + reason)
		get_tree().quit(2)
	return ok

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	# Unique flags avoid triggering the base showcase's check/capture paths.
	if not require_true(not ("--capture" in args or "--check" in args or "--reference" in args or "--masonry-relief" in args), "incompatible base/alternate mode flags"):
		return
	var capture_mode := "--spell-capture" in args
	var check_mode := "--spell-check" in args
	if not require_true(capture_mode != check_mode, "choose exactly one --spell-capture or --spell-check"):
		return
	if not require_true(ClassDB.class_exists("MathdotSpellFX3D"), "linked native MathdotSpellFX3D required; no reference fallback"):
		return
	await super._ready()
	if not require_true(missing.is_empty() and avatar != null and geometry_count >= 100 and instances.size() == 8 and not masonry_relief, "pinned ordinary harbor missing geometry or avatar"):
		return
	# Existing spell gallery used default glow; hold this value fixed for all
	# ordinary no-spell controls, light-only controls and effect samples.
	world.environment.glow_enabled = true
	for k in KINDS:
		var s = Spell.new()
		s.kind = k
		s.authored_four = true
		s.quality = 2
		s.cast_shadows = false
		s.allow_reference = false
		s.position = SPELL_ORIGIN
		add_child(s)
		if not require_true(s.prepare(), "prepare " + str(k) + ": " + str(s.last_error)):
			return
		if not require_true(s.timing != null and s.timing.get_class() == "MathdotSpellFX3D", "expected actual native timing class " + str(k)):
			return
		if not require_true(s.body.mesh.get_surface_count() == 1 and s.body.mesh.surface_get_array_index_len(0) > 0, "actual authored mesh " + str(k)):
			return
		native_spells.append(s)
		if not require_true(inactive(s), "prepared spell must be invisible and idle"):
			return
	if check_mode:
		run_native_checks()
		return
	if not require_true(RenderingServer.get_current_rendering_method() == "forward_plus" and RenderingServer.get_current_rendering_driver_name() == "vulkan" and DisplayServer.get_name().to_lower() != "headless", "actual Forward+ Vulkan display required"):
		return
	out_dir = OS.get_environment("DOTS_ARTIFACT_DIR")
	if not require_true(not out_dir.is_empty() and out_dir.is_absolute_path(), "absolute DOTS_ARTIFACT_DIR required"):
		return
	if not require_true(DirAccess.make_dir_recursive_absolute(out_dir) == OK and not FileAccess.file_exists(out_dir.path_join("spell_repair.json")), "fresh output directory required"):
		return
	await capture_baselines()

func inactive(s) -> bool:
	var l: OmniLight3D = s.timing.get_spell_light()
	return not s.active and not s.timing.is_active() and not s.is_processing() and not s.timing.is_processing() and not s.body.visible and s.authored != null and not s.authored.visible and (s.overlay == null or not s.overlay.visible) and l != null and not l.visible and is_zero_approx(l.light_energy)

func all_inactive() -> bool:
	for s in native_spells:
		if not inactive(s):
			return false
	return true

func start_native(s) -> bool:
	return s.start_spell(s.kind + 17, 0.35, 0.20, 0.16, 0.75, true)

func phase_correct(s, phase: int, expected_time: float) -> bool:
	var l: OmniLight3D = s.timing.get_spell_light()
	return s.active and s.timing.is_active() and not s.is_processing() and not s.timing.is_processing() and s.timing.get_phase() == phase and absf(float(s.timing.get_elapsed()) - expected_time) < 0.000001 and s.timing.get_alpha() > 0.0 and not s.body.visible and s.authored != null and s.authored.visible and l != null and l.visible and l.light_color.is_equal_approx(s.active_tint()) and l.light_energy > 0.0 and is_equal_approx(l.light_energy, float(s.timing.get_current_energy())) and is_equal_approx(l.omni_range, 3.8) and not l.shadow_enabled

func run_native_checks() -> void:
	for s in native_spells:
		if not require_true(start_native(s), "native start " + str(s.kind)):
			return
		var before := 0.0
		for p in PHASE_TIMES.size():
			var target: float = PHASE_TIMES[p]
			if not require_true(s.advance_seconds(target - before) and phase_correct(s, p, target), "native phase " + str(s.kind) + "/" + PHASE_NAMES[p]):
				return
			before = target
		s.stop_spell()
		if not require_true(all_inactive(), "all stopped, no native or visual work"):
			return
	print("SPELL_HARBOR_NATIVE_CHECKS checks=", check_count, " failures=0 four_presets=true native=true no_images=true")
	cleanup()
	get_tree().quit(0)

func vec(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

func observed_batches(s) -> Array:
	var actual := []
	for node in s.authored.batches:
		var mm: MultiMesh = node.multimesh
		var nonzero := 0
		for i in mm.instance_count:
			if mm.get_instance_custom_data(i).a > 0.0001:
				nonzero += 1
		actual.append({"instances": mm.instance_count, "nonzero_alpha": nonzero})
	return actual

func state(s) -> Dictionary:
	var l: OmniLight3D = s.timing.get_spell_light()
	return {
		"native_class": s.timing.get_class(),
		"kind": s.kind,
		"preset_name": ("Fire orb" if s.kind == 3 else Spell.NAMES[s.kind]),
		"authored_visible": s.authored.visible,
		"batches": observed_batches(s),
		"crystal_instances": s.authored.crystal_nodes.size(),
		"seed": s.kind + 17,
		"quality": s.quality,
		"elapsed": s.timing.get_elapsed(),
		"phase": s.timing.get_phase(),
		"progress": s.timing.get_progress(),
		"alpha": s.timing.get_alpha(),
		"scale": s.timing.get_scale_factor(),
		"light_energy": l.light_energy,
		"light_color": [l.light_color.r, l.light_color.g, l.light_color.b],
		"light_radius": l.omni_range,
		"light_position": vec(l.global_position),
		"light_visible": l.visible,
		"shadows": l.shadow_enabled,
		"body_visible": s.body.visible,
		"overlay_visible": s.overlay != null and s.overlay.visible,
		"legacy_hidden_body_triangles": s.body.mesh.surface_get_array_index_len(0) / 3,
		"legacy_hidden_overlay_triangles": s.overlay.mesh.get_mesh_arrays()[Mesh.ARRAY_INDEX].size() / 3 if s.overlay != null else 0
	}

func fixed_view(view: int) -> void:
	camera.position = CENTER + VIEW_DIR.normalized() * float(DISTANCES[view])
	camera.look_at(CENTER)

func draw_image(filename: String, metadata: Dictionary, effect = null) -> bool:
	for j in 5:
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
	if effect != null:
		if not require_true(absf(float(effect.timing.get_elapsed()) - float(metadata.effect.elapsed)) < 0.000001, "manual native effect advanced during settling"):
			return false
	var img := get_viewport().get_texture().get_image()
	var path := out_dir.path_join(filename)
	if not require_true(img != null and not img.is_empty() and img.get_size() == Vector2i(960, 540) and not FileAccess.file_exists(path), "actual viewport dimensions/fresh file"):
		return false
	if not require_true(img.save_png(path) == OK, "saving actual viewport PNG"):
		return false
	metadata.filename = filename
	metadata.sha256 = FileAccess.get_sha256(path)
	metadata.camera_position = vec(camera.global_position)
	metadata.camera_target = vec(CENTER)
	metadata.camera_fov = camera.fov
	metadata.hero_position = vec(avatar.global_position)
	metadata.spell_origin = vec(SPELL_ORIGIN)
	metadata.glow_enabled = world.environment.glow_enabled
	records.append(metadata)
	print("SPELL_HARBOR_CAPTURE ", filename)
	return true

func capture_baselines() -> void:
	for light_mode in LIGHTING:
		set_light(light_mode)
		for v in DISTANCES.size():
			fixed_view(v)
			var suffix: String = VIEW_NAMES[v] + "_" + light_mode
			if not require_true(all_inactive(), "ordinary no-spell control not idle"):
				return
			if not await draw_image("ordinary_" + suffix + ".png", {"mode": "ordinary_no_spell", "view": VIEW_NAMES[v], "lighting": light_mode}):
				return
			for i in native_spells.size():
				var s = native_spells[i]
				if not require_true(all_inactive() and start_native(s), "one active native spell " + LABELS[i]):
					return
				var previous := 0.0
				for p in PHASE_TIMES.size():
					var target: float = PHASE_TIMES[p]
					if not require_true(s.advance_seconds(target - previous) and phase_correct(s, p, target), "phase mismatch " + LABELS[i] + "/" + PHASE_NAMES[p]):
						return
					var metadata := {"mode": "repaired_effect", "view": VIEW_NAMES[v], "lighting": light_mode, "label": LABELS[i], "phase_name": PHASE_NAMES[p], "effect": state(s)}
					if not await draw_image(LABELS[i] + "_" + PHASE_NAMES[p] + "_" + suffix + ".png", metadata, s):
						return
					previous = target
				# Direct light-only control at hit. Native light stays identical;
				# temporarily hide the existing mesh and screen-reading shell.
				if light_mode == "night" and v == 1:
					var before: Dictionary = state(s)
					s.body.hide()
					s.authored.hide()
					if s.overlay != null:
						s.overlay.hide()
					var after: Dictionary = state(s)
					if not require_true(after.light_visible and after.light_energy == before.light_energy and after.light_position == before.light_position and after.elapsed == before.elapsed and not after.body_visible and not after.overlay_visible and not after.authored_visible, "light-only control changed native light/time"):
						return
					var metadata := {"mode": "native_light_only", "view": VIEW_NAMES[v], "lighting": light_mode, "label": LABELS[i], "phase_name": "hit", "effect": after}
					if not await draw_image(LABELS[i] + "_light_only_hit_" + suffix + ".png", metadata, s):
						return
				s.stop_spell()
				if not require_true(all_inactive(), "native stop did not extinguish everything"):
					return
	if not require_true(records.size() == 56, "expected 4 ordinary + 48 effect + 4 native light only"):
		return
	var summary := {
		"scope": "opt-in repaired SpellFX3D first four; fire is warm distinct authored replacement for old blue arcane slot",
		"source": "actual forward_plus Vulkan displayed viewport; software GPU times not benchmarked",
		"engine": Engine.get_version_info(),
		"renderer": RenderingServer.get_current_rendering_method(),
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"display": DisplayServer.get_name(),
		"checks": check_count,
		"native": true,
		"records": records}
	var file := FileAccess.open(out_dir.path_join("spell_repair.json"), FileAccess.WRITE)
	if not require_true(file != null, "baseline manifest write"):
		return
	file.store_string(JSON.stringify(summary, "\t"))
	file.close()
	print("SPELL_HARBOR_REPAIR checks=", check_count, " failures=0 images=", records.size(), " native=true")
	cleanup()
	get_tree().quit(0)

func cleanup() -> void:
	for s in native_spells:
		s.stop_spell()
		s.body.mesh = null
		if s.overlay != null:
			s.overlay.mesh = null

