class_name FrameGenerationEffect
extends CompositorEffect
## Collects what frame generation needs from each frame: depth, movement and the camera while the 3D picture is made, and the
## finished picture before the interface is drawn on it. Runs on the rendering thread.

const GROUP := &"frame_generation"

## A camera that jumps further than this between two pictures (metres, or turning by degrees) has cut to another view.
const CUT_METRES := 4.0
const CUT_DEGREES := 40.0

var _device: RenderingDevice
var _shaders: Array[RID] = []
var _pipelines: Array[RID] = []
var _sampler: RID
var _kept: RID # the picture without the interface
var _kept_size := Vector2i.ZERO
var _nothing: RID
var _restart := true
## Why the last frame had nothing for frame generation, "" when it had.
var missing := "no 3D picture yet"
var _last: Dictionary = {}
var _frame: Dictionary = {} # this frame's numbers, waiting for before_interface()


func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	needs_motion_vectors = true
	access_resolved_depth = true


func restart() -> void:
	_restart = true


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _device != null:
		for rid: RID in _shaders + [_sampler, _kept, _nothing]:
			if rid.is_valid():
				_device.free_rid(rid)


func _render_callback(_type: int, data: RenderData) -> void:
	_frame = {}
	missing = "the 3D picture is not the window's own"
	var buffers := data.get_render_scene_buffers() as RenderSceneBuffersRD
	if buffers == null or not FrameGeneration.is_on() or buffers.get_view_count() != 1 or not _prepare():
		return
	var small := buffers.get_internal_size()
	var full := buffers.get_target_size()
	var velocity := buffers.get_velocity_layer(0)
	if not velocity.is_valid() or small.x < 64 or small.y < 64:
		missing = "no movement for a picture of %s" % small
		return
	var storage := RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT
	if not buffers.has_texture(GROUP, &"depth"):
		buffers.create_texture(GROUP, &"depth", RenderingDevice.DATA_FORMAT_R32_SFLOAT, storage,
				RenderingDevice.TEXTURE_SAMPLES_1, small, 1, 1, true, false)
		buffers.create_texture(GROUP, &"motion", RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT, storage,
				RenderingDevice.TEXTURE_SAMPLES_1, small, 1, 1, true, false)
	var depth := buffers.get_texture(GROUP, &"depth")
	var motion := buffers.get_texture(GROUP, &"motion")

	# The camera, now and in the picture before. Smoothing over time adds a tiny shake to the projection; AMD wants it apart.
	var scene := data.get_render_scene_data()
	var seen := scene.get_cam_projection()
	var shake := Vector2(-seen.z.x, -seen.z.y)
	var steady := seen
	steady.z.x = 0.0
	steady.z.y = 0.0
	var place := scene.get_cam_transform()
	var world_to_screen := steady * Projection(place.affine_inverse())
	var now := Time.get_ticks_usec()
	var fresh: bool = _restart or _last.is_empty() or _last.size != small or now - int(_last.time) > 200000 \
			or _is_cut(_last.place, place)
	_restart = false
	var back: Projection = (_last.matrix if not fresh else world_to_screen) * world_to_screen.inverse()
	var frame_ms := clampf((now - int(_last.get("time", now - 16667))) / 1000.0, 1.0, 100.0)
	_last = {"matrix": world_to_screen, "time": now, "place": place, "size": small}

	var push := PackedFloat32Array()
	for column: Vector4 in [back.x, back.y, back.z, back.w]:
		push.append_array([column.x, column.y, column.z, column.w])
	var bytes := push.to_byte_array()
	bytes.append_array(PackedInt32Array([small.x, small.y, 0, 0]).to_byte_array())
	_run(0, [_sampled(0, buffers.get_depth_layer(0)), _sampled(1, velocity), _written(2, depth), _written(3, motion)],
			bytes, small)

	var numbers := PackedFloat32Array([shake.x * small.x * 0.5, shake.y * small.y * 0.5, frame_ms,
			seen.w.z / (1.0 + seen.z.z), seen.w.z / maxf(seen.z.z, 0.0000001), 2.0 * atan(1.0 / absf(seen.y.y))])
	for v: Vector3 in [place.origin, place.basis.y.normalized(), place.basis.x.normalized(), -place.basis.z.normalized()]:
		numbers.append_array([v.x, v.y, v.z])
	_frame = {"depth": depth, "motion": motion, "small": small, "full": full, "fresh": fresh, "numbers": numbers}
	missing = "the interface was not announced"


## Called by the engine when the viewport's 3D picture is finished and nothing 2D is on it yet.
func before_interface(picture: RID) -> void:
	if _frame.is_empty():
		return
	var frame := _frame
	_frame = {}
	var source := RenderingServer.texture_get_rd_texture(picture)
	if not source.is_valid():
		return
	var format := _device.texture_get_format(source)
	var size := Vector2i(format.width, format.height)
	if size != frame.full:
		missing = "the window is %s, the 3D picture %s" % [size, frame.full]
		return
	# A full-screen window is 2 pixels bigger than its picture, and AMD wants the picture as big as the window.
	var window := String(FrameGeneration.bridge().call("command", "window"))
	var whole := Vector2i(window.get_slice(",", 0).to_int(), window.get_slice(",", 1).to_int())
	var spare := whole - size
	if spare.x < 0 or spare.y < 0 or spare.x > 2 or spare.y > 2:
		missing = "the window is %s, the 3D picture %s" % [whole, size]
		return
	if whole != _kept_size:
		if _kept.is_valid():
			_device.free_rid(_kept)
		_kept = _picture(whole)
		_kept_size = whole
	var linear := int(format.format == RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT)
	_run(1, [_sampled(0, source), _written(1, _kept)],
			PackedInt32Array([size.x, size.y, linear, 0]).to_byte_array(), whole)
	_run(2, [_sampled(0, frame.depth), _sampled(1, frame.motion), _sampled(2, _kept), _written(3, _nothing)],
			PackedByteArray(), Vector2i.ONE)
	var taken: bool = FrameGeneration.bridge().call("frame", PackedInt64Array([_handle(frame.depth), _handle(frame.motion), _handle(_kept),
			frame.small.x, frame.small.y, size.x, size.y, int(frame.fresh)]), frame.numbers)
	missing = "" if taken else "AMD's swap chain is not there"


static func _is_cut(from: Transform3D, to: Transform3D) -> bool:
	return from.origin.distance_to(to.origin) > CUT_METRES or from.basis.z.angle_to(to.basis.z) > deg_to_rad(CUT_DEGREES)


func _run(which: int, uniforms: Array, push: PackedByteArray, size: Vector2i) -> void:
	var typed: Array[RDUniform] = []
	typed.assign(uniforms)
	var list := _device.compute_list_begin()
	_device.compute_list_bind_compute_pipeline(list, _pipelines[which])
	_device.compute_list_bind_uniform_set(list, UniformSetCacheRD.get_cache(_shaders[which], 0, typed), 0)
	if not push.is_empty():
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


func _picture(size: Vector2i) -> RID:
	var format := RDTextureFormat.new()
	format.width = size.x
	format.height = size.y
	format.format = RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM
	format.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT
	return _device.texture_create(format, RDTextureView.new())


func _prepare() -> bool:
	if _device != null:
		return _pipelines.size() == 3
	_device = RenderingServer.get_rendering_device()
	for name: String in ["prepare.glsl", "keep_picture.glsl", "last_look.glsl"]:
		var file := load(FrameGeneration.here().path_join(name)) as RDShaderFile
		var shader := _device.shader_create_from_spirv(file.get_spirv()) if file != null else RID()
		if not shader.is_valid():
			return false
		_shaders.append(shader)
		_pipelines.append(_device.compute_pipeline_create(shader))
	_sampler = _device.sampler_create(RDSamplerState.new())
	_nothing = _picture(Vector2i.ONE)
	return true
