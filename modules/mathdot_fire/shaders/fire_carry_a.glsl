// First half of carrying heat, smoke, fuel and tone along: a plain look back.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D gas_map;
layout(set = 0, binding = 3, rgba16f) uniform restrict writeonly image3D result;

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	const vec4 wall = wall_at(c);
	if (wall.w < 0.0) {
		imageStore(result, c, vec4(0.0));
		return;
	}
	vec3 v = texelFetch(speed_map, c, 0).xyz;
	vec3 way = (p.shift.xyz - v * p.box_size.w) / p.box_min.w;
	if (wall.w <= length(way) + 3.0) {
		imageStore(result, c, read_open(gas_map, walk(vec3(c), way, wall.w), 0.0));
		return;
	}
	vec3 from = cell_to_uvw(vec3(c)) + (p.shift.xyz - v * p.box_size.w) / p.box_size.xyz;
	imageStore(result, c, textureLod(gas_map, from, 0.0));
}
