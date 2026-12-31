#[versions]

prepare = "#define MODE_PREPARE";
cells = "#define MODE_CELLS";
points = "#define MODE_POINTS";
show = "#define MODE_SHOW";

#[compute]

#version 450

#VERSION_DEFINES

// Flesh as a cage of cubes around the bones. Everything is counted in the space of the figure at rest: how far each point
// of the cage is from where the bones alone would put it. The same steps, for the processor, with a comparison to real
// tissue physics: mathdot/checks/soft-flesh/reference/cage.cpp.

layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;

struct Point {
	vec3 rest; // In units of the skeleton.
	float outside; // Meters from the skin, positive outside.
	uvec2 bones;
	uvec2 weights;
	float inverse_mass;
	float hold; // How firmly bone holds it, for each kilogram.
	uint skip; // Which of the body's own shapes never touch it.
	uint near_skin;
};

struct Shape {
	vec4 a; // Capsule: start and radius. Otherwise: rows of the matrix from the world into the shape.
	vec4 b; // Capsule: end and radius.
	vec4 c; // Capsule: start at rest, in units of the skeleton. w: kind.
	vec4 d; // Capsule: end at rest. Otherwise: half size.
};

#if defined(MODE_PREPARE) || defined(MODE_POINTS)
layout(set = 0, binding = 0, std430) buffer restrict readonly Points {
	Point data[];
}
points;
#endif

#if defined(MODE_POINTS)
layout(set = 0, binding = 1, std430) buffer restrict readonly PointCells {
	uint data[]; // Eight for each point: where the force of a cell on it lies.
}
point_cells;
#endif

#if defined(MODE_CELLS)
layout(set = 0, binding = 2, std430) buffer restrict readonly CellPoints {
	uint data[];
}
cell_points;
#endif

#if defined(MODE_CELLS)
layout(set = 0, binding = 3, std430) buffer restrict readonly CellStiffness {
	float data[];
}
cell_stiffness;
#endif

#if defined(MODE_PREPARE)
layout(set = 0, binding = 4, std430) buffer restrict readonly Bones {
	vec4 data[];
}
bones;
#endif

#if defined(MODE_PREPARE)
layout(set = 0, binding = 5, std430) buffer restrict readonly Shapes {
	Shape data[];
}
shapes;
#endif

struct State {
	vec4 moved;
	vec4 speed;
	vec4 pull;
	vec4 last; // Where the bones put it.
	vec4 last_speed; // In w whether it is known.
	vec4 walls[3]; // Planes that it must not cross.
};

layout(set = 0, binding = 6, std430) buffer restrict States {
	State data[];
}
states;

#if defined(MODE_CELLS) || defined(MODE_POINTS)
layout(set = 0, binding = 7, std430) buffer restrict Forces {
	vec4 data[];
}
forces;
#endif

#if defined(MODE_SHOW)
layout(set = 0, binding = 8, std430) buffer restrict Shown {
	vec4 data[];
}
shown;
#endif

layout(push_constant, std430) uniform Params {
	uint point_count;
	uint cell_count;
	uint shape_count;
	uint flags;

	vec3 origin_shift; // How far the figure's origin has moved since the last frame.
	float frame_time;

	float step_time;
	float squeeze;
	float lag;
	float cell_size; // Meters.

	vec3 gravity;
	float scale; // Meters in one unit of the skeleton.

	vec3 rest_gravity;
	float strength;

	float limit;
	float drag;
	float rub;
	float pad;
}
params;

#define FLAG_RESTART 1u // Forget everything.
#define PRESS 28.0
#define FLAG_JUMPED 2u // Moved to another place, which is not a movement.

#ifdef MODE_PREPARE

void add_wall(inout vec4 walls[3], vec4 wall, vec3 at) {
	// Keeps the three that press the most.
	float depth = wall.w - dot(wall.xyz, at);
	for (int i = 0; i < 3; i++) {
		float other = walls[i].w > -1e9 ? walls[i].w - dot(walls[i].xyz, at) : -1e10;
		if (depth > other) {
			vec4 swap = walls[i];
			walls[i] = wall;
			wall = swap;
			depth = other;
		}
	}
}

// Distance to a capsule whose ends differ in size, and the way out.
vec4 capsule(vec3 p, vec4 a, vec4 b) {
	vec3 ab = b.xyz - a.xyz;
	float t = clamp(dot(p - a.xyz, ab) / max(dot(ab, ab), 1e-10), 0.0, 1.0);
	vec3 away = p - a.xyz - ab * t;
	float len = length(away);
	return vec4(len > 1e-6 ? away / len : vec3(0.0, 1.0, 0.0), len - mix(a.w, b.w, t));
}

void main() {
	uint n = gl_GlobalInvocationID.x;
	if (n >= params.point_count) {
		return;
	}
	Point p = points.data[n];
	uvec4 which = uvec4(p.bones.x & 0xFFFF, p.bones.x >> 16, p.bones.y & 0xFFFF, p.bones.y >> 16) * 3;
	vec4 weight = vec4(unpackUnorm2x16(p.weights.x), unpackUnorm2x16(p.weights.y));
	weight /= weight.x + weight.y + weight.z + weight.w;
	vec4 m0 = vec4(0.0);
	vec4 m1 = vec4(0.0);
	vec4 m2 = vec4(0.0);
	for (int i = 0; i < 4; i++) {
		m0 += bones.data[which[i]] * weight[i];
		m1 += bones.data[which[i] + 1] * weight[i];
		m2 += bones.data[which[i] + 2] * weight[i];
	}
	vec3 at = vec3(dot(m0, vec4(p.rest, 1.0)), dot(m1, vec4(p.rest, 1.0)), dot(m2, vec4(p.rest, 1.0)));
	vec3 ax = normalize(vec3(m0.x, m1.x, m2.x));
	vec3 ay = vec3(m0.y, m1.y, m2.y);
	ay = normalize(ay - ax * dot(ax, ay));
	mat3 turn = mat3(ax, ay, cross(ax, ay)); // From rest to the world.

	State s = states.data[n];
	bool restart = (params.flags & FLAG_RESTART) != 0;
	bool jumped = (params.flags & FLAG_JUMPED) != 0;
	if (restart) {
		s.moved = vec4(0.0);
		s.speed = vec4(0.0);
	}
	// After a jump to another place, the movement goes on as it was. After a start, it isn't known for one frame.
	vec3 speed = restart ? vec3(0.0) : jumped ? s.last_speed.xyz : (at - (s.last.xyz - params.origin_shift)) / params.frame_time;
	vec3 change = restart || jumped || s.last_speed.w == 0.0 ? vec3(0.0) : (speed - s.last_speed.xyz) / params.frame_time;
	s.last = vec4(at, 0.0);
	s.last_speed = vec4(speed, restart ? 0.0 : 1.0);
	s.pull = vec4((params.gravity - change) * turn - params.rest_gravity, 0.0);

	for (int i = 0; i < 3; i++) {
		s.walls[i] = vec4(0.0, 0.0, 0.0, -1e10);
	}
	if (p.near_skin != 0) {
		vec3 now = at + turn * s.moved.xyz;
		for (uint i = 0; i < params.shape_count; i++) {
			Shape shape = shapes.data[i];
			int kind = int(shape.c.w);
			vec4 out_way;
			if (kind == 0) {
				if (i < 32 && (p.skip & (1u << i)) != 0) {
					continue;
				}
				vec4 b = shape.b;
				out_way = capsule(now, shape.a, b);
				// A shape never pushes harder than it does at rest, where nothing presses.
				if (shape.d.w > 0.0) {
					vec4 rest = capsule(p.rest * params.scale, vec4(shape.c.xyz * params.scale, shape.a.w), vec4(shape.d.xyz * params.scale, shape.b.w));
					out_way.w += max(0.0, -(rest.w + p.outside));
				}
			} else {
				vec3 q = vec3(dot(shape.a, vec4(now, 1.0)), dot(shape.b, vec4(now, 1.0)), dot(vec4(shape.c.xyz, shape.d.w), vec4(now, 1.0)));
				vec3 local;
				float gap;
				if (kind == 1) { // Box.
					vec3 e = abs(q) - shape.d.xyz;
					vec3 beyond = max(e, 0.0);
					float far = length(beyond);
					if (far > 1e-6) {
						local = sign(q) * beyond / far;
						gap = far;
					} else {
						gap = max(e.x, max(e.y, e.z));
						local = sign(q) * vec3(equal(vec3(gap), e));
						local = normalize(local + vec3(0.0, 1e-9, 0.0));
					}
				} else { // Plane.
					local = vec3(0.0, 1.0, 0.0);
					gap = q.y;
				}
				out_way = vec4(local.x * shape.a.xyz + local.y * shape.b.xyz + local.z * shape.c.xyz, gap);
			}
			float gap = out_way.w + p.outside;
			if (gap < 0.03 && gap > -0.12) {
				vec3 normal = out_way.xyz * turn;
				float way = dot(normal, s.moved.xyz) - gap;
				// The skin lies between points at its surface and deeper ones, which give way less. So those outside go a little too far.
				way += way > 0.0 ? min(way * min(params.cell_size * PRESS, 0.7), 0.006) : 0.0;
				if (kind == 0 && way > 0.04) {
					// A limb that passes right through another one must not drag its flesh along.
					way = max(0.12 - 2.0 * way, 0.0);
				}
				add_wall(s.walls, vec4(normal, way), s.moved.xyz);
			}
		}
	}
	states.data[n] = s;
}

#endif

#ifdef MODE_CELLS

void main() {
	uint c = gl_GlobalInvocationID.x;
	if (c >= params.cell_count) {
		return;
	}
	float h = params.cell_size;
	mat3 d = mat3(0.0);
	mat3 w = mat3(0.0);
	vec3 bend[4] = vec3[](vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0));
	for (uint i = 0; i < 8; i++) {
		vec3 s = vec3((i & 4) != 0 ? 1.0 : -1.0, (i & 2) != 0 ? 1.0 : -1.0, (i & 1) != 0 ? 1.0 : -1.0);
		uint n = cell_points.data[c * 8 + i];
		vec3 a = states.data[n].moved.xyz;
		vec3 r = states.data[n].speed.xyz * params.lag;
		d += outerProduct(a, s);
		w += outerProduct(r, s);
		a += r;
		bend[0] += a * (s.x * s.y);
		bend[1] += a * (s.y * s.z);
		bend[2] += a * (s.z * s.x);
		bend[3] += a * (s.x * s.y * s.z);
	}
	d = d / (4.0 * h) + mat3(1.0);
	w = w / (4.0 * h);
	mat3 cofactor = mat3(cross(d[1], d[2]), cross(d[2], d[0]), cross(d[0], d[1]));
	float volume = dot(d[0], cofactor[0]);
	float spread = w[0].x + w[1].y + w[2].z;
	mat3 stress = d + cofactor * (params.squeeze * (volume - 1.0) - 1.0 / max(volume, 0.2)) + w + transpose(w) + mat3(spread / 3.0);
	float stiffness = cell_stiffness.data[c];
	stress *= -stiffness * h * h * 0.25;
	float bend_scale = -stiffness * h / 64.0;
	for (uint i = 0; i < 8; i++) {
		vec3 s = vec3((i & 4) != 0 ? 1.0 : -1.0, (i & 2) != 0 ? 1.0 : -1.0, (i & 1) != 0 ? 1.0 : -1.0);
		vec3 bent = 3.0 * (bend[0] * (s.x * s.y) + bend[1] * (s.y * s.z) + bend[2] * (s.z * s.x)) + 1.5 * bend[3] * (s.x * s.y * s.z);
		forces.data[c * 8 + i] = vec4(stress * s + bent * bend_scale, 0.0);
	}
}

#endif

#ifdef MODE_POINTS

void main() {
	uint n = gl_GlobalInvocationID.x;
	if (n >= params.point_count) {
		return;
	}
	vec3 force = vec3(0.0);
	for (uint i = 0; i < 8; i++) {
		uint which = point_cells.data[n * 8 + i];
		if (which != 0xFFFFFFFF) {
			force += forces.data[which].xyz;
		}
	}
	float time = params.step_time;
	float hold = points.data[n].hold;
	vec3 moved = states.data[n].moved.xyz;
	vec3 speed = states.data[n].speed.xyz;
	// The hold of the bone is solved for the end of the step, so that it can't overshoot.
	speed += (force * points.data[n].inverse_mass + states.data[n].pull.xyz) * time - moved * (time * hold);
	speed /= 1.0 + time * (time + params.lag) * hold + time * params.drag;
	vec3 next = moved + speed * time;
	if (points.data[n].near_skin != 0) {
		for (int i = 0; i < 3; i++) {
			vec4 wall = states.data[n].walls[i];
			float depth = wall.w - dot(wall.xyz, next);
			if (depth > 0.0) {
				// Deep places come out over a few steps, without being thrown.
				next += wall.xyz * min(depth, 2.0 * time);
				float into = min(dot(speed, wall.xyz), 0.0);
				vec3 along = speed - wall.xyz * dot(speed, wall.xyz);
				speed = along * (1.0 - params.rub) + wall.xyz * (dot(speed, wall.xyz) - into);
			}
		}
	}
	float far = length(next);
	if (far > params.limit) {
		next *= params.limit / far;
		speed *= 0.5;
	}
	// A cage that breaks starts again.
	if (!(far < 10.0)) {
		next = vec3(0.0);
		speed = vec3(0.0);
	}
	states.data[n].moved = vec4(next, 0.0);
	states.data[n].speed = vec4(speed, 0.0);
}

#endif

#ifdef MODE_SHOW

void main() {
	uint n = gl_GlobalInvocationID.x;
	if (n >= params.point_count) {
		return;
	}
	shown.data[n] = vec4(states.data[n].moved.xyz * (params.strength / params.scale), 0.0);
}

#endif
