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
	return is_solid(c) ? own : texelFetch(pressure_map, c, 0).r;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	const vec4 wall = wall_at(c);
	if (wall.w < 0.0) {
		imageStore(result, c, vec4(wall.xyz, 0.0));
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
	if (wall.w < 2.0) {
		// Nothing may flow into a wall that is next to this cell.
		for (int axis = 0; axis < 3; axis++) {
			ivec3 o = ivec3(0);
			o[axis] = 1;
			vec4 after = wall_at(c + o);
			vec4 before = wall_at(c - o);
			if (after.w < 0.0) {
				v[axis] = min(v[axis], after[axis]);
			}
			if (before.w < 0.0) {
				v[axis] = max(v[axis], before[axis]);
			}
		}
	}
	imageStore(result, c, vec4(v, 0.0));
}
