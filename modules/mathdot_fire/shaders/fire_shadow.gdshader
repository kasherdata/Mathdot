shader_type spatial;
// Only drawn into shadow maps: lets as many dots through as the smoke lets light through.
render_mode cull_front, unshaded;

uniform sampler3D gas_map : filter_linear, repeat_disable, hint_default_transparent;
uniform vec3 box_min;
uniform vec3 box_size;
uniform float shadow_amount;
uniform vec4 own_lamp = vec4(1e6);
varying vec3 local_vertex;

void vertex() {
	local_vertex = VERTEX;
	// The ground lies in the box's bottom. The caster has to stay above it by more than the
	// shadow bias, or the ground under the box gets no shadow, with a straight edge around it.
	if (VERTEX.y < box_min.y + 0.01) {
		VERTEX.y += min(0.2, box_size.y * 0.1);
	}
}

void fragment() {
	mat4 to_local = inverse(MODEL_MATRIX);
	vec3 way;
	if (PROJECTION_MATRIX[3][3] != 0.0) {
		way = (to_local * vec4(INV_VIEW_MATRIX[2].xyz, 0.0)).xyz;
	} else {
		vec3 eye = (to_local * vec4(INV_VIEW_MATRIX[3].xyz, 1.0)).xyz;
		// The node's own light stands for flames all over the smoke, so this smoke doesn't hold it back.
		if (distance(eye, own_lamp.xyz) < 0.02) {
			discard;
		}
		way = eye - local_vertex;
	}
	way /= length((MODEL_MATRIX * vec4(way, 0.0)).xyz);
	vec3 inv = 1.0 / (way + vec3(equal(way, vec3(0.0))) * 1e-6);
	vec3 hi = max((box_min - local_vertex) * inv, (box_min + box_size - local_vertex) * inv);
	float span = max(min(hi.x, min(hi.y, hi.z)), 0.0);
	float depth = 0.0;
	for (int i = 0; i < 14; i++) {
		vec3 uvw = (local_vertex + way * span * (float(i) + 0.5) / 14.0 - box_min) / box_size;
		depth += textureLod(gas_map, uvw, 0.0).g;
	}
	float open = exp(-depth * span / 14.0 * shadow_amount);
	// Bayer's 4 by 4 pattern. The soft edge of a shadow averages about as many dots, so they blur into gray.
	ivec2 d = ivec2(int(FRAGCOORD.x) & 3, int(FRAGCOORD.y) & 3);
	int order = (((d.x ^ d.y) & 1) << 3) | ((d.y & 1) << 2) | (((d.x ^ d.y) & 2)) | ((d.y & 2) >> 1);
	float dot_at = (float(order) + 0.5) / 16.0;
	if (open > dot_at) {
		discard;
	}
	ALBEDO = vec3(0.0);
}
