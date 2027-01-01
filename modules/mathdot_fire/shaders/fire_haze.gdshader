shader_type spatial;
// Hot air bends the light, so what lies behind it wobbles. Reads the finished picture of
// the solid things a little beside where they are. Drawn before the flames.
render_mode unshaded, cull_front, depth_draw_never, depth_test_disabled, fog_disabled, shadows_disabled;

uniform sampler3D air_map : filter_linear, repeat_disable, hint_default_transparent;
uniform sampler3D detail_noise : filter_linear, repeat_enable;
uniform highp sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D picture : hint_screen_texture, filter_linear, repeat_disable;

uniform vec3 box_min;
uniform vec3 box_size;
uniform float has_floor;
uniform float gas_time;
uniform float detail_rise;
uniform float haze_size;
uniform float haze;

varying vec3 local_vertex;
varying vec3 local_eye;

void vertex() {
	local_vertex = VERTEX;
	local_eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

vec3 to_view(vec2 uv, mat4 unproject) {
	vec4 v = unproject * vec4(uv * 2.0 - 1.0, max(textureLod(depth_map, uv, 0.0).r, 1e-7), 1.0);
	return v.xyz / v.w;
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
	way /= length((MODEL_MATRIX * vec4(way, 0.0)).xyz);
	vec3 inv = 1.0 / (way + vec3(equal(way, vec3(0.0))) * 1e-6);
	vec3 a = (box_min - eye) * inv;
	vec3 b = (box_min + box_size - eye) * inv;
	vec3 lo = min(a, b);
	vec3 hi = max(a, b);
	float from = max(max(lo.x, max(lo.y, lo.z)), 0.0);
	float to = min(hi.x, min(hi.y, hi.z));
	vec3 solid = to_view(SCREEN_UV, INV_PROJECTION_MATRIX);
	vec3 way_view = (VIEW_MATRIX * MODEL_MATRIX * vec4(way, 0.0)).xyz;
	vec3 eye_view = (VIEW_MATRIX * MODEL_MATRIX * vec4(eye, 1.0)).xyz;
	float solid_at = (eye_view.z - solid.z) / max(-way_view.z, 1e-4);
	to = min(to, solid_at);
	if (to <= from) {
		discard;
	}
	const int STEPS = 12;
	float stride = (to - from) / float(STEPS);
	vec3 bend = vec3(0.0);
	float all = 0.0;
	float middle = 0.0;
	for (int i = 0; i < STEPS; i++) {
		float at = from + stride * (float(i) + 0.5);
		vec3 place = eye + way * at;
		vec3 uvw = (place - box_min) / box_size;
		vec3 rim = min(uvw, 1.0 - uvw);
		float keep = smoothstep(0.0, 0.18, min(rim.x, min(rim.z, min(1.0 - uvw.y, has_floor > 0.5 ? 1.0 : uvw.y))));
		float air = textureLod(air_map, uvw, 0.0).r * keep;
		if (air > 0.004) {
			vec3 q = place - vec3(0.0, gas_time * (detail_rise + 0.6), 0.0);
			vec3 n = textureLod(detail_noise, q / (haze_size * 4.0), 0.0).xyz + 0.6 * textureLod(detail_noise, q / (haze_size * 2.1) + 0.37, 0.0).xyz;
			// The farther away the thing behind is, the more a bend moves it.
			bend += n * (air * min(solid_at - at, 4.0));
			all += air;
			middle += air * at;
		}
	}
	if (all < 0.01) {
		discard;
	}
	middle /= all;
	vec3 moved = (VIEW_MATRIX * MODEL_MATRIX * vec4(bend * (stride * haze * 0.035), 0.0)).xyz;
	vec4 clip = PROJECTION_MATRIX * vec4(solid + vec3(moved.xy, 0.0), 1.0);
	vec2 uv = clip.xy / clip.w * 0.5 + 0.5;
	// Things in front of the hot air don't smear into it.
	if (-to_view(uv, INV_PROJECTION_MATRIX).z < -(eye_view.z + way_view.z * middle)) {
		uv = SCREEN_UV;
	}
#ifdef SORTED_LAYERS
	LAYER_SPAN = vec2(0.0); // None: it bends all that lies behind the back of its box.
#endif
	ALBEDO = textureLod(picture, clamp(uv, vec2(0.0), vec2(1.0)), 0.0).rgb;
	ALPHA = smoothstep(0.01, 0.15, all);
}
