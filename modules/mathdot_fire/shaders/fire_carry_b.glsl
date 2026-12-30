// Second half: go forward again, see what got blurred, and put half of that back
// (MacCormack's method, Selle and others 2008). Then the source adds and the fire burns.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2) uniform sampler3D gas_map;
layout(set = 0, binding = 3) uniform sampler3D once_map;
layout(set = 0, binding = 4, rgba16f) uniform restrict writeonly image3D result;

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	const vec4 wall = wall_at(c);
	if (wall.w < 0.0) {
		// The outermost cells of a wall show what is next to them, so no gap shows between gas and wall.
		vec4 sum = vec4(0.0);
		float open = 0.0;
		for (int i = 0; i < 6; i++) {
			ivec3 o = ivec3(0);
			o[i / 2] = (i & 1) * 2 - 1;
			ivec3 n = c + o;
			if (all(greaterThanEqual(n, ivec3(0))) && all(lessThan(n, p.grid.xyz)) && !is_solid(n)) {
				sum += texelFetch(once_map, n, 0);
				open += 1.0;
			}
		}
		imageStore(result, c, sum / max(open, 1.0));
		return;
	}
	const float dt = p.box_size.w;
	vec3 uvw = cell_to_uvw(vec3(c));
	vec3 place = cell_to_place(vec3(c));
	vec3 v = texelFetch(speed_map, c, 0).xyz;
	vec3 step_uvw = (p.shift.xyz - v * dt) / p.box_size.xyz;

	vec4 once = texelFetch(once_map, c, 0);
	vec4 back = textureLod(once_map, uvw - step_uvw, 0.0);
	vec4 before = texelFetch(gas_map, c, 0);
	vec4 gas = once + 0.5 * p.yields.z * (before - back);
	// Never beyond what was really there.
	ivec3 base = ivec3(floor((uvw + step_uvw) * vec3(p.grid.xyz) - 0.5));
	vec4 low = vec4(1e9);
	vec4 high = vec4(-1e9);
	for (int i = 0; i < 8; i++) {
		ivec3 n = base + ivec3(i & 1, (i >> 1) & 1, i >> 2);
		bool inside = all(greaterThanEqual(n, ivec3(0))) && all(lessThan(n, p.grid.xyz));
		vec4 s = inside ? texelFetch(gas_map, n, 0) : vec4(0.0);
		low = min(low, s);
		high = max(high, s);
	}
	gas = clamp(gas, low, high);
	if (wall.w <= length(step_uvw * vec3(p.grid.xyz)) + 3.0) {
		gas = once; // What was put back would come out of the wall.
	}

	vec3 outward;
	float share = source_share(place, outward);
	if (share * p.source_rate.w > 0.0 && is_reached(c)) {
		float patches = value_noise(place / max(p.source.w * 2.5, 0.03) + vec3(0.0, -p.up.w * 3.0, p.up.w * 1.3));
		float patches2 = value_noise(place / max(p.source.w * 5.0, 0.08) + vec3(7.0, -p.up.w * 1.1, 3.0));
		// Lumps, but about the same amount in all, or no two blasts are equally large.
		float lumps = value_noise(place / max(p.source.y * 0.27, 0.03) + vec3(3.0, 11.0 - p.up.w * 0.7, 5.0));
		float much = share * p.source_rate.w * mix(1.0, smoothstep(0.3, 0.7, patches) * smoothstep(0.15, 0.75, lumps) * 4.0, p.source_push.w);
		gas.b += p.source_rate.x * much * dt;
		gas.g += p.source_rate.y * much * dt;
		gas.r += p.source_rate.z * much * dt;
		gas.a = mix(gas.a, smoothstep(0.3, 0.7, patches2), clamp(much * dt * 12.0, 0.0, 1.0));
	}

	// Fuel turns into heat and smoke.
	float burnt = gas.b * (1.0 - exp(-p.burn.y * dt));
	gas.b -= burnt;
	gas.r += burnt * p.yields.x;
	gas.g += burnt * p.yields.y;
	// Hot gas shines its heat away faster. The constant part gives flames an end.
	gas.r = min(gas.r, 2.5);
	gas.r -= p.burn.x * dt * (0.22 + 0.78 * gas.r * gas.r);
	gas.g *= exp(-p.burn.z * dt);
	gas = max(gas, vec4(0.0));
	gas.g = gas.g < 0.004 ? 0.0 : min(gas.g, 60.0);
	gas.b = min(gas.b, 20.0);
	gas.a = min(gas.a, 1.0);
	imageStore(result, c, gas);
}
