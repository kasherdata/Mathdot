#[compute]

#version 450

#VERSION_DEFINES

// Mathdot final picture: everything between the lit scene and the display curve's
// output, in linear light. The regular tone mapping pass still runs afterwards with
// its linear curve, for anti-aliasing, adjustments, color correction and encoding.
//
// MODE_GRID        one thread group per screen tile: a small brightness histogram.
// MODE_GRID_BLUR   smooths the histograms into a bilateral grid and a coarse map.
// MODE_METER       reads all histograms and adapts one exposure value.
// MODE_GLOW_FIRST  half size copy for the glow, exposed, with bright sparkles tamed.
// MODE_GLOW_DOWN   next smaller copy.
// MODE_GLOW_UP     adds the smaller copies back up, each with its share.
// MODE_COMPOSITE   exposure, local exposure, glow, tone curve, grading.
//
// Sources are listed in mathdot/checks/final-picture/README.md.

layout(set = 0, binding = 0, std140) uniform Settings {
	vec2 pixel_size; // of the scene color
	ivec2 grid_tiles;

	float exposure; // from the Environment
	float meter_strength;
	float meter_min_log;
	float meter_max_log;

	float adapt_up; // share of the way to go this frame, 1 = at once
	float adapt_down;
	float meter_key_log; // where the metered middle should land, log2
	float local_shadows; // contrast kept in dark areas, 1 = untouched

	float local_highlights;
	float local_coarse; // 0 = follow edges exactly, 1 = only the coarse map
	float glow_amount;
	float glow_threshold; // 0 = every light spreads

	float curve_power;
	float curve_knee; // k in x^n / (x^n + k)
	float curve_scale;
	float hue_keep;

	vec3 white_balance;
	float saturation;

	vec3 shadow_tint;
	float vignette;

	vec3 highlight_tint;
	float output_max;

	uint look;
	float aspect;
	float local_max_lift;
	float color_keep;
}
s;

#define LOOK_FILM 1
#define LOOK_PAINTED 2

const float LOG_MIN = -14.0;
const float LOG_RANGE = 24.0;
const int GRID_BINS = 32;
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

float to_log(vec3 c) {
	return clamp(log2(max(dot(c, LUMA), 1e-6)), LOG_MIN, LOG_MIN + LOG_RANGE);
}

// Non-finite pixels would spread over the whole picture through the glow.
vec3 clean(vec3 c) {
	return mix(clamp(c, vec3(0.0), vec3(65000.0)), vec3(0.0), bvec3(any(isnan(c)) || any(isinf(c))));
}

#if defined(MODE_GLOW_FIRST) || defined(MODE_COMPOSITE)

layout(set = 0, binding = 2) uniform sampler3D grid;
layout(set = 0, binding = 3) uniform sampler2D coarse_map;
layout(set = 0, binding = 4) uniform sampler2D metered;

// How much this place is lifted or held back. The large-scale brightness ("base") is
// pulled toward middle gray, the rest of the picture's contrast stays as it is.
float local_gain(vec3 color, vec2 uv, float exposure_log) {
	if (s.local_shadows >= 0.999 && s.local_highlights >= 0.999) {
		return 1.0;
	}
	float l = to_log(color);
	// Bins are read between their centers.
	vec2 cell = texture(grid, vec3(uv, (l - LOG_MIN) / LOG_RANGE)).rg;
	float base = cell.g > 1e-3 ? cell.r / cell.g : l;
	base = mix(base, textureLod(coarse_map, uv, 0.0).r, s.local_coarse);

	const float middle = -2.4739; // log2(0.18)
	float d = base + exposure_log - middle;
	// The middle stays free, with a smooth start on both sides. The bright side starts
	// later, so that a sunny place keeps its sun and only a window from a dark room bends.
	float amount = d * d / (abs(d) + (d > 0.0 ? 2.0 : 0.5));
	float shift = d > 0.0 ? -amount * (1.0 - s.local_highlights) : amount * (1.0 - s.local_shadows);
	return exp2(min(shift, s.local_max_lift));
}

float exposure_log() {
	return texelFetch(metered, ivec2(0), 0).r + log2(max(s.exposure, 1e-6));
}

#endif

#ifdef MODE_GRID

// 8x8 threads with 4 samples each: 256 evenly spread samples per tile at any resolution.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 1) uniform sampler2D source_color;
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image3D out_grid;

shared uint bin_count[GRID_BINS];
shared uint bin_sum[GRID_BINS]; // fixed point position inside the bin

void main() {
	uint t = gl_LocalInvocationIndex;
	if (t < GRID_BINS) {
		bin_count[t] = 0;
		bin_sum[t] = 0;
	}
	barrier();

	for (int i = 0; i < 4; i++) {
		vec2 p = (vec2(gl_LocalInvocationID.xy) * 2.0 + vec2(i & 1, i >> 1) + 0.5) / 16.0;
		vec2 uv = (vec2(gl_WorkGroupID.xy) + p) / vec2(s.grid_tiles);
		float x = (to_log(clean(textureLod(source_color, uv, 0.0).rgb)) - LOG_MIN) * (float(GRID_BINS) / LOG_RANGE);
		int bin = clamp(int(x), 0, GRID_BINS - 1);
		atomicAdd(bin_count[bin], 1);
		atomicAdd(bin_sum[bin], uint(clamp(x - float(bin), 0.0, 1.0) * 1024.0));
	}
	memoryBarrierShared();
	barrier();

	if (t < GRID_BINS) {
		float n = float(bin_count[t]);
		float sum = (float(t) * n + float(bin_sum[t]) / 1024.0) * (LOG_RANGE / float(GRID_BINS)) + LOG_MIN * n;
		imageStore(out_grid, ivec3(gl_WorkGroupID.xy, t), vec4(sum, n, 0.0, 0.0) / 256.0);
	}
}

#endif

#ifdef MODE_GRID_BLUR

layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;

layout(set = 0, binding = 2) uniform sampler3D grid;
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image3D out_grid;
layout(rgba16f, set = 0, binding = 7) uniform restrict writeonly image2D out_coarse;

void main() {
	ivec3 p = ivec3(gl_GlobalInvocationID);
	ivec3 last = ivec3(s.grid_tiles, GRID_BINS) - 1;
	if (any(greaterThan(p, last))) {
		return;
	}

	vec2 sum = vec2(0.0);
	for (int z = -1; z <= 1; z++) {
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				float w = float((2 - abs(x)) * (2 - abs(y)) * (2 - abs(z))) / 64.0;
				ivec3 q = p + ivec3(x, y, z);
				if (q.z < 0 || q.z > last.z) {
					continue;
				}
				sum += w * texelFetch(grid, ivec3(clamp(q.xy, ivec2(0), last.xy), q.z), 0).rg;
			}
		}
	}
	imageStore(out_grid, p, vec4(sum, 0.0, 0.0));

	if (p.z == 0) {
		// The coarse map: average log brightness, spread over about a sixth of the height.
		vec2 total = vec2(0.0);
		for (int y = -4; y <= 4; y++) {
			for (int x = -4; x <= 4; x++) {
				float w = exp(-float(x * x + y * y) / 9.0);
				ivec2 q = clamp(p.xy + ivec2(x, y), ivec2(0), last.xy);
				for (int z = 0; z < GRID_BINS; z++) {
					total += w * texelFetch(grid, ivec3(q, z), 0).rg;
				}
			}
		}
		imageStore(out_coarse, p.xy, vec4(total.r / max(total.g, 1e-5), 0.0, 0.0, 0.0));
	}
}

#endif

#ifdef MODE_METER

layout(local_size_x = 32, local_size_y = 1, local_size_z = 1) in;

layout(set = 0, binding = 2) uniform sampler3D grid;
layout(r32f, set = 0, binding = 6) uniform restrict image2D out_metered;

shared vec2 bins[GRID_BINS];

void main() {
	int bin = int(gl_LocalInvocationID.x);
	vec2 sum = vec2(0.0);
	for (int y = 0; y < s.grid_tiles.y; y++) {
		for (int x = 0; x < s.grid_tiles.x; x++) {
			vec2 p = ((vec2(x, y) + 0.5) / vec2(s.grid_tiles) - 0.5) * 2.0;
			float w = mix(0.3, 1.0, exp(-2.0 * dot(p, p))); // the middle counts more
			sum += w * texelFetch(grid, ivec3(x, y, bin), 0).rg;
		}
	}
	bins[bin] = sum;
	memoryBarrierShared();
	barrier();

	if (bin != 0) {
		return;
	}
	float total = 0.0;
	for (int i = 0; i < GRID_BINS; i++) {
		total += bins[i].g;
	}
	// Leave out the darkest tenth and the brightest eighth, so that a window, the sun or
	// a black corner doesn't decide for the whole picture.
	float low = total * 0.1;
	float high = total * 0.875;
	float seen = 0.0;
	vec2 kept = vec2(0.0);
	for (int i = 0; i < GRID_BINS; i++) {
		float n = bins[i].g;
		float part = max(0.0, min(seen + n, high) - max(seen, low));
		if (n > 0.0) {
			kept += bins[i] * (part / n);
		}
		seen += n;
	}
	float average = clamp(kept.r / max(kept.g, 1e-5), s.meter_min_log, s.meter_max_log);
	// Only part of the way, and less so upward: a night should still look like one.
	float goal = (s.meter_key_log - average) * s.meter_strength;
	goal *= goal > 0.0 ? 0.6 : 1.0;

	float was = imageLoad(out_metered, ivec2(0)).r;
	float rate = goal < was ? s.adapt_down : s.adapt_up;
	imageStore(out_metered, ivec2(0), vec4(was + (goal - was) * rate));
}

#endif

#if defined(MODE_GLOW_FIRST) || defined(MODE_GLOW_DOWN) || defined(MODE_GLOW_UP)

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 1) uniform sampler2D source_color; // one mip
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image2D out_color;

layout(push_constant, std430) uniform Pass {
	vec2 source_pixel;
	ivec2 size;
	float small_share; // GLOW_UP: how much of the smaller, wider copy
	float own_share;
	float pad[2];
}
pass;

#endif

#ifdef MODE_GLOW_FIRST

vec3 take(vec2 uv) {
	vec3 c = clean(textureLod(source_color, uv, 0.0).rgb);
	float e = exposure_log();
	// Lights spread with more of their real strength than the held back picture shows.
	float g = local_gain(c, uv, e);
	c *= exp2(e) * (g < 1.0 ? sqrt(sqrt(g)) : g);
	if (s.glow_threshold > 0.0) {
		// Painted look: only what is brighter than paint spreads.
		float peak = max(c.r, max(c.g, c.b));
		c *= max(peak - s.glow_threshold, 0.0) / max(peak, 1e-4);
	}
	return c;
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, pass.size))) {
		return;
	}
	vec2 uv = (vec2(pos) + 0.5) / vec2(pass.size);
	vec2 px = pass.source_pixel;

	// Thirteen reads as five overlapping boxes; each box is weighted down by its own
	// brightness, so one glittering pixel doesn't make the glow flicker.
	vec3 c = vec3(0.0);
	float sum = 0.0;
	for (int i = 0; i < 5; i++) {
		vec2 o = i == 4 ? vec2(0.0) : vec2((i & 1) * 2 - 1, (i >> 1) * 2 - 1);
		vec3 box = vec3(0.0);
		box += take(uv + (o + vec2(-0.5, -0.5)) * px);
		box += take(uv + (o + vec2(0.5, -0.5)) * px);
		box += take(uv + (o + vec2(-0.5, 0.5)) * px);
		box += take(uv + (o + vec2(0.5, 0.5)) * px);
		box *= 0.25;
		float w = (i == 4 ? 0.5 : 0.125) / (1.0 + dot(box, LUMA) * 0.05);
		c += box * w;
		sum += w;
	}
	imageStore(out_color, pos, vec4(c / sum, 1.0));
}

#endif

#ifdef MODE_GLOW_DOWN

vec3 take(vec2 uv) {
	return textureLod(source_color, uv, 0.0).rgb;
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, pass.size))) {
		return;
	}
	vec2 uv = (vec2(pos) + 0.5) / vec2(pass.size);
	vec2 px = pass.source_pixel;

	vec3 c = take(uv) * 0.125;
	for (int i = 0; i < 4; i++) {
		vec2 o = vec2((i & 1) * 2 - 1, (i >> 1) * 2 - 1);
		c += take(uv + o * px) * 0.125; // inner box
		c += take(uv + o * 2.0 * px) * 0.03125; // corners
	}
	c += (take(uv + vec2(2.0, 0.0) * px) + take(uv - vec2(2.0, 0.0) * px) + take(uv + vec2(0.0, 2.0) * px) + take(uv - vec2(0.0, 2.0) * px)) * 0.0625;
	imageStore(out_color, pos, vec4(c, 1.0));
}

#endif

#ifdef MODE_GLOW_UP

layout(set = 0, binding = 5) uniform sampler2D own_color; // the copy of this size

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	if (any(greaterThanEqual(pos, pass.size))) {
		return;
	}
	vec2 uv = (vec2(pos) + 0.5) / vec2(pass.size);
	vec3 c = vec3(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			float w = float((2 - abs(x)) * (2 - abs(y))) / 16.0;
			c += w * textureLod(source_color, uv + vec2(x, y) * pass.source_pixel, 0.0).rgb;
		}
	}
	c = c * pass.small_share + texelFetch(own_color, pos, 0).rgb * pass.own_share;
	imageStore(out_color, pos, vec4(c, 1.0));
}

#endif

#ifdef MODE_COMPOSITE

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 1) uniform sampler2D source_color;
layout(set = 0, binding = 5) uniform sampler2D glow_color;
layout(rgba16f, set = 0, binding = 6) uniform restrict writeonly image2D out_color;

// Oklab, Björn Ottosson, public domain.
vec3 to_oklab(vec3 c) {
	const mat3 a = mat3(0.4122214708, 0.2119034982, 0.0883024619, 0.5363325363, 0.6806995451, 0.2817188376, 0.0514459929, 0.1073969566, 0.6299787005);
	const mat3 b = mat3(0.2104542553, 1.9779984951, 0.0259040371, 0.7936177850, -2.4285922050, 0.7827717662, -0.0040720468, 0.4505937099, -0.8086757660);
	return b * pow(max(a * c, vec3(0.0)), vec3(1.0 / 3.0));
}

vec3 from_oklab(vec3 c) {
	const mat3 b = mat3(1.0, 1.0, 1.0, 0.3963377774, -0.1055613458, -0.0894841775, 0.2158037573, -0.0638541728, -1.2914855480);
	const mat3 a = mat3(4.0767416621, -1.2684380046, -0.0041960863, -3.3077115913, 2.6097574011, -0.7034186147, 0.2309699292, -0.3413193965, 1.7076147010);
	vec3 l = b * c;
	return a * (l * l * l);
}

vec3 film(vec3 c) {
	// Let strong colors share a little light with their neighbors first, as film layers
	// do. This is what makes a very bright color turn white instead of sticking.
	const float share = 0.045;
	vec3 mixed = mix(c, vec3(dot(c, vec3(1.0 / 3.0))), share);

	vec3 p = pow(max(mixed, vec3(0.0)), vec3(s.curve_power));
	vec3 r = min(s.curve_scale * p / (p + s.curve_knee), vec3(1.0));

	// Three separate curves push orange to yellow and blue to cyan. Take brightness and
	// color strength from them, but most of the hue from the scene.
	vec3 want = to_oklab(c);
	vec3 have = to_oklab(r);
	float chroma = length(have.yz);
	float scene_chroma = length(want.yz);
	if (chroma > 1e-4 && scene_chroma > 1e-4) {
		vec2 dir = mix(have.yz / chroma, want.yz / scene_chroma, s.hue_keep);
		// Bright colors also keep a part of their strength: a blue sky in a window stays
		// blue. This fades out for lights, whose core should burn white.
		float same = scene_chroma * have.x / max(want.x, 1e-4);
		float peak = max(c.r, max(c.g, c.b));
		chroma = mix(chroma, max(chroma, same), s.color_keep / (1.0 + peak * peak * 0.02));
		have.yz = normalize(dir) * chroma;
	}
	// Color strength: more in the middle, nothing extra for what is strong already.
	have.yz *= 1.0 + (s.saturation - 1.0) * (1.0 - smoothstep(0.05, 0.25, chroma));
	vec3 o = from_oklab(have);

	// Back into range by losing color, never by clipping one channel.
	float gray = clamp(dot(o, LUMA), 0.0, 1.0);
	float top = max(o.r, max(o.g, o.b));
	float bottom = min(o.r, min(o.g, o.b));
	float keep = 1.0;
	if (top > 1.0) {
		keep = min(keep, (1.0 - gray) / max(top - gray, 1e-4));
	}
	if (bottom < 0.0) {
		keep = min(keep, gray / max(gray - bottom, 1e-4));
	}
	return mix(vec3(gray), o, clamp(keep, 0.0, 1.0)) * s.output_max;
}

// Paint stays exactly as painted below the knee; only what is brighter bends, all three
// channels together, and turns white far above. The bend is the one in the Khronos PBR
// Neutral tone mapper, without its offset for reflections.
vec3 painted(vec3 c) {
	const float start = 0.8;
	float peak = max(c.r, max(c.g, c.b)) / s.output_max;
	if (peak <= start) {
		return c;
	}
	const float d = 1.0 - start;
	float bent = 1.0 - d * d / (peak + d - start);
	c *= bent / peak;
	float white = 1.0 - 1.0 / (0.12 * (peak - bent) + 1.0);
	return mix(c, vec3(bent * s.output_max), white);
}

void main() {
	ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
	vec2 uv = (vec2(pos) + 0.5) * s.pixel_size;
	if (any(greaterThanEqual(uv, vec2(1.0)))) {
		return;
	}
	vec4 source = texelFetch(source_color, pos, 0);
	vec3 c = clean(source.rgb);
	float e = exposure_log();
	c *= exp2(e) * local_gain(c, uv, e);

	if (s.glow_amount > 0.0) {
		vec3 glow = textureLod(glow_color, uv, 0.0).rgb;
		// A lens moves light, it doesn't add any. Painted looks add their glow instead,
		// because their threshold has already left out the paint.
		c = s.glow_threshold > 0.0 ? c + glow * s.glow_amount : mix(c, glow, s.glow_amount);
	}

	if (s.vignette > 0.0) {
		// Natural falloff of a lens, cos^4.
		vec2 q = (uv - 0.5) * vec2(s.aspect, 1.0) * s.vignette;
		float f = 1.0 / (1.0 + dot(q, q));
		c *= f * f;
	}

	c *= s.white_balance;
	if (s.look == LOOK_PAINTED) {
		c = painted(c);
	} else {
		c = film(c);
		float l = sqrt(clamp(dot(c, LUMA) / s.output_max, 0.0, 1.0));
		c *= mix(s.shadow_tint, s.highlight_tint, smoothstep(0.0, 0.8, l));
	}
	imageStore(out_color, pos, vec4(c, source.a));
}

#endif
