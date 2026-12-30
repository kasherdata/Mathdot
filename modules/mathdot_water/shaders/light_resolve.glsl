#version 450
// Turns the counted rays into brightness. 1.0 is what calm water lets through.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0, r32ui) uniform restrict uimage2DArray hits;
layout(set = 0, binding = 1, rgba16f) uniform restrict writeonly image2DArray pattern;

layout(push_constant, std430) uniform Params {
	float scale;
	float pad0;
	float pad1;
	float pad2;
}
params;

void main() {
	ivec2 cell = ivec2(gl_GlobalInvocationID.xy);
	vec4 light;
	for (int i = 0; i < 4; i++) {
		light[i] = float(imageLoad(hits, ivec3(cell, i)).r) * params.scale;
		imageStore(hits, ivec3(cell, i), uvec4(0));
	}
	imageStore(pattern, ivec3(cell, 0), light);
}
