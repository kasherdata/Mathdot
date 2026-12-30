// What the scene shader needs: haze over distance and the shadow of the clouds.

#include "../environment/atmosphere_params_inc.glsl"

layout(set = 1, binding = 48, std140) uniform AtmosphereBlock {
	AtmosphereParams atmosphere;
};
layout(set = 1, binding = 49) uniform texture3D atmosphere_aerial_table;
layout(set = 1, binding = 50) uniform texture2D atmosphere_cloud_shadow_map;

// "fog" holds the light that other fog adds and the share of light it lets through.
vec4 atmosphere_apply_haze(vec4 fog, vec2 screen_uv, float dist) {
	float w = sqrt(dist * atmosphere.camera.w / atmosphere.aerial.x);
	vec4 air = textureLod(sampler3D(atmosphere_aerial_table, SAMPLER_LINEAR_CLAMP), vec3(screen_uv, min(w, 1.0)), 0.0);
	float near = clamp(w * 128.0, 0.0, 1.0);
	near *= near;
	air.rgb *= near * atmosphere.aerial.y;
	air.a = mix(1.0, air.a, near);
	return vec4(air.rgb * fog.a + fog.rgb, air.a * fog.a);
}

float atmosphere_cloud_shadow(vec3 world, vec3 light_dir) {
	vec3 sun = atmosphere.sun_direction.xyz;
	if (sun.y < 0.02 || dot(light_dir, sun) < 0.9999) {
		return 1.0;
	}
	float h = max(world.y - atmosphere.ozone.w, 0.0) * atmosphere.camera.w;
	// The map holds the shadow on flat ground, so follow the sun down to it.
	vec2 q = world.xz * atmosphere.camera.w - sun.xz / max(sun.y, 0.08) * h;
	q = (q - atmosphere.cloud_shadow.xz) / atmosphere.cloud_shadow.y;
	float edge = max(abs(q.x), abs(q.y));
	float shade = textureLod(sampler2D(atmosphere_cloud_shadow_map, SAMPLER_LINEAR_CLAMP), q * 0.5 + 0.5, 0.0).r;
	return mix(shade, 1.0, smoothstep(0.85, 1.0, edge));
}
