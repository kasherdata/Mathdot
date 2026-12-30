#[compute]

#version 450

#VERSION_DEFINES

// Spreads each pixel along its way. See mathdot/research/motion-blur/README.md.

#include "motion_blur_inc.glsl"

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D source_color;
layout(set = 0, binding = 1) uniform sampler2D source_motion;
layout(set = 0, binding = 2) uniform sampler2D source_tiles;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D dest;

float dither(vec2 p) {
	p += float(params.frame & 63u) * 5.588238;
	return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))));
}

// How much of the time the sample covers this pixel (x), and how much this pixel
// uncovers what is at the sample (y).
vec2 cover(float distance_here, float distance_there, float offset, float reach_here, float reach_there) {
	float nearer = (distance_here - distance_there) / max(min(distance_here, distance_there) * 0.02, 1e-4);
	vec2 order = clamp(0.5 + vec2(nearer, -nearer), 0.0, 1.0);
	vec2 reach = clamp(vec2(reach_there, reach_here) - offset + 1.0, 0.0, 1.0);
	return order * reach;
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, params.size))) {
		return;
	}
	vec2 texel = 1.0 / vec2(params.size);
	vec2 uv = (vec2(pos) + 0.5) * texel;
	vec4 here = texelFetch(source_color, pos, 0);

	// Look into the next tile now and then, to hide the edges between tiles.
	float noise = dither(vec2(pos));
	vec2 tile_uv = uv * vec2(params.source_size) / float(params.tile_size);
	vec2 shift = (vec2(noise, dither(vec2(pos) + 37.0)) - 0.5) * 0.5;
	vec2 longest = texelFetch(source_tiles, clamp(ivec2(tile_uv + shift), ivec2(0), textureSize(source_tiles, 0) - 1), 0).xy;
	float longest_length = length(longest);
	if (longest_length < 0.5) {
		imageStore(dest, pos, here);
		return;
	}

	vec4 motion = textureLod(source_motion, uv, 0.0);
	float reach_here = length(motion.xy);

	vec3 sum = vec3(0.0);
	float weight = 0.0;
	int pairs = params.samples / 2;
	for (int i = 0; i < pairs; i++) {
		// Every other pair follows the pixel's own way, where it has one.
		bool own = (i & 1) == 1 && reach_here > 0.5;
		vec2 way = own ? motion.xy : longest;
		float way_length = own ? reach_here : longest_length;
		float t = (float(i) + noise) / float(pairs);
		float offset = t * way_length;

		vec2 uv_a = clamp(uv + way * t * texel, texel * 0.5, 1.0 - texel * 0.5);
		vec2 uv_b = clamp(uv - way * t * texel, texel * 0.5, 1.0 - texel * 0.5);
		vec3 motion_a = textureLod(source_motion, uv_a, 0.0).xyz;
		vec3 motion_b = textureLod(source_motion, uv_b, 0.0).xyz;
		vec2 cover_a = cover(motion.z, motion_a.z, offset, reach_here, length(motion_a.xy));
		vec2 cover_b = cover(motion.z, motion_b.z, offset, reach_here, length(motion_b.xy));
		float weight_a = min(cover_a.x + cover_a.y, 1.0);
		float weight_b = min(cover_b.x + cover_b.y, 1.0);

		// What is behind the edge of something that moves can't be seen on its own side.
		// The other side shows what it probably looks like.
		if (motion_a.z > motion_b.z && cover_b.x > 0.0 && cover_a.y == 0.0) {
			weight_b = max(weight_a, weight_b);
		} else if (motion_b.z > motion_a.z && cover_a.x > 0.0 && cover_b.y == 0.0) {
			weight_a = max(weight_a, weight_b);
		}

		sum += textureLod(source_color, uv_a, 0.0).rgb * weight_a + textureLod(source_color, uv_b, 0.0).rgb * weight_b;
		weight += weight_a + weight_b;
	}
	sum /= float(pairs * 2);
	weight /= float(pairs * 2);
	imageStore(dest, pos, vec4(sum + here.rgb * (1.0 - weight), here.a));
}
