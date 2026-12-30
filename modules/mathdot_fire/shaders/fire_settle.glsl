// Takes the slope of the pressure off the speed, so the gas flows around instead of piling up.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D pressure_map;
layout(set = 0, binding = 3, rgba16f) uniform restrict writeonly image3D result;

float q(ivec3 c, float own) {
	if (c.y < 0 && p.shift.w > 0.5) {
		return own;
	}
	if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, p.grid.xyz))) {
		return 0.0;
	}
	return texelFetch(pressure_map, c, 0).r;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	float own = texelFetch(pressure_map, c, 0).r;
	vec3 slope = vec3(q(c + ivec3(1, 0, 0), own) - q(c - ivec3(1, 0, 0), own),
			q(c + ivec3(0, 1, 0), own) - q(c - ivec3(0, 1, 0), own),
			q(c + ivec3(0, 0, 1), own) - q(c - ivec3(0, 0, 1), own));
	vec3 v = texelFetch(speed_map, c, 0).xyz - slope * (0.5 / p.box_min.w);
	if (p.shift.w > 0.5 && c.y == 0) {
		v.y = max(v.y, 0.0);
	}
	imageStore(result, c, vec4(v, 0.0));
}
