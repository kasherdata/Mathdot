#version 450
// One row or column of an inverse FFT for each group. Stockham order, so nothing has to be sorted.

layout(local_size_x = 128, local_size_y = 1, local_size_z = 1) in;

layout(set = 0, binding = 0, rgba32f) uniform restrict image2DArray spectrum;

layout(push_constant, std430) uniform Params {
	int vertical;
	int pad0;
	int pad1;
	int pad2;
}
params;

const uint SIZE = 256;
const uint STAGES = 8;
const float PI = 3.14159265359;

shared vec4 line[2][SIZE];

ivec3 place(uint i) {
	return params.vertical != 0 ? ivec3(gl_WorkGroupID.y, i, gl_WorkGroupID.z) : ivec3(i, gl_WorkGroupID.y, gl_WorkGroupID.z);
}

void main() {
	uint j = gl_LocalInvocationID.x;
	line[0][j] = imageLoad(spectrum, place(j));
	line[0][j + SIZE / 2] = imageLoad(spectrum, place(j + SIZE / 2));

	uint from = 0;
	for (uint stage = 0; stage < STAGES; stage++) {
		memoryBarrierShared();
		barrier();
		uint span = 1u << stage;
		uint k = j & (span - 1u);
		float angle = PI * float(k) / float(span);
		vec2 w = vec2(cos(angle), sin(angle));
		vec4 a = line[from][j];
		vec4 b = line[from][j + SIZE / 2];
		b = vec4(b.x * w.x - b.y * w.y, b.x * w.y + b.y * w.x, b.z * w.x - b.w * w.y, b.z * w.y + b.w * w.x);
		uint to = (j - k) * 2u + k;
		line[1 - from][to] = a + b;
		line[1 - from][to + span] = a - b;
		from = 1 - from;
	}

	memoryBarrierShared();
	barrier();
	imageStore(spectrum, place(j), line[from][j]);
	imageStore(spectrum, place(j + SIZE / 2), line[from][j + SIZE / 2]);
}
