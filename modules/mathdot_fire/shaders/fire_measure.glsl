// Adds up how bright the flames are and where, for the light that the node casts.
layout(local_size_x = 8, local_size_y = 8, local_size_z = 8) in;
layout(set = 0, binding = 1) uniform sampler3D gas_map;
layout(set = 0, binding = 2, std430) restrict buffer Sums {
	vec4 sums[];
};

shared vec4 cells[512];

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	vec4 mine = vec4(0.0);
	if (all(lessThan(c, p.grid.xyz))) {
		float hot = smoothstep(0.1, 1.5, texelFetch(gas_map, c, 0).r);
		hot *= hot;
		mine = vec4(cell_to_place(vec3(c)) * hot, hot);
	}
	cells[gl_LocalInvocationIndex] = mine;
	barrier();
	if (gl_LocalInvocationIndex == 0) {
		vec4 sum = vec4(0.0);
		for (int i = 0; i < 512; i++) {
			sum += cells[i];
		}
		uvec3 groups = gl_NumWorkGroups;
		sums[1 + gl_WorkGroupID.x + groups.x * (gl_WorkGroupID.y + groups.y * gl_WorkGroupID.z)] = sum;
	}
}
