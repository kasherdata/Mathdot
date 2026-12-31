/**************************************************************************/
/*  mathdot_cloth_solver.h                                                */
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

#pragma once

#include "core/math/vector3.h"
#include "core/math/vector3i.h"
#include "core/templates/local_vector.h"

#if !defined(REAL_T_IS_DOUBLE) && (defined(__SSE2__) || defined(_M_X64))
#define MATHDOT_CLOTH_SSE
#include <emmintrin.h>
#endif

// Moves the points of a piece of cloth. It knows nothing about scenes or meshes:
// MathdotCloth3D tells it where the animation wants each point to be.
// How it works and where it comes from: mathdot/research/cloth/README.md.
struct MathdotClothSolver {
	struct Link {
		uint32_t a = 0;
		uint32_t b = 0;
		float length = 0.0f;
		float give = 0.0f; // Compliance: 0 doesn't stretch at all.
	};

	struct Capsule {
		Vector3 from[2]; // Its two ends in the last frame,
		Vector3 to[2]; // and in this one.
		float radius[2] = {}; // At its two ends.
		Vector3 now; // Its first end in this substep,
		Vector3 axis; // the way to the other one,
		float scale = 0.0f; // and one over its square.
	};

	// Two pieces of cloth over each other, for example a cape over a robe.
	struct Layer {
		uint32_t base = 0; // The island whose triangles tell the way out,
		uint32_t other = 0; // and the one that stays on that side of it.
		float side = 1.0f; // 1 in front of the triangles, -1 behind them.
		float facing = 1.0f; // 1 if both have their front on the same side, else -1.
		float base_moves = 0.5f; // Its share when they are pushed apart.
	};

	// One entry for each point.
	LocalVector<Vector3> position;
	LocalVector<Vector3> previous;
	LocalVector<Vector3> target_from; // Where the animation had the point in the last frame,
	LocalVector<Vector3> target; // and where it has it in this one.
	LocalVector<float> reach; // How far it may get away from there, 0 for points that don't move by themselves.
	LocalVector<Vector3> push; // From the wind.

	LocalVector<Link> links;
	LocalVector<Link> bends; // Soft, against folding.
	LocalVector<uint32_t> triangles;

	// The way along the cloth to the nearest point that is held. It keeps long cloth from stretching.
	LocalVector<uint32_t> held_by;
	LocalVector<float> held_length;

	LocalVector<Capsule> capsules;
	LocalVector<float> room; // For each capsule and point, how far out it may be pushed at most. 0 is not at all.

	LocalVector<uint32_t> island; // For each point, a number that is the same for all that hang together.
	LocalVector<Layer> layers;
	float layer_distance = 0.01f;
	float layer_search = 0.12f;
	float layer_edge = 0.05f; // How far beside the last point of the base still counts as over it.

	Vector3 gravity = Vector3(0, -9.8, 0);
	Vector3 wind;
	float wind_grip = 1.0f; // How much the cloth is moved by air, per second.
	float follow = 10.0f; // How strongly it is drawn to where the animation wants it, per second squared.
	float damping = 0.5f; // Part of the speed that is lost per second.
	float friction = 0.3f;
	int substeps = 5;

	_FORCE_INLINE_ bool is_held(uint32_t p_point) const { return reach[p_point] <= 0.0f; }

	void reset() {
		for (uint32_t i = 0; i < position.size(); i++) {
			position[i] = target[i];
			previous[i] = target[i];
			target_from[i] = target[i];
		}
	}

	// Where the animation wants it, and as fast. For cloth that nobody sees.
	void go_along(float p_delta) {
		const uint32_t count = position.size();
		if (weight.size() != count) {
			_prepare();
		}
		for (uint32_t i = 0; i < count; i++) {
			const Vector3 way = target[i] - target_from[i];
			position[i] = target[i];
			previous[i] = target[i] - way / substeps;
			last_speed[i] = way;
			target_from[i] = target[i];
		}
		if (p_delta > 0.0f) {
			last_h = p_delta / substeps;
		}
		_end_capsules();
	}

	// The farthest that any point went in the last frame.
	float get_fastest() const {
		float most = 0.0f;
		for (const Vector3 &speed : last_speed) {
			most = MAX(most, speed.length_squared());
		}
		return Math::sqrt(most);
	}

	void add_wind(float p_delta) {
		for (Vector3 &p : push) {
			p = Vector3();
		}
		if (wind_grip <= 0.0f) {
			return;
		}
		// Air pushes against the broad side of cloth, and slides along it.
		const float share = 1.0f / (1.0f + wind_grip * p_delta);
		const float inv_delta = 1.0f / p_delta;
		for (uint32_t i = 0; i + 2 < triangles.size(); i += 3) {
			const uint32_t a = triangles[i], b = triangles[i + 1], c = triangles[i + 2];
			if (is_held(a) && is_held(b) && is_held(c)) {
				continue;
			}
			const Vector3 normal = (position[b] - position[a]).cross(position[c] - position[a]).normalized();
			const Vector3 speed = (last_speed[a] + last_speed[b] + last_speed[c]) * (inv_delta / 3.0f);
			const Vector3 force = normal * (normal.dot(wind - speed) * wind_grip * share);
			push[a] += force * weight[a];
			push[b] += force * weight[b];
			push[c] += force * weight[c];
		}
	}

	void step(float p_delta) {
		const uint32_t count = position.size();
		if (count == 0 || p_delta <= 0.0f) {
			return;
		}
		if (weight.size() != count) {
			_prepare();
		}
		_find_contacts();
		_find_touches(p_delta);
		add_wind(p_delta);
		for (uint32_t i = 0; i < count; i++) {
			last_speed[i] = position[i];
		}

		const float h = p_delta / substeps;
		const float keep = 1.0f / (1.0f + damping * h);
		const float inv_h2 = 1.0f / (h * h);

		for (int s = 0; s < substeps; s++) {
			const float t = float(s + 1) / substeps;

			for (uint32_t i = 0; i < count; i++) {
				if (is_held(i)) {
					previous[i] = position[i];
					position[i] = target_from[i].lerp(target[i], t);
					continue;
				}
				// The speed is kept as the distance of one substep, for the length of the last one.
				const Vector3 move = (position[i] - previous[i]) * (keep * h / last_h);
				previous[i] = position[i];
				const Vector3 home = target_from[i].lerp(target[i], t);
				position[i] += move + (gravity + push[i] + (home - position[i]) * follow) * (h * h);
			}
			last_h = h;

			// Once there and once back. One way alone isn't the same in both directions,
			// and what it leaves over turns into speed that grows and tears the cloth.
			for (uint32_t i = 0; i < count; i++) {
				at[i].x = position[i].x;
				at[i].y = position[i].y;
				at[i].z = position[i].z;
			}
			for (uint32_t i = 0; i < link_fours.size(); i++) {
				_pull(link_fours[i], inv_h2);
			}
			for (const Four &four : bend_fours) {
				_pull(four, inv_h2);
			}
			for (uint32_t i = link_fours.size(); i > 0; i--) {
				_pull(link_fours[i - 1], inv_h2);
			}
			for (uint32_t i = 0; i < count; i++) {
				position[i] = Vector3(at[i].x, at[i].y, at[i].z);
			}

			for (const Contact &contact : contacts) {
				const float distance = (position[contact.other] - position[contact.base]).dot(contact.out);
				if (distance >= layer_distance) {
					continue;
				}
				// They stop coming closer. What is left is worked off slowly, and doesn't turn into speed.
				const float before = (previous[contact.other] - previous[contact.base]).dot(contact.out);
				const float stop = CLAMP(before - distance, 0.0f, layer_distance - distance);
				const float rest = MIN(layer_distance - distance - stop, 0.004f);
				const Vector3 way_other = contact.out * contact.other_moves;
				const Vector3 way_base = contact.out * contact.base_moves;
				position[contact.other] += way_other * (stop + rest);
				previous[contact.other] += way_other * rest;
				position[contact.base] -= way_base * (stop + rest);
				previous[contact.base] -= way_base * rest;
			}

			for (uint32_t i = 0; i < count; i++) {
				if (is_held(i)) {
					continue;
				}
				Vector3 &p = position[i];

				if (held_by[i] != UINT32_MAX) {
					const Vector3 &from = position[held_by[i]];
					const Vector3 way = p - from;
					const float length2 = way.length_squared();
					if (length2 > held_length[i] * held_length[i]) {
						p = from + way * (held_length[i] / Math::sqrt(length2));
					}
				}

				const Vector3 home = target_from[i].lerp(target[i], t);
				const Vector3 away = p - home;
				const float away2 = away.length_squared();
				if (away2 > reach[i] * reach[i]) {
					p = home + away * (reach[i] / Math::sqrt(away2));
				}
			}

			for (Capsule &capsule : capsules) {
				capsule.now = capsule.from[0].lerp(capsule.to[0], t);
				capsule.axis = capsule.from[1].lerp(capsule.to[1], t) - capsule.now;
				capsule.scale = 1.0f / MAX(capsule.axis.length_squared(), 1e-9f);
			}
			for (const Touch &touch : touches) {
				const Capsule &capsule = capsules[touch.capsule];
				Vector3 &p = position[touch.point];
				const Vector3 from = p - capsule.now;
				const float along = CLAMP(from.dot(capsule.axis) * capsule.scale, 0.0f, 1.0f);
				const Vector3 out = from - capsule.axis * along;
				const float distance2 = out.length_squared();
				const float radius = MIN(Math::lerp(capsule.radius[0], capsule.radius[1], along), touch.most);
				if (distance2 >= radius * radius || distance2 < 1e-12f) {
					continue;
				}
				const float distance = Math::sqrt(distance2);
				const Vector3 normal = out / distance;
				p += normal * (radius - distance);

				// Cloth that rests on a body moves along with it.
				const Vector3 carried = (capsule.to[0] - capsule.from[0]).lerp(capsule.to[1] - capsule.from[1], along) / substeps;
				const Vector3 slide = p - previous[touch.point] - carried;
				previous[touch.point] += (slide - normal * slide.dot(normal)) * friction;
			}
		}

		for (uint32_t i = 0; i < count; i++) {
			last_speed[i] = position[i] - last_speed[i];
			target_from[i] = target[i];
		}
		_end_capsules();
	}

private:
	void _end_capsules() {
		for (Capsule &capsule : capsules) {
			capsule.from[0] = capsule.to[0];
			capsule.from[1] = capsule.to[1];
		}
	}

	struct Contact {
		uint32_t base = 0;
		uint32_t other = 0;
		float base_moves = 0.0f;
		float other_moves = 0.0f;
		Vector3 out;
	};
	struct Touch {
		uint32_t point = 0;
		uint32_t capsule = 0;
		float most = 0.0f;
	};
	LocalVector<Contact> contacts;
	LocalVector<Touch> touches;
	LocalVector<Vector3> normals;
	LocalVector<uint32_t> nearest; // For each layer and point, the nearest point of the base in the last frame.
	LocalVector<uint32_t> beside; // The points that each one is linked to,
	LocalVector<uint32_t> beside_first; // and where they start.
	uint32_t contact_turn = 0;
	LocalVector<uint32_t> cell_first; // The points of a layer by where they are: the first in each cell,
	LocalVector<uint32_t> cell_next; // and the one after each.

	LocalVector<float> weight; // One over the triangles at each point.
	LocalVector<Vector3> last_speed; // Way of the last frame.
	LocalVector<float> last_length; // How far it may go in this one.
	float last_h = 1.0f / 480.0f;

	// Four links that have no point in common, to pull them all at once.
	struct Four {
		uint32_t a[4];
		uint32_t b[4];
		float length[4];
		float give[4];
	};
	struct alignas(16) At {
		float x = 0.0f;
		float y = 0.0f;
		float z = 0.0f;
		float moves = 0.0f; // 0 if it is held, else 1.
	};
	LocalVector<Four> link_fours;
	LocalVector<Four> bend_fours;
	LocalVector<At> at; // The points while the links are pulled, and four more for empty places.

	// Takes a few hundred links at a time, and sorts them so that those of one group have no point in
	// common. A processor that works on several fours at once then doesn't have to wait for one of them to
	// do the next. Sorting all of them at once would be faster still, but a pull would then only reach
	// a few points on in each turn, and the cloth would stretch.
	void _make_fours(const LocalVector<Link> &p_links, LocalVector<Four> &r_fours) {
		const uint32_t count = position.size();
		r_fours.clear();
		LocalVector<uint64_t> used; // For each point, the groups that it is in.
		used.resize(count);
		for (uint64_t &u : used) {
			u = 0;
		}
		LocalVector<uint32_t> filled; // For each group, how many are in its last four.
		LocalVector<LocalVector<Four>> groups;
		const uint32_t at_once = 48;
		auto finish = [&]() {
			for (const LocalVector<Four> &group : groups) {
				for (const Four &four : group) {
					r_fours.push_back(four);
				}
			}
			groups.clear();
			filled.clear();
			for (uint64_t &u : used) {
				u = 0;
			}
		};
		for (uint32_t i = 0; i < p_links.size(); i++) {
			const Link &link = p_links[i];
			if (i % at_once == 0) {
				finish();
			}
			const uint64_t both = used[link.a] | used[link.b];
			uint32_t group = 0;
			while (group < 63 && (both >> group) & 1) {
				group++;
			}
			if (group < 63) {
				used[link.a] |= uint64_t(1) << group;
				used[link.b] |= uint64_t(1) << group;
			}
			while (group >= groups.size()) {
				groups.push_back(LocalVector<Four>());
				filled.push_back(4);
			}
			// More than that at one point: the last group has one link in each four.
			if (filled[group] == 4 || group == 63) {
				Four four;
				for (uint32_t k = 0; k < 4; k++) {
					four.a[k] = count + k;
					four.b[k] = count + k;
					four.length[k] = 0.0f;
					four.give[k] = 0.0f;
				}
				groups[group].push_back(four);
				filled[group] = 0;
			}
			Four &four = groups[group][groups[group].size() - 1];
			const uint32_t k = filled[group]++;
			four.a[k] = link.a;
			four.b[k] = link.b;
			four.length[k] = link.length;
			four.give[k] = link.give;
		}
		finish();
	}

	_FORCE_INLINE_ void _pull(const Four &p_four, float p_inv_h2) {
#ifdef MATHDOT_CLOTH_SSE
		__m128 a0 = _mm_load_ps(&at[p_four.a[0]].x), a1 = _mm_load_ps(&at[p_four.a[1]].x), a2 = _mm_load_ps(&at[p_four.a[2]].x), a3 = _mm_load_ps(&at[p_four.a[3]].x);
		__m128 b0 = _mm_load_ps(&at[p_four.b[0]].x), b1 = _mm_load_ps(&at[p_four.b[1]].x), b2 = _mm_load_ps(&at[p_four.b[2]].x), b3 = _mm_load_ps(&at[p_four.b[3]].x);
		_MM_TRANSPOSE4_PS(a0, a1, a2, a3);
		_MM_TRANSPOSE4_PS(b0, b1, b2, b3);
		const __m128 x = _mm_sub_ps(b0, a0), y = _mm_sub_ps(b1, a1), z = _mm_sub_ps(b2, a2);
		const __m128 length = _mm_sqrt_ps(_mm_add_ps(_mm_add_ps(_mm_mul_ps(x, x), _mm_mul_ps(y, y)), _mm_mul_ps(z, z)));
		const __m128 share = _mm_add_ps(_mm_add_ps(a3, b3), _mm_mul_ps(_mm_loadu_ps(p_four.give), _mm_set1_ps(p_inv_h2)));
		const __m128 below = _mm_add_ps(_mm_mul_ps(length, share), _mm_set1_ps(1e-12f)); // Never 0.
		const __m128 correction = _mm_div_ps(_mm_sub_ps(length, _mm_loadu_ps(p_four.length)), below);
		const __m128 for_a = _mm_mul_ps(correction, a3), for_b = _mm_mul_ps(correction, b3);
		a0 = _mm_add_ps(a0, _mm_mul_ps(x, for_a));
		a1 = _mm_add_ps(a1, _mm_mul_ps(y, for_a));
		a2 = _mm_add_ps(a2, _mm_mul_ps(z, for_a));
		b0 = _mm_sub_ps(b0, _mm_mul_ps(x, for_b));
		b1 = _mm_sub_ps(b1, _mm_mul_ps(y, for_b));
		b2 = _mm_sub_ps(b2, _mm_mul_ps(z, for_b));
		_MM_TRANSPOSE4_PS(a0, a1, a2, a3);
		_MM_TRANSPOSE4_PS(b0, b1, b2, b3);
		_mm_store_ps(&at[p_four.a[0]].x, a0);
		_mm_store_ps(&at[p_four.a[1]].x, a1);
		_mm_store_ps(&at[p_four.a[2]].x, a2);
		_mm_store_ps(&at[p_four.a[3]].x, a3);
		_mm_store_ps(&at[p_four.b[0]].x, b0);
		_mm_store_ps(&at[p_four.b[1]].x, b1);
		_mm_store_ps(&at[p_four.b[2]].x, b2);
		_mm_store_ps(&at[p_four.b[3]].x, b3);
#else
		for (int k = 0; k < 4; k++) {
			At &a = at[p_four.a[k]];
			At &b = at[p_four.b[k]];
			const float x = b.x - a.x, y = b.y - a.y, z = b.z - a.z;
			const float length = Math::sqrt(x * x + y * y + z * z);
			const float correction = (length - p_four.length[k]) / (length * (a.moves + b.moves + p_four.give[k] * p_inv_h2) + 1e-12f);
			const float for_a = correction * a.moves, for_b = correction * b.moves;
			a.x += x * for_a;
			a.y += y * for_a;
			a.z += z * for_a;
			b.x -= x * for_b;
			b.y -= y * for_b;
			b.z -= z * for_b;
		}
#endif
	}

	// Which points could reach which capsules in this frame.
	void _find_touches(float p_delta) {
		touches.clear();
		for (uint32_t i = 0; i < position.size(); i++) {
			last_length[i] = last_speed[i].length() * 1.5f + 5.0f * p_delta * p_delta;
		}
		for (uint32_t j = 0; j < capsules.size(); j++) {
			const Capsule &capsule = capsules[j];
			const Vector3 a = (capsule.from[0] + capsule.to[0]) * 0.5f;
			const Vector3 axis = (capsule.from[1] + capsule.to[1]) * 0.5f - a;
			const float scale = 1.0f / MAX(axis.length_squared(), 1e-9f);
			const float way = 0.5f * MAX(capsule.from[0].distance_to(capsule.to[0]), capsule.from[1].distance_to(capsule.to[1]));
			const float near_radius = MAX(capsule.radius[0], capsule.radius[1]) + way + 0.03f;
			const uint32_t count = position.size();
			for (uint32_t i = 0; i < count; i++) {
				const float most = room[j * position.size() + i];
				if (most <= 0.0f || is_held(i)) {
					continue;
				}
				const Vector3 from = position[i] - a;
				const Vector3 out = from - axis * CLAMP(from.dot(axis) * scale, 0.0f, 1.0f);
				const float reach_now = near_radius + last_length[i];
				if (out.length_squared() < reach_now * reach_now) {
					Touch touch;
					touch.point = i;
					touch.capsule = j;
					touch.most = most;
					touches.push_back(touch);
				}
			}
		}
	}

	static _FORCE_INLINE_ uint32_t _cell(const Vector3i &p_cell) {
		return (uint32_t(p_cell.x) * 73856093u ^ uint32_t(p_cell.y) * 19349663u ^ uint32_t(p_cell.z) * 83492791u) & 1023u;
	}

	// For each point of a layer, the nearest one of its base, and which way is out there.
	void _find_contacts() {
		contacts.clear();
		if (layers.is_empty()) {
			return;
		}
		normals.resize(position.size());
		cell_next.resize(position.size());
		cell_first.resize(1024);
		for (Vector3 &n : normals) {
			n = Vector3();
		}
		for (uint32_t i = 0; i + 2 < triangles.size(); i += 3) {
			const uint32_t a = triangles[i], b = triangles[i + 1], c = triangles[i + 2];
			const Vector3 normal = (position[c] - position[a]).cross(position[b] - position[a]);
			normals[a] += normal;
			normals[b] += normal;
			normals[c] += normal;
		}
		// Most points stay near the same one, so it is enough to look around that. In each frame, some
		// look everywhere again.
		const uint32_t turns = 8;
		contact_turn = (contact_turn + 1) % turns;
		const bool all = nearest.size() != layers.size() * position.size();
		if (all) {
			nearest.resize(layers.size() * position.size());
		}
		for (uint32_t l = 0; l < layers.size(); l++) {
			const Layer &layer = layers[l];
			for (uint32_t &first : cell_first) {
				first = UINT32_MAX;
			}
			for (uint32_t i = 0; i < position.size(); i++) {
				if (island[i] == layer.base) {
					uint32_t &first = cell_first[_cell(Vector3i((position[i] / layer_search).floor()))];
					cell_next[i] = first;
					first = i;
				}
			}
			for (uint32_t i = 0; i < position.size(); i++) {
				if (island[i] != layer.other) {
					continue;
				}
				uint32_t &best = nearest[l * position.size() + i];
				float best_distance = layer_search * layer_search;
				auto look = [&](uint32_t p_candidate) {
					const float distance = position[i].distance_squared_to(position[p_candidate]);
					// A thin robe has its far side close by too.
					if (distance < best_distance && normals[i].dot(normals[p_candidate]) * layer.facing > 0.0f) {
						best_distance = distance;
						best = p_candidate;
						return true;
					}
					return false;
				};
				if (all || i % turns == contact_turn) {
					best = UINT32_MAX;
					const Vector3i cell = Vector3i((position[i] / layer_search).floor());
					for (int n = 0; n < 27; n++) {
						for (uint32_t candidate = cell_first[_cell(cell + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1))]; candidate != UINT32_MAX; candidate = cell_next[candidate]) {
							look(candidate);
						}
					}
				} else if (best != UINT32_MAX) {
					const uint32_t before = best;
					best = UINT32_MAX;
					look(before);
					uint32_t from = before;
					for (int steps = 0; steps < 8; steps++) {
						bool nearer = false;
						for (uint32_t k = beside_first[from]; k < beside_first[from + 1]; k++) {
							nearer = look(beside[k]) || nearer;
						}
						if (!nearer) {
							break;
						}
						from = best;
					}
				}
				if (best == UINT32_MAX || (is_held(i) && is_held(best))) {
					continue;
				}
				Contact contact;
				contact.base = best;
				contact.other = i;
				const float base_moves = is_held(best) ? 0.0f : layer.base_moves;
				const float other_moves = is_held(i) ? 0.0f : 1.0f - layer.base_moves;
				contact.base_moves = base_moves / (base_moves + other_moves);
				contact.other_moves = other_moves / (base_moves + other_moves);
				contact.out = normals[best].normalized() * layer.side;
				// Next to its edge and not over it.
				const Vector3 from = position[i] - position[best];
				if ((from - contact.out * from.dot(contact.out)).length_squared() > layer_edge * layer_edge) {
					continue;
				}
				contacts.push_back(contact);
			}
		}
	}

	void _prepare() {
		const uint32_t count = position.size();
		weight.resize(count);
		last_speed.resize(count);
		push.resize(count);
		last_length.resize(count);
		for (uint32_t i = 0; i < count; i++) {
			weight[i] = 0.0f;
			last_speed[i] = Vector3();
			push[i] = Vector3();
		}
		for (uint32_t i : triangles) {
			weight[i] += 1.0f;
		}
		for (float &w : weight) {
			w = w > 0.0f ? 1.0f / w : 0.0f;
		}
		nearest.clear();
		beside_first.resize(count + 1);
		for (uint32_t &first : beside_first) {
			first = 0;
		}
		for (const Link &link : links) {
			beside_first[link.a]++;
			beside_first[link.b]++;
		}
		uint32_t sum = 0;
		for (uint32_t &first : beside_first) {
			sum += first;
			first = sum;
		}
		beside.resize(sum);
		for (const Link &link : links) {
			beside[--beside_first[link.a]] = link.b;
			beside[--beside_first[link.b]] = link.a;
		}
		_make_fours(links, link_fours);
		_make_fours(bends, bend_fours);
		at.resize(count + 4);
		for (uint32_t i = 0; i < count + 4; i++) {
			at[i] = At();
			at[i].moves = i < count && !is_held(i) ? 1.0f : 0.0f;
		}
	}
};
