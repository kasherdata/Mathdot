shader_type spatial;
render_mode depth_draw_always, cull_back;
//DEFINES

// Mathdot water surface. One shader for sea, lake and river. PAINTED switches to the drawn look,
// RIVER to a surface that follows a path. Where each idea comes from is in mathdot/research/water.

uniform sampler2DArray displacement_map : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform sampler2DArray slope_map : hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray light_map : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D pattern_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bed_map : hint_default_black, filter_linear, repeat_disable; // depth, distance to shore, arrival time of swell, openness
uniform sampler2D flow_map : hint_default_black, filter_linear, repeat_disable; // velocity, white water
uniform sampler2D screen_map : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D depth_map : hint_depth_texture, repeat_disable, filter_nearest;

uniform vec4 tile_lengths = vec4(211.0, 47.0, 11.0, 0.0);
uniform vec4 light_depths = vec4(0.3, 0.9, 2.2, 5.0);
uniform vec4 bed_rect = vec4(0.0, 0.0, 0.0, 0.0); // Corner and one over size, in the node's space. Zero size: no map.
uniform float default_depth = 20.0;
uniform vec2 half_size = vec2(1e9);
uniform float water_time = 0.0;
uniform vec2 sun_run = vec2(0.0); // How far refracted sunlight travels sideways per meter of depth.

uniform vec3 deep_color : source_color = vec3(0.01, 0.07, 0.09);
uniform vec3 clear_color : source_color = vec3(0.35, 0.75, 0.75);
uniform float clarity = 4.0;
uniform float refraction = 1.0;
uniform float light_pattern = 1.0;
uniform float foam_amount = 1.0;
uniform float shore_foam_depth = 0.35;
uniform float reflections = 1.0;
uniform vec4 surf = vec4(0.0, 7.0, 0.0, 0.0); // height, period

varying vec2 wave_pos; // Where this point of the surface is when the water is calm, in world space.
varying vec2 local_pos;
varying vec3 calm_normal;
varying float crest;
varying vec3 seen_bottom;
varying vec3 v_world;
varying float glint_alpha2;
varying float foam_mask;
varying float sun_pattern;
varying float body_share;

// ---------------------------------------------------------------- the water's bed

struct Bed {
	float depth;
	float shore;
	float arrival;
	float openness;
};

Bed read_bed(vec2 p) {
	vec2 uv = (p - bed_rect.xy) * bed_rect.zw;
	Bed bed = Bed(default_depth, 1000.0, 0.0, 1.0);
	if (bed_rect.z > 0.0) {
		vec2 edge = min(uv, 1.0 - uv);
		float inside = smoothstep(0.0, 0.04, min(edge.x, edge.y));
		vec4 t = textureLod(bed_map, uv, 0.0);
		bed.depth = mix(default_depth, t.x, inside);
		bed.shore = mix(1000.0, t.y, inside);
		bed.arrival = t.z;
		bed.openness = mix(1.0, t.w, inside);
	}
	return bed;
}

// Waves feel the ground when it is closer than about half their length, and get small behind walls.
vec3 wave_sizes(Bed bed) {
	vec3 size = smoothstep(vec3(0.0), vec3(5.0, 1.3, 0.12), vec3(bed.depth));
	return size * mix(vec3(0.06, 0.25, 0.75), vec3(1.0), bed.openness);
}

// ---------------------------------------------------------------- swell that rolls onto beaches

float slow_noise(vec2 p) {
	return textureLod(pattern_map, p, 0.0).b;
}

// x: height, y: white water. The crests follow the arrival time that was solved over the bed, so
// they bend around headlands and come in parallel to the shore.
vec2 surf_wave(vec2 p) {
	if (surf.x <= 0.0 || bed_rect.z <= 0.0) {
		return vec2(0.0);
	}
	Bed bed = read_bed(p);
	if (bed.depth <= 0.0 || bed.openness < 0.02 || bed.shore > 900.0) {
		return vec2(0.0);
	}
	float turn = (water_time - bed.arrival) / surf.y;
	float number = floor(turn + 0.5);
	float phase = turn - number; // From -0.5 to 0.5, and 0 when the crest passes.
	float vary = 0.45 + 0.9 * slow_noise(p * 0.011 + vec2(number * 0.37, number * 0.13));
	float open_height = surf.x * vary * bed.openness * (1.0 - smoothstep(4.0, 9.0, bed.depth));
	open_height *= 1.0 - smoothstep(0.3, 0.8, bed.depth / max(bed.shore, 0.1)); // Only slopes make rollers, not walls and rocks.
	// Green's law: a wave that slows down grows with depth to the power of -1/4, until it breaks at 0.78 of the depth.
	float grown = open_height * pow(4.0 / max(bed.depth, 0.05), 0.25);
	float limit = 0.78 * bed.depth;
	float height = min(grown, limit);
	float broken = smoothstep(0.7, 1.25, grown / max(limit, 0.001));
	// Steep in front, long behind.
	float away = sqrt(phase * phase + 0.0006) - 0.0245;
	float fades = 1.0 - 4.0 * phase * phase; // Nothing is left where the next wave takes over.
	float shape = exp(-away * (phase < 0.0 ? mix(14.0, 40.0, broken) : mix(6.0, 9.0, broken))) * fades;
	float white = broken * exp(-away * (phase < 0.0 ? 60.0 : 6.0)) * 1.1 * fades * smoothstep(0.02, 0.15, open_height);
	return vec2(height * (shape - 0.12 * fades), clamp(white, 0.0, 1.0));
}

// ---------------------------------------------------------------- vertices

void vertex() {
	vec3 p = VERTEX;
#ifdef RIVER
	float cell = UV2.x;
	float grow = 1.0;
#else
	// Square rings around the camera. Each ring moves in steps of two of its own cells, and its
	// outer part melts into the next ring's coarser grid, so nothing pops or tears.
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	float cell = UV2.x;
	float reach = cell * 64.0;
	p.xz += floor(eye.xz / (2.0 * cell)) * 2.0 * cell;
	vec2 off = abs(p.xz - eye.xz);
	float melt = clamp((max(off.x, off.y) / reach - 0.6) / 0.3, 0.0, 1.0);
	vec2 from_middle = fract(p.xz / (4.0 * cell) + 0.0001) - 0.5;
	p.xz += step(abs(from_middle), vec2(0.4)) * from_middle * 4.0 * cell * melt;
	p.xz += VERTEX.xz * UV2.y; // The last ring reaches to the horizon.
	p.xz = clamp(p.xz, -half_size, half_size);
	float grow = exp2(melt);
#endif
	local_pos = p.xz;
	wave_pos = (MODEL_MATRIX * vec4(p, 1.0)).xz;
	calm_normal = normalize(mat3(MODEL_MATRIX) * NORMAL);

	Bed bed = read_bed(p.xz);
	vec3 size = wave_sizes(bed);
	vec3 lod = max(log2(cell * grow * 256.0 / tile_lengths.xyz), vec3(0.0));
	vec3 move = vec3(0.0);
#ifdef RIVER
	size *= vec3(0.0, 0.35, 1.0);
#endif
#ifdef PAINTED
	size.z *= 0.35;
#endif
	move += textureLod(displacement_map, vec3(wave_pos / tile_lengths.x, 0.0), lod.x).xyz * size.x;
	move += textureLod(displacement_map, vec3(wave_pos / tile_lengths.y, 1.0), lod.y).xyz * size.y;
	move += textureLod(displacement_map, vec3(wave_pos / tile_lengths.z, 2.0), lod.z).xyz * size.z;
#ifndef RIVER
	move.y += surf_wave(p.xz).x;
#endif
	crest = move.y;
	VERTEX = p + transpose(mat3(MODEL_MATRIX)) * move;
	NORMAL = vec3(0.0, 1.0, 0.0);
	v_world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// ---------------------------------------------------------------- helpers for pixels

vec3 behind_at(vec2 uv, mat4 inv_projection) {
	float z = textureLod(depth_map, uv, 0.0).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	z = z * 2.0 - 1.0;
#else
	z = max(z, 1e-7);
#endif
	vec4 v = inv_projection * vec4(uv * 2.0 - 1.0, z, 1.0);
	return v.xyz / v.w;
}

// Screen reflections for the water alone. rgb: what the ray meets, a: how sure that is.
// A general reflection system can replace this one function.
vec4 water_reflection(vec3 start, vec3 dir, mat4 projection, mat4 inv_projection, float blur) {
	float stride = 0.12 + length(start) * 0.012;
	float t = stride;
	float last = 0.0;
	for (int i = 0; i < 30; i++) {
		vec3 q = start + dir * t;
		vec4 clip = projection * vec4(q, 1.0);
		vec2 uv = clip.xy / clip.w * 0.5 + 0.5;
		if (clip.w <= 0.0 || any(lessThan(uv, vec2(0.0))) || any(greaterThan(uv, vec2(1.0)))) {
			break;
		}
		float scene = behind_at(uv, inv_projection).z;
		float under = scene - q.z; // More than zero: the ray is behind what the screen shows.
		if (under > 0.0 && under < stride * 1.6 + 0.4) {
			float a = last;
			float b = t;
			for (int j = 0; j < 5; j++) {
				float m = (a + b) * 0.5;
				vec3 r = start + dir * m;
				vec4 c = projection * vec4(r, 1.0);
				vec2 u = c.xy / c.w * 0.5 + 0.5;
				if (behind_at(u, inv_projection).z > r.z) {
					b = m;
				} else {
					a = m;
				}
				uv = u;
			}
			vec2 edge = smoothstep(vec2(0.0), vec2(0.08), uv) * smoothstep(vec2(0.0), vec2(0.08), 1.0 - uv);
			float sure = edge.x * edge.y * (1.0 - smoothstep(22.0, 30.0, float(i)));
			return vec4(textureLod(screen_map, uv, blur).rgb, sure);
		}
		last = t;
		stride *= 1.17;
		t += stride;
	}
	return vec4(0.0);
}

// The pattern is ranked, so exactly this share of it lies below a given value.
float foam_cover(float share, vec2 uv, float soft) {
	// Farther away, larger copies of the pattern take over, so that there is always something to see.
	float zoom = max(log2(length(fwidth(uv)) * 60.0) * 0.5, 0.0);
	float near_size = exp2(-2.0 * floor(zoom));
	float t = mix(texture(pattern_map, uv * near_size).r, texture(pattern_map, uv * near_size * 0.25).r, smoothstep(0.2, 0.8, fract(zoom)));
	float wide = clamp((zoom - 2.0) * 0.6, 0.0, 1.0);
	return mix(smoothstep(-soft, soft, share * (1.0 + soft * 2.0) - soft - t), share, wide);
}

vec4 slopes_at(float layer, float tile) {
	vec4 s = texture(slope_map, vec3(wave_pos / tile, layer));
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	s.w = 0.0; // No waves there, so no foam from them.
#endif
	return s;
}

#ifdef RIVER
// Lets the ripples ride on the current. Two copies take turns, and their sum is scaled so
// that the water looks equally lively at every moment of the turn.
vec4 flowing_slopes(float layer, float tile, vec2 velocity, float seconds, out float shade) {
	float turn = water_time / seconds + slow_noise(wave_pos * 0.013) * 1.0;
	float a = fract(turn);
	float b = fract(turn + 0.5);
	float wa = 1.0 - abs(2.0 * a - 1.0);
	float wb = 1.0 - wa;
	vec2 jump = vec2(0.37, 0.61);
	vec4 sa = texture(slope_map, vec3((wave_pos - velocity * (a - 0.5) * seconds) / tile + jump * floor(turn), layer));
	vec4 sb = texture(slope_map, vec3((wave_pos - velocity * (b - 0.5) * seconds) / tile + jump.yx * floor(turn + 0.5) + 0.5, layer));
	float keep = inversesqrt(wa * wa + wb * wb);
	shade = keep;
	vec4 s = (sa * wa + sb * wb);
	s.xy *= keep;
	return s;
}

float flowing_foam(float share, float size, vec2 velocity, float seconds, float soft) {
	float turn = water_time / seconds + slow_noise(wave_pos * 0.013);
	float a = fract(turn);
	float b = fract(turn + 0.5);
	float wa = 1.0 - abs(2.0 * a - 1.0);
	float ca = foam_cover(share, (wave_pos - velocity * (a - 0.5) * seconds) / size, soft);
	float cb = foam_cover(share, (wave_pos - velocity * (b - 0.5) * seconds) / size + 0.5, soft);
	return ca * wa + cb * (1.0 - wa);
}
#endif

float pattern_light(vec2 floor_pos, float depth, vec2 big_slope) {
	// The larger waves shift the pattern the way they bend the light. That also hides the tiling.
	vec2 uv = (floor_pos - sun_run * depth + big_slope * depth * 0.25) / tile_lengths.z;
	vec4 light = texture(light_map, vec3(uv, 0.0));
	float shallow = clamp(depth / light_depths.x, 0.0, 1.0);
	float value = mix(1.0, light.x, shallow);
	value = mix(value, light.y, smoothstep(light_depths.x, light_depths.y, depth));
	value = mix(value, light.z, smoothstep(light_depths.y, light_depths.z, depth));
	value = mix(value, light.w, smoothstep(light_depths.z, light_depths.w, depth));
	return value;
}

// ---------------------------------------------------------------- pixels

void fragment() {
	Bed bed = read_bed(local_pos);
	vec3 size = wave_sizes(bed);
	vec3 eye_world = CAMERA_POSITION_WORLD;
	vec3 view = normalize(eye_world - v_world);
	float distance_to_eye = length(eye_world - v_world);

	// ---- shape of the surface
	vec2 slope = vec2(0.0);
	vec2 big_slope;
	float hidden = 0.0; // Steepness squared that this pixel is too wide to show.
#ifdef RIVER
	vec4 flow = textureLod(flow_map, (local_pos - bed_rect.xy) * bed_rect.zw, 0.0);
	vec2 velocity = (mat3(MODEL_MATRIX) * vec3(flow.x, 0.0, flow.y)).xz;
	float shade;
	float lively = mix(0.55, 1.6, clamp(length(velocity) * 0.5, 0.0, 1.0)) + flow.z;
	vec4 s1 = flowing_slopes(1.0, tile_lengths.y * 0.5, velocity, 3.0, shade);
	vec4 s2 = flowing_slopes(2.0, tile_lengths.z, velocity, 1.6, shade);
	size *= vec3(0.0, 0.35, 1.0) * lively;
	vec4 s0 = vec4(0.0);
#else
	vec4 s0 = slopes_at(0.0, tile_lengths.x);
	vec4 s1 = slopes_at(1.0, tile_lengths.y);
	vec4 s2 = slopes_at(2.0, tile_lengths.z);
#endif
#ifdef PAINTED
	size *= vec3(1.0, 0.7, 0.3);
#endif
	big_slope = s0.xy * size.x + s1.xy * size.y;
	slope = big_slope + s2.xy * size.z;
	hidden = max(s0.z - dot(s0.xy, s0.xy), 0.0) * size.x * size.x + max(s1.z - dot(s1.xy, s1.xy), 0.0) * size.y * size.y + max(s2.z - dot(s2.xy, s2.xy), 0.0) * size.z * size.z;
	vec2 roller = vec2(0.0);
#ifndef RIVER
	roller = surf_wave(local_pos);
	if (surf.x > 0.0 && bed.shore < 900.0) {
		float e = 0.35;
		vec2 rise = vec2(surf_wave(local_pos + vec2(e, 0.0)).x, surf_wave(local_pos + vec2(0.0, e)).x) - roller.x;
		vec3 turned = mat3(MODEL_MATRIX) * vec3(rise.x / e, 0.0, rise.y / e);
		slope += clamp(turned.xz, vec2(-1.2), vec2(1.2));
	}
#endif

	vec3 normal = normalize(calm_normal + vec3(-slope.x, 0.0, -slope.y));
	// A pixel can't show a side of a wave that faces away, and a reflection can't come from below the horizon.
	float facing = dot(normal, view);
	normal = normalize(normal + view * max(0.0, 0.02 - facing));
	vec3 mirrored = reflect(-view, normal);
	if (mirrored.y < 0.015) {
		mirrored = normalize(vec3(mirrored.x, 0.015 - mirrored.y * 0.3, mirrored.z));
		normal = normalize(view + mirrored);
	}
	facing = clamp(dot(normal, view), 0.0, 1.0);

	// ---- what lies below
	vec3 straight = behind_at(SCREEN_UV, INV_PROJECTION_MATRIX);
	float thickness = max(length(straight) - length(VERTEX), 0.0);
	vec3 bend = refract(-view, normal, 1.0 / 1.333) - refract(-view, calm_normal, 1.0 / 1.333);
	vec3 target = v_world - view * thickness + bend * min(thickness, clarity * 2.0) * refraction;
	vec4 target_clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(target, 1.0);
	vec2 bent_uv = clamp(target_clip.xy / target_clip.w * 0.5 + 0.5, vec2(0.002), vec2(0.998));
	vec3 bottom = behind_at(bent_uv, INV_PROJECTION_MATRIX);
	if (bottom.z > VERTEX.z - 0.02) {
		// Something in front of the water. Look straight down instead.
		bent_uv = SCREEN_UV;
		bottom = straight;
	}
	float path = max(length(bottom) - length(VERTEX), 0.0);
	vec3 bottom_world = (INV_VIEW_MATRIX * vec4(bottom, 1.0)).xyz;
	float below = max(v_world.y - bottom_world.y, 0.0);
	float contact = max(v_world.y - (INV_VIEW_MATRIX * vec4(straight, 1.0)).y, 0.0);

	vec3 absorb = -log(max(clear_color, vec3(0.002))) / clarity;
	vec3 passes = exp(-absorb * (path + below * 0.6));
	float murk = 1.0 - exp(-(path + below * 0.4) / (clarity * 2.6));
	vec3 bottom_light = textureLod(screen_map, bent_uv, 0.0).rgb;

	// Mean mirror strength of a rough sea: Bruneton, Neyret, Holzschuch 2010.
	float spread = sqrt(hidden * 0.5);
	float mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0 * exp(-2.69 * spread)) / (1.0 + 22.7 * pow(spread, 1.5));

	// ---- foam
	float edge = clamp(contact / 0.05, 0.0, 1.0);
	float white;
	vec2 foam_uv = wave_pos;
#ifndef PAINTED
	float crests = smoothstep(0.03, 0.6, s0.w * size.x * 0.6 + s1.w * size.y * 0.75) * 0.72;
	float ragged = slow_noise(wave_pos * 0.05 + vec2(water_time * 0.01, 0.0));
	float shore_width = shore_foam_depth * (0.45 + 1.1 * ragged);
	float touch = (1.0 - smoothstep(0.0, shore_width, contact)) * (0.5 + 0.6 * ragged);
	float wall = (1.0 - smoothstep(0.05, 0.25 + 0.9 * ragged * bed.openness, bed.shore)) * (0.3 + 0.9 * ragged);
	float share = max(crests, max(touch * 0.8, wall * mix(0.3, 0.8, bed.openness))) * foam_amount;
	share = max(share, roller.y * foam_amount);
	#ifdef RIVER
	share = max(share * 0.7, clamp(flow.z, 0.0, 1.0) * 0.85 * foam_amount);
	white = flowing_foam(share, 2.6, velocity, 1.8, 0.22);
	#else
	white = foam_cover(share, foam_uv / 3.1, 0.2);
	white *= mix(1.0, 0.55 + 0.6 * foam_cover(clamp(share * 1.3, 0.0, 1.0), foam_uv / 0.83 + 0.31, 0.35), step(share, 0.95));
	#endif
	white = clamp(white * edge, 0.0, 1.0);
	passes *= 1.0 - murk;
	vec3 body = deep_color * murk;
	vec3 foam_color = vec3(0.78, 0.82, 0.83);
#else
	// Drawn water: flat steps of color, a net of light lines, and clear bands of foam at the shore.
	float line_wobble = slow_noise(wave_pos * 0.035 + water_time * 0.006) * 2.0 - 1.0;
	float fine_wobble = slow_noise(wave_pos * 0.16 - water_time * 0.012) * 2.0 - 1.0;
	#ifdef RIVER
	float room = 0.45; // A river is narrow, so its lines stay closer to the bank.
	#else
	float room = 1.0;
	#endif
	// The map of the ground knows its own shores. Depth on the screen adds what isn't in it, such as moving boats.
	float stranger = smoothstep(0.08, 0.3, abs(bed.depth - contact));
	float from_shore = min(bed.shore, contact * 3.0 + (1.0 - stranger) * 9.0) + (line_wobble * 0.45 + fine_wobble * 0.16) * room;
	float pixel = max(fwidth(from_shore), 0.002);
	float band = 1.0 - smoothstep(0.16 - pixel, 0.16 + pixel, from_shore + 0.12 * sin(water_time * 0.9 + line_wobble * 4.0));
	float roll = fract(water_time * 0.11 + line_wobble * 0.15);
	float line_at = mix(2.6 * room, 0.3, roll);
	float line_size = mix(0.015, 0.075, roll) * smoothstep(0.0, 0.25, roll) * (0.4 + 1.2 * slow_noise(wave_pos * 0.21));
	float shore_line = (1.0 - smoothstep(line_size - pixel, line_size + pixel, abs(from_shore - line_at))) * smoothstep(0.42, 0.5, slow_noise(wave_pos * 0.11 + 0.4) + roll * 0.35);
	float roll2 = fract(roll + 0.5);
	float line_at2 = mix(2.6 * room, 0.3, roll2);
	float line_size2 = mix(0.015, 0.075, roll2) * smoothstep(0.0, 0.25, roll2) * (0.4 + 1.2 * slow_noise(wave_pos * 0.17 + 0.3));
	shore_line = max(shore_line, (1.0 - smoothstep(line_size2 - pixel, line_size2 + pixel, abs(from_shore - line_at2))) * smoothstep(0.42, 0.5, slow_noise(wave_pos * 0.09 + 0.1) + roll2 * 0.35));

	vec2 net_uv = wave_pos / 7.5 + big_slope * 0.1;
	#ifdef RIVER
	float turn = water_time / 4.0;
	float ta = fract(turn);
	float tw = abs(2.0 * ta - 1.0);
	float net = mix(texture(pattern_map, net_uv - velocity * (ta - 0.5) * 4.0 / 7.5).g, texture(pattern_map, net_uv + 0.37 - velocity * (fract(turn + 0.5) - 0.5) * 4.0 / 7.5).g, tw);
	#else
	float net = texture(pattern_map, net_uv + water_time * vec2(0.008, 0.005)).g;
	net = min(net, texture(pattern_map, net_uv * 0.71 - water_time * vec2(0.006, 0.009) + 0.5).g + 0.05);
	#endif
	float net_pixel = clamp(length(fwidth(net_uv)) * 9.0, 0.02, 1.0);
	float patches = smoothstep(0.3, 0.75, slow_noise(wave_pos * 0.023 + water_time * 0.004));
	float net_line = (1.0 - smoothstep(0.015, 0.03 + net_pixel, net)) * patches * (1.0 - smoothstep(0.3, 1.0, net_pixel));
	float crests = smoothstep(0.35, 0.5, s0.w * size.x * 0.6 + s1.w * size.y);
	white = max(max(band, shore_line), crests * step(texture(pattern_map, wave_pos / 6.0).r, 0.55));
	white = max(white, roller.y > 0.45 ? 1.0 : 0.0);
	#ifdef RIVER
	float streak = flowing_foam(clamp(flow.z * 0.65, 0.0, 0.6), 3.4, velocity, 2.2, 0.1);
	white = max(white, smoothstep(0.35, 0.6, streak) * 0.92);
	#endif
	white = clamp(white * foam_amount * edge, 0.0, 1.0);
	murk = max(murk, 0.3 * smoothstep(0.0, 0.3, contact)); // Drawn water has a color of its own, also where it is shallow.
	// Three steps of depth with soft borders instead of an even fade.
	float steps = murk * 3.0;
	float stepped = (floor(steps) + smoothstep(0.35, 0.65, fract(steps))) / 3.0;
	murk = mix(murk, stepped, 0.75);
	vec3 body = mix(mix(clear_color * 0.55, deep_color, 0.35), deep_color, smoothstep(0.3, 0.9, murk)) * murk;
	body = mix(body, clear_color * 1.15, net_line * 0.42);
	passes = mix(vec3(1.0), clear_color, clamp(murk * 1.6, 0.0, 1.0)) * (1.0 - murk);
	vec3 foam_color = vec3(0.95, 0.98, 1.0);
	mirror *= 0.75;
#endif

	// ---- put it together
	foam_mask = white;
	body_share = murk;
	sun_pattern = (pattern_light(bottom_world.xz, below, big_slope) - 1.0) * light_pattern * exp(-below / (clarity * 2.5)) * smoothstep(0.0, 0.25, below);
	seen_bottom = bottom_light * passes * (1.0 - mirror) * (1.0 - white);
	ALBEDO = mix(body, foam_color, white);
	EMISSION = seen_bottom;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(normal, normalize(mix(normal, calm_normal, 0.5)), white), 0.0)).xyz);
	glint_alpha2 = clamp(0.0009 + hidden, 0.0009, 1.0);
	ROUGHNESS = clamp(sqrt(sqrt(glint_alpha2)), 0.05, 1.0);
	ROUGHNESS = mix(ROUGHNESS, 0.9, white);
	SPECULAR = 0.354 * mix(edge, 0.3, white);
	METALLIC = 0.0;
	if (reflections > 0.0 && white < 0.95) {
		vec3 dir = normalize((VIEW_MATRIX * vec4(mirrored, 0.0)).xyz);
		vec4 met = water_reflection(VERTEX, dir, PROJECTION_MATRIX, INV_PROJECTION_MATRIX, clamp(log2(1.0 + ROUGHNESS * 24.0) - 1.0, 0.0, 5.0));
		RADIANCE = vec4(met.rgb, met.a * reflections);
	}
	ALPHA = clamp(contact / 0.02, 0.0, 1.0);
}

// ---------------------------------------------------------------- light

void light() {
	float to_light = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	vec3 incoming = LIGHT_COLOR * ATTENUATION;
#ifdef PAINTED
	float lit = smoothstep(0.12, 0.3, to_light) * 0.85 + to_light * 0.15;
#else
	float lit = to_light;
#endif
	DIFFUSE_LIGHT += incoming * lit / PI;

	// Sun and lamps on the waves. The width of the highlight comes from the steepness the pixel hides.
	vec3 half_way = normalize(LIGHT + VIEW);
	float nh = clamp(dot(NORMAL, half_way), 0.0, 1.0);
	float nv = max(dot(NORMAL, VIEW), 0.02);
	float vh = clamp(dot(VIEW, half_way), 0.0, 1.0);
	// Lamps are no points: they have a size and light up what is around them. As points they'd leave hard dots that
	// come and go with each wave. The lamp itself is in the reflection anyway, where the screen shows it.
	float glint_width = LIGHT_IS_DIRECTIONAL ? glint_alpha2 : min(glint_alpha2 + 0.05, 1.0);
	float d = nh * nh * (glint_width - 1.0) + 1.0;
	float ggx = glint_width / (PI * d * d);
	float g = 0.5 / max(to_light * sqrt(nv * nv * (1.0 - glint_width) + glint_width) + nv * sqrt(to_light * to_light * (1.0 - glint_width) + glint_width), 1e-4);
	float fresnel = 0.02 + 0.98 * pow(1.0 - vh, 5.0);
	float glint = min(ggx * g * fresnel * to_light, 60.0);
#ifdef PAINTED
	glint = smoothstep(0.25, 0.7, glint) * 1.3 + min(glint, 0.2);
#endif
	SPECULAR_LIGHT += incoming * glint * (1.0 - foam_mask);

	// Light that enters the back of a wave and leaves through its front: Mihelich and Tcheblokov, GDC 2019.
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float through = pow(clamp(dot(LIGHT, -VIEW), 0.0, 1.0), 4.0) * pow(0.5 - 0.5 * dot(LIGHT, NORMAL), 3.0) * clamp(crest, 0.0, 2.0) * 2.0;
	float toward = pow(clamp(dot(VIEW, NORMAL), 0.0, 1.0), 2.0) * 0.03;
	SPECULAR_LIGHT += incoming / PI * (through + toward * body_share) * clear_color * deep_color * 14.0 * (1.0 - foam_mask);

	if (LIGHT_IS_DIRECTIONAL) {
		// The bottom already has even sunlight. This only moves it around, and shadows keep it out.
		float share = 0.75 * ATTENUATION;
		SPECULAR_LIGHT += seen_bottom * max(sun_pattern, -0.85) * share;
	}
}
