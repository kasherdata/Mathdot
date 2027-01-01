shader_type spatial;
// One small glowing streak for each spark, stretched along the way it flies.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;

uniform highp sampler2D spark_map : filter_nearest, repeat_disable;
uniform vec3 spark_color : source_color;
uniform float spark_energy;
uniform float spark_size;
uniform float spark_stretch;
varying float glow;
#ifdef SORTED_LAYERS
varying vec3 flying;
#endif

void vertex() {
	ivec2 at = ivec2(int(UV2.x + 0.5), 0);
	vec4 a = texelFetch(spark_map, at, 0);
	vec4 b = texelFetch(spark_map, at + ivec2(0, 1), 0);
	vec3 place = (MODEL_MATRIX * vec4(a.xyz, 1.0)).xyz;
	vec3 speed = (MODEL_MATRIX * vec4(b.xyz, 0.0)).xyz;
#ifdef SORTED_LAYERS
	flying = speed;
#endif
	vec3 to_eye = normalize(CAMERA_POSITION_WORLD - place);
	vec3 along = speed - to_eye * dot(speed, to_eye);
	float fast = length(along);
	along = fast > 1e-3 ? along / fast : INV_VIEW_MATRIX[1].xyz;
	vec3 across = normalize(cross(along, to_eye));
	float size = spark_size * (0.55 + 0.9 * b.w) * smoothstep(0.0, 0.25, a.w);
	float half_long = size * 0.5 + fast * spark_stretch * 0.5;
	vec3 corner = place + across * UV.x * size * 0.5 + along * UV.y * half_long;
	POSITION = a.w > 0.0 ? PROJECTION_MATRIX * VIEW_MATRIX * vec4(corner, 1.0) : vec4(2.0, 2.0, 2.0, 1.0);
	// Sparks flicker and cool.
	glow = a.w * (0.6 + 0.4 * sin(a.w * 60.0 + b.w * 40.0)) * size / max(half_long * 2.0, 1e-4) * 1.6;
}

void fragment() {
	float r = clamp(1.0 - dot(UV, UV), 0.0, 1.0);
	ALBEDO = mix(spark_color, vec3(1.0), 0.25 * r) * spark_energy * r * r * glow;
	ALPHA = 1.0;
#ifdef SORTED_LAYERS
	LAYER_VELOCITY = flying;
#endif
}
