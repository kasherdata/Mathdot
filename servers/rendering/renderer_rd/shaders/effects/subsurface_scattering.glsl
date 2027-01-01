#[compute]

#version 450

#VERSION_DEFINES

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

#ifdef USE_25_SAMPLES
const int kernel_size = 13;

const vec2 kernel[kernel_size] = vec2[](
		vec2(0.530605, 0.0),
		vec2(0.0211412, 0.0208333),
		vec2(0.0402784, 0.0833333),
		vec2(0.0493588, 0.1875),
		vec2(0.0410172, 0.333333),
		vec2(0.0263642, 0.520833),
		vec2(0.017924, 0.75),
		vec2(0.0128496, 1.02083),
		vec2(0.0094389, 1.33333),
		vec2(0.00700976, 1.6875),
		vec2(0.00500364, 2.08333),
		vec2(0.00333804, 2.52083),
		vec2(0.000973794, 3.0));

const vec4 skin_kernel[kernel_size] = vec4[](
		vec4(0.530605, 0.613514, 0.739601, 0),
		vec4(0.0211412, 0.0459286, 0.0378196, 0.0208333),
		vec4(0.0402784, 0.0657244, 0.04631, 0.0833333),
		vec4(0.0493588, 0.0367726, 0.0219485, 0.1875),
		vec4(0.0410172, 0.0199899, 0.0118481, 0.333333),
		vec4(0.0263642, 0.0119715, 0.00684598, 0.520833),
		vec4(0.017924, 0.00711691, 0.00347194, 0.75),
		vec4(0.0128496, 0.00356329, 0.00132016, 1.02083),
		vec4(0.0094389, 0.00139119, 0.000416598, 1.33333),
		vec4(0.00700976, 0.00049366, 0.000151938, 1.6875),
		vec4(0.00500364, 0.00020094, 5.28848e-005, 2.08333),
		vec4(0.00333804, 7.85443e-005, 1.2945e-005, 2.52083),
		vec4(0.000973794, 1.11862e-005, 9.43437e-007, 3));

#endif //USE_25_SAMPLES

#ifdef USE_17_SAMPLES
const int kernel_size = 9;
const vec2 kernel[kernel_size] = vec2[](
		vec2(0.536343, 0.0),
		vec2(0.0324462, 0.03125),
		vec2(0.0582416, 0.125),
		vec2(0.0571056, 0.28125),
		vec2(0.0347317, 0.5),
		vec2(0.0216301, 0.78125),
		vec2(0.0144609, 1.125),
		vec2(0.0100386, 1.53125),
		vec2(0.00317394, 2.0));

const vec4 skin_kernel[kernel_size] = vec4[](
		vec4(0.536343, 0.624624, 0.748867, 0),
		vec4(0.0324462, 0.0656718, 0.0532821, 0.03125),
		vec4(0.0582416, 0.0659959, 0.0411329, 0.125),
		vec4(0.0571056, 0.0287432, 0.0172844, 0.28125),
		vec4(0.0347317, 0.0151085, 0.00871983, 0.5),
		vec4(0.0216301, 0.00794618, 0.00376991, 0.78125),
		vec4(0.0144609, 0.00317269, 0.00106399, 1.125),
		vec4(0.0100386, 0.000914679, 0.000275702, 1.53125),
		vec4(0.00317394, 0.000134823, 3.77269e-005, 2));
#endif //USE_17_SAMPLES

#ifdef USE_11_SAMPLES
const int kernel_size = 6;
const vec2 kernel[kernel_size] = vec2[](
		vec2(0.560479, 0.0),
		vec2(0.0771802, 0.08),
		vec2(0.0821904, 0.32),
		vec2(0.03639, 0.72),
		vec2(0.0192831, 1.28),
		vec2(0.00471691, 2.0));

const vec4 skin_kernel[kernel_size] = vec4[](

		vec4(0.560479, 0.669086, 0.784728, 0),
		vec4(0.0771802, 0.113491, 0.0793803, 0.08),
		vec4(0.0821904, 0.0358608, 0.0209261, 0.32),
		vec4(0.03639, 0.0130999, 0.00643685, 0.72),
		vec4(0.0192831, 0.00282018, 0.00084214, 1.28),
		vec4(0.00471691, 0.000184771, 5.07565e-005, 2));

#endif //USE_11_SAMPLES

#ifdef USE_REAL_SIZE
const int kernel_size = 13;

// How much red, green and blue light lands on each side, and how far away in
// millimeters. Made by mathdot/checks/skin/kernel.py.
const vec4 skin_kernel[kernel_size] = vec4[](
		vec4(0.065097, 0.112072, 0.151656, 0.0000),
		vec4(0.076167, 0.116207, 0.143111, 0.0972),
		vec4(0.092333, 0.118758, 0.127302, 0.3889),
		vec4(0.083956, 0.087739, 0.079758, 0.8750),
		vec4(0.067417, 0.056323, 0.042578, 1.5556),
		vec4(0.050338, 0.032975, 0.019836, 2.4306),
		vec4(0.035769, 0.017641, 0.007920, 3.5000),
		vec4(0.024363, 0.008522, 0.002676, 4.7639),
		vec4(0.015881, 0.003686, 0.000763, 6.2222),
		vec4(0.009862, 0.001423, 0.000183, 7.8750),
		vec4(0.005810, 0.000490, 0.000037, 9.7222),
		vec4(0.003239, 0.000151, 0.000006, 11.7639),
		vec4(0.002316, 0.000049, 0.000001, 14.0000));
#endif //USE_REAL_SIZE

layout(push_constant, std430) uniform Params {
	ivec2 screen_size;
	float camera_z_far;
	float camera_z_near;

	bool vertical;
	bool orthogonal;
	float unit_size;
	float scale;

	float depth_scale;
#ifdef USE_REAL_SIZE
	// Turns the depth buffer into a distance in meters, and meters into a part of the screen.
	float depth_a;
	float depth_b;
	float projection_scale;
	uint flags;
	float eye_scale_x; // These turn a place on the screen into a direction from the eye.
	float eye_scale_y;
	float eye_shift;
#else
	uint pad[7];
#endif
}
params;

layout(set = 0, binding = 0) uniform sampler2D source_image;
layout(rgba16f, set = 1, binding = 0) uniform restrict writeonly image2D dest_image;
layout(set = 2, binding = 0) uniform sampler2D source_depth;
#ifdef USE_REAL_SIZE
layout(rgba16f, set = 3, binding = 0) uniform restrict image2D shine_image;
layout(set = 3, binding = 1) uniform sampler2D source_normal;
#endif

#ifdef USE_REAL_SIZE
float distance_at(vec2 uv) {
	float depth = textureLod(source_depth, uv, 0.0).r;
	return params.orthogonal ? (params.depth_b - depth) / params.depth_a : params.depth_b / (depth + params.depth_a);
}

// Skin is never darker than this, as the root of its brightness. What is darker in its texture is a painted shadow.
const float DARKEST = 0.25;

#define FLAG_PACKED 1 // Skin packs the brightness of its color with its strength.
#define FLAG_NORMALS 2 // There are normals to read.

vec3 place_at(vec2 uv) {
	float away = distance_at(uv);
	vec2 screen = (uv * 2.0 - 1.0) * vec2(params.eye_scale_x, params.eye_scale_y);
	screen.x += params.eye_shift;
	return vec3(screen * (params.orthogonal ? 1.0 : away), away);
}

vec2 screen_at(vec3 place) {
	vec2 screen = place.xy / (params.orthogonal ? 1.0 : place.z);
	screen.x -= params.eye_shift;
	return screen / vec2(params.eye_scale_x, params.eye_scale_y) * 0.5 + 0.5;
}

vec3 normal_from_depth(vec2 uv, vec3 place) {
	vec2 pixel = 1.0 / vec2(params.screen_size);
	vec3 right = place_at(uv + vec2(pixel.x, 0.0)) - place;
	vec3 left = place - place_at(uv - vec2(pixel.x, 0.0));
	vec3 below = place_at(uv + vec2(0.0, pixel.y)) - place;
	vec3 above = place - place_at(uv - vec2(0.0, pixel.y));
	return normalize(cross(abs(right.z) < abs(left.z) ? right : left, abs(below.z) < abs(above.z) ? below : above));
}

// How much of what skin mirrors is really seen from there, and not hidden by skin close by.
// In the folds of an ear, the sky or a lamp would else shine on an edge that only faces the other side of the fold.
float shine_seen(vec2 uv) {
	vec3 place = place_at(uv);
	vec3 view = params.orthogonal ? vec3(0.0, 0.0, 1.0) : normalize(place);
	vec3 normal;
	if (bool(params.flags & FLAG_NORMALS)) {
		normal = normalize(textureLod(source_normal, uv, 0.0).rgb * 2.0 - 1.0) * vec3(1.0, 1.0, -1.0);
	} else {
		normal = normal_from_depth(uv, place);
		normal *= -sign(dot(normal, view));
	}
	vec3 mirrored = reflect(view, normal);

	float hidden = 0.0;
	float way = 0.001;
	for (int i = 0; i < 9; i++) {
		vec3 on_way = place + mirrored * way;
		vec2 on_screen = screen_at(on_way);
		if (on_way.z <= 0.0 || any(lessThan(on_screen, vec2(0.0))) || any(greaterThan(on_screen, vec2(1.0)))) {
			break;
		}
		float behind = on_way.z - distance_at(on_screen);
		// Skin mirrors blurred, so what just touches the way hides only a part. Things are taken to be a few centimeters thick.
		hidden = max(hidden, smoothstep(0.0, 0.5 * way, behind) * (1.0 - smoothstep(0.04, 0.08, behind)));
		way *= 1.6;
	}
	return 1.0 - hidden;
}

// The tint of the skin's color, with a brightness of one.
vec3 tint_at(ivec2 pixel) {
	uint code = packHalf2x16(vec2(imageLoad(shine_image, pixel).a, 0.0)) & 0xFFFF;
	code = code < 32768 ? code - 1024 : code - 32768 - 1024 + 30720;
	vec2 tint = vec2(code / 247, code % 247) / 246.0;
	vec3 color = vec3(1.0, max(tint * tint, vec2(0.01))); // Never zero, because the first pass divides by it.
	return color / dot(color, vec3(0.2126, 0.7152, 0.0722));
}

// The light on skin without its color. The first pass takes the color out, the second puts it back.
vec4 light_at(vec2 uv) {
	if (!bool(params.flags & FLAG_PACKED)) {
		return textureLod(source_image, uv, 0.0);
	}
	// What is packed can't be mixed between pixels.
	ivec2 place = clamp(ivec2(uv * vec2(params.screen_size)), ivec2(0), params.screen_size - 1);
	vec4 color = texelFetch(source_image, place, 0);
	if (color.a < 0.0) {
		float shade = max(fract(-color.a), DARKEST);
		if (!params.vertical) {
			color.rgb /= shade * shade * tint_at(place);
		}
	}
	return color;
}

// The brightness and tint of the color, without the steps that its texels leave on a sharp edge up close.
// It is smoothed along the edge only, so the edge itself, pores and brows stay sharp.
float shade_along_edge(vec2 uv, float shade, float here, float pixels_per_meter, inout vec3 tint) {
	float unit = 0.0003 * pixels_per_meter;
	if (unit < 1.0) {
		return shade; // No texel is this large on the screen.
	}
	ivec2 center = ivec2(uv * vec2(params.screen_size));
	float shades[25];
	for (int i = 0; i < 25; i++) {
		ivec2 place = clamp(center + ivec2(round(vec2(i % 5 - 2, i / 5 - 2) * unit)), ivec2(0), params.screen_size - 1);
		float packed = texelFetch(source_image, place, 0).a;
		shades[i] = packed < 0.0 ? max(fract(-packed), DARKEST) : shade;
	}
	// Across an edge, all changes point the same way. Between the hairs of a brow they cancel each other out.
	vec2 change = vec2(0.0);
	float changes = 0.000001;
	for (int y = 0; y < 4; y++) {
		for (int x = 0; x < 4; x++) {
			float a = shades[y * 5 + x];
			float b = shades[y * 5 + x + 1];
			float c = shades[y * 5 + x + 5];
			float d = shades[y * 5 + x + 6];
			vec2 g = 0.5 * vec2(b + d - a - c, c + d - a - b);
			change += g;
			changes += length(g);
		}
	}
	float total = length(change);
	float edge = smoothstep(0.02, 0.05, total / 16.0) * smoothstep(0.65, 0.85, total / changes);
	if (edge <= 0.0) {
		return shade;
	}
	vec2 along = vec2(-change.y, change.x) / total * unit;

	float sum = shade;
	float weights = 1.0;
	vec3 color = shade * shade * tint; // Dark texels have little say in the tint.
	for (int i = 1; i <= 5; i++) {
		float weight = exp(-0.125 * float(i * i));
		for (int side = -1; side <= 1; side += 2) {
			ivec2 place = clamp(center + ivec2(round(along * float(i * side))), ivec2(0), params.screen_size - 1);
			float packed = texelFetch(source_image, place, 0).a;
			float away = distance_at((vec2(place) + 0.5) / vec2(params.screen_size)) - here;
			if (packed < 0.0 && abs(away) < 0.005) {
				float there = max(fract(-packed), DARKEST);
				sum += weight * there;
				weights += weight;
				color += weight * there * there * tint_at(place);
			}
		}
	}
	tint = mix(tint, color / dot(color, vec3(0.2126, 0.7152, 0.0722)), edge);
	return mix(shade, sum / weights, edge);
}

vec3 scatter(vec4 base_color, vec2 uv, vec2 dir) {
	float strength = abs(base_color.a);
	bool skin = base_color.a < 0.0;
	float shade = 1.0;
	vec3 tint = vec3(1.0);
	bool packed_color = bool(params.flags & FLAG_PACKED) && skin;
	if (packed_color) {
		shade = max(fract(strength), DARKEST);
		shade *= shade;
		strength = (floor(strength) + 1.0) / 8.0;
		tint = tint_at(ivec2(uv * vec2(params.screen_size)));
		if (!params.vertical) {
			base_color.rgb /= shade * tint;
			shade = 1.0;
			tint = vec3(1.0);
		}
	}
	float here = distance_at(uv);
	float to_uv = params.projection_scale / (params.orthogonal ? 1.0 : here);

	// On a slope, the same way over the skin covers less of the screen.
	vec2 pixel = dir / vec2(params.screen_size);
	float up = distance_at(uv + pixel) - here;
	float down = here - distance_at(uv - pixel);
	float slope = (abs(up) < abs(down) ? up : down) / (dot(pixel, dir) / to_uv);
	slope = clamp(slope, -3.0, 3.0);
	float millimeter = 0.001 * strength * params.scale / sqrt(1.0 + slope * slope);
	if (skin_kernel[kernel_size - 1].a * millimeter * to_uv < dot(pixel, dir)) {
		return base_color.rgb * shade * tint; // Smaller than a pixel.
	}

	vec3 color = base_color.rgb * (skin ? skin_kernel[0].rgb : skin_kernel[0].ggg);
	for (int i = 1; i < kernel_size; i++) {
		vec3 weight = skin ? skin_kernel[i].rgb : skin_kernel[i].ggg;
		float way = skin_kernel[i].a * millimeter;
		for (float side = -1.0; side <= 1.0; side += 2.0) {
			vec2 place = uv + dir * side * way * to_uv;
			vec4 other = light_at(place);
			// Light doesn't jump over gaps, from a finger to the face behind it.
			// Up a slope, skin that bends around an edge lies between flat and its slope here. That is no gap.
			float deeper = distance_at(place) - here;
			float sloped = slope * side * way;
			float gap = sloped < 0.0 ? max(max(sloped - deeper, deeper), 0.0) : abs(deeper - sloped);
			float reached = abs(other.a) < 0.001 ? 0.0 : exp(-gap / (0.0005 + 0.5 * way));
			color += weight * mix(base_color.rgb, other.rgb, reached);
		}
	}
	if (params.vertical && packed_color) {
		shade = shade_along_edge(uv, sqrt(shade), here, to_uv * float(params.screen_size.y), tint);
		shade *= shade;
	}
	return color * shade * tint;
}
#else
void do_filter(inout vec3 color_accum, inout vec3 divisor, vec2 uv, vec2 step, bool p_skin) {
	// Accumulate the other samples:
	for (int i = 1; i < kernel_size; i++) {
		// Fetch color and depth for current sample:
		vec2 offset = uv + kernel[i].y * step;
		vec4 color = texture(source_image, offset);

		if (abs(color.a) < 0.001) {
			break; //mix no more
		}

		vec3 w;
		if (p_skin) {
			//skin
			w = skin_kernel[i].rgb;
		} else {
			w = vec3(kernel[i].x);
		}

		color_accum += color.rgb * w;
		divisor += w;
	}
}
#endif //USE_REAL_SIZE

void main() {
	// Pixel being shaded
	ivec2 ssC = ivec2(gl_GlobalInvocationID.xy);

	if (any(greaterThanEqual(ssC, params.screen_size))) { //too large, do nothing
		return;
	}

	vec2 uv = (vec2(ssC) + 0.5) / vec2(params.screen_size);

	// Fetch color of current pixel:
#ifdef USE_REAL_SIZE
	// Exactly this pixel. With filtering, rounding lets a trace of the skin next to it in, and a lash would pass for skin.
	vec4 base_color = texelFetch(source_image, ssC, 0);
#else
	vec4 base_color = texture(source_image, uv);
#endif
	float strength = abs(base_color.a);

	if (strength > 0.0) {
		vec2 dir = params.vertical ? vec2(0.0, 1.0) : vec2(1.0, 0.0);

#ifdef USE_REAL_SIZE
		base_color.rgb = scatter(base_color, uv, dir);
		if (params.vertical) {
			vec4 shine = imageLoad(shine_image, ssC);
			if (any(greaterThan(shine.rgb, vec3(0.0)))) {
				imageStore(shine_image, ssC, vec4(shine.rgb * shine_seen(uv), shine.a));
			}
		}
#else

		// Fetch linear depth of current pixel:
		float depth = texture(source_depth, uv).r * 2.0 - 1.0;
		float depth_scale;

		if (params.orthogonal) {
			depth = -(depth * (params.camera_z_far - params.camera_z_near) - (params.camera_z_far + params.camera_z_near)) / 2.0;
			depth_scale = params.unit_size; //remember depth is negative by default in OpenGL
		} else {
			depth = 2.0 * params.camera_z_near * params.camera_z_far / (params.camera_z_far + params.camera_z_near + depth * (params.camera_z_far - params.camera_z_near));
			depth_scale = params.unit_size / depth; //remember depth is negative by default in OpenGL
		}

		float scale = mix(params.scale, depth_scale, params.depth_scale);

		// Calculate the final step to fetch the surrounding pixels:
		vec2 step = scale * dir;
		step *= strength;
		step /= 3.0;
		// Accumulate the center sample:

		vec3 divisor;
		bool skin = bool(base_color.a < 0.0);

		if (skin) {
			//skin
			divisor = skin_kernel[0].rgb;
		} else {
			divisor = vec3(kernel[0].x);
		}

		vec3 color = base_color.rgb * divisor;

		do_filter(color, divisor, uv, step, skin);
		do_filter(color, divisor, uv, -step, skin);

		base_color.rgb = color / divisor;
#endif //USE_REAL_SIZE
	}

	imageStore(dest_image, ssC, base_color);
}
