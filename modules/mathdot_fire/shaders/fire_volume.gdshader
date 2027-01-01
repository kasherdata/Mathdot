shader_type spatial;
// Draws the gas as a real volume: walks through it along each line of sight.
// The engine's own light loop then lights the smoke, at the place where most of
// it is seen. Six stored directions say how much light gets there from each side.
#ifdef SMOKE_LIGHT
// Lit in eight places along the line of sight, so that beams and shadows show inside the smoke. Fog lies over it.
render_mode blend_premul_alpha, cull_front, depth_draw_never, depth_test_disabled, specular_disabled;
#else
render_mode blend_premul_alpha, cull_front, depth_draw_never, depth_test_disabled, fog_disabled, specular_disabled;
#endif

uniform highp sampler3D gas_map : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler3D plus_map : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler3D minus_map : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler3D detail_noise : filter_linear, repeat_enable;
uniform highp sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;

#ifdef SORTED_LAYERS
uniform sampler3D speed_map : filter_linear, repeat_disable, hint_default_transparent;
uniform float speed_scale = 1.0;
#endif

uniform vec3 box_min;
uniform vec3 box_size;
uniform float cell;
uniform float gas_time;
uniform float detail_rise;
uniform float edge_fade = 0.12;
uniform float has_floor;

uniform vec3 flame_core : source_color;
uniform vec3 flame_middle : source_color;
uniform vec3 flame_edge : source_color;
uniform vec3 tone_color : source_color;
uniform float tone_amount;
uniform float flame_energy;
uniform float flame_opacity;
uniform vec3 smoke_color : source_color;
uniform float glow_on_smoke;
uniform float detail;
uniform float detail_size;
uniform int max_steps;
uniform vec4 own_lamp; // Where the node's own light is, and how wide the flames are that it stands for.

varying vec3 local_vertex;
varying vec3 local_eye;
varying vec3 open_plus;
varying vec3 open_minus;
varying vec4 to_own_lamp;

void vertex() {
	local_vertex = VERTEX;
	local_eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

vec3 flame_ramp(float heat, float tone) {
	vec3 c = mix(flame_edge, flame_middle, smoothstep(0.15, 0.8, heat));
	c = mix(c, flame_core, smoothstep(0.75, 1.9, heat));
	return mix(c, tone_color * dot(c, vec3(0.333)) * 1.6, tone * tone_amount);
}

void fragment() {
	vec3 way;
	vec3 eye;
	if (PROJECTION_MATRIX[3][3] == 0.0) {
		eye = local_eye;
		way = local_vertex - local_eye;
	} else {
		way = (inverse(MODEL_MATRIX) * vec4(-INV_VIEW_MATRIX[2].xyz, 0.0)).xyz;
		eye = local_vertex - way * 1000.0;
	}
	// Lengths along the line are world meters, also if the node is scaled.
	float stretch = length((MODEL_MATRIX * vec4(way, 0.0)).xyz);
	way /= stretch;

	vec3 inv = 1.0 / (way + vec3(equal(way, vec3(0.0))) * 1e-6);
	vec3 a = (box_min - eye) * inv;
	vec3 b = (box_min + box_size - eye) * inv;
	vec3 lo = min(a, b);
	vec3 hi = max(a, b);
	float from = max(max(lo.x, max(lo.y, lo.z)), 0.0);
	float to = min(hi.x, min(hi.y, hi.z));

	// Stop at solid things.
	float depth = textureLod(depth_map, SCREEN_UV, 0.0).r;
	vec4 solid = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	float solid_z = -solid.z / solid.w;
	vec3 way_view = (VIEW_MATRIX * MODEL_MATRIX * vec4(way, 0.0)).xyz;
	vec3 eye_view = (VIEW_MATRIX * MODEL_MATRIX * vec4(eye, 1.0)).xyz;
	if (depth > 0.0) {
		to = min(to, (solid_z + eye_view.z) / max(-way_view.z, 1e-4));
	}
	float span = to - from;
	if (span <= 0.0) {
		discard;
	}
	// One step for each cell, but none smaller than what one pixel shows.
	int steps = clamp(int(ceil(span / (cell * 0.9))), 4, max_steps);
	float stride = span / float(steps);
	// Neighboring pixels start at different depths, so layers don't show.
	float start = fract(52.9829189 * fract(dot(floor(FRAGCOORD.xy), vec2(0.06711056, 0.00583715))));
	float at = from + stride * start;
#ifdef SMOKE_LIGHT
	// Eight pieces of the way, each with one place in the middle of what is seen of it.
	float spot_at[8];
	float spot_share[8];
	for (int i = 0; i < 8; i++) {
		spot_at[i] = 0.0;
		spot_share[i] = 0.0;
	}
#endif

#ifdef SORTED_LAYERS
	// Where along the line most of what is seen lies, and how far it is spread.
	vec3 spread = vec3(0.0);
#endif

	float clear = 1.0;
	vec3 shine = vec3(0.0);
	float seen = 0.0;
	float seen_at = 0.0;
	vec3 plus = vec3(0.0);
	vec3 minus = vec3(0.0);
	for (int i = 0; i < steps; i++) {
		vec3 place = eye + way * at;
		vec3 uvw = (place - box_min) / box_size;
		// The grid is coarse. Shaking where it's read adds curls smaller than a cell.
		vec3 n = textureLod(detail_noise, (place - vec3(0.0, gas_time * detail_rise, 0.0)) / (detail_size * 4.0), 0.0).xyz;
		uvw += n * detail / box_size;
		vec4 gas = textureLod(gas_map, uvw, 0.0);
		if (gas.r + gas.g > 0.01) {
			vec3 rim = min(uvw, 1.0 - uvw);
			float keep = smoothstep(0.0, edge_fade, min(rim.x, min(rim.z, min(1.0 - uvw.y, has_floor > 0.5 ? 1.0 : uvw.y))));
			float hot = smoothstep(0.1, 1.5, gas.r);
			hot *= hot * keep;
			float smoke = gas.g * keep;
			vec4 p = textureLod(plus_map, uvw, 0.0);
			vec3 m = textureLod(minus_map, uvw, 0.0).xyz;
			vec3 flame = flame_ramp(gas.r, gas.a) * flame_energy;
			float thick = smoke + hot * flame_opacity;
			float pass = exp(-thick * stride);
			float share = thick > 1e-4 ? (1.0 - pass) / thick : stride;
			share *= clear;
			shine += flame * hot * share;
			float mine = smoke * share;
			shine += smoke_color * mix(flame_middle, tone_color, gas.a * tone_amount) * (p.w * glow_on_smoke * flame_energy * mine);
			seen += mine;
			seen_at += mine * at;
#ifdef SMOKE_LIGHT
			int piece = min(i * 8 / steps, 7);
			spot_share[piece] += mine;
			spot_at[piece] += mine * at;
#endif
			plus += p.xyz * mine;
			minus += m * mine;
#ifdef SORTED_LAYERS
			float weight = clear * (1.0 - pass) + 0.3 * dot(flame, vec3(0.333)) * hot * share;
			spread += weight * vec3(1.0, at, at * at);
#endif
			clear *= pass;
			if (clear < 0.015) {
				clear = 0.0;
				break;
			}
		}
		at += stride;
	}
	if (clear > 0.998 && dot(shine, vec3(1.0)) < 0.002) {
		discard;
	}
#ifdef SORTED_LAYERS
	{
		// An even cloud with the same middle and spread, so that other things can stand in it.
		float center = spread.y / max(spread.x, 1e-6);
		float wide = max(1.732 * sqrt(max(spread.z / max(spread.x, 1e-6) - center * center, 0.0)), stride);
		LAYER_SPAN = -eye_view.z - way_view.z * vec2(max(center - wide, from), min(center + wide, to));
		vec3 uvw = (eye + way * center - box_min) / box_size;
		LAYER_VELOCITY = mat3(MODEL_MATRIX) * textureLod(speed_map, uvw, 0.0).xyz * speed_scale;
	}
#endif
	float one = 1.0 / max(seen, 1e-5);
	open_plus = plus * one;
	open_minus = minus * one;
	// Light from all around comes mostly from the open side.
	vec3 open_side = open_plus - open_minus + vec3(0.0, 0.05, 0.0);
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(open_side, 0.0)).xyz);
	AO = dot(open_plus + open_minus, vec3(1.0 / 6.0));
	LIGHT_VERTEX = eye_view + way_view * (seen > 1e-5 ? seen_at * one : (from + to) * 0.5);
#ifdef SMOKE_LIGHT
	float middle = seen > 1e-5 ? seen_at * one : 0.0;
	for (int i = 0; i < 8; i++) {
		spot_at[i] /= max(spot_share[i], 1e-7);
	}
	LIGHT_SPOTS = mat4(
			vec4(spot_at[0], spot_at[1], spot_at[2], spot_at[3]) - middle,
			vec4(spot_at[4], spot_at[5], spot_at[6], spot_at[7]) - middle,
			vec4(spot_share[0], spot_share[1], spot_share[2], spot_share[3]) * one,
			vec4(spot_share[4], spot_share[5], spot_share[6], spot_share[7]) * one);
#endif
	// The flames' own light on this smoke is already in the glow. The lamp stands for a
	// whole fire, so close to it the smoke would get far too much from that one point.
	vec3 lamp_way = (VIEW_MATRIX * MODEL_MATRIX * vec4(own_lamp.xyz, 1.0)).xyz - LIGHT_VERTEX;
	float lamp_far = dot(lamp_way, lamp_way);
	to_own_lamp = vec4(lamp_way * inversesqrt(max(lamp_far, 1e-6)), own_lamp.w > 0.0 ? lamp_far / (lamp_far + own_lamp.w * own_lamp.w) : 1.0);
	ALBEDO = smoke_color * seen;
	EMISSION = shine;
	ROUGHNESS = 1.0;
	METALLIC = 0.0;
	SPECULAR = 0.0;
	ALPHA = 1.0 - clear;
	PREMUL_ALPHA_FACTOR = 1.0;
}

void light() {
	vec3 l = vec3(dot(LIGHT, normalize((VIEW_MATRIX * MODEL_MATRIX[0]).xyz)),
			dot(LIGHT, normalize((VIEW_MATRIX * MODEL_MATRIX[1]).xyz)),
			dot(LIGHT, normalize((VIEW_MATRIX * MODEL_MATRIX[2]).xyz)));
	vec3 sides = mix(open_minus, open_plus, step(vec3(0.0), l));
	float open = dot(l * l, sides);
	// Smoke throws a bit more light onward than back (Henyey and Greenstein 1941, g = 0.45).
	float c = -dot(VIEW, LIGHT);
	float onward = 0.7975 / pow(1.2025 - 0.9 * c, 1.5);
	float own = LIGHT_IS_DIRECTIONAL ? 0.0 : smoothstep(0.9998, 0.99995, dot(LIGHT, to_own_lamp.xyz));
	open *= mix(1.0, to_own_lamp.w * to_own_lamp.w, own);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * open * mix(1.0, onward, 0.35) * (0.7 / PI);
}
