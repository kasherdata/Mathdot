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
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"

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
	LocalVector<float> room; // For each point and capsule, how far out it may be pushed at most. 0 is not at all.

	LocalVector<uint32_t> island; // For each point, a number that is the same for all that hang together.
	LocalVector<Layer> layers;
	float layer_distance = 0.01f;
	float layer_search = 0.12f;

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
			for (uint32_t i = 0; i < links.size(); i++) {
				_pull(links[i], inv_h2);
			}
			for (const Link &link : bends) {
				_pull(link, inv_h2);
			}
			for (uint32_t i = links.size(); i > 0; i--) {
				_pull(links[i - 1], inv_h2);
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
		for (Capsule &capsule : capsules) {
			capsule.from[0] = capsule.to[0];
			capsule.from[1] = capsule.to[1];
		}
	}

private:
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
	HashMap<Vector3i, LocalVector<uint32_t>> cells;

	LocalVector<float> weight; // One over the triangles at each point.
	LocalVector<Vector3> last_speed; // Way of the last frame.
	float last_h = 1.0f / 480.0f;

	_FORCE_INLINE_ void _pull(const Link &p_link, float p_inv_h2) {
		const float wa = is_held(p_link.a) ? 0.0f : 1.0f;
		const float wb = is_held(p_link.b) ? 0.0f : 1.0f;
		const Vector3 way = position[p_link.b] - position[p_link.a];
		const float length = way.length();
		if (length < 1e-7f) {
			return;
		}
		const float correction = (length - p_link.length) / (length * (wa + wb + p_link.give * p_inv_h2));
		position[p_link.a] += way * (correction * wa);
		position[p_link.b] -= way * (correction * wb);
	}

	// Which points could reach which capsules in this frame.
	void _find_touches(float p_delta) {
		touches.clear();
		for (uint32_t j = 0; j < capsules.size(); j++) {
			const Capsule &capsule = capsules[j];
			const Vector3 a = (capsule.from[0] + capsule.to[0]) * 0.5f;
			const Vector3 axis = (capsule.from[1] + capsule.to[1]) * 0.5f - a;
			const float scale = 1.0f / MAX(axis.length_squared(), 1e-9f);
			const float way = 0.5f * MAX(capsule.from[0].distance_to(capsule.to[0]), capsule.from[1].distance_to(capsule.to[1]));
			const float near_radius = MAX(capsule.radius[0], capsule.radius[1]) + way + 0.03f;
			for (uint32_t i = 0; i < position.size(); i++) {
				const float most = room[i * capsules.size() + j];
				if (most <= 0.0f || is_held(i)) {
					continue;
				}
				const Vector3 from = position[i] - a;
				const Vector3 out = from - axis * CLAMP(from.dot(axis) * scale, 0.0f, 1.0f);
				const float reach_now = near_radius + last_speed[i].length() * 1.5f + 5.0f * p_delta * p_delta;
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

	// For each point of a layer, the nearest one of its base, and which way is out there.
	void _find_contacts() {
		contacts.clear();
		if (layers.is_empty()) {
			return;
		}
		normals.resize(position.size());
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
		for (const Layer &layer : layers) {
			cells.clear();
			for (uint32_t i = 0; i < position.size(); i++) {
				if (island[i] == layer.base) {
					cells[Vector3i((position[i] / layer_search).floor())].push_back(i);
				}
			}
			for (uint32_t i = 0; i < position.size(); i++) {
				if (island[i] != layer.other) {
					continue;
				}
				uint32_t best = UINT32_MAX;
				float best_distance = layer_search * layer_search;
				const Vector3i cell = Vector3i((position[i] / layer_search).floor());
				for (int n = 0; n < 27; n++) {
					const LocalVector<uint32_t> *list = cells.getptr(cell + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
					if (!list) {
						continue;
					}
					for (uint32_t candidate : *list) {
						const float distance = position[i].distance_squared_to(position[candidate]);
						// A thin robe has its far side close by too.
						if (distance < best_distance && normals[i].dot(normals[candidate]) * layer.facing > 0.0f) {
							best_distance = distance;
							best = candidate;
						}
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
				if ((from - contact.out * from.dot(contact.out)).length_squared() > 0.05f * 0.05f) {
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
	}
};
