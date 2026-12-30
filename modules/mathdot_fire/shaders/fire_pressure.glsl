// One round of evening out the pressure. The last picture's pressure is the first guess.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D spread_map;
layout(set = 0, binding = 2) uniform sampler3D pressure_map;
layout(set = 0, binding = 3, r16f) uniform restrict writeonly image3D result;

float q(ivec3 c, float own) {
	if (c.y < 0 && p.shift.w > 0.5) {
		return own; // The floor pushes back.
	}
	if (any(lessThan(c, ivec3(0))) || any(greaterThanEqual(c, p.grid.xyz))) {
		return 0.0; // Open air.
	}
	return is_solid(c) ? own : texelFetch(pressure_map, c, 0).r;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	float own = texelFetch(pressure_map, c, 0).r;
	float sum = q(c + ivec3(1, 0, 0), own) + q(c - ivec3(1, 0, 0), own) + q(c + ivec3(0, 1, 0), own) + q(c - ivec3(0, 1, 0), own) + q(c + ivec3(0, 0, 1), own) + q(c - ivec3(0, 0, 1), own);
	float h = p.box_min.w;
	imageStore(result, c, vec4((sum - texelFetch(spread_map, c, 0).r * h * h) / 6.0));
}
