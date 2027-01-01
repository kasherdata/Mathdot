#[compute]

#version 450

#VERSION_DEFINES

// Lays the see-through layers of each pixel over the picture, sorted from back to front.
// MODE_BEHIND takes only those behind a surface that bends the view, and writes the picture this surface reads.
// MODE_CHOOSE then decides for each pixel whose motion the smoothing over time should follow.
// See mathdot/research/sorted-layers/README.md.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#include "../sorted_layers_inc.glsl"

// Layers that are sorted exactly. If a pixel has more, the farthest are laid down as they come.
#define MAX_LAYERS 32
// Layers with a depth of their own, like a cloud, that one thing can stand in the middle of.
#define MAX_SPANS 4
#define MAX_WALK 512

#ifdef MODE_CHOOSE
#define REACH 2
layout(set = 0, binding = 0) uniform sampler2D parts;
layout(rg16f, set = 0, binding = 1) uniform restrict writeonly image2D motion_image;
#else
layout(r32ui, set = 0, binding = 0) uniform restrict readonly uimage2D heads;

layout(set = 0, binding = 1, std430) restrict readonly buffer Layers {
	uint count;
	uint limit;
	float pad0;
	float pad1;
	uint data[];
}
layers;

#ifdef MODE_BEHIND
layout(set = 0, binding = 2) uniform sampler2D source_color;
layout(set = 0, binding = 3) uniform sampler2D bent_depth;
layout(rgba16f, set = 0, binding = 4) uniform restrict writeonly image2D dest_color;
#else
layout(rgba16f, set = 0, binding = 2) uniform restrict image2D color_image;
#ifdef MODE_MOTION
// xy: motion of the layers. z: light that comes from them. w: light that comes from the solid things behind.
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D parts_image;
#endif
#endif
#endif // MODE_CHOOSE

layout(push_constant, std430) uniform Params {
	ivec2 from;
	ivec2 size;
	vec4 unproject; // View distance = -(x * depth + y) / (z * depth + w).
}
params;

#ifndef MODE_CHOOSE
struct Look {
	vec3 color; // What is seen so far, from the back.
	float ground; // How much of the light comes from the solid things.
	float moving; // How much the layers change.
	vec2 motion;
};

float brightness(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void lay_over(inout Look look, vec3 color, vec3 cover, vec2 motion) {
	vec3 now = color + look.color * (1.0 - cover);
#ifdef MODE_MOTION
	// A layer counts for as much as it adds or hides, so clear glass counts little and dark smoke much.
	float change = max(brightness(color), abs(brightness(now) - brightness(look.color)));
	float clear = 1.0 - dot(cover, vec3(1.0 / 3.0));
	look.ground *= clear;
	look.moving = look.moving * clear + change;
	look.motion = look.motion * clear + change * motion;
#endif
	look.color = now;
}

#ifdef MODE_BEHIND
float to_distance(float depth) {
	return -(params.unproject.x * depth + params.unproject.y) / (params.unproject.z * depth + params.unproject.w);
}

// Beside the glass, its depth goes on as at its nearest edge, because the bent view also reads there.
float cut_distance(ivec2 pos) {
	ivec2 most = textureSize(bent_depth, 0) - 1;
	float depth = texelFetch(bent_depth, pos, 0).r;
	for (int reach = 6; reach <= 192 && depth == 0.0; reach *= 2) {
		for (int i = 0; i < 8; i++) {
			const ivec2 ways[8] = ivec2[](ivec2(1, 0), ivec2(-1, 0), ivec2(0, 1), ivec2(0, -1), ivec2(1, 1), ivec2(-1, 1), ivec2(1, -1), ivec2(-1, -1));
			depth = max(depth, texelFetch(bent_depth, clamp(pos + ways[i] * reach, ivec2(0), most), 0).r);
		}
	}
	return depth == 0.0 ? 0.0 : to_distance(depth);
}
#endif

void main() {
	ivec2 pos = params.from + ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, params.from + params.size))) {
		return;
	}

	uint node = imageLoad(heads, pos).r & LAYER_NEXT_MASK;
	Look look;
	vec4 base;
#ifdef MODE_BEHIND
	base = texelFetch(source_color, pos, 0);
	if (node == LAYER_NONE) {
		imageStore(dest_color, pos, base);
		return;
	}
	const float cut = cut_distance(pos);
#else
#ifdef MODE_MOTION
	base = imageLoad(color_image, pos);
	if (node == LAYER_NONE) {
		imageStore(parts_image, pos, vec4(0.0, 0.0, 0.0, brightness(base.rgb)));
		return;
	}
#else
	if (node == LAYER_NONE) {
		return;
	}
	base = imageLoad(color_image, pos);
#endif
	const float cut = 0.0;
#endif
	look.color = base.rgb;
	look.ground = brightness(base.rgb);
	look.moving = 0.0;
	look.motion = vec2(0.0);

	// Collect, sorted with the farthest first.
	float at[MAX_LAYERS];
	uint which[MAX_LAYERS];
	int total = 0;
	float span_near[MAX_SPANS];
	float span_far[MAX_SPANS];
	uint span_node[MAX_SPANS];
	int spans = 0;
	for (int walked = 0; walked < MAX_WALK && node != LAYER_NONE; walked++) {
		uint place = (node - 1u) * LAYER_SIZE;
		uint next = layers.data[place];
		float near = uintBitsToFloat(layers.data[place + 1]);
		float far = uintBitsToFloat(layers.data[place + 2]);
		uint mine = node;
		node = next & LAYER_NEXT_MASK;
		if (far <= cut) {
			continue;
		}
		if (far > near * 1.0005) {
			if (spans < MAX_SPANS) {
				span_near[spans] = near;
				span_far[spans] = far;
				span_node[spans] = mine;
				spans++;
				continue;
			}
			near = (near + far) * 0.5;
			if (near <= cut) {
				continue;
			}
		}
		if (total == MAX_LAYERS) {
			// No room: the farthest of all goes down first.
			uint last = mine;
			if (at[0] > near) {
				last = which[0];
				int k = 1;
				for (; k < MAX_LAYERS && at[k] > near; k++) {
					at[k - 1] = at[k];
					which[k - 1] = which[k];
				}
				at[k - 1] = near;
				which[k - 1] = mine;
			}
			last = (last - 1u) * LAYER_SIZE;
			lay_over(look, layer_unpack(layers.data[last + 3]), layer_unpack(layers.data[last + 4]), unpackHalf2x16(layers.data[last + 5]));
			continue;
		}
		int k = total;
		// The list holds the newest first. Of two at the same depth, the later one stays on top, as it was drawn.
		for (; k > 0 && at[k - 1] <= near; k--) {
			at[k] = at[k - 1];
			which[k] = which[k - 1];
		}
		at[k] = near;
		which[k] = mine;
		total++;
	}

	float done = 1e30; // Everything behind this is laid down.
	for (int i = 0; i <= total; i++) {
		const float stop = i < total ? at[i] : cut;
		// The parts of clouds between the last layer and this one. Several clouds in one place are mixed.
		while (spans > 0 && done > stop) {
			float edge = stop;
			for (int s = 0; s < spans; s++) {
				if (span_far[s] < done) {
					edge = max(edge, span_far[s]);
				}
				if (span_near[s] < done) {
					edge = max(edge, span_near[s]);
				}
			}
			vec3 thick = vec3(0.0);
			vec3 glow = vec3(0.0);
			vec2 motion = vec2(0.0);
			float all = 0.0;
			for (int s = 0; s < spans; s++) {
				if (span_near[s] <= edge && span_far[s] >= done) {
					uint place = (span_node[s] - 1u) * LAYER_SIZE;
					float part = (done - edge) / (span_far[s] - span_near[s]);
					vec3 cover = min(layer_unpack(layers.data[place + 4]), vec3(0.9999));
					vec3 t = -log(1.0 - cover);
					vec3 color = layer_unpack(layers.data[place + 3]);
					thick += t * part;
					glow += color * mix(vec3(1.0), t / max(cover, vec3(1e-4)), greaterThan(cover, vec3(1e-4))) * part;
					float weight = brightness(color) + brightness(cover) + 1e-6;
					motion += unpackHalf2x16(layers.data[place + 5]) * weight;
					all += weight;
				}
			}
			if (all > 0.0) {
				vec3 cover = 1.0 - exp(-thick);
				lay_over(look, glow * mix(vec3(1.0), cover / max(thick, vec3(1e-4)), greaterThan(thick, vec3(1e-4))), cover, motion / all);
			}
			done = edge;
		}
		done = stop;
		if (i < total) {
			uint place = (which[i] - 1u) * LAYER_SIZE;
			vec3 color = layer_unpack(layers.data[place + 3]);
			vec3 cover = layer_unpack(layers.data[place + 4]);
			if ((layers.data[place] & LAYER_BENT) != 0u) {
				look.color = color + look.color * (1.0 - cover);
			} else {
				lay_over(look, color, cover, unpackHalf2x16(layers.data[place + 5]));
			}
		}
	}

#ifdef MODE_BEHIND
	imageStore(dest_color, pos, vec4(look.color, base.a));
#else
	imageStore(color_image, pos, vec4(look.color, base.a));
#ifdef MODE_MOTION
	imageStore(parts_image, pos, vec4(look.motion / max(look.moving, 1e-6), max(brightness(look.color) - look.ground, 1e-6), look.ground));
#endif
#endif
}

#else // MODE_CHOOSE

// A pixel has one motion, but it may show a wall through smoke that goes another way. What needs smoothing
// is detail, so the motion of whatever shows more of it here wins: a wall behind thin smoke, hair before a wall.
void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, params.size))) {
		return;
	}
	vec4 here = texelFetch(parts, pos, 0);
	if (here.z <= 0.0) {
		return;
	}
	vec2 sum = vec2(0.0);
	vec2 squares = vec2(0.0);
	float all = 0.0;
	for (int y = -REACH; y <= REACH; y++) {
		for (int x = -REACH; x <= REACH; x++) {
			vec2 light = texelFetch(parts, clamp(pos + ivec2(x, y), ivec2(0), params.size - 1), 0).zw;
			float weight = exp(-float(x * x + y * y) * (1.5 / float(REACH * REACH)));
			sum += light * weight;
			squares += light * light * weight;
			all += weight;
		}
	}
	vec2 detail = max(squares / all - (sum / all) * (sum / all), vec2(0.0));
	if (detail.x > detail.y) {
		imageStore(motion_image, pos, vec4(here.xy, 0.0, 0.0));
	}
}
#endif
