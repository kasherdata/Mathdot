// The gas carries its own speed along, then heat, weight, wind, turbulence, the source
// and things that walk through it change that speed.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D gas_map;
layout(set = 0, binding = 3) uniform sampler3D curl_map;
layout(set = 0, binding = 4) uniform sampler3D swirl_noise;
layout(set = 0, binding = 5, rgba16f) uniform restrict writeonly image3D result;

float spin(ivec3 c) {
	return texelFetch(curl_map, clamp(c, ivec3(0), p.grid.xyz - 1), 0).w;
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
	const float dt = p.box_size.w;
	const float h = p.box_min.w;
	vec3 uvw = cell_to_uvw(vec3(c));
	vec3 place = cell_to_place(vec3(c));

	vec3 here = texelFetch(speed_map, c, 0).xyz;
	vec3 v;
	vec3 way = p.shift.xyz - here * dt;
	if (wall.w > length(way) / h + 3.0) {
		v = textureLod(speed_map, uvw + way / p.box_size.xyz, 0.0).xyz;
	} else {
		vec3 from = clamp(walk(vec3(c), way / h, wall.w), vec3(0.0), vec3(p.grid.xyz - 1));
		v = read_open(speed_map, from, 0.0).xyz;
	}
	vec4 gas = texelFetch(gas_map, c, 0);

	vec3 push = p.up.xyz * (p.forces.x * gas.r - p.forces.y * gas.g);

	// Small curls die out on a coarse grid, so give them back what they lost.
	vec4 curl = texelFetch(curl_map, c, 0);
	vec3 toward = vec3(spin(c + ivec3(1, 0, 0)) - spin(c - ivec3(1, 0, 0)),
			spin(c + ivec3(0, 1, 0)) - spin(c - ivec3(0, 1, 0)),
			spin(c + ivec3(0, 0, 1)) - spin(c - ivec3(0, 0, 1)));
	toward /= length(toward) + 1e-3;
	push += cross(toward, curl.xyz) * (p.forces.z * h);

	float body = clamp(gas.r + gas.g * 0.15, 0.0, 1.0);
	vec3 where = place - p.up.xyz * (p.up.w * p.flow.y);
	vec3 noise = textureLod(swirl_noise, where / (p.flow.x * 4.0), 0.0).xyz + 0.5 * textureLod(swirl_noise, where / (p.flow.x * 1.9) + 0.37, 0.0).xyz;
	push += noise * (p.forces.w * body);

	vec3 arm = place - p.source_at.xyz;
	arm -= p.up.xyz * dot(arm, p.up.xyz);
	float reach = length(arm);
	float grip = body * smoothstep(0.0, 0.1, reach);
	arm /= max(reach, 1e-3);
	push += (cross(p.up.xyz, arm) * p.flow.z - arm * p.flow.w) * grip;

	v += push * dt;
	v = mix(p.wind.xyz, v, exp(-p.wind.w * dt));

	vec3 outward;
	float share = source_share(place, outward) * p.source_rate.w;
	if (share > 0.0 && !is_reached(c)) {
		share = 0.0;
	}
	v = mix(v, p.source_push.xyz + outward * p.source_at.w, share * (1.0 - exp(-dt * 30.0)));

	for (int i = 0; i < p.counts.y; i++) {
		vec3 d = place - p.stir_at[i].xyz;
		float along = clamp(dot(d, p.up.xyz), 0.0, p.stir_push[i].w);
		d -= p.up.xyz * along;
		float near = 1.0 - smoothstep(p.stir_at[i].w * 0.7, p.stir_at[i].w * 1.3, length(d));
		v = mix(v, p.stir_push[i].xyz + d * 1.5 / max(p.stir_at[i].w, 0.05) * length(p.stir_push[i].xyz), near * 0.8);
	}

	v = clamp(v, vec3(-60.0), vec3(60.0));
	if (p.shift.w > 0.5 && c.y == 0) {
		v.y = max(v.y, 0.0);
	}
	imageStore(result, c, vec4(v, 0.0));
}
