// Which cells are inside solid things, how far the others are from one, and how fast it moves.
layout(local_size_x = 4, local_size_y = 4, local_size_z = 4) in;

struct Wall {
	vec4 rows[3]; // From the box's space to the shape's own.
	vec4 size; // Half sizes, or radius and half height. w: thickening.
	vec4 speed; // w: meters for each unit of the shape.
	ivec4 kind; // Kind, first point, number of points or planes.
};
layout(set = 0, binding = 1, std430) restrict readonly buffer Walls {
	ivec4 count;
	Wall walls[64];
	vec4 points[];
};
layout(set = 0, binding = 2, rgba16f) uniform restrict writeonly image3D solid_map;

float to_triangle(vec3 q, vec3 a, vec3 b, vec3 c, vec3 n) {
	vec3 ab = b - a;
	vec3 bc = c - b;
	vec3 ca = a - c;
	vec3 qa = q - a;
	vec3 qb = q - b;
	vec3 qc = q - c;
	if (dot(cross(ab, n), qa) <= 0.0 && dot(cross(bc, n), qb) <= 0.0 && dot(cross(ca, n), qc) <= 0.0) {
		return abs(dot(qa, n));
	}
	vec3 da = qa - ab * clamp(dot(qa, ab) / max(dot(ab, ab), 1e-12), 0.0, 1.0);
	vec3 db = qb - bc * clamp(dot(qb, bc) / max(dot(bc, bc), 1e-12), 0.0, 1.0);
	vec3 dc = qc - ca * clamp(dot(qc, ca) / max(dot(ca, ca), 1e-12), 0.0, 1.0);
	return sqrt(min(dot(da, da), min(dot(db, db), dot(dc, dc))));
}

float to_wall(Wall w, vec3 q, float h) {
	if (w.kind.x == 0) { // Ball.
		return length(q) - w.size.x;
	}
	if (w.kind.x == 1) { // Box.
		vec3 d = abs(q) - w.size.xyz;
		return length(max(d, 0.0)) + min(max(d.x, max(d.y, d.z)), 0.0);
	}
	if (w.kind.x == 2) { // Capsule.
		q.y -= clamp(q.y, -w.size.y, w.size.y);
		return length(q) - w.size.x;
	}
	if (w.kind.x == 3) { // Cylinder.
		vec2 d = vec2(length(q.xz), abs(q.y)) - w.size.xy;
		return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
	}
	if (w.kind.x == 4) { // Planes around a solid body.
		float far = -1e9;
		for (int i = 0; i < w.kind.z; i++) {
			vec4 plane = points[w.kind.y + i];
			far = max(far, dot(plane.xyz, q) - plane.w);
		}
		return far - w.size.w;
	}
	// Triangles are thin, so they count as one cell thick, behind the side they show.
	float near = 1e9;
	float half_thick = h * 0.525;
	for (int i = 0; i < w.kind.z; i += 3) {
		vec3 a = points[w.kind.y + i].xyz;
		vec3 b = points[w.kind.y + i + 1].xyz;
		vec3 c = points[w.kind.y + i + 2].xyz;
		vec3 n = cross(a - c, a - b);
		n /= max(length(n), 1e-12);
		near = min(near, to_triangle(q + n * half_thick, a, b, c, -n));
	}
	return near - half_thick;
}

void main() {
	ivec3 c = ivec3(gl_GlobalInvocationID);
	if (any(greaterThanEqual(c, p.grid.xyz))) {
		return;
	}
	vec4 place = vec4(cell_to_place(vec3(c)), 1.0);
	float near = 1e6;
	vec3 speed = vec3(0.0);
	for (int i = 0; i < count.x; i++) {
		vec3 q = vec3(dot(walls[i].rows[0], place), dot(walls[i].rows[1], place), dot(walls[i].rows[2], place));
		float unit = walls[i].speed.w;
		float d = to_wall(walls[i], q, p.box_min.w / unit) * unit;
		if (d < near) {
			near = d;
			speed = walls[i].speed.xyz;
		}
	}
	imageStore(solid_map, c, vec4(speed, clamp(near / p.box_min.w, -8.0, 100.0)));
}
