extends Node
## One switch for the upscaler of the main screen. It is the autoload `Upscaler`:
##
##     Upscaler.mode = Upscaler.FSR4                          # or Upscaler.OFF
##     Upscaler.quality = Upscaler.Quality.PERFORMANCE
##     $Info.text = Upscaler.active()                         # "FSR 4.1.2", "FSR 2.2" or ""
##
## The project settings in Rendering > Scaling 3D are what a game starts with. Where FSR 4 can't run, the
## engine's own FSR 2.2 takes its place, at the same quality step, and reason() says why.

signal changed ## The upscaler in use is another one now, also after a fault while running.

enum { OFF, FSR4 }
enum Quality { NATIVE, QUALITY, BALANCED, PERFORMANCE, ULTRA_PERFORMANCE }

const SCALES: Array[float] = [1.0, 1.0 / 1.5, 1.0 / 1.7, 0.5, 1.0 / 3.0]
const SETTING_MODE := "rendering/scaling_3d/upscaler"
const SETTING_QUALITY := "rendering/scaling_3d/upscaler_quality"
const SETTING_SHARPNESS := "rendering/scaling_3d/upscaler_sharpness"

var mode := OFF:
	set(value):
		mode = clampi(value, OFF, FSR4)
		_apply()
var quality := Quality.QUALITY:
	set(value):
		quality = clampi(value, 0, SCALES.size() - 1) as Quality
		_apply()
## 0 = no extra sharpening, 1 = the most.
var sharpness := 0.25:
	set(value):
		sharpness = clampf(value, 0.0, 1.0)
		_apply()

var _bridge: RefCounted
var _effect: CompositorEffect
var _own: Compositor # for worlds that have none
var _checked := false
var _reason := ""
var _running := false # FSR 4 draws the main screen
var _before := {} # what the screen was set to before the upscaler
var _holder: Compositor # the compositor our effect is in now
var _scenario := RID() # the world that got _own
var _ready_once := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ready_once = true
	quality = ProjectSettings.get_setting(SETTING_QUALITY, Quality.QUALITY)
	sharpness = ProjectSettings.get_setting(SETTING_SHARPNESS, 0.25)
	mode = ProjectSettings.get_setting(SETTING_MODE, OFF)


func _exit_tree() -> void:
	_stop()


## True when FSR 4 can run on this computer. The first call loads AMD's files.
func fsr4_available() -> bool:
	if not _checked:
		_checked = true
		_reason = _start()
	return _reason.is_empty()


## Why FSR 4 can't run here, in plain words ("" when it can).
func reason() -> String:
	fsr4_available()
	return _reason


## What draws the main screen now: "FSR 4.1.2", "FSR 2.2", "plain scaling", or "" when the upscaler is off.
func active() -> String:
	if mode == OFF:
		return ""
	if _running:
		var version := String(status().get("version", "")) # known from the first picture on
		return "FSR " + (version if not version.is_empty() else "4")
	return "FSR 2.2" if _forward_plus() else "plain scaling"


## Call after a cut to another camera or a new level. Big jumps are noticed without it.
func cut() -> void:
	if _effect != null:
		_effect.restart()


## For looking for faults: version, pictures done and failed, error.
func status() -> Dictionary:
	var out := {}
	if _bridge != null:
		for part: String in String(_bridge.call("status")).split(";"):
			out[part.get_slice("=", 0)] = part.substr(part.find("=") + 1)
	return out


func _apply() -> void:
	if not _ready_once:
		return
	var view := get_tree().root
	if mode == OFF:
		_stop()
		if not _before.is_empty():
			for key: String in _before:
				view.set(key, _before[key])
			_before = {}
			changed.emit()
		return
	var was := active() if not _before.is_empty() else ""
	if _before.is_empty():
		for key: String in ["scaling_3d_mode", "scaling_3d_scale", "msaa_3d", "use_taa", "screen_space_aa", "fsr_sharpness"]:
			_before[key] = view.get(key)
	var can := fsr4_available()
	view.scaling_3d_scale = SCALES[quality]
	if _forward_plus():
		# Both do their own smoothing. More on top would only cost time and blur.
		view.msaa_3d = Viewport.MSAA_DISABLED
		view.use_taa = false
		view.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
		view.fsr_sharpness = 2.0 * (1.0 - sharpness) # the engine counts the other way round
		if can != _running:
			view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR # so that the engine sets the screen up afresh
		view.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2
	else:
		view.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	if can:
		_effect.sharpness = sharpness
		_effect.target = RenderingServer.viewport_get_render_target(view.get_viewport_rid())
		if not _running:
			_running = true
			RenderingServer.frame_pre_draw.connect(_attach)
	elif was.is_empty() and DisplayServer.get_name() != "headless":
		push_warning("FSR 4 can't run here: %s. Using %s instead." % [_reason, active()])
	if active() != was:
		changed.emit()


func _stop() -> void:
	if not _running:
		return
	_running = false
	RenderingServer.frame_pre_draw.disconnect(_attach)
	_detach()
	RenderingServer.call_on_render_thread(_effect.forget)
	_sweep()


## AMD's memory is given back a few pictures later, when the card no longer needs it.
func _sweep() -> void:
	for i: int in 16:
		if not is_inside_tree() or _running:
			return
		await get_tree().process_frame
		_bridge.call("forget", 0)


## Before each picture: our effect has to be the last one of whatever compositor draws the main screen.
func _attach() -> void:
	var view := get_tree().root
	_effect.mipmap_bias = view.texture_mipmap_bias
	_effect.anisotropy = int(view.anisotropic_filtering_level)
	var world := view.find_world_3d()
	if world == null:
		return
	var wanted: Compositor = null
	var camera := view.get_camera_3d()
	if camera != null and camera.compositor != null:
		wanted = camera.compositor
	else: # the engine takes the first WorldEnvironment that has one
		var first := get_tree().get_first_node_in_group("_world_compositor_%d" % world.scenario.get_id()) as WorldEnvironment
		if first != null:
			wanted = first.compositor
	if wanted == null:
		if _holder != null or _scenario != world.scenario:
			_detach()
			_scenario = world.scenario
			RenderingServer.scenario_set_compositor(_scenario, _own.get_rid())
		return
	var effects := wanted.compositor_effects
	if wanted == _holder and not effects.is_empty() and effects[-1] == _effect:
		return
	_detach()
	effects = wanted.compositor_effects
	effects.erase(_effect)
	effects.append(_effect)
	wanted.compositor_effects = effects
	_holder = wanted


func _detach() -> void:
	if _holder != null:
		var effects := _holder.compositor_effects
		effects.erase(_effect)
		_holder.compositor_effects = effects
		_holder = null
	if _scenario.is_valid():
		# Only where nobody has put another one since.
		if is_inside_tree() and get_tree().get_first_node_in_group("_world_compositor_%d" % _scenario.get_id()) == null:
			RenderingServer.scenario_set_compositor(_scenario, RID())
		_scenario = RID()


## The effect met a fault: no FSR 4 for the rest of this run.
func _failed(why: String) -> void:
	if not _running:
		return
	_reason = why if not why.is_empty() else "it stopped working"
	_stop()
	push_warning("FSR 4 was switched off: %s. Using FSR 2.2 instead." % _reason)
	get_tree().root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	_apply()
	changed.emit()


static func _forward_plus() -> bool:
	return RenderingServer.get_current_rendering_method() == "forward_plus"


func _start() -> String:
	if OS.get_name() != "Windows":
		return "it needs Windows"
	if not ClassDB.class_exists("MathdotUpscalerBridge"):
		return "the add-on's plugin file is missing"
	# Not preloaded, so that the game still runs if it was exported without this file.
	var effect := (get_script() as Script).resource_path.get_base_dir().path_join("upscaler_effect.gd")
	if not ResourceLoader.exists(effect):
		return "the add-on's files are missing in this game"
	if not _forward_plus():
		return "it needs the Forward+ renderer"
	var device := RenderingServer.get_rendering_device()
	if device == null or RenderingServer.get_current_rendering_driver_name() != "d3d12":
		return "it needs Direct3D 12 (Project Settings > Rendering > Rendering Device > Driver > Windows)"
	var made: RefCounted = ClassDB.instantiate("MathdotUpscalerBridge")
	var problem := String(made.call("start",
			device.get_driver_resource(RenderingDevice.DRIVER_RESOURCE_LOGICAL_DEVICE, RID(), 0), _dll_folder()))
	if not problem.is_empty():
		return problem
	if not Array(String(made.call("versions")).split(",")).any(func(v: String) -> bool: return v.begins_with("4.")):
		return "this graphics card or its driver doesn't support it"
	_bridge = made
	_effect = (load(effect) as GDScript).new()
	_effect.bridge = made
	_effect.on_fault = _failed
	_own = Compositor.new()
	_own.compositor_effects = [_effect]
	return ""


## In the editor the files are in the project; in an exported game, beside the .exe.
func _dll_folder() -> String:
	var folder := ProjectSettings.globalize_path((get_script() as Script).resource_path.get_base_dir().path_join("bin"))
	if OS.has_feature("editor") and DirAccess.dir_exists_absolute(folder):
		return folder
	return OS.get_executable_path().get_base_dir()
