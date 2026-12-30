// Sparks ride on the gas. Row 0: place, share of life left. Row 1: speed, own number.
layout(local_size_x = 16, local_size_y = 1, local_size_z = 1) in;
layout(set = 0, binding = 1) uniform sampler3D speed_map;
layout(set = 0, binding = 2, rgba32f) uniform restrict image2D sparks;

void main() {
	int i = int(gl_GlobalInvocationID.x);
	if (i >= p.counts.x) {
		return;
	}
	const float dt = p.box_size.w;
	vec4 a = imageLoad(sparks, ivec2(i, 0));
	vec4 b = imageLoad(sparks, ivec2(i, 1));
	float t = p.up.w;
	a.xyz -= p.shift.xyz;
	a.w -= dt / p.sparks.z * (0.6 + 0.8 * hash(vec3(i, 3.7, 1.0)));
	if (a.w <= 0.0) {
		a.w = 0.0;
		// Not all at once, except in a burst.
		if (p.source_rate.w > 0.0 && hash(vec3(i, t * 61.0, 5.0)) < dt / p.sparks.z * 2.0 + float(p.counts.z)) {
			vec3 r = vec3(hash(vec3(i, t * 13.0, 1.0)), hash(vec3(i, t * 17.0, 2.0)), hash(vec3(i, t * 19.0, 3.0)));
			float angle = r.x * 6.2832;
			int shape = int(p.source.x);
			vec3 way = vec3(cos(angle), 0.0, sin(angle));
			vec3 place;
			if (shape == 0) {
				float z = r.y * 2.0 - 1.0;
				way = vec3(way.x * sqrt(1.0 - z * z), z, way.z * sqrt(1.0 - z * z));
				place = way * p.source.y * sqrt(r.z);
			} else if (shape == 1) {
				place = way * p.source.y * sqrt(r.y) + vec3(0.0, (r.z - 0.5) * p.source.z, 0.0);
			} else if (shape == 2) {
				place = way * (p.source.y + (r.y - 0.5) * p.source.z);
			} else {
				place = vec3((r.x * 2.0 - 1.0) * p.source.y, (r.y - 0.5) * p.source.z, (r.z - 0.5) * p.source.z);
			}
			a = vec4(p.source_at.xyz + place, 1.0);
			vec3 wild = vec3(hash(vec3(i, t, 7.0)), hash(vec3(i, t, 8.0)), hash(vec3(i, t, 9.0))) * 2.0 - 1.0;
			b.xyz = p.source_push.xyz + way * p.source_at.w + (wild + p.up.xyz * 0.6) * p.sparks.x * (0.4 + 0.9 * r.z);
			b.w = r.x;
		}
	} else {
		vec3 uvw = (a.xyz - p.box_min.xyz) / p.box_size.xyz;
		bool inside = all(greaterThan(uvw, vec3(0.0))) && all(lessThan(uvw, vec3(1.0)));
		vec3 gas = inside ? textureLod(speed_map, uvw, 0.0).xyz : p.wind.xyz;
		vec3 jitter = vec3(hash(vec3(i, t * 7.0, 1.0)), hash(vec3(i, t * 7.0, 2.0)), hash(vec3(i, t * 7.0, 3.0))) * 2.0 - 1.0;
		b.xyz = mix(gas + jitter * 0.6 * p.sparks.w, b.xyz, exp(-dt * p.sparks.w));
		b.xyz -= p.up.xyz * p.sparks.y * dt;
		vec3 before = a.xyz;
		a.xyz += b.xyz * dt;
		if (p.counts.w > 0 && inside) {
			ivec3 c = ivec3(floor((a.xyz - p.box_min.xyz) / p.box_min.w));
			vec4 wall = wall_at(c);
			if (wall.w < 0.0) {
				vec3 off = vec3(wall_at(c + ivec3(1, 0, 0)).w - wall_at(c - ivec3(1, 0, 0)).w,
						wall_at(c + ivec3(0, 1, 0)).w - wall_at(c - ivec3(0, 1, 0)).w,
						wall_at(c + ivec3(0, 0, 1)).w - wall_at(c - ivec3(0, 0, 1)).w);
				off /= max(length(off), 1e-3);
				a.xyz = before;
				b.xyz -= off * min(dot(b.xyz - wall.xyz, off), 0.0) * 1.35;
				b.xyz *= 0.7;
			}
		}
		if (p.shift.w > 0.5 && a.y < p.box_min.y + 0.01) {
			a.y = p.box_min.y + 0.01;
			b.xyz = vec3(b.x * 0.5, abs(b.y) * 0.35, b.z * 0.5);
		}
	}
	imageStore(sparks, ivec2(i, 0), a);
	imageStore(sparks, ivec2(i, 1), b);
}
