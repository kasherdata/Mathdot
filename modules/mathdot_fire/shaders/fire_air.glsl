// The hot air that stays when a flame has gone out. Too clear to see, but it bends the light.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D gas_map;
layout(set = 0, binding = 3) uniform sampler3D air_map;
layout(set = 0, binding = 4, r16f) uniform restrict writeonly image3D result;

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	ivec3 size = (p.grid.xyz + 1) / 2;
	if (any(greaterThanEqual(c, size))) {
		return;
	}
	vec3 uvw = (vec3(c) + 0.5) / vec3(size);
	vec3 cell = uvw * vec3(p.grid.xyz) - 0.5;
	vec4 wall = wall_at(ivec3(floor(cell + 0.5)));
	if (wall.w < 0.0) {
		imageStore(result, c, vec4(0.0));
		return;
	}
	vec3 v = textureLod(speed_map, uvw, 0.0).xyz;
	vec3 from = walk(cell, (p.shift.xyz - v * p.box_size.w) / p.box_min.w, wall.w);
	float air = textureLod(air_map, cell_to_uvw(from), 0.0).r * exp(-p.box_size.w * p.burn.x * 0.4);
	imageStore(result, c, vec4(max(air, min(textureLod(gas_map, uvw, 0.0).r, 1.5))));
}
