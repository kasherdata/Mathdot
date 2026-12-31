class_name FrameGeneration
extends RefCounted
## Shows a generated picture between every two of the game's own (AMD's frame generation).
##
## Needs Mathdot with RenderingDevice.screen_set_swap_chain_provider(), Windows and Direct3D 12. Radeon RX 9000 cards get
## AMD's machine-learning version, other cards the older one. Anywhere else available() is false, reason() says why, and
## nothing changes.
##
## [codeblock]
## if FrameGeneration.use(get_viewport()):       # the window's main viewport
##     FrameGeneration.give_to($WorldEnvironment) # every world that is shown needs this
## [/codeblock]
## Off again: use(view, false). For a moment only (a cut scene, a photo mode): pause(true), which costs nothing to undo.
## Best from 60 real pictures a second, never below 30: it makes the picture smoother, not the controls quicker.

static var _bridge: RefCounted = null
static var _effect: FrameGenerationEffect = null
static var _own_compositor: Compositor = null
static var _view: WeakRef = null
static var _checked := false
static var _reason := ""


## True when frame generation can run on this computer.
static func available() -> bool:
	if not _checked:
		_checked = true
		_reason = _start()
	return _reason.is_empty()


## Why it cannot run here, in plain words ("" when it can).
static func reason() -> String:
	available()
	return _reason


## True while it is switched on.
static func is_on() -> bool:
	return _view != null


## Switches it on or off for the main window. `view` is the window's own viewport. True if it is on now. The window gets a
## new swap chain, so expect one short hitch.
static func use(view: Viewport, wanted: bool = true) -> bool:
	var on: bool = wanted and available()
	if on == is_on():
		return on
	var device := RenderingServer.get_rendering_device()
	if on:
		_view = weakref(view)
		RenderingServer.viewport_set_before_2d_callback(view.get_viewport_rid(), effect().before_interface)
		device.screen_set_swap_chain_provider(_bridge.call("provider"))
	else:
		var old := _view.get_ref() as Viewport
		_view = null
		if old != null:
			RenderingServer.viewport_set_before_2d_callback(old.get_viewport_rid(), Callable())
		device.screen_set_swap_chain_provider(0)
	return on


## Adds the part that watches depth and movement to `world`'s compositor (or takes it away).
static func give_to(world: WorldEnvironment, wanted: bool = true) -> void:
	if wanted and available():
		if world.compositor == null:
			if _own_compositor == null:
				_own_compositor = Compositor.new()
			world.compositor = _own_compositor
		if not world.compositor.compositor_effects.has(effect()):
			var effects := world.compositor.compositor_effects.duplicate()
			effects.append(effect())
			world.compositor.compositor_effects = effects
	elif world.compositor != null and _effect != null:
		var left: Array[CompositorEffect] = world.compositor.compositor_effects.filter(
				func(e: CompositorEffect) -> bool: return e != _effect)
		world.compositor.compositor_effects = left
		if world.compositor == _own_compositor:
			world.compositor = null


## Stops and goes on without a new swap chain.
static func pause(stop: bool) -> void:
	if _bridge != null:
		_bridge.call("command", "on=%d" % int(not stop))


## Call after a camera cut or a new level: nothing is generated between two views that don't belong together.
static func restart() -> void:
	if _effect != null:
		_effect.restart()


## The version, how many pictures were real and generated, and the last error.
static func status() -> Dictionary:
	var out := {}
	if _bridge != null:
		for part: String in String(_bridge.call("status")).split(";"):
			out[part.get_slice("=", 0)] = part.substr(part.find("=") + 1)
	if _effect != null:
		out["missing"] = _effect.missing
	return out


## The compositor effect that does the watching.
static func effect() -> FrameGenerationEffect:
	if _effect == null:
		_effect = FrameGenerationEffect.new()
	return _effect


## The plugin itself (null when it cannot run here).
static func bridge() -> RefCounted:
	return _bridge


static func here() -> String:
	return (FrameGeneration as Script).resource_path.get_base_dir()


static func _start() -> String:
	if not ClassDB.class_exists("FrameGenerationBridge"):
		return "the frame generation plugin is not loaded"
	var device := RenderingServer.get_rendering_device()
	if device == null or RenderingServer.get_current_rendering_driver_name() != "d3d12":
		return "frame generation needs Direct3D 12"
	if not device.has_method("screen_set_swap_chain_provider"):
		return "this engine has no place for frame generation, a newer Mathdot is needed"
	var made: RefCounted = ClassDB.instantiate("FrameGenerationBridge")
	var handle := device.get_driver_resource(RenderingDevice.DRIVER_RESOURCE_LOGICAL_DEVICE, RID(), 0)
	var window := DisplayServer.window_get_native_handle(DisplayServer.WINDOW_HANDLE)
	var problem := String(made.call("start", handle, window, _dll_folder()))
	if problem.is_empty():
		_bridge = made
	return problem


## In the editor the files sit in the project; in an exported project, beside the .exe.
static func _dll_folder() -> String:
	var folder := ProjectSettings.globalize_path(here().path_join("bin"))
	if FileAccess.file_exists(folder.path_join("amd_fidelityfx_loader_dx12.dll")):
		return folder
	return OS.get_executable_path().get_base_dir()
