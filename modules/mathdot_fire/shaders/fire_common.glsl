#version 450
// Shared by all steps of the gas. Lengths are meters, times are seconds.

#define MAX_STIRS 8

layout(set = 0, binding = 0, std140) uniform Params {
	vec4 box_min; // w: width of a cell.
	vec4 box_size; // w: length of this step.
	ivec4 grid; // w: number of this step.
	vec4 up; // Up in the box's own directions. w: time.
	vec4 shift; // How far the box moved in this step. w: 1 if the box stands on a floor.
	vec4 wind; // w: drag.
	vec4 forces; // Lift of heat, weight of smoke, curl, turbulence.
	vec4 flow; // Size and speed of the turbulence, swirl, pull to the middle.
	vec4 burn; // Cooling, burning, fading of smoke, expansion.
	vec4 yields; // Heat and smoke from fuel, detail kept by the second look, stretch of the source.
	vec4 source; // Shape, radius, half height, softness.
	vec4 source_at; // w: outward speed.
	vec4 source_push; // w: patchiness.
	vec4 source_rate; // Fuel, smoke, heat, 1 while it burns.
	vec4 sparks; // Speed, gravity, life, share of the gas's speed.
	ivec4 counts; // Sparks, stirs, 1 if all sparks start now, 1 if there are walls.
	vec4 stir_at[MAX_STIRS]; // Foot of an upright capsule. w: radius.
	vec4 stir_push[MAX_STIRS]; // Its speed. w: height.
}
p;

vec3 cell_to_uvw(vec3 cell) {
	return (cell + 0.5) / vec3(p.grid.xyz);
}

vec3 cell_to_place(vec3 cell) {
	return p.box_min.xyz + (cell + 0.5) * p.box_min.w;
}

float hash(vec3 v) {
	v = fract(v * vec3(0.1031, 0.1030, 0.0973));
	v += dot(v, v.yxz + 33.33);
	return fract((v.x + v.y) * v.z);
}

float value_noise(vec3 v) {
	vec3 i = floor(v);
	vec3 f = fract(v);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

// How much of the source is at a place, 0 to 1, and which way is out.
float source_share(vec3 place, out vec3 outward) {
	vec3 d = place - p.source_at.xyz;
	// A source that flies leaves a line behind in each step, not beads.
	vec3 back = -p.shift.xyz * p.yields.w;
	float long2 = dot(back, back);
	if (long2 > 1e-8) {
		d -= back * clamp(dot(d, back) / long2, 0.0, 1.0);
	}
	float radius = p.source.y;
	float high = p.source.z;
	float away;
	int shape = int(p.source.x);
	if (shape == 0) { // Ball.
		away = length(d) - radius;
		outward = d;
	} else if (shape == 1) { // Disc.
		away = max(length(d.xz) - radius, abs(d.y) - high);
		outward = vec3(d.x, 0.0, d.z);
	} else if (shape == 2) { // Ring.
		float flat_distance = max(length(d.xz), 1e-4);
		away = length(vec2(flat_distance - radius, d.y)) - high;
		outward = vec3(d.x, 0.0, d.z);
	} else { // Wall, across the box's X.
		vec3 q = abs(d) - vec3(radius, high, high);
		away = max(q.x, max(q.y, q.z));
		outward = vec3(0.0, 0.0, -1.0);
	}
	outward /= max(length(outward), 1e-4);
	return 1.0 - smoothstep(-p.source.w, p.source.w, away);
}
