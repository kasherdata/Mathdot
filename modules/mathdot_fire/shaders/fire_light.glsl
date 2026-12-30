// For each place on a grid half as fine: how much light gets there from six sides,
// and how much of the flames' own light. The volume shader mixes the six sides for
// each lamp, so any number of lamps costs no extra step here.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D gas_map;
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image3D plus_map;
layout(set = 0, binding = 3, rgba16f) uniform restrict writeonly image3D minus_map;

float through(vec3 from, vec3 way) {
	float depth = 0.0;
	float at = p.box_min.w;
	for (int i = 0; i < 7; i++) {
		float wide = at * 0.7;
		depth += textureLod(gas_map, (from + way * (at + wide * 0.5) - p.box_min.xyz) / p.box_size.xyz, 0.0).g * wide;
		at += wide;
	}
	return exp(-depth * 0.75);
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	ivec3 size = (p.grid.xyz + 1) / 2;
	if (any(greaterThanEqual(c, size))) {
		return;
	}
	vec3 place = p.box_min.xyz + (vec3(c) + 0.5) / vec3(size) * p.box_size.xyz;
	vec3 plus = vec3(through(place, vec3(1, 0, 0)), through(place, vec3(0, 1, 0)), through(place, vec3(0, 0, 1)));
	vec3 minus = vec3(through(place, vec3(-1, 0, 0)), through(place, vec3(0, -1, 0)), through(place, vec3(0, 0, -1)));

	// Shells of growing size, 12 ways each. Turned by a third of a step from shell to shell.
	float glow = 0.0;
	float reach = p.box_min.w * 2.0;
	for (int shell = 0; shell < 4; shell++) {
		float sum = 0.0;
		for (int i = 0; i < 12; i++) {
			float z = 1.0 - (float(i) + 0.5) / 6.0;
			float a = (float(i) + float(shell) * 0.33) * 2.399963;
			vec3 way = vec3(cos(a) * sqrt(1.0 - z * z), z, sin(a) * sqrt(1.0 - z * z));
			vec4 gas = textureLod(gas_map, (place + way * reach - p.box_min.xyz) / p.box_size.xyz, 0.0);
			float hot = smoothstep(0.1, 1.5, gas.r);
			sum += hot * hot;
		}
		// The light falls off with the square of the distance, the shell grows with it.
		glow += sum / 12.0 * reach * 0.8;
		reach *= 1.8;
	}
	imageStore(plus_map, c, vec4(plus, glow));
	imageStore(minus_map, c, vec4(minus, 0.0));
}
