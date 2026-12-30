#version 450
// Turns the resting wave spectrum into the spectrum at one moment.
// Tessendorf, "Simulating Ocean Water", SIGGRAPH course notes 2001.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0, rgba32f) uniform restrict readonly image2DArray rest_spectrum;
layout(set = 0, binding = 1, rgba32f) uniform restrict writeonly image2DArray moving_spectrum;

layout(push_constant, std430) uniform Params {
	vec4 lengths; // Side of each tile in meters.
	float time;
	float gravity;
	float depth;
	float loop_time; // All waves repeat after this many seconds, so time can wrap without a jump.
}
params;

const int SIZE = 256;
const float TAU = 6.28318530718;

vec2 cmul(vec2 a, vec2 b) {
	return vec2(a.x * b.x - a.y * b.y, a.x * b.y + a.y * b.x);
}

vec2 times_i(vec2 a) {
	return vec2(-a.y, a.x);
}

void main() {
	ivec3 cell = ivec3(gl_GlobalInvocationID);
	ivec2 n = ivec2(cell.x < SIZE / 2 ? cell.x : cell.x - SIZE, cell.y < SIZE / 2 ? cell.y : cell.y - SIZE);
	vec2 k = vec2(n) * TAU / params.lengths[cell.z];
	float k_length = length(k);

	vec4 rest = imageLoad(rest_spectrum, cell);
	vec2 h = vec2(0.0);
	vec2 dir = vec2(0.0);
	if (k_length > 0.0) {
		dir = k / k_length;
		float omega = sqrt(params.gravity * k_length * tanh(min(k_length * params.depth, 20.0)));
		float turns = round(omega * params.loop_time / TAU);
		float phase = TAU * fract(turns * (params.time / params.loop_time));
		vec2 e = vec2(cos(phase), -sin(phase));
		h = cmul(rest.xy, e) + cmul(rest.zw, vec2(e.x, -e.y));
	}

	vec2 ih = times_i(h);
	vec2 dx = ih * dir.x;
	vec2 dz = ih * dir.y;
	vec2 slope_x = ih * k.x;
	vec2 slope_z = ih * k.y;
	vec2 dxx = -h * (k.x * dir.x);
	vec2 dzz = -h * (k.y * dir.y);
	vec2 dxz = -h * (k.x * dir.y);

	// Two real fields share one complex transform.
	imageStore(moving_spectrum, ivec3(cell.xy, cell.z * 2), vec4(dx + times_i(h), dz + times_i(dxz)));
	imageStore(moving_spectrum, ivec3(cell.xy, cell.z * 2 + 1), vec4(slope_x + times_i(slope_z), dxx + times_i(dzz)));
}
