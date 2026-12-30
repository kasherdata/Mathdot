// Put before the steps that have to know where solid things are.
// xyz: speed of the solid thing that is closest. w: distance to it in cells, negative inside.
layout(set = 0, binding = 8) uniform sampler3D solid_map;

vec4 wall_at(ivec3 c) {
	return p.counts.w > 0 ? texelFetch(solid_map, clamp(c, ivec3(0), p.grid.xyz - 1), 0) : vec4(0.0, 0.0, 0.0, 1e3);
}

bool is_solid(ivec3 c) {
	return wall_at(c).w < 0.0;
}

// From one place toward another, but no farther than the first wall. Counted in cells.
vec3 walk(vec3 from, vec3 way, float room) {
	float far = max(abs(way.x), max(abs(way.y), abs(way.z)));
	if (room > length(way) + 1.0) {
		return from + way;
	}
	int steps = clamp(int(ceil(far)), 1, 16);
	vec3 last = from;
	for (int i = 1; i <= steps; i++) {
		vec3 next = from + way * (float(i) / float(steps));
		if (is_solid(ivec3(floor(next + 0.5)))) {
			break;
		}
		last = next;
	}
	return last;
}

// Reads between cells, but takes nothing out of walls. Outside the box there is nothing.
vec4 read_open(sampler3D map, vec3 cell, float room) {
	if (room > 2.0) {
		return textureLod(map, cell_to_uvw(cell), 0.0);
	}
	vec3 base = floor(cell);
	vec3 f = cell - base;
	vec4 sum = vec4(0.0);
	float weights = 0.0;
	for (int i = 0; i < 8; i++) {
		ivec3 o = ivec3(i & 1, (i >> 1) & 1, i >> 2);
		ivec3 n = ivec3(base) + o;
		vec3 w = mix(1.0 - f, f, vec3(o));
		float weight = w.x * w.y * w.z + 1e-5;
		if (any(lessThan(n, ivec3(0))) || any(greaterThanEqual(n, p.grid.xyz))) {
			weights += weight;
		} else if (!is_solid(n)) {
			sum += texelFetch(map, n, 0) * weight;
			weights += weight;
		}
	}
	return weights > 0.0 ? sum / weights : vec4(0.0);
}

// Whether the source gets to a place, or a wall stands between them.
bool is_reached(ivec3 c) {
	if (p.counts.w == 0) {
		return true;
	}
	vec3 to = cell_to_place(vec3(c));
	vec3 from = p.source_at.xyz;
	int shape = int(p.source.x);
	if (shape == 1 || shape == 2) {
		from.y = to.y;
	} else if (shape == 3) {
		from.x = to.x;
	}
	vec3 way = (from - to) / p.box_min.w;
	int steps = clamp(int(ceil(max(abs(way.x), max(abs(way.y), abs(way.z))))), 1, 96);
	bool was_solid = false;
	for (int i = 0; i <= steps; i++) {
		bool solid = is_solid(ivec3(floor(vec3(c) + way * (float(i) / float(steps)) + 0.5)));
		// A source may sit in a solid bowl. Only a wall with air behind it stops it.
		if (was_solid && !solid) {
			return false;
		}
		was_solid = solid;
	}
	return true;
}
