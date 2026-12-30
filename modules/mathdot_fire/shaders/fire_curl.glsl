// How fast the gas turns at each place.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image3D curl_map;

vec3 v(ivec3 c) {
	return texelFetch(speed_map, clamp(c, ivec3(0), p.grid.xyz - 1), 0).xyz;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	vec3 x = v(c + ivec3(1, 0, 0)) - v(c - ivec3(1, 0, 0));
	vec3 y = v(c + ivec3(0, 1, 0)) - v(c - ivec3(0, 1, 0));
	vec3 z = v(c + ivec3(0, 0, 1)) - v(c - ivec3(0, 0, 1));
	vec3 curl = vec3(y.z - z.y, z.x - x.z, x.y - y.x) * (0.5 / p.box_min.w);
	imageStore(curl_map, c, vec4(curl, length(curl)));
}
