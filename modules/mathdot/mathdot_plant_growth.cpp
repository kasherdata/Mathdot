/**************************************************************************/
/*  mathdot_plant_growth.cpp                                              */
/**************************************************************************/
/*                         This file is part of:                          */
/*                             GODOT ENGINE                               */
/*                        https://godotengine.org                         */
/**************************************************************************/
/* Copyright (c) 2014-present Godot Engine contributors (see AUTHORS.md). */
/* Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur.                  */
/*                                                                        */
/* Permission is hereby granted, free of charge, to any person obtaining  */
/* a copy of this software and associated documentation files (the        */
/* "Software"), to deal in the Software without restriction, including    */
/* without limitation the rights to use, copy, modify, merge, publish,    */
/* distribute, sublicense, and/or sell copies of the Software, and to     */
/* permit persons to whom the Software is furnished to do so, subject to  */
/* the following conditions:                                              */
/*                                                                        */
/* The above copyright notice and this permission notice shall be         */
/* included in all copies or substantial portions of the Software.        */
/*                                                                        */
/* THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,        */
/* EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF     */
/* MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. */
/* IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY   */
/* CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,   */
/* TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE      */
/* SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.                 */
/**************************************************************************/

#include "mathdot_plant_growth.h"

#include "core/math/face3.h"
#include "core/math/geometry_3d.h"

static float _toward(float p_from, float p_to, float p_step) {
	return p_from < p_to ? MIN(p_to, p_from + p_step) : MAX(p_to, p_from - p_step);
}

static float _smooth(float p_from, float p_to, float p_x) {
	return Math::smoothstep(p_from, p_to, p_x);
}

void MathdotGarmentSurface::clear() {
	vertices.clear();
	triangles.clear();
	grid.clear();
}

void MathdotGarmentSurface::finish() {
	LocalVector<Triangle> kept;
	double area = 0.0;
	for (const Triangle &from : triangles) {
		Triangle triangle = from;
		const Vector3 a = vertices[triangle.corners[0]].rest;
		const Vector3 cross = (vertices[triangle.corners[1]].rest - a).cross(vertices[triangle.corners[2]].rest - a);
		const float length = cross.length();
		if (!(length > 1e-10f)) {
			continue;
		}
		area += length * 0.5;
		triangle.normal = cross / length * triangle.side;
		kept.push_back(triangle);
	}
	triangles = kept;

	// Which triangles hang together.
	LocalVector<uint32_t> group;
	group.resize(vertices.size());
	for (uint32_t i = 0; i < group.size(); i++) {
		group[i] = i;
	}
	auto find = [&](uint32_t p_from) {
		while (group[p_from] != p_from) {
			group[p_from] = group[group[p_from]];
			p_from = group[p_from];
		}
		return p_from;
	};
	for (const Triangle &triangle : triangles) {
		const uint32_t first = find(triangle.corners[0]);
		group[find(triangle.corners[1])] = first;
		group[find(triangle.corners[2])] = first;
	}

	cell = MAX(0.02f, triangles.is_empty() ? 0.0f : float(Math::sqrt(area / triangles.size())) * 2.0f);
	grid.clear();
	for (uint32_t i = 0; i < triangles.size(); i++) {
		Triangle &triangle = triangles[i];
		triangle.part = find(triangle.corners[0]);
		AABB box(vertices[triangle.corners[0]].rest, Vector3());
		box.expand_to(vertices[triangle.corners[1]].rest);
		box.expand_to(vertices[triangle.corners[2]].rest);
		const Vector3i from = Vector3i((box.position / cell).floor());
		const Vector3i to = Vector3i((box.get_end() / cell).floor());
		for (int x = from.x; x <= to.x; x++) {
			for (int y = from.y; y <= to.y; y++) {
				for (int z = from.z; z <= to.z; z++) {
					grid[Vector3i(x, y, z)].push_back(i);
				}
			}
		}
	}
}

Vector3 MathdotGarmentSurface::get_point(const Place &p_place) const {
	const Triangle &triangle = triangles[p_place.triangle];
	return vertices[triangle.corners[0]].rest * (1.0f - p_place.b - p_place.c) + vertices[triangle.corners[1]].rest * p_place.b + vertices[triangle.corners[2]].rest * p_place.c;
}

bool MathdotGarmentSurface::find_closest(const Vector3 &p_point, const Vector3 &p_normal, uint32_t p_part, float p_reach, Place &r_place) const {
	float best = p_reach * p_reach;
	bool found = false;
	const Vector3 room = Vector3(p_reach, p_reach, p_reach);
	const Vector3i from = Vector3i(((p_point - room) / cell).floor());
	const Vector3i to = Vector3i(((p_point + room) / cell).floor());
	for (int x = from.x; x <= to.x; x++) {
		for (int y = from.y; y <= to.y; y++) {
			for (int z = from.z; z <= to.z; z++) {
				const LocalVector<uint32_t> *list = grid.getptr(Vector3i(x, y, z));
				if (!list) {
					continue;
				}
				for (uint32_t i : *list) {
					const Triangle &triangle = triangles[i];
					if ((p_part != UINT32_MAX && triangle.part != p_part) || triangle.normal.dot(p_normal) < 0.0f) {
						continue;
					}
					const Vector3 a = vertices[triangle.corners[0]].rest;
					const Vector3 e1 = vertices[triangle.corners[1]].rest - a;
					const Vector3 e2 = vertices[triangle.corners[2]].rest - a;
					const Vector3 close = Face3(a, a + e1, a + e2).get_closest_point_to(p_point);
					const float distance = close.distance_squared_to(p_point);
					if (distance < best) {
						best = distance;
						found = true;
						const Vector3 way = close - a;
						const float d11 = e1.dot(e1), d12 = e1.dot(e2), d22 = e2.dot(e2);
						const float w1 = way.dot(e1), w2 = way.dot(e2);
						const float under = d11 * d22 - d12 * d12;
						r_place.triangle = i;
						r_place.b = under > 0.0f ? CLAMP((d22 * w1 - d12 * w2) / under, 0.0f, 1.0f) : 0.0f;
						r_place.c = under > 0.0f ? CLAMP((d11 * w2 - d12 * w1) / under, 0.0f, 1.0f - r_place.b) : 0.0f;
					}
				}
			}
		}
	}
	return found;
}

void MathdotGarmentSurface::scatter(float p_spacing, RandomPCG &p_random, int p_most, LocalVector<Place> &r_places) const {
	r_places.clear();
	if (triangles.is_empty()) {
		return;
	}
	LocalVector<double> sums;
	double area = 0.0;
	for (const Triangle &triangle : triangles) {
		const Vector3 a = vertices[triangle.corners[0]].rest;
		area += (vertices[triangle.corners[1]].rest - a).cross(vertices[triangle.corners[2]].rest - a).length() * 0.5;
		sums.push_back(area);
	}
	const int tries = int(MIN(area / (p_spacing * p_spacing) * 12.0, p_most * 14.0)) + 1;
	HashMap<Vector3i, LocalVector<uint32_t>> taken;
	LocalVector<Vector3> points;
	for (int i = 0; i < tries && int(r_places.size()) < p_most; i++) {
		const double at = p_random.randd() * area;
		uint32_t low = 0, high = sums.size() - 1;
		while (low < high) {
			const uint32_t middle = (low + high) / 2;
			if (sums[middle] < at) {
				low = middle + 1;
			} else {
				high = middle;
			}
		}
		Place place;
		place.triangle = low;
		place.b = p_random.randf();
		place.c = p_random.randf();
		if (place.b + place.c > 1.0f) {
			place.b = 1.0f - place.b;
			place.c = 1.0f - place.c;
		}
		const Vector3 point = get_point(place);
		const Vector3 normal = triangles[low].normal;
		const Vector3i center = Vector3i((point / p_spacing).floor());
		bool free = true;
		for (int n = 0; n < 27 && free; n++) {
			const LocalVector<uint32_t> *list = taken.getptr(center + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
			if (!list) {
				continue;
			}
			for (uint32_t other : *list) {
				if (points[other].distance_squared_to(point) < p_spacing * p_spacing && triangles[r_places[other].triangle].normal.dot(normal) > 0.0f) {
					free = false;
					break;
				}
			}
		}
		if (free) {
			taken[center].push_back(points.size());
			points.push_back(point);
			r_places.push_back(place);
		}
	}
}

template <typename F>
void MathdotPlantGrowth::_around(const HashMap<Vector3i, LocalVector<uint32_t>> &p_grid, const Vector3 &p_point, F p_function) const {
	const Vector3i center = _cell(p_point);
	for (int n = 0; n < 27; n++) {
		const LocalVector<uint32_t> *list = p_grid.getptr(center + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
		if (list) {
			for (uint32_t i : *list) {
				p_function(i);
			}
		}
	}
}

void MathdotPlantGrowth::setup(const MathdotGarmentSurface *p_surface, const Vector3 &p_heart, float p_spacing, int p_roots, uint64_t p_seed) {
	surface = p_surface;
	heart = p_heart;
	step = p_spacing;
	reach = p_spacing * 4.25f;
	random.seed(p_seed);
	spots.clear();
	spot_grid.clear();
	roots.clear();

	LocalVector<MathdotGarmentSurface::Place> places;
	surface->scatter(step * 0.92f, random, most_nodes * 2, places);
	for (const MathdotGarmentSurface::Place &place : places) {
		const MathdotGarmentSurface::Triangle &triangle = surface->triangles[place.triangle];
		float plants = 0.0f;
		Spot spot;
		for (int i = 0; i < 3; i++) {
			const float weight = i == 0 ? 1.0f - place.b - place.c : (i == 1 ? place.b : place.c);
			plants += surface->vertices[triangle.corners[i]].plants * weight;
			spot.flowers += surface->vertices[triangle.corners[i]].flowers * weight;
		}
		if (plants < 0.02f || random.randf() > plants) {
			continue;
		}
		spot.position = surface->get_point(place);
		spot.normal = triangle.normal;
		spot.part = triangle.part;
		spot_grid[_cell(spot.position)].push_back(spots.size());
		spots.push_back(spot);
	}

	// Every part of the garment gets a root, and the others go as far from each other as possible.
	LocalVector<float> far_from;
	far_from.resize(spots.size());
	for (uint32_t i = 0; i < spots.size(); i++) {
		far_from[i] = 100.0f - spots[i].position.distance_to(heart);
	}
	while (!spots.is_empty()) {
		uint32_t best = 0;
		for (uint32_t i = 1; i < spots.size(); i++) {
			best = far_from[i] > far_from[best] ? i : best;
		}
		const bool new_part = far_from[best] > 50.0f;
		if (int(roots.size()) >= p_roots && !new_part) {
			break;
		}
		if (far_from[best] <= 0.0f || roots.size() >= 256) {
			break;
		}
		roots.push_back(best);
		for (uint32_t i = 0; i < spots.size(); i++) {
			if (spots[i].part == spots[best].part) {
				far_from[i] = MIN(far_from[i], spots[i].position.distance_to(spots[best].position));
			}
		}
	}
	restart();
}

void MathdotPlantGrowth::restart() {
	time = 0.0f;
	debt = 0.0f;
	log_debt = 0.0f;
	sap = 1.0f;
	joy = joy_goal;
	guard = guard_goal;
	gloom = gloom_goal;
	average_wilt = 0.0f;
	deepest = 1;
	nodes.clear();
	flowers.clear();
	fallen.clear();
	touches.clear();
	log.clear();
	node_grid.clear();
	for (Spot &spot : spots) {
		spot.nearest = NONE;
		spot.distance = 1e9f;
		spot.tries = 0;
		spot.wound = 0.0f;
	}
	for (uint32_t root : roots) {
		const Spot &spot = spots[root];
		MathdotGarmentSurface::Place place;
		if (surface->find_closest(spot.position, spot.normal, spot.part, reach, place)) {
			Vector3 up = Vector3(0, 1, 0).slide(spot.normal);
			_add_node(spot.position, up.length_squared() > 1e-4f ? up.normalized() : spot.normal.get_any_perpendicular(), place, NONE, spot.flowers);
		}
	}
}

uint32_t MathdotPlantGrowth::_add_node(const Vector3 &p_position, const Vector3 &p_direction, const MathdotGarmentSurface::Place &p_place, uint32_t p_parent, float p_flowers) {
	const MathdotGarmentSurface::Triangle &triangle = surface->triangles[p_place.triangle];
	const uint32_t index = nodes.size();
	Node node;
	node.place = p_place;
	node.position = p_position;
	node.normal = triangle.normal;
	const Vector3 flat = p_direction.slide(triangle.normal);
	node.direction = flat.length_squared() > 1e-8f ? flat.normalized() : triangle.normal.get_any_perpendicular();
	node.side_axis = node.direction.cross(node.normal);
	node.along = get_along(*surface, p_place.triangle, node.direction);
	node.parent = p_parent;
	node.part = triangle.part;
	node.flowers = p_flowers;
	node.seed = random.randf();
	node.heart_distance = p_position.distance_to(heart);
	node.uneven = get_uneven(p_position, node.seed, MIN(node.heart_distance, 1.0f));
	node.born = time;
	node.last_position = Vector3(Math::INF, 0, 0); // Not seen yet.
	if (p_parent != NONE) {
		Node &parent = nodes[p_parent];
		parent.kids++;
		node.depth = parent.depth + 1;
		node.side = -parent.side;
		deepest = MAX(deepest, node.depth);
	}
	nodes.push_back(node);
	node_grid[_cell(p_position)].push_back(index);
	_around(spot_grid, p_position, [&](uint32_t p_spot) {
		Spot &spot = spots[p_spot];
		if (spot.part == node.part && spot.normal.dot(node.normal) > -0.2f) {
			const float distance = spot.position.distance_to(p_position);
			if (distance < spot.distance) {
				spot.distance = distance;
				spot.nearest = index;
			}
		}
	});
	return index;
}

void MathdotPlantGrowth::_run_hold() {
	for (Node &node : nodes) {
		node.hold = node.kids == 0 && time - node.born < 0.8f ? 1.0f : 0.0f;
		node.load = 1.0f;
	}
	for (uint32_t i = nodes.size(); i-- > 0;) {
		const Node &node = nodes[i];
		if (node.parent != NONE) {
			Node &parent = nodes[node.parent];
			parent.hold = MAX(parent.hold, node.hold * TIP_HOLD);
			parent.load += node.load;
		}
	}
}

int MathdotPlantGrowth::grow_step() {
	HashMap<uint32_t, Call> calls;
	for (uint32_t i = 0; i < spots.size(); i++) {
		const Spot &spot = spots[i];
		if (spot.nearest == NONE || spot.distance > reach || spot.distance < step * (1.0f - 0.17f * spot.wound) * 0.92f || spot.tries > 5) {
			continue;
		}
		Call &call = calls[spot.nearest];
		call.pull += (spot.position - nodes[spot.nearest].position) / spot.distance;
		call.wound = MAX(call.wound, spot.wound);
		call.spots.push_back(i);
	}
	int made = 0;
	for (const KeyValue<uint32_t, Call> &entry : calls) {
		const Node node = nodes[entry.key];
		const Call &call = entry.value;
		if (!(node.kids == 0 || node.depth == 0 || (node.kids < 3 && node.hold < WAKE)) || nodes.size() >= most_nodes || sap <= 0.06f) {
			continue;
		}
		const float length = step * (1.0f - 0.17f * call.wound);
		// Shoots swing from side to side while they grow, and lean toward the light.
		Vector3 way = call.pull.normalized() + node.direction * 0.45f - node.side_axis * (Math::sin(node.depth * 0.9f + node.seed) * 0.35f);
		way += (node.side_axis * node.sun.x + node.direction * node.sun.y) * (0.3f * sun_follow);
		MathdotGarmentSurface::Place place;
		bool grew = false;
		// If several spots pull it to where another shoot is already, it goes straight for one of them.
		for (int attempt = 0; attempt < 2 && !grew; attempt++) {
			if (attempt == 1) {
				way = spots[call.spots[random.rand(call.spots.size())]].position - node.position;
			}
			way = way.normalized();
			if (!surface->find_closest(node.position + way * length, node.normal, node.part, length, place)) {
				continue;
			}
			const Vector3 at = surface->get_point(place);
			float close = 1e9f;
			_around(node_grid, at, [&](uint32_t p_other) {
				if (nodes[p_other].part == node.part) {
					close = MIN(close, nodes[p_other].position.distance_to(at));
				}
			});
			if (close <= length * 0.45f) {
				continue;
			}
			float some_flowers = 0.0f;
			float nearest = 1e9f;
			for (uint32_t i : call.spots) {
				const float distance = spots[i].position.distance_squared_to(at);
				if (distance < nearest) {
					nearest = distance;
					some_flowers = spots[i].flowers;
				}
			}
			_add_node(at, at - node.position, place, entry.key, some_flowers);
			made++;
			grew = true;
		}
		if (!grew) {
			for (uint32_t i : call.spots) {
				spots[i].tries++;
			}
		}
	}
	sap = MAX(0.0f, sap - made * NODE_COST);
	_run_hold();
	return made;
}

Vector2 MathdotPlantGrowth::get_heard(float p_heart_distance) const {
	if (log.is_empty()) {
		return Vector2(joy, guard);
	}
	return log[MAX(0, int(log.size()) - 1 - int(p_heart_distance / WAVE_SPEED * 20.0f))];
}

float MathdotPlantGrowth::get_fold(const Vector3 &p_position) const {
	float fold = 0.0f;
	for (const Touch &one : touches) {
		const float distance = one.position.distance_to(p_position);
		const float since = time - one.time - distance / TOUCH_SPEED;
		if (distance < TOUCH_REACH && since > 0.0f) {
			fold = MAX(fold, _smooth(0.0f, 0.18f, since) * (1.0f - _smooth(2.2f, 5.0f, since)) * (1.0f - 0.5f * distance / TOUCH_REACH));
		}
	}
	return fold;
}

float MathdotPlantGrowth::get_coverage() const {
	if (spots.is_empty()) {
		return 0.0f;
	}
	int covered = 0;
	for (const Spot &spot : spots) {
		covered += spot.distance < step * 1.5f ? 1 : 0;
	}
	return float(covered) / spots.size();
}

Vector2 MathdotPlantGrowth::get_along(const MathdotGarmentSurface &p_surface, uint32_t p_triangle, const Vector3 &p_direction) {
	const MathdotGarmentSurface::Triangle &triangle = p_surface.triangles[p_triangle];
	const Vector3 a = p_surface.vertices[triangle.corners[0]].rest;
	const Vector3 e1 = p_surface.vertices[triangle.corners[1]].rest - a;
	const Vector3 e2 = p_surface.vertices[triangle.corners[2]].rest - a;
	const float d11 = e1.dot(e1), d12 = e1.dot(e2), d22 = e2.dot(e2);
	const float w1 = p_direction.dot(e1), w2 = p_direction.dot(e2);
	const float under = d11 * d22 - d12 * d12;
	return under > 0.0f ? Vector2(d22 * w1 - d12 * w2, d11 * w2 - d12 * w1) / under : Vector2(1, 0);
}

void MathdotPlantGrowth::turn_to_sun(Vector3 &r_facing, const Vector3 &p_rest, const Vector3 &p_sun, float p_light, float p_follow, float p_time, float p_delta) {
	// Two pulls, each with the sine of the angle to its goal: the light, and the plant's own sense of being bent.
	const float speed = p_delta / MAX(p_time, 0.001f);
	const int parts = CLAMP(int(Math::ceil(speed * 4.0f * 3.0f)), 1, 32);
	const float part = MIN(speed / parts, 0.25f);
	for (int i = 0; i < parts; i++) {
		Vector3 pull = p_sun * (3.0f * p_light * p_follow) + p_rest;
		r_facing = (r_facing + (pull - r_facing * pull.dot(r_facing)) * part).normalized();
	}
	// The stalk can't bend into the garment.
	const float least = 0.25f;
	if (r_facing.z < least) {
		Vector2 flat = Vector2(r_facing.x, r_facing.y);
		flat = flat.length_squared() > 1e-8f ? flat.normalized() * Math::sqrt(1.0f - least * least) : Vector2(Math::sqrt(1.0f - least * least), 0);
		r_facing = Vector3(flat.x, flat.y, least);
	}
}

void MathdotPlantGrowth::_drop(const Node &p_node, FallenKind p_kind, const Flower *p_flower) {
	if (fallen.size() > 400) {
		return;
	}
	Fallen one;
	one.kind = p_kind;
	one.place = p_node.place;
	one.brown = p_node.brown;
	one.size = p_flower ? p_flower->size : 1.0f;
	one.mood = p_flower ? p_flower->mood : 0.0f;
	fallen.push_back(one);
}

void MathdotPlantGrowth::advance(float p_delta, bool p_growing) {
	time += p_delta;
	guard = _toward(guard, guard_goal, p_delta * (guard_goal > guard ? 3.0f : 0.7f));
	joy = _toward(joy, joy_goal, p_delta * 0.5f);
	gloom = _toward(gloom, gloom_goal, p_delta * 2.0f / MAX(wither_time, 0.1f));
	sap = CLAMP(sap + p_delta * sap_rate, 0.0f, 1.0f);
	log_debt += p_delta;
	while (log_debt > 0.05f) {
		log_debt -= 0.05f;
		log.push_back(Vector2(joy, guard));
	}
	if (log.size() > 400) {
		// The oldest are farther away than anything on a garment.
		const uint32_t extra = log.size() - 200;
		for (uint32_t i = 0; i < 200; i++) {
			log[i] = log[i + extra];
		}
		log.resize(200);
	}
	for (uint32_t i = touches.size(); i-- > 0;) {
		if (time - touches[i].time > 7.0f) {
			touches.remove_at(i);
		}
	}
	debt += (p_growing ? p_delta : 0.0f) * pace * (0.25f + 0.75f * sap) * (1.0f - 0.65f * guard);
	if (debt > 1.0f) {
		debt = MIN(debt - 1.0f, 1.0f);
		grow_step();
	}

	const float older = p_delta * pace / USUAL_PACE;
	float all_wilt = 0.0f;
	for (Node &node : nodes) {
		node.stem = MIN(1.0f, node.stem + older * 0.8f);
		node.grown = MIN(1.0f, node.grown + older * 0.42f);
		node.born -= older - p_delta; // Leaves turn green sooner if everything grows faster.
		node.shock = MAX(0.0f, node.shock - p_delta * 0.13f);
		// The far ends of the shoots go without first.
		const float thirst = CLAMP(_smooth(0.0f, 0.42f, 0.42f - sap * (1.25f - 0.55f * node.depth / deepest) + node.seed * 0.06f) + node.shock, 0.0f, 1.0f);
		node.wilt = get_wither_step(node.wilt, MAX(thirst, get_gloom(node.uneven)), node.seed, p_delta);
		node.brown = get_brown_step(node.wilt, node.brown, node.seed, p_delta);
		all_wilt += node.wilt;
		node.fold = touches.is_empty() ? 0.0f : get_fold(node.position);
		if (node.leaf && node.brown > 0.55f + node.seed * 0.45f) {
			_drop(node, FALLEN_LEAF);
			node.leaf = false;
			node.grown = 0.0f;
		} else if (!node.leaf && node.wilt < 0.3f) {
			node.leaf = true;
			node.grown = 0.0f;
			node.brown = 0.0f;
			node.born = time;
		}
	}
	average_wilt = nodes.is_empty() ? gloom : all_wilt / nodes.size();
	_grow_flowers(p_delta);
}

float MathdotPlantGrowth::get_uneven(const Vector3 &p_position, float p_seed, float p_far_out) {
	const Vector3 at = p_position * 11.0f;
	const float patch = 0.5f + 0.5f * Math::sin(at.x + 1.7f * Math::sin(at.y * 0.7f + 2.0f)) * Math::cos(at.y * 0.9f + 1.3f * Math::sin(at.z + 0.6f));
	return CLAMP(0.42f * patch + 0.3f * p_seed + 0.28f * p_far_out, 0.0f, 1.0f);
}

float MathdotPlantGrowth::get_gloom(float p_uneven) const {
	return _smooth(0.0f, 1.0f, gloom * 1.6f - p_uneven * 0.75f);
}

float MathdotPlantGrowth::get_wither_step(float p_from, float p_to, float p_seed, float p_delta) const {
	const float own = 0.5f + Math::fposmod(p_seed * 23.7f, 1.0f);
	return _toward(p_from, p_to, p_delta * own * (p_to > p_from ? 2.0f : 2.6f) / MAX(wither_time, 0.1f));
}

float MathdotPlantGrowth::get_brown_step(float p_wilt, float p_brown, float p_seed, float p_delta) const {
	// Leaves that stay darken only so far. The others go on until they fall.
	const float most = is_staying(p_seed) ? 0.5f : 1.0f;
	const float brown = p_brown + p_delta * (p_wilt > 0.75f ? 1.6f : -2.0f) / MAX(wither_time, 0.1f);
	return CLAMP(brown, 0.0f, MAX(most, p_brown > most ? p_brown - p_delta * 0.1f : 0.0f));
}

void MathdotPlantGrowth::_grow_flowers(float p_delta) {
	// A bud needs an old enough shoot, room, and a wearer who isn't bitter.
	for (int k = 0; k < 10 && flowers.size() < most_flowers && !nodes.is_empty(); k++) {
		const uint32_t index = random.rand(nodes.size());
		Node &node = nodes[index];
		const Vector2 heard = get_heard(node.heart_distance);
		const float likely = CLAMP(node.flowers * flower_amount, 0.0f, 1.0f);
		if (node.flower != NONE || node.grown < 0.7f || node.wilt > 0.3f || heard.y > 0.3f || heard.x < -0.45f || random.randf() >= likely) {
			continue;
		}
		const float gap = Math::lerp(4.2f, 1.3f, likely) * flower_size;
		bool room = true;
		for (const Flower &flower : flowers) {
			if (nodes[flower.node].part == node.part && nodes[flower.node].position.distance_to(node.position) < gap) {
				room = false;
				break;
			}
		}
		if (!room) {
			continue;
		}
		Flower flower;
		flower.node = index;
		flower.life = flower_life * (0.7f + 0.8f * random.randf());
		flower.mood = heard.x;
		flower.seed = random.randf();
		flower.petals = petals > 0 ? petals : (random.randf() < 0.35f ? 21 : 13);
		flower.size = flower_size * Math::lerp(0.8f, 1.25f, random.randf());
		node.flower = flowers.size();
		flowers.push_back(flower);
	}
	bool any_gone = false;
	for (Flower &flower : flowers) {
		const Node &node = nodes[flower.node];
		const Vector2 heard = get_heard(node.heart_distance);
		flower.grown = MIN(1.0f, flower.grown + p_delta * pace / USUAL_PACE * 0.3f * (1.0f - flower.wilt));
		const float want = CLAMP(0.72f + heard.x * 0.5f - heard.y * 0.95f - node.fold * 0.7f, 0.0f, 1.0f) * _smooth(0.55f, 1.0f, flower.grown) * (1.0f - flower.wilt * 0.6f);
		flower.open = _toward(flower.open, want, p_delta * (want < flower.open ? 1.5f : 0.45f));
		flower.wilt = _toward(flower.wilt, MAX(node.wilt, MAX(heard.x < -0.3f ? 0.55f : 0.0f, flower.lost > 0.0f ? 0.8f : 0.0f)), p_delta * (flower.lost > 0.0f || heard.x < -0.3f ? 0.35f : 3.0f / MAX(wither_time, 0.1f)));
		flower.age += p_delta * (flower.open > 0.3f ? 1.0f : 0.2f) * (node.wilt > 0.3f && is_staying(node.seed) ? 0.0f : (heard.x < -0.3f || node.wilt > 0.6f ? 2.0f : 1.0f));
		if (flower.age > flower.life) {
			const int before = int(flower.lost * flower.petals);
			flower.lost = MIN(1.0f, flower.lost + p_delta * 0.3f);
			for (int i = before; i < int(flower.lost * flower.petals); i++) {
				_drop(node, FALLEN_PETAL, &flower);
			}
			if (flower.lost >= 1.0f) {
				flower.hip += p_delta / 9.0f;
			}
		}
		flower.gone = flower.gone || flower.hip > 1.0f;
		any_gone = any_gone || flower.gone;
	}
	if (any_gone) {
		uint32_t kept = 0;
		for (uint32_t i = 0; i < flowers.size(); i++) {
			if (flowers[i].gone) {
				nodes[flowers[i].node].flower = NONE;
			} else {
				nodes[flowers[i].node].flower = kept;
				flowers[kept++] = flowers[i];
			}
		}
		flowers.resize(kept);
	}
}

void MathdotPlantGrowth::touch(const Vector3 &p_position) {
	Touch one;
	one.position = p_position;
	one.time = time;
	if (touches.size() >= 16) {
		touches.remove_at(0);
	}
	touches.push_back(one);
}

int MathdotPlantGrowth::cut(const Vector3 &p_position, float p_radius) {
	int count = 0;
	for (Node &node : nodes) {
		if (node.position.distance_to(p_position) < p_radius) {
			node.dead = true;
			count++;
			if (node.leaf) {
				_drop(node, FALLEN_LEAF);
			}
			if (node.flower != NONE) {
				for (int i = 0; i < 6; i++) {
					_drop(node, FALLEN_PETAL, &flowers[node.flower]);
				}
			}
		}
	}
	if (count == 0) {
		return 0;
	}
	sap = MAX(0.0f, sap - 0.035f);
	_remove_dead();
	for (Spot &spot : spots) {
		const float distance = spot.position.distance_to(p_position);
		if (distance < p_radius + step * 2.0f) {
			spot.tries = 0;
			if (distance < p_radius) {
				spot.wound = MIN(2.0f, spot.wound + 1.0f); // It comes back thicker.
			}
		}
	}
	return count;
}

void MathdotPlantGrowth::_remove_dead() {
	LocalVector<uint32_t> new_index;
	new_index.resize(nodes.size());
	uint32_t kept = 0;
	for (uint32_t i = 0; i < nodes.size(); i++) {
		new_index[i] = nodes[i].dead ? NONE : kept++;
	}
	LocalVector<int> limp; // How far each is behind the cut, or -1.
	limp.resize(kept);
	for (uint32_t i = 0; i < nodes.size(); i++) {
		if (new_index[i] == NONE) {
			continue;
		}
		Node node = nodes[i];
		const uint32_t to = new_index[i];
		limp[to] = -1;
		node.kids = 0;
		if (node.parent != NONE) {
			node.parent = new_index[node.parent];
			// What was cut off its root hangs limp, and then takes root where it lies.
			limp[to] = node.parent == NONE ? 0 : (limp[node.parent] >= 0 ? limp[node.parent] + 1 : -1);
			if (node.parent != NONE) {
				nodes[node.parent].kids++;
			}
		}
		if (limp[to] >= 0) {
			node.shock = MAX(node.shock, 0.85f - 0.03f * limp[to]);
		}
		nodes[to] = node;
	}
	nodes.resize(kept);

	uint32_t kept_flowers = 0;
	for (uint32_t i = 0; i < flowers.size(); i++) {
		const uint32_t node = new_index[flowers[i].node];
		if (node != NONE) {
			flowers[i].node = node;
			nodes[node].flower = kept_flowers;
			flowers[kept_flowers++] = flowers[i];
		}
	}
	flowers.resize(kept_flowers);

	node_grid.clear();
	for (uint32_t i = 0; i < nodes.size(); i++) {
		node_grid[_cell(nodes[i].position)].push_back(i);
	}
	for (Spot &spot : spots) {
		if (spot.nearest == NONE) {
			continue;
		}
		spot.nearest = new_index[spot.nearest];
		if (spot.nearest == NONE) {
			spot.distance = 1e9f;
			_around(node_grid, spot.position, [&](uint32_t p_node) {
				const float distance = nodes[p_node].position.distance_to(spot.position);
				if (nodes[p_node].part == spot.part && nodes[p_node].normal.dot(spot.normal) > -0.2f && distance < spot.distance) {
					spot.distance = distance;
					spot.nearest = p_node;
				}
			});
		}
	}
	_run_hold();
}
