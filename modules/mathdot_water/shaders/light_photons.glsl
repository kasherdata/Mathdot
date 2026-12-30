#version 450
// Sends a regular grid of sun rays through the smallest waves and counts where they land,
// at four depths. Each ray's light is shared between the four nearest cells, so no light is
// lost or made up, also where the pattern folds over itself.
// Follows the measurements in review/shallow-water-conservative-caustics.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2DArray slopes;
layout(set = 0, binding = 1) uniform sampler2DArray displacement;
layout(set = 0, binding = 2, r32ui) uniform restrict uimage2DArray hits;

layout(push_constant, std430) uniform Params {
	vec4 depths;
	vec4 sun; // Where the light goes, y is negative. w: how much steeper to make the waves.
	float tile;
	float layer;
	int rays; // Per side.
	int pad;
}
params;

const float ETA = 1.0 / 1.333;
const int SIZE = 256;

void main() {
	ivec2 ray = ivec2(gl_GlobalInvocationID.xy);
	vec2 uv = (vec2(ray) + 0.5) / float(params.rays);
	vec2 slope = textureLod(slopes, vec3(uv, params.layer), 0.0).xy * params.sun.w;
	float height = textureLod(displacement, vec3(uv, params.layer), 0.0).y;

	vec3 light = params.sun.xyz;
	vec3 normal = normalize(vec3(-slope.x, 1.0, -slope.y));
	vec3 bent = refract(light, normal, ETA);
	vec3 bent_flat = refract(light, vec3(0.0, 1.0, 0.0), ETA);
	// Light that falls on this piece of surface, compared with calm water.
	float weight = max(0.0, 1.0 + dot(light.xz, slope) / -light.y);
	if (weight <= 0.0 || bent.y > -0.05) {
		return;
	}
	vec2 run = bent.xz / -bent.y;
	vec2 run_flat = bent_flat.xz / -bent_flat.y;

	for (int i = 0; i < 4; i++) {
		vec2 landing = uv * params.tile + run * (params.depths[i] + height) - run_flat * params.depths[i];
		vec2 texel = landing / params.tile * float(SIZE) - 0.5;
		vec2 base = floor(texel);
		vec2 f = texel - base;
		ivec2 p = ivec2(base);
		float w = weight * 1024.0;
		imageAtomicAdd(hits, ivec3((p + ivec2(0, 0)) & (SIZE - 1), i), uint(w * (1.0 - f.x) * (1.0 - f.y) + 0.5));
		imageAtomicAdd(hits, ivec3((p + ivec2(1, 0)) & (SIZE - 1), i), uint(w * f.x * (1.0 - f.y) + 0.5));
		imageAtomicAdd(hits, ivec3((p + ivec2(0, 1)) & (SIZE - 1), i), uint(w * (1.0 - f.x) * f.y + 0.5));
		imageAtomicAdd(hits, ivec3((p + ivec2(1, 1)) & (SIZE - 1), i), uint(w * f.x * f.y + 0.5));
	}
}
