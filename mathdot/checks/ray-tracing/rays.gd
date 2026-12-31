extends CompositorEffect
## Builds the ray tracing structures from the scene's own triangles and draws mirror reflections after the opaque pass.
## Everything here runs on the render thread.

var things: Array = [] # {mesh: int, transform: Transform3D, color: Color, moves: bool}
var meshes: Array = [] # {vertices, normals, indices}
var sun := Vector3.UP
var sun_energy := 1.0
var ambient := Color.BLACK
var background := Color.BLACK
var everywhere := false
var shadow_rays := true
var strength := 1.0
var flat := false ## One ray and a plain color per object, no light at what it hits.
var rebuilt_bodies := 0 ## So many of the meshes are built anew every frame, as animated characters would need.
var error := ""
var triangles := 0

var rd: RenderingDevice
var shader: RID
var pipeline: RID
var sampler: RID
var blases: Array[RID] = []
var tlas: RID
var params: RID
var thing_buffer: RID
var normal_buffer: RID
var index_buffer: RID
var instances: Array[RDAccelerationStructureInstance] = []
var ready := false


func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_OPAQUE
	needs_normal_roughness = true


func _setup() -> void:
	rd = RenderingServer.get_rendering_device()
	if not rd.has_feature(RenderingDevice.SUPPORTS_RAY_QUERY):
		error = "no ray queries with this driver"
		return
	var source := RDShaderSource.new()
	source.source_compute = FileAccess.get_file_as_string("res://trace.glsl").replace("\r", "")
	if flat:
		source.source_compute = source.source_compute.replace("#version 460\n", "#version 460\n#define FLAT\n")
	var spirv := rd.shader_compile_spirv_from_source(source)
	if spirv.compile_error_compute != "":
		error = spirv.compile_error_compute
		return
	shader = rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		error = "the driver refused the shader"
		return
	pipeline = rd.compute_pipeline_create(shader)
	sampler = rd.sampler_create(RDSamplerState.new())
	var all_normals := PackedFloat32Array()
	var all_indices := PackedInt32Array()
	var where: Array[Vector2i] = []
	for m: Dictionary in meshes:
		where.append(Vector2i(all_indices.size(), all_normals.size() / 4))
		var points: PackedByteArray = (m.vertices as PackedVector3Array).to_byte_array()
		var index_bytes: PackedByteArray = (m.indices as PackedInt32Array).to_byte_array()
		var bits := RenderingDevice.BUFFER_CREATION_ACCELERATION_STRUCTURE_BUILD_INPUT_READ_ONLY_BIT
		var g := RDAccelerationStructureGeometry.new()
		g.flags = RenderingDevice.ACCELERATION_STRUCTURE_GEOMETRY_OPAQUE_BIT
		g.vertex_buffer = rd.vertex_buffer_create(points.size(), points, bits)
		g.vertex_count = m.vertices.size()
		g.vertex_stride = 12
		g.vertex_format = RenderingDevice.DATA_FORMAT_R32G32B32_SFLOAT
		g.index_buffer = rd.index_buffer_create(m.indices.size(), RenderingDevice.INDEX_BUFFER_FORMAT_UINT32, index_bytes, false, bits)
		g.index_count = m.indices.size()
		blases.append(rd.blas_create([g], RenderingDevice.ACCELERATION_STRUCTURE_PREFER_FAST_TRACE_BIT))
		if not blases[-1].is_valid() or rd.blas_build(blases[-1]) != OK:
			error = "a mesh could not be built"
			return
		all_indices.append_array(m.indices)
		for n: Vector3 in m.normals:
			all_normals.append_array([n.x, n.y, n.z, 0.0])
	normal_buffer = rd.storage_buffer_create(all_normals.size() * 4, all_normals.to_byte_array())
	index_buffer = rd.storage_buffer_create(all_indices.size() * 4, all_indices.to_byte_array())
	var data := StreamPeerBuffer.new()
	for i in things.size():
		var t: Dictionary = things[i]
		var b: Basis = t.transform.basis
		for r in 3:
			for c in 3:
				data.put_float(b[c][r])
			data.put_float(0.0)
		for v: float in [t.color.r, t.color.g, t.color.b, 1.0]:
			data.put_float(v)
		for v: int in [where[t.mesh].x, where[t.mesh].y, 0, 0]:
			data.put_u32(v)
		triangles += meshes[t.mesh].indices.size() / 3
		var instance := RDAccelerationStructureInstance.new()
		instance.blas = blases[t.mesh]
		instance.id = i
		instance.hit_sbt_range = 1 << 32 # Not used by ray queries, but the engine refuses 0.
		instance.transform = t.transform
		instance.flags = RenderingDevice.ACCELERATION_STRUCTURE_INSTANCE_TRIANGLE_FACING_CULL_DISABLE_BIT
		instances.append(instance)
	thing_buffer = rd.storage_buffer_create(data.data_array.size(), data.data_array)
	params = rd.uniform_buffer_create(192)
	tlas = rd.tlas_create(instances.size(), RenderingDevice.ACCELERATION_STRUCTURE_PREFER_FAST_TRACE_BIT)
	ready = tlas.is_valid()
	if not ready:
		error = "the scene list could not be made"


func _uniform(type: int, binding: int, ids: Array) -> RDUniform:
	var u := RDUniform.new()
	u.uniform_type = type
	u.binding = binding
	for id: RID in ids:
		u.add_id(id)
	return u


func _render_callback(_type: int, data: RenderData) -> void:
	if error != "":
		return
	if not ready:
		_setup()
		if not ready:
			return
	var buffers := data.get_render_scene_buffers() as RenderSceneBuffersRD
	var size := buffers.get_internal_size()
	if size.x == 0:
		return
	rd.capture_timestamp("rays bodies")
	for i in rebuilt_bodies:
		rd.blas_build(blases[i % blases.size()])
	rd.capture_timestamp("rays list")
	for i in instances.size():
		if things[i].moves:
			instances[i].transform = things[i].transform
	if rd.tlas_build(tlas, instances) != OK:
		error = "the scene list could not be built"
		return
	rd.capture_timestamp("rays trace")
	var scene := data.get_render_scene_data()
	var numbers := PackedFloat32Array()
	var inverse := scene.get_cam_projection().inverse()
	for c in 4:
		numbers.append_array([inverse[c].x, inverse[c].y, inverse[c].z, inverse[c].w])
	var camera := scene.get_cam_transform()
	for c in 3:
		numbers.append_array([camera.basis[c].x, camera.basis[c].y, camera.basis[c].z, 0.0])
	numbers.append_array([camera.origin.x, camera.origin.y, camera.origin.z, 1.0])
	numbers.append_array([sun.x, sun.y, sun.z, sun_energy, ambient.r, ambient.g, ambient.b, 0.0, background.r, background.g, background.b, 0.0])
	numbers.append_array([float(everywhere), float(shadow_rays), strength, 0.0])
	rd.buffer_update(params, 0, 192, numbers.to_byte_array())
	var uniforms := UniformSetCacheRD.get_cache(shader, 0, [
		_uniform(RenderingDevice.UNIFORM_TYPE_ACCELERATION_STRUCTURE, 0, [tlas]),
		_uniform(RenderingDevice.UNIFORM_TYPE_IMAGE, 1, [buffers.get_color_layer(0)]),
		_uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, [sampler, buffers.get_depth_layer(0)]),
		_uniform(RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, [sampler, buffers.get_texture("forward_clustered", "normal_roughness")]),
		_uniform(RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER, 4, [params]),
		_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, 5, [thing_buffer]),
		_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, 6, [normal_buffer]),
		_uniform(RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, 7, [index_buffer]),
	])
	var list := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list, pipeline)
	rd.compute_list_bind_uniform_set(list, uniforms, 0)
	rd.compute_list_dispatch(list, ceili(size.x / 8.0), ceili(size.y / 8.0), 1)
	rd.compute_list_end()
	rd.capture_timestamp("rays end")
