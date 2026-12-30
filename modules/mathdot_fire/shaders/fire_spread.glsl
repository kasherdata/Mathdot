// Where gas piles up or thins out. Burning fuel is allowed to swell.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D gas_map;
layout(set = 0, binding = 3, r16f) uniform restrict writeonly image3D result;

vec3 v(ivec3 c, ivec3 step_to) {
	ivec3 n = c + step_to;
	if (p.shift.w > 0.5 && n.y < 0) {
		vec3 s = texelFetch(speed_map, c, 0).xyz;
		return vec3(s.x, -s.y, s.z);
	}
	vec4 wall = wall_at(n);
	if (wall.w < 0.0) {
		// As much comes back from a wall as goes into it, apart from its own speed.
		vec3 s = texelFetch(speed_map, c, 0).xyz;
		return mix(s, 2.0 * wall.xyz - s, abs(vec3(step_to)));
	}
	return texelFetch(speed_map, clamp(n, ivec3(0), p.grid.xyz - 1), 0).xyz;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	if (is_solid(c)) {
		imageStore(result, c, vec4(0.0));
		return;
	}
	float spread = v(c, ivec3(1, 0, 0)).x - v(c, ivec3(-1, 0, 0)).x + v(c, ivec3(0, 1, 0)).y - v(c, ivec3(0, -1, 0)).y + v(c, ivec3(0, 0, 1)).z - v(c, ivec3(0, 0, -1)).z;
	spread *= 0.5 / p.box_min.w;
	spread -= texelFetch(gas_map, c, 0).b * p.burn.y * p.burn.w;
	imageStore(result, c, vec4(spread));
}
