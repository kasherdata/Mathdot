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

// Every pixel here is a tile of the screen.
// The contrast is the typical step in brightness between neighbors, as a part of the mean brightness. It is negative if it isn't known.
layout(set = 0, binding = 0) uniform sampler2D contrast_buffer;

layout(push_constant, std430) uniform Params {
	mat4 reprojection;
	ivec2 size;
	ivec2 tile_size;
	uint frame;
	float threshold;
	vec2 pad;
}
params;

const uint REFRESH_FRAMES = 8;

// 0 for every pixel, 1 for every second one and 2 for every fourth one, in both directions.
// It only depends on the contrast and the frame, so that the next frame can find out what was chosen in this one.
ivec2 choose_rate(ivec2 tile, uint frame) {
	// A coarse tile hides its own details, so every tile is shaded in full from time to time.
	uint turn = uint(tile.x * 3 + tile.y * 5);
	if ((turn + frame) % REFRESH_FRAMES == 0) {
		return ivec2(0);
	}
	// What moves into a tile was next to it before.
	ivec2 last_tile = textureSize(contrast_buffer, 0) - 1;
	vec2 contrast = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 near = texelFetch(contrast_buffer, clamp(tile + ivec2(x, y), ivec2(0), last_tile), 0).rg;
			if (near.x < 0.0) {
				return ivec2(0);
			}
			contrast = max(contrast, near);
		}
	}
	// If two pixels share a value, both are off by half the step between them. If four share one, the typical error is 2.2 times as large.
	ivec2 rate = ivec2(lessThanEqual(contrast * 0.5, vec2(params.threshold))) + ivec2(lessThanEqual(contrast * 1.12, vec2(params.threshold)));
	// Not every shape of a block is supported.
	return min(rate, rate.yx + 1);
}

#ifdef MODE_MEASURE

layout(set = 0, binding = 1) uniform sampler2D color_buffer; // Of the last frame.
layout(set = 0, binding = 2) uniform sampler2D depth_buffer;

layout(location = 0) out vec2 frag_contrast;

float get_brightness(ivec2 pos) {
	return dot(max(texelFetch(color_buffer, clamp(pos, ivec2(0), params.size - 1), 0).rgb, vec3(0.0)), vec3(0.2126, 0.7152, 0.0722));
}

void main() {
	ivec2 tile = ivec2(gl_FragCoord.xy);
	ivec2 middle = min(tile * params.tile_size + params.tile_size / 2, params.size - 1);

	// Where the middle of this tile was in the last frame, if nothing but the camera moves.
	float depth = texelFetch(depth_buffer, middle, 0).r;
	vec4 last_place = params.reprojection * vec4((vec2(middle) + 0.5) / vec2(params.size) * 2.0 - 1.0, depth, 1.0);
	vec2 last_uv = last_place.xy / last_place.w * 0.5 + 0.5;
	if (last_place.w <= 0.0 || any(lessThan(last_uv, vec2(0.0))) || any(greaterThanEqual(last_uv, vec2(1.0)))) {
		frag_contrast = vec2(-1.0);
		return;
	}
	ivec2 last_middle = ivec2(last_uv * vec2(params.size));
	ivec2 last_tile = last_middle / params.tile_size;

	// Every second pixel is enough, in a checkerboard pattern.
	ivec2 start = last_middle - params.tile_size / 2;
	vec2 steps = vec2(0.0);
	float mean = 0.0;
	float count = 0.0;
	for (int y = 0; y < params.tile_size.y; y++) {
		for (int x = y & 1; x < params.tile_size.x; x += 2) {
			ivec2 pos = start + ivec2(x, y);
			float here = get_brightness(pos);
			vec2 difference = vec2(get_brightness(pos + ivec2(1, 0)), get_brightness(pos + ivec2(0, 1))) - here;
			steps += difference * difference;
			mean += here;
			count += 1.0;
		}
	}
	vec2 contrast = sqrt(steps / count) / (mean / count + 0.02);

	// Where the last frame was coarse, details may be missing. Between blocks, the steps are longer, and there are none inside of them.
	vec2 before = texelFetch(contrast_buffer, last_tile, 0).rg;
	ivec2 rate = choose_rate(last_tile, params.frame - 1);
	contrast = mix(contrast, max(before, contrast / sqrt(vec2(ivec2(1) << rate))), greaterThan(rate, ivec2(0)));
	frag_contrast = min(contrast, vec2(1000.0));
}

#endif // MODE_MEASURE

#ifdef MODE_CHOOSE

#ifdef SPLIT_RG
layout(location = 0) out vec2 frag_rate;
#else
layout(location = 0) out uint frag_rate;
#endif

void main() {
	ivec2 rate = choose_rate(ivec2(gl_FragCoord.xy), params.frame);
#ifdef SPLIT_RG
	frag_rate = 1.0 / vec2(ivec2(1) << rate);
#else
	frag_rate = uint((rate.x << 2) | rate.y);
#endif
}

#endif // MODE_CHOOSE
