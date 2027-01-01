#[versions]

prepare = "#define MODE_PREPARE";
cells = "#define MODE_CELLS";
points = "#define MODE_POINTS";
show = "#define MODE_SHOW";
prepare_patch = "#define MODE_PREPARE\n#define PATCH";
gather_patch = "#define MODE_GATHER\n#define PATCH";
cells_patch = "#define MODE_CELLS\n#define PATCH";
points_patch = "#define MODE_POINTS\n#define PATCH";
show_patch = "#define MODE_SHOW\n#define PATCH";
points_glide = "#define MODE_POINTS\n#define GLIDE";
points_patch_glide = "#define MODE_POINTS\n#define PATCH\n#define GLIDE";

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
	uint near_skin; // Lowest bit: it lies near the skin. Others: how far it can move before skin and sheaths grow taut, in steps of 4 mm.
};

struct Shape {
	vec4 a; // Capsule: start and radius. Otherwise: rows of the matrix from the world into the shape.
	vec4 b; // Capsule: end and radius.
	vec4 c; // Capsule: start at rest, in units of the skeleton. w: kind.
	vec4 d; // Capsule: end at rest. w: 0 for a stranger, 1 for a limb of the body, 2 for its hands and feet. Otherwise: half size.
};

// A second cage of finer cells can lie in the first one (PATCH). It works only where something touches the body. There it feels
// everything by itself. Elsewhere it goes along with the first cage. Blocks of 64 points or cells wake and sleep together.

#ifdef MODE_PREPARE
layout(set = 0, binding = 0, std430) buffer restrict readonly Points {
	Point data[];
}
points;
#endif

#if defined(MODE_POINTS) || (defined(MODE_PREPARE) && defined(PATCH))
layout(set = 0, binding = 1, std430) buffer restrict readonly PointCells {
	uint data[]; // Eight for each point: where the force of a cell on it lies.
}
point_cells;
#endif

#if defined(MODE_CELLS) || (defined(MODE_PREPARE) && defined(PATCH))
layout(set = 0, binding = 2, std430) buffer restrict readonly CellPoints {
	uint data[];
}
cell_points;
#endif

#ifdef MODE_CELLS
layout(set = 0, binding = 3, std430) buffer restrict readonly CellStiffness {
	float data[];
}
cell_stiffness;
#endif

#ifdef MODE_PREPARE
layout(set = 0, binding = 4, std430) buffer restrict readonly Bones {
	vec4 data[];
}
bones;

layout(set = 0, binding = 5, std430) buffer restrict readonly Shapes {
	Shape data[];
}
shapes;
#endif

// What each small step reads is kept apart from the rest, so that it fits into the memory close to the processor.
struct Motion {
	vec4 moved; // In w: one of the numbers below.
	vec4 speed; // In w: how firmly bone holds it, a whole number, and behind the point how far it can move before it is taut.
};

#define FREE 0.0
#define TOUCHED 1.0
#define ASLEEP -1.0

#ifndef MODE_GATHER
layout(set = 0, binding = 6, std430) buffer restrict Motions {
	Motion data[];
}
motions;
#endif

#ifdef GLIDE
layout(set = 0, binding = 22, std430) buffer restrict readonly GlideInterfaces {
	vec4 data[]; // Rest-space unit plane normal, reducible structural hold per kg.
}
glide_interfaces;
#endif

#if defined(MODE_CELLS) || defined(MODE_POINTS)
layout(set = 0, binding = 7, std430) buffer restrict Forces {
	float data[]; // Three for each corner of each cell.
}
forces;
#endif

#ifdef MODE_SHOW
layout(set = 0, binding = 8, std430) buffer restrict Shown {
	vec4 data[];
}
shown;
#endif

#if defined(MODE_PREPARE) || defined(MODE_POINTS) || (defined(MODE_SHOW) && defined(PATCH))
layout(set = 0, binding = 9, std430) buffer restrict Pulls {
	vec4 data[]; // In w: one divided by the mass. For points asleep: where they go in this frame.
}
pulls;
#endif

#if defined(MODE_PREPARE) || defined(MODE_POINTS)
layout(set = 0, binding = 10, std430) buffer restrict Walls {
	vec4 data[][3]; // Planes that a point must not cross.
}
walls;
#endif

#ifdef MODE_PREPARE
struct Last {
	vec4 at; // Where the bones put it. In w: how long it stays awake, in seconds.
	vec4 speed; // In w: whether it is known.
};

layout(set = 0, binding = 11, std430) buffer restrict Lasts {
	Last data[];
}
lasts;
#endif

#ifdef PATCH
#ifdef MODE_PREPARE
layout(set = 0, binding = 12, std430) buffer restrict readonly Links {
	uint data[]; // Where the links of each point start. Then for each link: point of the first cage, and its share.
}
links;

layout(set = 0, binding = 13, std430) buffer restrict readonly GuideMotions {
	Motion data[];
}
guide_motions;

layout(set = 0, binding = 14, std430) buffer restrict Guides {
	vec4 data[]; // Where the first cage was in the last frame.
}
guides;
#endif

#if defined(MODE_PREPARE) || defined(MODE_GATHER)
layout(set = 0, binding = 15, std430) buffer Awake {
	uint data[]; // For each block of points, then for each block of cells.
}
awake;
#endif

#if defined(MODE_GATHER) || defined(MODE_CELLS) || defined(MODE_POINTS)
layout(set = 0, binding = 16, std430) buffer restrict Blocks {
	uint data[]; // Those that are awake: points, then cells.
}
blocks;
#endif

#ifdef MODE_GATHER
layout(set = 0, binding = 17, std430) buffer restrict Counts {
	uint data[]; // Workgroups for points, then for cells.
}
counts;
#endif
#endif

#if defined(MODE_PREPARE) || defined(MODE_SHOW)
// All figures write here, so that the engine finishes one before it starts the next. Otherwise it mixes their steps, and their data
// push each other out of the memory close to the processor.
layout(set = 0, binding = 18, std430) buffer restrict Turn {
	uint data[];
}
turn_of_figures;
#endif

#ifdef MODE_CELLS
layout(set = 0, binding = 19, std430) buffer restrict Pressures {
	float data[]; // How far each cell has been out of its volume lately.
}
pressures;
#endif

#ifdef MODE_PREPARE
layout(set = 0, binding = 20, std430) buffer restrict readonly PointMuscles {
	uvec4 data[]; // Up to four for each point. 8 bits: which muscle. 12: how much of it is there. 12: how far it lifts the skin, from -32 to 32 mm for each whole it thickens by.
}
point_muscles;

layout(set = 0, binding = 21, std430) buffer restrict readonly Muscles {
	vec4 data[]; // x: how much thicker than at rest. y: how firmly it holds, for each kilogram.
}
muscles;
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
	float margin; // Meters from a shape within which fine cells work.

	float bend; // Resistance of a cell against bending, compared with exact elasticity.
	float keep; // How much harder a cell resists a lasting change of volume than a quick one.
	float keep_time; // Seconds until it does.
	float flat_press; // For flat surfaces, instead of PRESS.
}
params;

#define FLAG_RESTART 1u // Forget everything.
#define PRESS 28.0
#define FLAG_JUMPED 2u // Moved to another place, which is not a movement.
#define FLAG_MUSCLES 4u
#define AWAKE_TIME 0.5 // Seconds, for a dent to come out.
#define CLOSER 0.008 // The body's own limbs wake flesh if they are this much closer than at rest.
#define FIRM 4e5 // Held by bone like this, flesh hardly moves. As in MathdotFlesh3D.
#define WALL_MARGIN 1.75 // Flesh that lies on furniture bulges farther around than flesh under a finger.

#define POINT_BLOCKS ((params.point_count + 63) / 64)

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

	if (n == 0) {
		turn_of_figures.data[0]++;
	}
	Motion m = motions.data[n];
	Last last = lasts.data[n];
	bool restart = (params.flags & FLAG_RESTART) != 0;
	bool jumped = (params.flags & FLAG_JUMPED) != 0;
#ifdef PATCH
	vec3 guide = vec3(0.0);
	for (uint i = links.data[n]; i < links.data[n + 1]; i++) {
		uint link = links.data[i];
		guide += guide_motions.data[link & 0xFFFF].moved.xyz * (float(link >> 16) / 65535.0);
	}
	vec3 old_guide = restart ? guide : guides.data[n].xyz;
	guides.data[n] = vec4(guide, 0.0);
#else
	vec3 guide = vec3(0.0);
#endif
	bool touched_before = !restart && m.moved.w == TOUCHED;
	if (restart) {
		m.moved.xyz = guide;
		m.speed.xyz = vec3(0.0);
		last.at.w = 0.0;
	}
	// After a jump to another place, the movement goes on as it was. After a start, it isn't known for one frame.
	vec3 speed = restart ? vec3(0.0) : jumped ? last.speed.xyz : (at - (last.at.xyz - params.origin_shift)) / params.frame_time;
	vec3 change = restart || jumped || last.speed.w == 0.0 ? vec3(0.0) : (speed - last.speed.xyz) / params.frame_time;
	vec3 pull = (params.gravity - change) * turn - params.rest_gravity;
	float awake_time = max(last.at.w - params.frame_time, 0.0);
	float outside = p.outside;
	float hold = p.hold;
	if ((params.flags & FLAG_MUSCLES) != 0) {
		// A tense muscle keeps its flesh in place, and carries the skin farther out.
		uvec4 mine = point_muscles.data[n];
		for (int i = 0; i < 4 && mine[i] != 0; i++) {
			vec4 muscle = muscles.data[mine[i] & 0xFF];
			outside -= (float(mine[i] >> 20) / 4095.0 - 0.5) * 0.064 * muscle.x;
			hold += float(mine[i] >> 8 & 0xFFF) / 4095.0 * muscle.y;
		}
	}

	vec4 planes[3];
	for (int i = 0; i < 3; i++) {
		planes[i] = vec4(0.0, 0.0, 0.0, -1e10);
	}
#ifndef PATCH
	if ((p.near_skin & 1) != 0)
#endif
	{
		vec3 now = at + turn * m.moved.xyz;
		for (uint i = 0; i < params.shape_count; i++) {
			Shape shape = shapes.data[i];
			int kind = int(shape.c.w);
			vec4 out_way;
			float push_less = 0.0;
			float before = 1e10; // How far the shape is at rest.
			if (kind == 0) {
				if (i < 32 && (p.skip & (1u << i)) != 0) {
					continue;
				}
				vec4 b = shape.b;
				out_way = capsule(now, shape.a, b);
				// A shape never pushes harder than it does at rest, where nothing presses.
				if (shape.d.w > 0.0) {
					vec4 rest = capsule(p.rest * params.scale, vec4(shape.c.xyz * params.scale, shape.a.w), vec4(shape.d.xyz * params.scale, shape.b.w));
					before = rest.w;
					push_less = max(0.0, -(rest.w + p.outside));
				}
			} else {
				vec3 q = vec3(dot(shape.a, vec4(now, 1.0)), dot(shape.b, vec4(now, 1.0)), dot(vec4(shape.c.xyz, shape.d.w), vec4(now, 1.0)));
				vec3 local;
				float gap;
				if (kind == 1) { // Box.
					vec3 e = abs(q) - shape.d.xyz;
					// Where bone alone would put it. If the box lies between there and here, the way out leads back.
					vec3 home = vec3(dot(shape.a, vec4(at, 1.0)), dot(shape.b, vec4(at, 1.0)), dot(vec4(shape.c.xyz, shape.d.w), vec4(at, 1.0)));
					vec3 way_there = q - home;
					way_there += vec3(lessThan(abs(way_there), vec3(1e-7))) * 1e-7;
					vec3 enter = (-sign(way_there) * shape.d.xyz - home) / way_there;
					vec3 leave = (sign(way_there) * shape.d.xyz - home) / way_there;
					float first = max(enter.x, max(enter.y, enter.z));
					bool between = first > 0.0 && first < 1.0 && first < min(leave.x, min(leave.y, leave.z));
					vec3 beyond = max(e, 0.0);
					float far = length(beyond);
					int side_before = -1;
					for (int side = 0; side < 6 && touched_before && p.hold < FIRM; side++) {
						// It lay on this side, and still does, even if the box is a little thinner than the flesh that it presses. Hands may pass.
						vec3 way = vec3(0.0);
						way[side / 2] = (side & 1) != 0 ? 1.0 : -1.0;
						vec3 across = e;
						across[side / 2] = -1.0;
						if (max(across.x, max(across.y, across.z)) < 0.0 && dot(way, home) > -shape.d[side / 2] - 0.01) {
							vec3 out_there = (way.x * shape.a.xyz + way.y * shape.b.xyz + way.z * shape.c.xyz) * turn;
							for (int k = 0; k < 3; k++) {
								side_before = walls.data[n][k].w > -1e9 && dot(walls.data[n][k].xyz, out_there) > 0.8 ? side : side_before;
							}
						}
					}
					if (side_before >= 0) {
						local = vec3(0.0);
						local[side_before / 2] = (side_before & 1) != 0 ? 1.0 : -1.0;
						gap = dot(local, q) - shape.d[side_before / 2];
					} else if (between) {
						int side = enter.x == first ? 0 : enter.y == first ? 1 : 2;
						local = vec3(0.0);
						local[side] = -sign(way_there[side]);
						gap = dot(local, q) - shape.d[side];
					} else if (far > 1e-6) {
						local = sign(q) * beyond / far;
						gap = far;
					} else {
						// Out through the nearest side. But a side that it came through stays the way out, or thin tables would be passed.
						gap = -1e10;
						float best = -1e10;
						local = vec3(0.0, 1.0, 0.0);
						for (int side = 0; side < 6; side++) {
							vec3 way = vec3(0.0);
							way[side / 2] = (side & 1) != 0 ? 1.0 : -1.0;
							float depth = dot(way, q) - shape.d[side / 2];
							vec3 out_there = (way.x * shape.a.xyz + way.y * shape.b.xyz + way.z * shape.c.xyz) * turn;
							bool known = false;
							for (int k = 0; k < 3 && touched_before; k++) {
								known = known || (walls.data[n][k].w > -1e9 && dot(walls.data[n][k].xyz, out_there) > 0.8);
							}
							float score = depth + (known ? 1.0 : 0.0);
							if (score > best) {
								best = score;
								gap = depth;
								local = way;
							}
						}
					}
				} else { // Plane.
					local = vec3(0.0, 1.0, 0.0);
					gap = q.y;
				}
				out_way = vec4(local.x * shape.a.xyz + local.y * shape.b.xyz + local.z * shape.c.xyz, gap);
			}
#ifdef PATCH
			// Arms and legs of the body itself are too blunt to need fine cells. Hands and feet do.
			bool blunt = kind == 0 && shape.d.w == 1.0;
			if (!blunt && out_way.w < min(params.margin * (kind == 0 ? 1.0 : WALL_MARGIN), before - CLOSER) && out_way.w > -0.12) {
				awake_time = AWAKE_TIME;
			}
#endif
			float gap = out_way.w + push_less + outside;
			if ((p.near_skin & 1) != 0 && gap < 0.03 && gap > -0.12) {
				vec3 normal = out_way.xyz * turn;
				float way = dot(normal, m.moved.xyz) - gap;
				// The skin lies between points at its surface and deeper ones, which give way less. So those outside go a little too far.
				way += way > 0.0 ? min(way * min(params.cell_size * (kind == 0 ? PRESS : params.flat_press), 0.7), 0.006) : 0.0;
				if (kind == 0 && way > 0.04) {
					// A limb that passes right through another one must not drag its flesh along.
					way = max(0.12 - 2.0 * way, 0.0);
				}
				add_wall(planes, vec4(normal, way), m.moved.xyz);
			}
		}
	}
	lasts.data[n] = Last(vec4(at, awake_time), vec4(speed, restart ? 0.0 : 1.0));
	m.speed.w = floor(min(hold, 5e5)) + float(min(p.near_skin >> 1, 31)) / 32.0;
	m.moved.w = planes[0].w > -1e9 ? TOUCHED : FREE;
	pulls.data[n] = vec4(pull, p.inverse_mass);
#ifdef PATCH
	if (awake_time <= 0.0) {
		// Goes along with the first cage. What is left of a dent fades.
		vec3 goal = guide + (m.moved.xyz - old_guide) * exp(-params.frame_time * 10.0);
		m.speed.xyz = (goal - m.moved.xyz) / params.frame_time;
		m.moved.w = ASLEEP;
		pulls.data[n].xyz = goal;
	} else {
		// Wakes the cells around, and all of their points.
		for (uint i = 0; i < 8; i++) {
			uint which = point_cells.data[n * 8 + i];
			if (which != 0xFFFFFFFF) {
				awake.data[POINT_BLOCKS + which / 512] = 1;
				for (uint k = which / 8 * 8; k < which / 8 * 8 + 8; k++) {
					uint other = cell_points.data[k];
					if (other < params.point_count) {
						awake.data[other / 64] = 1;
					}
				}
			}
		}
	}
#endif
	motions.data[n] = m;
	if (m.moved.w == TOUCHED) {
		walls.data[n] = planes;
	}
}

#endif

#ifdef MODE_GATHER

void main() {
	uint b = gl_GlobalInvocationID.x;
	uint point_blocks = POINT_BLOCKS;
	if (b >= point_blocks + (params.cell_count + 63) / 64 || awake.data[b] == 0) {
		return;
	}
	awake.data[b] = 0;
	bool of_cells = b >= point_blocks;
	uint which = atomicAdd(counts.data[of_cells ? 3 : 0], 1);
	blocks.data[which + (of_cells ? point_blocks : 0)] = of_cells ? b - point_blocks : b;
}

#endif

#ifdef MODE_CELLS

void main() {
#ifdef PATCH
	uint c = blocks.data[POINT_BLOCKS + gl_WorkGroupID.x] * 64 + gl_LocalInvocationID.x;
#else
	uint c = gl_GlobalInvocationID.x;
#endif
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
		vec3 a = motions.data[n].moved.xyz;
		vec3 r = motions.data[n].speed.xyz * params.lag;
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
	float squeeze = params.squeeze;
#ifdef PATCH
	// A cell that is torn far out of shape resists ever harder, more than the steps can follow. So its resistance stops growing.
	squeeze *= min(1.0, 4.5 / max(dot(cofactor[0], cofactor[0]) + dot(cofactor[1], cofactor[1]) + dot(cofactor[2], cofactor[2]), 1e-6));
#endif
	// A lasting pressure would squeeze flesh together like a sponge. So the resistance grows while it lasts, without shorter steps.
	float lasting = params.keep > 0.0 && (params.flags & FLAG_RESTART) == 0 ? pressures.data[c] : 0.0;
	lasting += (params.keep * clamp(volume - 1.0, -0.5, 0.5) - lasting) * (params.step_time / (params.keep_time + params.step_time));
	pressures.data[c] = lasting;
	mat3 stress = d + cofactor * (squeeze * (volume - 1.0 + lasting) - 1.0 / max(volume, 0.2)) + w + transpose(w) + mat3(spread / 3.0);
	float stiffness = cell_stiffness.data[c];
	stress *= -stiffness * h * h * 0.25;
	float bend_scale = -stiffness * h / 64.0 * params.bend;
	for (uint i = 0; i < 8; i++) {
		vec3 s = vec3((i & 4) != 0 ? 1.0 : -1.0, (i & 2) != 0 ? 1.0 : -1.0, (i & 1) != 0 ? 1.0 : -1.0);
		vec3 bent = 3.0 * (bend[0] * (s.x * s.y) + bend[1] * (s.y * s.z) + bend[2] * (s.z * s.x)) + 1.5 * bend[3] * (s.x * s.y * s.z);
		vec3 force = stress * s + bent * bend_scale;
		uint to = (c * 8 + i) * 3;
		forces.data[to] = force.x;
		forces.data[to + 1] = force.y;
		forces.data[to + 2] = force.z;
	}
}

#endif

#ifdef MODE_POINTS

const float TAUT = 10000.0; // Newtons per meter and kilogram, where flesh has moved as far as it easily can.

void main() {
#ifdef PATCH
	uint n = blocks.data[gl_WorkGroupID.x] * 64 + gl_LocalInvocationID.x;
#else
	uint n = gl_GlobalInvocationID.x;
#endif
	if (n >= params.point_count) {
		return;
	}
	Motion m = motions.data[n];
	float time = params.step_time;
#ifdef PATCH
	if (m.moved.w == ASLEEP) {
		motions.data[n].moved.xyz = m.moved.xyz + m.speed.xyz * time;
		return;
	}
#endif
	vec3 force = vec3(0.0);
	for (uint i = 0; i < 8; i++) {
		uint which = point_cells.data[n * 8 + i];
		if (which != 0xFFFFFFFF) {
			force += vec3(forces.data[which * 3], forces.data[which * 3 + 1], forces.data[which * 3 + 2]);
		}
	}
	vec4 pull = pulls.data[n];
	float hold = floor(m.speed.w);
	float reach = (m.speed.w - hold) * 0.128;
#ifdef GLIDE
	float structural_cap = hold;
#endif
	vec3 moved = m.moved.xyz;
	if (reach > 0.0) {
		// Skin and sheaths give way easily at first, then ever less. Without that, a hard swing would throw flesh about like a sack.
		float stretched = dot(moved, moved) / (reach * reach);
		hold += TAUT * min(stretched * stretched, 20.0);
	}
	vec3 speed = m.speed.xyz;
	// The hold of the bone is solved for the end of the step, so that it can't overshoot.
#ifdef GLIDE
	vec4 support = glide_interfaces.data[n];
	if (support.w > 0.0 && structural_cap < 4e5) {
		// The normal response, nonlinear sheath hold and non-structural
		// additions are retained. Only the selected tangential component
		// of the structural spring is reducible. Use the two implicit
		// eigenspaces, not a new integration or contact order.
		vec3 normal = support.xyz;
		float tangent_hold = hold - min(support.w, structural_cap * 0.95);
		vec3 accelerated = speed + (force * pull.w + pull.xyz) * time;
		vec3 xn = normal * dot(normal, moved);
		vec3 vn = normal * dot(normal, accelerated);
		vec3 vt = accelerated - vn;
		float decay = 1.0 + time * params.drag;
		float coefficient = time * (time + params.lag);
		speed = (vn - xn * (time * hold)) / (decay + coefficient * hold)
				+ (vt - (moved - xn) * (time * tangent_hold)) / (decay + coefficient * tangent_hold);
	} else {
#endif
	speed += (force * pull.w + pull.xyz) * time - moved * (time * hold);
	speed /= 1.0 + time * (time + params.lag) * hold + time * params.drag;
#ifdef GLIDE
	}
#endif
	vec3 next = moved + speed * time;
	if (m.moved.w == TOUCHED) {
		for (int i = 0; i < 3; i++) {
			vec4 wall = walls.data[n][i];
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
	motions.data[n] = Motion(vec4(next, m.moved.w), vec4(speed, m.speed.w));
}

#endif

#ifdef MODE_SHOW

void main() {
	uint n = gl_GlobalInvocationID.x;
	if (n >= params.point_count) {
		return;
	}
	if (n == 0) {
		turn_of_figures.data[0]++;
	}
	vec4 moved = motions.data[n].moved;
#ifdef PATCH
	if (moved.w == ASLEEP) {
		moved.xyz = pulls.data[n].xyz;
		motions.data[n].moved.xyz = moved.xyz;
	}
#endif
	shown.data[n] = vec4(moved.xyz * (params.strength / params.scale), 0.0);
}

#endif
