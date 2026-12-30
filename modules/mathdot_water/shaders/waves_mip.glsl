#version 450
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0, rgba16f) uniform restrict readonly image2DArray larger;
layout(set = 0, binding = 1, rgba16f) uniform restrict writeonly image2DArray smaller;

void main() {
	ivec3 cell = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(cell, imageSize(smaller)))) {
		return;
	}
	ivec2 p = cell.xy * 2;
	vec4 sum = imageLoad(larger, ivec3(p, cell.z)) + imageLoad(larger, ivec3(p + ivec2(1, 0), cell.z));
	sum += imageLoad(larger, ivec3(p + ivec2(0, 1), cell.z)) + imageLoad(larger, ivec3(p + ivec2(1, 1), cell.z));
	imageStore(smaller, cell, sum * 0.25);
}
