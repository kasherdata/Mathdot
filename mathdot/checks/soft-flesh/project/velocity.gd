extends CompositorEffect
## Adds up how far the motion vectors say that things have moved, in pixels (sum=1).

const CODE := "#version 450
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D velocity;
layout(set = 0, binding = 1, std430) buffer Result { uint sum; uint most; } result;
void main() {
	ivec2 size = textureSize(velocity, 0);
	ivec2 at = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(at, size))) return;
	vec2 v = texelFetch(velocity, at, 0).xy;
	if (v.x <= -0.9) return; // Nothing was drawn here.
	uint far = uint(length(v * vec2(size)) * 1000.0);
	atomicAdd(result.sum, far);
	atomicMax(result.most, far);
}"

var last := Vector2.ZERO # The sum over the picture, and the most.
var shader: RID
var pipeline: RID
var sampler: RID


func _init() -> void:
	effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
	needs_motion_vectors = true


func _render_callback(_type: int, data: RenderData) -> void:
	var rd := RenderingServer.get_rendering_device()
	if not shader.is_valid():
		var source := RDShaderSource.new()
		source.source_compute = CODE
		shader = rd.shader_create_from_spirv(rd.shader_compile_spirv_from_source(source))
		pipeline = rd.compute_pipeline_create(shader)
		sampler = rd.sampler_create(RDSamplerState.new())
	var buffers := data.get_render_scene_buffers() as RenderSceneBuffersRD
	var image := buffers.get_velocity_texture()
	if not image.is_valid():
		return
	var zero := PackedByteArray()
	zero.resize(8)
	var result := rd.storage_buffer_create(8, zero)
	var a := RDUniform.new()
	a.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
	a.binding = 0
	a.add_id(sampler)
	a.add_id(image)
	var b := RDUniform.new()
	b.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	b.binding = 1
	b.add_id(result)
	var uniforms := rd.uniform_set_create([a, b], shader, 0)
	var size := buffers.get_internal_size()
	var list := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(list, pipeline)
	rd.compute_list_bind_uniform_set(list, uniforms, 0)
	rd.compute_list_dispatch(list, (size.x + 7) / 8, (size.y + 7) / 8, 1)
	rd.compute_list_end()
	var numbers := rd.buffer_get_data(result).to_int32_array()
	last = Vector2(numbers[0], numbers[1]) / 1000.0
	rd.free_rid(result)
