extends CompositorEffect
## Runs AMD FSR 4 on the finished 3D picture, in place of Godot's own FSR 2.2.
##
## The screen itself stays set to FSR 2.2, so Godot keeps doing the preparation both need:
## the smaller picture size, the tiny camera shake that gathers extra detail, sharper
## textures. This effect then takes over the last step (see _take_over) and hands colour,
## depth and movement to the plugin.

const WANTED := RenderingServer.VIEWPORT_SCALING_3D_MODE_FSR2
## A mode Godot accepts but does nothing for on Direct3D 12: it leaves the last step to us.
const TAKEN := RenderingServer.VIEWPORT_SCALING_3D_MODE_METALFX_TEMPORAL
const GROUP := &"mathdot_upscaler"
const SHADERS := preload("shaders.gd")
const PICTURE := RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT

## A camera that jumps further than this between two pictures (metres, or turning by degrees)
## has cut to another view: the pictures before it are no help then.
const CUT_METRES := 4.0
const CUT_DEGREES := 40.0

var bridge: RefCounted
## Called with the reason when something fails.
var on_fault := Callable()
## Only this screen is drawn with FSR 4; others that show the same world are left alone.
var target := RID()
## 0 = no extra sharpening, 1 = the most.
var sharpness := 0.0
## What the screen's texture sharpness and smoothing are set to.
var mipmap_bias := 0.0
var anisotropy := RenderingServer.VIEWPORT_ANISOTROPY_4X

var _device: RenderingDevice
var _fill_shader: RID
var _fill_pipeline: RID
var _marker_shader: RID
var _marker_pipeline: RID
var _finish_shader: RID
var _finish_pipeline: RID
var _sampler: RID
var _turn := 0
var _before: Dictionary = {} # screen -> what the last picture used
var _asked: Dictionary = {} # screen -> true while a take-over is on its way
var _restart := false
var _broken := false


func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	needs_motion_vectors = true
	access_resolved_color = true
	access_resolved_depth = true


## Call after a camera cut or a new level: forget the pictures before it.
func restart() -> void:
	_restart = true


## Gives AMD's memory back. Runs on the render thread.
func forget() -> void:
	for id: int in _before:
		bridge.call("forget", id)
	_before.clear()
	_asked.clear()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _device != null:
		for rid: RID in [_sampler, _fill_shader, _marker_shader, _finish_shader]:
			if rid.is_valid():
				_device.free_rid(rid) # the pipelines go with their shaders


func _render_callback(_type: int, data: RenderData) -> void:
	var buffers := data.get_render_scene_buffers() as RenderSceneBuffersRD
	if bridge == null or buffers == null or _broken or buffers.get_view_count() != 1 \
			or buffers.get_render_target() != target:
		return
	var mode := buffers.get_scaling_3d_mode()
	if mode == WANTED:
		# Godot has just set this screen up (first picture, new size, new setting). Take the
		# last step over between two pictures; Godot's FSR 2.2 draws this one.
		if not _asked.has(buffers.get_instance_id()):
			_asked[buffers.get_instance_id()] = true
			_ask.call_deferred(buffers)
		return
	if mode != TAKEN or not _prepare():
		return
	_upscale(buffers, data.get_render_scene_data())


func _ask(buffers: RenderSceneBuffersRD) -> void:
	RenderingServer.call_on_render_thread(_take_over.bind(buffers))


## Sets the screen's buffers up again exactly as they were, but with the last step left free.
func _take_over(buffers: RenderSceneBuffersRD) -> void:
	_asked.erase(buffers.get_instance_id())
	if _broken or buffers.get_scaling_3d_mode() != WANTED:
		return
	var setup := RenderSceneBuffersConfiguration.new()
	setup.render_target = buffers.get_render_target()
	setup.internal_size = buffers.get_internal_size()
	setup.target_size = buffers.get_target_size()
	setup.view_count = buffers.get_view_count()
	setup.scaling_3d_mode = TAKEN
	setup.msaa_3d = buffers.get_msaa_3d()
	setup.screen_space_aa = buffers.get_screen_space_aa()
	setup.set_fsr_sharpness(buffers.get_fsr_sharpness())
	setup.set_texture_mipmap_bias(mipmap_bias + _size_bias(buffers))
	setup.anisotropic_filtering_level = anisotropy
	buffers.configure(setup)
	_before.erase(buffers.get_instance_id())


## Godot asks for sharper textures when the picture is drawn smaller than the screen.
static func _size_bias(buffers: RenderSceneBuffersRD) -> float:
	var drawn := float(buffers.get_internal_size().x)
	return log(minf(drawn / float(buffers.get_target_size().x), 1.0)) / log(2.0)


func _upscale(buffers: RenderSceneBuffersRD, scene: RenderSceneData) -> void:
	var small := buffers.get_internal_size()
	var full := buffers.get_target_size()
	if small.x < 64 or small.y < 64:
		return
	if not buffers.has_texture(GROUP, &"motion"):
		buffers.create_texture(GROUP, &"motion", PICTURE,
				RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT,
				RenderingDevice.TEXTURE_SAMPLES_1, small, 1, 1, true, false)
	if not buffers.has_texture(&"render_buffers", &"color_upscaled"):
		buffers.create_texture(&"render_buffers", &"color_upscaled", PICTURE,
				RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT
				| RenderingDevice.TEXTURE_USAGE_COLOR_ATTACHMENT_BIT
				| RenderingDevice.TEXTURE_USAGE_INPUT_ATTACHMENT_BIT,
				RenderingDevice.TEXTURE_SAMPLES_1, full, 1, 1, true, false)
	var colour := buffers.get_color_layer(0)
	var depth := buffers.get_depth_layer(0)
	var velocity := buffers.get_velocity_layer(0)
	var motion := buffers.get_texture(GROUP, &"motion")
	var output := buffers.get_texture(&"render_buffers", &"color_upscaled")
	if not velocity.is_valid():
		return

	# The camera, now and in the picture before. Godot has already added the tiny shake to
	# this projection; take it out again, FSR wants to know it separately.
	var seen := scene.get_cam_projection()
	var shake := Vector2(-seen.z.x, -seen.z.y)
	var steady := seen
	steady.z.x = 0.0
	steady.z.y = 0.0
	var world_to_screen := steady * Projection(scene.get_cam_transform().affine_inverse())
	var id := buffers.get_instance_id()
	var now := Time.get_ticks_usec()
	var last: Dictionary = _before.get(id, {})
	var place := scene.get_cam_transform()
	var fresh := last.is_empty() or _restart or _is_cut(last.place, place)
	_restart = false
	var back: Projection = (last.matrix if not fresh else world_to_screen) * world_to_screen.inverse()
	var frame_ms := clampf((now - int(last.get("time", now - 16667))) / 1000.0, 1.0, 100.0)
	_before[id] = {"matrix": world_to_screen, "time": now, "place": place}

	_fill_motion(depth, velocity, motion, small, back)

	var groups := Vector2i(ceili(full.x / 8.0) + 3, ceili(full.y / 8.0) + 1)
	var near := seen.w.z / (1.0 + seen.z.z)
	var far := seen.w.z / maxf(seen.z.z, 0.0000001)
	var armed: bool = bridge.call("arm", PackedInt64Array([
		id, _handle(colour), _handle(depth), _handle(motion), _handle(output),
		small.x, small.y, full.x, full.y, int(fresh), groups.x, groups.y,
	]), PackedFloat32Array([
		shake.x * small.x * 0.5, shake.y * small.y * 0.5, small.x, small.y,
		sharpness, frame_ms, near, far, 2.0 * atan(1.0 / absf(seen.y.y)),
	]))
	if not armed or not String(bridge.call("status")).contains(";failed=0;"):
		_give_up()
		return
	var list := _device.compute_list_begin()
	_device.compute_list_bind_compute_pipeline(list, _marker_pipeline)
	_device.compute_list_bind_uniform_set(list, UniformSetCacheRD.get_cache(_marker_shader, 0, [
		_sampled(0, colour), _sampled(1, depth), _sampled(2, motion), _written(3, output),
	]), 0)
	_device.compute_list_dispatch(list, groups.x, groups.y, 13)
	_device.compute_list_end()
	_finish(output, full)


## The very fine noise that hides colour stripes (SHADERS.FINISH).
func _finish(output: RID, size: Vector2i) -> void:
	_turn += 1
	var push := PackedInt32Array([size.x, size.y, _turn]).to_byte_array()
	push.append_array(PackedFloat32Array([1.0]).to_byte_array())
	var list := _device.compute_list_begin()
	_device.compute_list_bind_compute_pipeline(list, _finish_pipeline)
	_device.compute_list_bind_uniform_set(list,
			UniformSetCacheRD.get_cache(_finish_shader, 0, [_written(0, output)]), 0)
	_device.compute_list_set_push_constant(list, push, push.size())
	_device.compute_list_dispatch(list, ceili(size.x / 8.0), ceili(size.y / 8.0), 1)
	_device.compute_list_end()


static func _is_cut(from: Transform3D, to: Transform3D) -> bool:
	return from.origin.distance_to(to.origin) > CUT_METRES \
			or from.basis.z.angle_to(to.basis.z) > deg_to_rad(CUT_DEGREES)


## Godot leaves the sky without movement; work it out from the camera's own movement.
func _fill_motion(depth: RID, velocity: RID, motion: RID, size: Vector2i, back: Projection) -> void:
	var numbers := PackedFloat32Array()
	for column: Vector4 in [back.x, back.y, back.z, back.w]:
		numbers.append_array([column.x, column.y, column.z, column.w])
	var push := numbers.to_byte_array()
	push.append_array(PackedInt32Array([size.x, size.y, 0, 0]).to_byte_array())
	var list := _device.compute_list_begin()
	_device.compute_list_bind_compute_pipeline(list, _fill_pipeline)
	_device.compute_list_bind_uniform_set(list, UniformSetCacheRD.get_cache(_fill_shader, 0, [
		_sampled(0, depth), _sampled(1, velocity), _written(2, motion),
	]), 0)
	_device.compute_list_set_push_constant(list, push, push.size())
	_device.compute_list_dispatch(list, ceili(size.x / 8.0), ceili(size.y / 8.0), 1)
	_device.compute_list_end()


func _handle(texture: RID) -> int:
	return _device.get_driver_resource(RenderingDevice.DRIVER_RESOURCE_TEXTURE, texture, 0)


func _sampled(binding: int, texture: RID) -> RDUniform:
	var uniform := RDUniform.new()
	uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	uniform.binding = binding
	uniform.add_id(_sampler)
	uniform.add_id(texture)
	return uniform


func _written(binding: int, texture: RID) -> RDUniform:
	var uniform := RDUniform.new()
	uniform.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
	uniform.binding = binding
	uniform.add_id(texture)
	return uniform


func _prepare() -> bool:
	if _device != null:
		return _marker_pipeline.is_valid()
	_device = RenderingServer.get_rendering_device()
	_fill_shader = _compile(SHADERS.FILL_MOTION)
	_marker_shader = _compile(SHADERS.MARKER)
	_finish_shader = _compile(SHADERS.FINISH)
	if not (_fill_shader.is_valid() and _marker_shader.is_valid() and _finish_shader.is_valid()):
		_give_up()
		return false
	_fill_pipeline = _device.compute_pipeline_create(_fill_shader)
	_marker_pipeline = _device.compute_pipeline_create(_marker_shader)
	_finish_pipeline = _device.compute_pipeline_create(_finish_shader)
	var state := RDSamplerState.new()
	state.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	state.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	_sampler = _device.sampler_create(state)
	return true


func _compile(code: String) -> RID:
	var source := RDShaderSource.new()
	source.source_compute = code
	var spirv := _device.shader_compile_spirv_from_source(source)
	if not spirv.compile_error_compute.is_empty():
		push_error(spirv.compile_error_compute)
		return RID()
	return _device.shader_create_from_spirv(spirv)


## From now on leave the picture alone; upscaler.gd sets the screen up again with the engine's own FSR 2.2.
func _give_up() -> void:
	_broken = true
	on_fault.call_deferred(String(bridge.call("status")).get_slice(";error=", 1))
