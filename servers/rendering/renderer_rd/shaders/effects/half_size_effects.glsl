#[vertex]

#version 450

#VERSION_DEFINES

void main() {
	vec2 base_arr[3] = vec2[](vec2(-1.0, -1.0), vec2(-1.0, 3.0), vec2(3.0, -1.0));
	gl_Position = vec4(base_arr[gl_VertexIndex], 0.0, 1.0);
}

#[fragment]

#version 450

#VERSION_DEFINES

layout(set = 0, binding = 0) uniform sampler2D full_depth;

layout(push_constant, std430) uniform Params {
	vec4 depth_to_distance;
}
params;

vec4 depth_to_distance(vec4 depth) {
	vec4 p = params.depth_to_distance;
	return (p.x - depth * p.y) / (p.z - depth * p.w);
}

#ifdef MODE_SHRINK_DEPTH

layout(location = 0) out float depth_copy;

void main() {
	// At edges, every other pixel keeps the nearest of the four depths, the rest the farthest.
	// So both sides of an edge can be found again when the effects are merged.
	ivec2 pos = ivec2(gl_FragCoord.xy);
	ivec2 last = textureSize(full_depth, 0) - ivec2(1);
	ivec2 base = pos * 2;
	float a = texelFetch(full_depth, min(base, last), 0).r;
	float b = texelFetch(full_depth, min(base + ivec2(1, 0), last), 0).r;
	float c = texelFetch(full_depth, min(base + ivec2(0, 1), last), 0).r;
	float d = texelFetch(full_depth, min(base + ivec2(1, 1), last), 0).r;
	float lowest = min(min(a, b), min(c, d));
	float highest = max(max(a, b), max(c, d));
	float one_side = ((pos.x + pos.y) & 1) == 0 ? lowest : highest;
	// Without an edge, take the depth in the middle. It is exact on flat surfaces. Changing sides there
	// would draw a dotted line where an effect cuts through the ground.
	vec2 distances = depth_to_distance(vec4(highest, lowest, 0.0, 0.0)).xy; // Depth is reversed.
	float edge = smoothstep(0.01, 0.03, (distances.y - distances.x) / max(distances.x, 1e-6));
	depth_copy = mix((a + b + c + d) * 0.25, one_side, edge);
	gl_FragDepth = depth_copy;
}

#else

layout(set = 1, binding = 0) uniform sampler2D half_depth;
layout(set = 2, binding = 0) uniform sampler2D half_color;

layout(location = 0) out vec4 frag_color;

void main() {
	ivec2 half_size = textureSize(half_color, 0);
	vec2 place = gl_FragCoord.xy * vec2(half_size) / vec2(textureSize(full_depth, 0)) - 0.5;
	ivec2 base = ivec2(floor(place));
	vec2 part = place - vec2(base);
	ivec2 p0 = clamp(base, ivec2(0), half_size - ivec2(1));
	ivec2 p1 = clamp(base + ivec2(1), ivec2(0), half_size - ivec2(1));

	vec4 a = texelFetch(half_color, p0, 0);
	vec4 b = texelFetch(half_color, ivec2(p1.x, p0.y), 0);
	vec4 c = texelFetch(half_color, ivec2(p0.x, p1.y), 0);
	vec4 d = texelFetch(half_color, p1, 0);
	if (all(equal(max(max(a, b), max(c, d)), vec4(0.0)))) {
		discard;
	}

	vec4 depths;
	depths.x = texelFetch(half_depth, p0, 0).r;
	depths.y = texelFetch(half_depth, ivec2(p1.x, p0.y), 0).r;
	depths.z = texelFetch(half_depth, ivec2(p0.x, p1.y), 0).r;
	depths.w = texelFetch(half_depth, p1, 0).r;

	// Smooth blending on a surface. Across an edge, only the side that this pixel belongs to counts.
	float own = depth_to_distance(vec4(texelFetch(full_depth, ivec2(gl_FragCoord.xy), 0).r)).x;
	vec4 off = (depth_to_distance(depths) - own) / max(own, 1e-6);
	vec4 weights = vec4((1.0 - part.x) * (1.0 - part.y), part.x * (1.0 - part.y), (1.0 - part.x) * part.y, part.x * part.y);
	weights /= 1.0 + 1e4 * off * off;
	weights /= max(dot(weights, vec4(1.0)), 1e-20);

	frag_color = a * weights.x + b * weights.y + c * weights.z + d * weights.w;
}

#endif
