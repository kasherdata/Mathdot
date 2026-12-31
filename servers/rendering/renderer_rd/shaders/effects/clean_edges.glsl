#[compute]

#version 450

#VERSION_DEFINES

// Smooths edges over time, in two passes. How it works, and where the ideas come
// from: mathdot/research/clean-edges/README.md.

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(push_constant, std430) uniform Params {
	highp vec4 camera_x; // Three rows of the matrix that says where a point was a frame ago.
	highp vec4 camera_y;
	highp vec4 camera_w;


	ivec2 size;
	vec2 jitter; // Where the sample lies in its pixel, from the middle, in pixels.

	float depth_scale; // From the depth buffer to one over the distance.
	float depth_offset;
	float longest; // How many frames the memory reaches back.
	float sharpness;

	uint flags;
	uint pad[3];
}
params;

#define FLAG_ORTHOGONAL 1
#define FLAG_RESET 2

// Colors are averaged squeezed, so that one very bright sample doesn't fill a whole pixel.
vec3 squeeze(vec3 color) {
	return color / (1.0 + max(color.r, max(color.g, color.b)));
}

vec3 unsqueeze(vec3 color) {
	return color / max(1.0 - max(color.r, max(color.g, color.b)), 1.0 / 1024.0);
}

#ifdef MODE_RESOLVE

layout(set = 0, binding = 0) uniform sampler2D source_color;
layout(set = 0, binding = 1) uniform sampler2D source_depth;
layout(set = 0, binding = 2) uniform sampler2D source_velocity;
layout(set = 0, binding = 3) uniform sampler2D last_color; // rgb squeezed, a: how much is in it.
layout(set = 0, binding = 4) uniform sampler2D last_guide; // xy: motion in pixels, z: one over the distance, w: a lock, see below.
layout(rgba16f, set = 0, binding = 5) uniform restrict writeonly image2D dest_color;
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image2D dest_guide;

vec3 to_ycocg(vec3 c) {
	return vec3(dot(c, vec3(0.25, 0.5, 0.25)), 0.5 * (c.r - c.b), dot(c, vec3(-0.25, 0.5, -0.25)));
}

vec3 from_ycocg(vec3 c) {
	float t = c.x - c.z;
	return vec3(t + c.y, c.x + c.z, t - c.y);
}

float closeness(float depth) {
	float v = depth * params.depth_scale + params.depth_offset;
	return bool(params.flags & FLAG_ORTHOGONAL) ? 1.0 / max(v, 0.0001) : v;
}

// Where a point that stands still was a frame ago, as a step in the picture. Written with
// one over the distance, because the usual inverse matrix loses the digits that count here.
vec2 motion_from_camera(vec2 uv, float close) {
	vec4 p = vec4(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0, 1.0, close);
	if (bool(params.flags & FLAG_ORTHOGONAL)) {
		p.zw = vec2(1.0 / close, 1.0);
	}
	vec2 before = vec2(dot(params.camera_x, p), dot(params.camera_y, p)) / dot(params.camera_w, p);
	return vec2(0.5 + 0.5 * before.x, 0.5 - 0.5 * before.y) - uv;
}

// The step from a pixel to where the same thing was in the last picture, and one over its distance.
vec2 read_motion(ivec2 pos, out float close) {
	float depth = texelFetch(source_depth, pos, 0).r;
	close = closeness(depth);
	vec2 velocity = texelFetch(source_velocity, pos, 0).xy;
	// The camera's part at full precision. The buffer rounds to about a hundredth of a pixel, at even
	// speed always the same way. Over many frames that adds up and smears the picture, so the buffer
	// only counts for what moves by itself. The sky has no motion there at all.
	vec2 from_camera = motion_from_camera((vec2(pos) + 0.5) / vec2(params.size), close);
	bool still = all(lessThan(abs(velocity - from_camera) * vec2(params.size), vec2(0.03)));
	return still || depth <= 0.0 || all(lessThanEqual(velocity, vec2(-0.999))) ? from_camera : velocity;
}

// A cubic filter from 5 reads: the corners of the 4 x 4 pixels hardly count and are left out.
// SHARP is 0.5 for Catmull-Rom. More makes up for what is lost by reading a picture again and again.
#define SHARP 0.75
vec4 read_last(vec2 at) {
	vec2 middle = floor(at - 0.5) + 0.5;
	vec2 f = at - middle;
	vec2 g = f * f;
	vec2 h = g * f;
	vec2 w0 = -SHARP * (h - 2.0 * g + f);
	vec2 w1 = (2.0 - SHARP) * h - (3.0 - SHARP) * g + 1.0;
	vec2 w2 = (SHARP - 2.0) * h + (3.0 - 2.0 * SHARP) * g + SHARP * f;
	vec2 w3 = SHARP * (h - g);
	vec2 w12 = w1 + w2;
	vec2 pixel = 1.0 / vec2(params.size);
	vec2 t0 = (middle - 1.0) * pixel;
	vec2 t12 = (middle + w2 / w12) * pixel;
	vec2 t3 = (middle + 2.0) * pixel;
	vec4 k = vec4(w12.x * w0.y, w0.x * w12.y, w3.x * w12.y, w12.x * w3.y);
	float km = w12.x * w12.y;
	vec4 c = textureLod(last_color, t12, 0.0);
	vec4 sum = vec4(c.rgb, 1.0) * km;
	sum += vec4(textureLod(last_color, vec2(t12.x, t0.y), 0.0).rgb, 1.0) * k.x;
	sum += vec4(textureLod(last_color, vec2(t0.x, t12.y), 0.0).rgb, 1.0) * k.y;
	sum += vec4(textureLod(last_color, vec2(t3.x, t12.y), 0.0).rgb, 1.0) * k.z;
	sum += vec4(textureLod(last_color, vec2(t12.x, t3.y), 0.0).rgb, 1.0) * k.w;
	return vec4(max(sum.rgb / sum.a, vec3(0.0)), c.a);
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, params.size))) {
		return;
	}
	vec2 uv = (vec2(pos) + 0.5) / vec2(params.size);

	// What is around: colors, and the nearest thing, whose motion this pixel follows.
	// So the smooth border of a thing travels with it, and not with what is behind.
	vec3 around[9];
	float glass = 0.0;
	float nearest_depth = -1.0;
	ivec2 nearest_pos = pos;
	for (int i = 0; i < 9; i++) {
		ivec2 p = clamp(pos + ivec2(i % 3, i / 3) - 1, ivec2(0), params.size - 1);
		vec4 c = texelFetch(source_color, p, 0);
		around[i] = to_ycocg(squeeze(max(c.rgb, vec3(0.0))));
		glass = max(glass, c.a);
		float d = texelFetch(source_depth, p, 0).r;
		if (d > nearest_depth) {
			nearest_depth = d;
			nearest_pos = p;
		}
	}
	float near_here;
	vec2 velocity = read_motion(pos, near_here);
	if (nearest_pos != pos) {
		float near_there;
		vec2 other = read_motion(nearest_pos, near_there);
		// On one surface, the nearest neighbor only lies a little lower and moves a hundredth of a
		// pixel further. Following it would make all floors creep.
		if (any(greaterThan(abs(other - velocity) * vec2(params.size), vec2(0.1)))) {
			velocity = other;
		}
		near_here = near_there;
	}
	vec2 motion = velocity * vec2(params.size);
	float speed = length(motion);
	vec2 at = vec2(pos) + 0.5 + motion;

	// Is what the last picture shows there the same thing?
	float memory = 0.0;
	vec4 last = vec4(0.0);
	vec4 guide = vec4(0.0);
	if (!bool(params.flags & FLAG_RESET) && all(greaterThan(at, vec2(0.0))) && all(lessThan(at, vec2(params.size)))) {
		last = read_last(at);
		guide = texelFetch(last_guide, ivec2(at), 0);
		// Reading between pixels blurs a little, each time. The more it does, the shorter the memory.
		vec2 between = abs(fract(at) - 0.5) * 2.0; // 0 on the middle of a pixel, 1 between two.
		vec2 blur = between * (2.0 - between);
		memory = min(last.a, 1.0 / (1.0 / params.longest + 0.4 * min(blur.x + blur.y, 1.0)));
		// It moved differently: something else was there.
		float apart = length(guide.xy - motion);
		memory *= 1.0 - smoothstep(0.75, 1.5, apart / (0.5 + 0.35 * max(speed, length(guide.xy))));
		// It was much nearer: this place was hidden.
		memory *= 1.0 - smoothstep(0.04, 0.10, guide.z / max(near_here, 0.000001) - 1.0);
	}

	// The new picture at the middle of the pixel. The more memory there is, the more only
	// samples close to the middle count, which is sharper.
	float narrow = mix(1.6, 5.0, clamp(memory * 0.5, 0.0, 1.0));
	vec3 color = vec3(0.0);
	float total = 0.0;
	vec3 mean = vec3(0.0);
	vec3 mean2 = vec3(0.0);
	vec3 lowest = around[4];
	vec3 highest = around[4];
	for (int i = 0; i < 9; i++) {
		vec2 d = vec2(i % 3, i / 3) - 1.0 + params.jitter;
		float w = exp(-narrow * dot(d, d));
		color += around[i] * w;
		total += w;
		mean += around[i];
		mean2 += around[i] * around[i];
		lowest = min(lowest, around[i]);
		highest = max(highest, around[i]);
	}
	color /= total;
	mean /= 9.0;
	vec3 spread = sqrt(max(mean2 / 9.0 - mean * mean, vec3(0.0)));

	// A thin bar or a hair is missed by all samples around in some frames, and memory would lose
	// it. So where a sample hits something thinner than a pixel, brighter or darker than both
	// sides, the pixel remembers for a while that its memory may be brighter, or darker, than
	// everything around. Above zero is for bright things, below for dark ones.
	float thin = 0.0;
	for (int i = 0; i < 4; i++) {
		float a = around[4].x - around[i].x;
		float b = around[4].x - around[8 - i].x;
		if (a * b > 0.0 && min(abs(a), abs(b)) > abs(thin)) {
			thin = sign(a) * min(abs(a), abs(b));
		}
	}
	// See-through things have no motion of their own. Memory would leave trails, or let sparks fade.
	float clear = clamp(glass * 4.0, 0.0, 1.0);
	float lock = sign(thin) * clamp(abs(thin) / 0.04 - 1.0, 0.0, 1.0) * (1.0 - clear);

	// Everything else in the memory that looks like nothing around here is pulled back.
	if (memory > 0.0) {
		float weight = clamp(total, 0.1, 1.0);
		vec3 old = to_ycocg(last.rgb);
		vec3 low = max(mean - spread * 1.25, lowest);
		vec3 high = min(mean + spread * 1.25, highest);
		vec3 middle = 0.5 * (low + high);
		vec3 reach = max(0.5 * (high - low), vec3(0.002));
		vec3 away = abs(old - middle) / reach;
		float most = max(max(away.x, max(away.y, away.z)), 1.0);
		vec3 pulled = middle + (old - middle) / most;
		float held = (old.x > middle.x ? max(guide.w, 0.0) : max(-guide.w, 0.0)) * (1.0 - clear);
		float lost = clamp(length(pulled - old) * 8.0, 0.0, 1.0) * (1.0 - held);
		old = mix(pulled, old, held);
		lost = max(lost, clear * smoothstep(0.06, 0.2, length(old - color)));
		memory *= 1.0 - 0.9 * lost;
		float kept = max(abs(guide.w) - 1.0 / 10.0, 0.0) * (1.0 - clear);
		lock = abs(lock) >= kept ? lock : sign(guide.w) * kept;
		color = mix(old, color, weight / (memory + weight));
		memory += weight;
	} else {
		memory = 1.0;
	}

	imageStore(dest_color, pos, vec4(clamp(from_ycocg(color), vec3(0.0), vec3(0.999)), min(memory, params.longest)));
	imageStore(dest_guide, pos, vec4(motion, near_here, lock));
}

#endif // MODE_RESOLVE

#ifdef MODE_FINISH

layout(set = 0, binding = 0) uniform sampler2D source_color;
layout(rgba16f, set = 0, binding = 1) uniform restrict writeonly image2D dest_color;

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, params.size))) {
		return;
	}
	vec3 color = texelFetch(source_color, pos, 0).rgb;
	if (params.sharpness > 0.0) {
		// Averages over moving pictures lose a little detail. Bring it back, but
		// never past what the neighbors show, so that no bright borders appear.
		vec3 a = texelFetch(source_color, max(pos - ivec2(1, 0), ivec2(0)), 0).rgb;
		vec3 b = texelFetch(source_color, min(pos + ivec2(1, 0), params.size - 1), 0).rgb;
		vec3 c = texelFetch(source_color, max(pos - ivec2(0, 1), ivec2(0)), 0).rgb;
		vec3 d = texelFetch(source_color, min(pos + ivec2(0, 1), params.size - 1), 0).rgb;
		vec3 lowest = min(color, min(min(a, b), min(c, d)));
		vec3 highest = max(color, max(max(a, b), max(c, d)));
		color = clamp(color + params.sharpness * (color - 0.25 * (a + b + c + d)), lowest, highest);
	}
	imageStore(dest_color, pos, vec4(unsqueeze(color), 1.0));
}

#endif // MODE_FINISH
