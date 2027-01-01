/**************************************************************************/
/*  mathdot_flesh_body.cpp                                                */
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

#include "mathdot_flesh_body.h"

#include "core/math/geometry_3d.h"

#include <utility>

namespace {

// Shear stiffness of soft tissue in pascals: relaxed muscle under a layer of fat.
const float STIFFNESS[MathdotFleshBody::PART_MAX] = { 5000, 2000, 4000, 2800, 1800, 3500, 2600, 2400, 1300, 2400, 2800, 2600 };
constexpr float DENSITY = 1000.0f;
constexpr float HOLD = 60.0f;
constexpr float RIBS_WIDE = 0.82f; // Half the width and depth of the ribs, in halves of the trunk's width.
constexpr float RIBS_DEEP = 0.56f;
constexpr float CHEST_SOFTER = 0.24f; // 700 pascals. Then it moves about as far as measured on runners.

const char *PART_NAMES[MathdotFleshBody::PART_MAX] = { "firm", "head", "neck", "shoulder", "chest", "ribs", "belly", "hips", "upper_arm", "forearm", "thigh", "calf" };

bool has(const String &p_name, const char *p_a, const char *p_b = nullptr, const char *p_c = nullptr, const char *p_d = nullptr) {
	return p_name.contains(p_a) || (p_b && p_name.contains(p_b)) || (p_c && p_name.contains(p_c)) || (p_d && p_name.contains(p_d));
}

float along_segment(const Vector3 &p_at, const Vector3 &p_from, const Vector3 &p_to) {
	const Vector3 way = p_to - p_from;
	return (p_at - p_from).dot(way) / MAX(way.length_squared(), 1e-12f);
}

float to_segment(const Vector3 &p_at, const Vector3 &p_from, const Vector3 &p_to) {
	return p_at.distance_to(p_from.lerp(p_to, CLAMP(along_segment(p_at, p_from, p_to), 0.0f, 1.0f)));
}

} // namespace

void MathdotFleshBody::Weights::add(int p_bone, float p_weight) {
	if (p_weight <= 0.0f) {
		return;
	}
	int least = 0;
	for (int i = 0; i < 4; i++) {
		if (weights[i] > 0.0f && bones[i] == p_bone) {
			weights[i] += p_weight;
			return;
		}
		if (weights[i] < weights[least]) {
			least = i;
		}
	}
	if (p_weight > weights[least]) {
		bones[least] = p_bone;
		weights[least] = p_weight;
	}
}

void MathdotFleshBody::Weights::add(const Weights &p_other, float p_share) {
	for (int i = 0; i < 4; i++) {
		add(p_other.bones[i], p_other.weights[i] * p_share);
	}
}

void MathdotFleshBody::Weights::normalize() {
	const float sum = weights[0] + weights[1] + weights[2] + weights[3];
	if (sum <= 0.0f) {
		weights[0] = 1.0f;
		return;
	}
	for (float &weight : weights) {
		weight /= sum;
	}
}

int MathdotFleshBody::Weights::strongest() const {
	int best = 0;
	for (int i = 1; i < 4; i++) {
		if (weights[i] > weights[best]) {
			best = i;
		}
	}
	return bones[best];
}

float MathdotFleshBody::get_default_stiffness(Part p_part) {
	return STIFFNESS[p_part];
}

// Knows the names of Godot's humanoid profile, and of the usual skeletons from Unreal, Mixamo, Blender's Rigify and MakeHuman.
MathdotFleshBody::Part MathdotFleshBody::part_of(const String &p_name, int &r_side) {
	const String name = p_name.to_lower().replace("mixamorig", "").replace(":", "").replace(" ", "_").replace("-", "_").replace(".", "_");
	r_side = 0;
	if (name.contains("left") || name.ends_with("_l") || name.contains("_l_") || name.begins_with("l_")) {
		r_side = 1;
	} else if (name.contains("right") || name.ends_with("_r") || name.contains("_r_") || name.begins_with("r_")) {
		r_side = -1;
	}
	if (has(name, "hand", "finger", "thumb", "wrist") || has(name, "index", "middle", "ring", "little") || has(name, "pinky", "metacarpal", "palm", "weapon")) {
		return PART_FIRM;
	}
	if (has(name, "foot", "toe", "ball", "heel") || has(name, "ankle", "eye", "teeth", "tongue") || has(name, "hair", "skirt", "cape", "cloth")) {
		return PART_FIRM;
	}
	if (has(name, "forearm", "fore_arm", "lowerarm", "lower_arm") || has(name, "elbow")) {
		return PART_FOREARM;
	}
	if (has(name, "clavicle", "collar", "shoulder")) {
		return PART_SHOULDER;
	}
	if (has(name, "arm")) {
		return PART_UPPER_ARM;
	}
	if (has(name, "calf", "shin", "lowerleg", "lower_leg") || has(name, "knee")) {
		return PART_CALF;
	}
	if (has(name, "thigh", "upleg", "upperleg", "upper_leg")) {
		return PART_THIGH;
	}
	if (has(name, "leg")) {
		return PART_CALF; // Mixamo: UpLeg, then Leg.
	}
	if (has(name, "neck")) {
		return PART_NECK;
	}
	if (has(name, "head", "jaw", "skull", "face") || has(name, "cheek")) {
		return PART_HEAD;
	}
	if (has(name, "upperchest", "upper_chest", "breast", "spine_03") || has(name, "spine2", "spine_002", "spine_003", "spine_04") || has(name, "spine_05")) {
		return PART_CHEST;
	}
	if (has(name, "chest", "rib", "spine_02", "spine1") || has(name, "spine_001")) {
		return PART_RIBS;
	}
	if (has(name, "spine", "belly", "stomach", "waist") || has(name, "abdomen")) {
		return PART_BELLY;
	}
	if (has(name, "hip", "pelvis", "butt", "glute")) {
		return PART_HIPS;
	}
	return PART_MAX; // Unknown.
}

void MathdotFleshBody::name_parts(const Dictionary &p_own) {
	for (Bone &bone : bones) {
		int side = 0;
		Part part = part_of(bone.name, side);
		if (part == PART_MAX) {
			// Such as a twist bone without a telling name.
			part = bone.parent >= 0 ? bones[bone.parent].part : PART_FIRM;
			side = side == 0 && bone.parent >= 0 ? bones[bone.parent].side : side;
		}
		if (p_own.has(bone.name)) {
			const String own = p_own[bone.name];
			for (int i = 0; i < PART_MAX; i++) {
				if (own == PART_NAMES[i]) {
					part = Part(i);
				}
			}
		}
		bone.part = part;
		bone.side = side;
	}
	// Names with plain numbers don't tell how many bones a spine has. Then the last one below the neck is the chest.
	const int neck = _find(PART_NECK, 0) >= 0 ? _find(PART_NECK, 0) : _find(PART_HEAD, 0);
	if (neck >= 0 && bones[neck].parent >= 0 && _find(PART_CHEST, 0) < 0) {
		Bone &last = bones[bones[neck].parent];
		if ((last.part == PART_BELLY || last.part == PART_RIBS) && !p_own.has(last.name)) {
			last.part = PART_CHEST;
			if (last.parent >= 0 && bones[last.parent].part == PART_BELLY && !p_own.has(bones[last.parent].name)) {
				bones[last.parent].part = PART_RIBS;
			}
		}
	}
}

Basis MathdotFleshBody::find_front() const {
	Vector3 way;
	for (const Bone &toe : bones) {
		if (toe.part != PART_FIRM || toe.parent < 0) {
			continue;
		}
		const Bone &foot = bones[toe.parent];
		if (foot.part == PART_FIRM && foot.parent >= 0 && bones[foot.parent].part == PART_CALF) {
			way += toe.rest - foot.rest;
		}
	}
	if (way.x * way.x + way.z * way.z < 1e-12f) {
		return Basis();
	}
	const float angle = Math::round(Math::atan2(-way.x, way.z) / (Math::PI * 0.5f)) * (Math::PI * 0.5f);
	return Basis(Vector3(0, 1, 0), angle);
}

float MathdotFleshBody::guess_fat(const LocalVector<Skin> &p_skin) const {
	// Muscles show as ridges and hollows along a limb. So: what is left of its thickness when everything round and smooth is taken away.
	// Tried with 36 bodies of MakeHuman. Those with little muscle and average weight have 3.5 to 4 percent, strong or bony ones 5 to 7.
	constexpr int TERMS = 20;
	const Part chain[4] = { PART_UPPER_ARM, PART_FOREARM, PART_THIGH, PART_CALF };
	float lowest = 1e20f;
	float highest = -1e20f;
	for (const Skin &skin : p_skin) {
		lowest = MIN(lowest, float(skin.at.y));
		highest = MAX(highest, float(skin.at.y));
	}
	float relief = 0.0f;
	float thick = 0.0f;
	const uint32_t every = p_skin.size() / 40000 + 1;
	for (int c = 0; c < 4; c++) {
		float relief_sum = 0.0f;
		float thick_sum = 0.0f;
		int found = 0;
		for (int side = -1; side <= 1; side += 2) {
			const int start = _find(chain[c], side);
			int end = c % 2 == 0 ? _find(chain[c + 1], side) : -1;
			for (uint32_t i = 0; i < bones.size() && end < 0; i++) {
				if (bones[i].part == PART_FIRM && bones[i].side == side && bones[i].parent >= 0 && bones[bones[i].parent].part == chain[c]) {
					end = i;
				}
			}
			if (start < 0 || end < 0) {
				continue;
			}
			const Vector3 from = bones[start].rest;
			const float length = from.distance_to(bones[end].rest);
			if (length <= 0.0f) {
				continue;
			}
			const Vector3 axis = (bones[end].rest - from) / length;
			const Vector3 front = axis.cross(Math::abs(axis.y) < 0.9f ? Vector3(0, 1, 0) : Vector3(1, 0, 0)).normalized();
			const Vector3 aside = axis.cross(front);
			struct Place {
				float along;
				float angle;
				float radius;
				int cell;
			};
			LocalVector<Place> places;
			int counts[12 * 16] = {};
			for (uint32_t i = 0; i < p_skin.size(); i += every) {
				const Skin &skin = p_skin[i];
				float mine = 0.0f;
				for (int b = 0; b < 8; b++) {
					const Bone &bone = bones[skin.bones[b]];
					mine += bone.part == chain[c] && bone.side == side ? skin.weights[b] : 0.0f;
				}
				if (mine < 0.5f) {
					continue;
				}
				const Vector3 away = skin.at - from;
				Place place;
				place.along = away.dot(axis) / length;
				place.radius = (away - axis * away.dot(axis)).length();
				if (place.along < 0.12f || place.along > 0.88f || place.radius > length * 0.42f) {
					continue;
				}
				place.angle = Math::atan2(float(away.dot(aside)), float(away.dot(front)));
				place.cell = CLAMP(int(place.along * 12.0f), 0, 11) * 16 + CLAMP(int((place.angle / float(Math::TAU) + 0.5f) * 16.0f), 0, 15);
				counts[place.cell]++;
				places.push_back(place);
			}
			if (places.size() < 100) {
				continue;
			}
			// The closest smooth shape: round, off center or oval, and each of it changing along the limb. Every part of the limb counts the same.
			double table[TERMS][TERMS + 1] = {};
			const auto get_terms = [](const Place &p_place, double *r_terms) {
				int at = 0;
				for (int wave = 0; wave < 3; wave++) {
					double power = 1.0;
					for (int p = 0; p < 4; p++) {
						r_terms[at++] = Math::cos(double(wave * p_place.angle)) * power;
						if (wave > 0) {
							r_terms[at++] = Math::sin(double(wave * p_place.angle)) * power;
						}
						power *= p_place.along;
					}
				}
			};
			double terms[TERMS];
			double all = 0.0;
			double radius = 0.0;
			for (const Place &place : places) {
				const double weight = 1.0 / counts[place.cell];
				get_terms(place, terms);
				for (int a = 0; a < TERMS; a++) {
					for (int b = 0; b < TERMS; b++) {
						table[a][b] += terms[a] * terms[b] * weight;
					}
					table[a][TERMS] += terms[a] * place.radius * weight;
				}
				all += weight;
				radius += place.radius * weight;
			}
			for (int a = 0; a < TERMS; a++) {
				table[a][a] += all * 1e-9;
			}
			for (int a = 0; a < TERMS; a++) {
				for (int b = a + 1; b < TERMS; b++) {
					const double share = table[b][a] / table[a][a];
					for (int k = a; k <= TERMS; k++) {
						table[b][k] -= table[a][k] * share;
					}
				}
			}
			double smooth[TERMS];
			for (int a = TERMS - 1; a >= 0; a--) {
				smooth[a] = table[a][TERMS];
				for (int b = a + 1; b < TERMS; b++) {
					smooth[a] -= table[a][b] * smooth[b];
				}
				smooth[a] /= table[a][a];
			}
			double left = 0.0;
			for (const Place &place : places) {
				get_terms(place, terms);
				double apart = place.radius;
				for (int a = 0; a < TERMS; a++) {
					apart -= smooth[a] * terms[a];
				}
				left += apart * apart / counts[place.cell];
			}
			relief_sum += Math::sqrt(left / all) / (radius / all);
			thick_sum += radius / all / MAX(highest - lowest, 1e-9f);
			found++;
		}
		if (found == 0) {
			return 0.5f;
		}
		relief += relief_sum / found * 0.25f;
		thick += thick_sum / found;
	}
	const float lean = Math::smoothstep(0.047f, 0.062f, relief);
	const float heavy = Math::smoothstep(0.128f, 0.155f, thick) * (1.0f - lean);
	return 0.5f - 0.5f * lean + 0.5f * heavy;
}

int MathdotFleshBody::_find(Part p_part, int p_side) const {
	for (uint32_t i = 0; i < bones.size(); i++) {
		if (bones[i].part == p_part && bones[i].side == p_side) {
			return i;
		}
	}
	return -1;
}

String MathdotFleshBody::build(const LocalVector<Skin> &p_skin, const LocalVector<uint32_t> &p_triangles, float p_cell_size) {
	// Ordinary rebuild invalidates only the internal generated-fixture certificate.
	conforming_slab_active = false;
	points.clear();
	cells.clear();
	limbs.clear();
	if (p_skin.is_empty() || p_triangles.is_empty()) {
		return "There is no skinned mesh on the skeleton.";
	}
	AABB box(p_skin[0].at, Vector3());
	for (const Skin &skin : p_skin) {
		if (!skin.at.is_finite()) {
			return "A mesh has broken points.";
		}
		box.expand_to(skin.at);
	}
	height = box.size.y;
	if (height <= 0.0f) {
		return "The figure is flat.";
	}
	cell_size = p_cell_size > 0.0f ? p_cell_size : height / 64.0f;
	if (box.size.x / cell_size > 400 || box.size.y / cell_size > 400 || box.size.z / cell_size > 400) {
		return "The cells are too small for this figure.";
	}
	const float fine = cell_size * 0.5f;

	// ---- Which small cells lie in the body.
	low = Vector3i((box.position / cell_size).floor()) - Vector3i(2, 2, 2);
	size = Vector3i((box.get_end() / cell_size).ceil()) + Vector3i(2, 2, 2) - low;
	const Vector3i fs = size * 2;
	const uint32_t count = fs.x * fs.y * fs.z;
	const int32_t step[3] = { fs.y * fs.z, fs.z, 1 };
	const Vector3 corner = Vector3(low) * cell_size;
	const auto index_of = [&](const Vector3i &p_cell) { return (p_cell.x * fs.y + p_cell.y) * fs.z + p_cell.z; };
	const auto cell_of = [&](uint32_t p_index) { return Vector3i(p_index / step[0], p_index / fs.z % fs.y, p_index % fs.z); };
	const auto inside_grid = [&](const Vector3i &p_cell) { return p_cell.x >= 0 && p_cell.y >= 0 && p_cell.z >= 0 && p_cell.x < fs.x && p_cell.y < fs.y && p_cell.z < fs.z; };

	LocalVector<int32_t> shell_of; // Number of the shell cell, or -1.
	shell_of.resize(count);
	for (int32_t &one : shell_of) {
		one = -1;
	}
	struct Shell {
		Vector3i cell;
		Weights weights;
		Vector3 sum;
		uint32_t samples = 0;
	};
	LocalVector<Shell> shell;
	for (uint32_t t = 0; t + 2 < p_triangles.size(); t += 3) {
		const Skin *skin[3] = { &p_skin[p_triangles[t]], &p_skin[p_triangles[t + 1]], &p_skin[p_triangles[t + 2]] };
		const float longest = MAX(skin[0]->at.distance_to(skin[1]->at), MAX(skin[1]->at.distance_to(skin[2]->at), skin[2]->at.distance_to(skin[0]->at)));
		const int steps = CLAMP(int(Math::ceil(longest / (fine * 0.45f))), 1, 64);
		for (int i = 0; i <= steps; i++) {
			for (int j = 0; j + i <= steps; j++) {
				const float share[3] = { 1.0f - float(i + j) / steps, float(i) / steps, float(j) / steps };
				const Vector3 at = skin[0]->at * share[0] + skin[1]->at * share[1] + skin[2]->at * share[2];
				const Vector3i cell = Vector3i(((at - corner) / fine).floor()).clamp(Vector3i(), fs - Vector3i(1, 1, 1));
				int32_t &which = shell_of[index_of(cell)];
				if (which < 0) {
					which = shell.size();
					shell.push_back(Shell());
					shell[which].cell = cell;
				}
				Shell &one = shell[which];
				one.sum += at;
				one.samples++;
				for (int k = 0; k < 3; k++) {
					for (int b = 0; b < 8; b++) {
						one.weights.add(skin[k]->bones[b], skin[k]->weights[b] * share[k]);
					}
				}
			}
		}
	}
	for (Shell &one : shell) {
		one.weights.normalize();
	}

	// Air flows in from outside, but not through gaps such as between a shirt and the neck. Then it returns to the surface.
	enum : uint8_t { CLOSED = 1,
		AIR = 2 };
	LocalVector<uint8_t> state;
	state.resize(count);
	memset(state.ptr(), 0, count);
	LocalVector<uint32_t> front;
	for (const Shell &one : shell) {
		front.push_back(index_of(one.cell));
		state[front[front.size() - 1]] = CLOSED;
	}
	const auto spread = [&](uint32_t p_from, const auto &p_visit) {
		const Vector3i cell = cell_of(p_from);
		for (int axis = 0; axis < 3; axis++) {
			for (int way = -1; way <= 1; way += 2) {
				Vector3i next = cell;
				next[axis] += way;
				if (inside_grid(next)) {
					p_visit(uint32_t(index_of(next)));
				}
			}
		}
	};
	uint32_t begin = 0;
	for (int round = 0; round < 2; round++) {
		const uint32_t end = front.size();
		for (; begin < end; begin++) {
			spread(front[begin], [&](uint32_t p_next) {
				if (!state[p_next]) {
					state[p_next] = CLOSED;
					front.push_back(p_next);
				}
			});
		}
	}
	front.clear();
	front.push_back(0);
	state[0] = AIR;
	for (uint32_t i = 0; i < front.size(); i++) {
		spread(front[i], [&](uint32_t p_next) {
			if (!state[p_next]) {
				state[p_next] = AIR;
				front.push_back(p_next);
			}
		});
	}
	begin = 0;
	for (int round = 0; round < 2; round++) {
		const uint32_t end = front.size();
		for (; begin < end; begin++) {
			spread(front[begin], [&](uint32_t p_next) {
				if (state[p_next] != AIR && shell_of[p_next] < 0) {
					state[p_next] = AIR;
					front.push_back(p_next);
				}
			});
		}
	}

	// ---- The nearest place on the skin, for all cells in the body and a few around it.
	LocalVector<int32_t> nearest;
	nearest.resize(count);
	LocalVector<float> distance;
	distance.resize(count);
	for (uint32_t i = 0; i < count; i++) {
		nearest[i] = shell_of[i];
		distance[i] = shell_of[i] >= 0 ? 0.0f : 1e10f;
	}
	front.clear();
	for (const Shell &one : shell) {
		front.push_back(index_of(one.cell));
	}
	LocalVector<uint32_t> next_front;
	for (int round = 0; round < 64 && !front.is_empty(); round++) {
		next_front.clear();
		for (const uint32_t from : front) {
			const Vector3i cell = cell_of(from);
			const Vector3i source = shell[nearest[from]].cell;
			for (int n = 0; n < 27; n++) {
				const Vector3i next = cell + Vector3i(n / 9 - 1, n / 3 % 3 - 1, n % 3 - 1);
				if (n == 13 || !inside_grid(next)) {
					continue;
				}
				const uint32_t to = index_of(next);
				if (state[to] == AIR && round > 6) {
					continue;
				}
				const float apart = Vector3(next - source).length();
				if (apart < distance[to] - 1e-4f) {
					distance[to] = apart;
					nearest[to] = nearest[from];
					next_front.push_back(to);
				}
			}
		}
		SWAP(front, next_front);
	}

	// ---- Bones, and flesh that lies so thin over them that it can't move.
	LocalVector<uint32_t> body;
	for (uint32_t i = 0; i < count; i++) {
		if (state[i] != AIR || shell_of[i] >= 0) {
			body.push_back(i);
		}
	}
	const float unit = height / 1.6f; // The sizes below are for a person of 1.6 m.
	const auto place = [&](uint32_t p_index) { return corner + (Vector3(cell_of(p_index)) + Vector3(0.5f, 0.5f, 0.5f)) * fine; };
	const auto main_bone = [&](uint32_t p_index) -> const Bone & { return bones[shell[nearest[p_index]].weights.strongest()]; };

	struct Slice {
		float left = 1e10f;
		float right = -1e10f;
		float back = 1e10f;
	};
	LocalVector<Slice> slices;
	slices.resize(size.y);
	const auto is_trunk = [](Part p_part) { return p_part == PART_CHEST || p_part == PART_RIBS || p_part == PART_BELLY || p_part == PART_HIPS; };
	const int head = _find(PART_HEAD, 0);
	const int ribs = _find(PART_RIBS, 0) >= 0 ? _find(PART_RIBS, 0) : _find(PART_CHEST, 0);
	const int hips = _find(PART_HIPS, 0);
	float crown = -1e10f;
	for (const uint32_t i : body) {
		const Vector3 at = place(i);
		const Part part = main_bone(i).part;
		if (is_trunk(part)) {
			Slice &slice = slices[cell_of(i).y / 2];
			slice.left = MIN(slice.left, at.x);
			slice.right = MAX(slice.right, at.x);
			slice.back = MIN(slice.back, at.z);
		} else if (part == PART_HEAD) {
			crown = MAX(crown, at.y);
		}
	}

	struct Segment {
		Part part;
		int side;
		Vector3 from;
		Vector3 to;
		float radius;
		float joint; // Around its start.
	};
	LocalVector<Segment> segments;
	const Part chain[2][2] = { { PART_UPPER_ARM, PART_FOREARM }, { PART_THIGH, PART_CALF } };
	const float thick[2][2] = { { 0.016f, 0.014f }, { 0.022f, 0.022f } };
	const float joint[2][2] = { { 0.040f, 0.032f }, { 0.0f, 0.052f } };
	for (int side = -1; side <= 1; side += 2) {
		for (int limb = 0; limb < 2; limb++) {
			const int upper = _find(chain[limb][0], side);
			const int lower = _find(chain[limb][1], side);
			if (upper < 0 || lower < 0) {
				continue;
			}
			int end = -1; // The hand or foot: the firm bone that hangs on the lower bone, or on one of its twist bones.
			for (uint32_t i = 0; i < bones.size() && end < 0; i++) {
				if (bones[i].part == PART_FIRM && bones[i].parent >= 0 && bones[bones[i].parent].part == chain[limb][1] && bones[bones[i].parent].side == side) {
					end = i;
				}
			}
			segments.push_back({ chain[limb][0], side, bones[upper].rest, bones[lower].rest, thick[limb][0] * unit, joint[limb][0] * unit });
			if (end >= 0) {
				segments.push_back({ chain[limb][1], side, bones[lower].rest, bones[end].rest, thick[limb][1] * unit, joint[limb][1] * unit });
			}
		}
	}

	// How far a place lies outside of the ribs, which are ovals that follow the outline of the trunk.
	const auto over_ribs = [&](const Vector3 &p_at) {
		const Slice &slice = slices[CLAMP(int(Math::floor((p_at.y - corner.y) / cell_size)), 0, size.y - 1)];
		const float half = (slice.right - slice.left) * 0.5f;
		const float deep = RIBS_DEEP * half;
		const float x = (p_at.x - (slice.right + slice.left) * 0.5f) / (RIBS_WIDE * half);
		const float z = (p_at.z - slice.back - 0.015f * unit - deep) / deep;
		const float far = Math::sqrt(x * x + z * z);
		const float slope = Math::sqrt(Math::pow(x / (RIBS_WIDE * half), 2.0f) + Math::pow(z / deep, 2.0f)) / MAX(far, 1e-6f);
		return (far - 1.0f) / MAX(slope, 1e-6f);
	};

	// Where the chest stands out far over the ribs, it is fat and glands, which are softer than muscle.
	const auto get_softer = [&](uint32_t p_index) {
		const Vector3 at = place(p_index);
		const Slice &slice = slices[cell_of(p_index).y / 2];
		if (main_bone(p_index).part != PART_CHEST || at.z < slice.back + 0.015f * unit + RIBS_DEEP * 0.5f * (slice.right - slice.left)) {
			return 1.0f;
		}
		const float thick = MAX(over_ribs(at), 0.0f) + (distance[p_index] + 0.5f) * fine;
		return Math::lerp(1.0f, CHEST_SOFTER, Math::smoothstep(0.025f * unit, 0.045f * unit, thick));
	};

	const auto is_core = [&](uint32_t p_index) {
		const Vector3 at = place(p_index);
		const float depth = (distance[p_index] + 0.5f) * fine;
		const Bone &bone = main_bone(p_index);
		const bool covered = depth > 0.004f * unit;
		if (bone.part == PART_FIRM) {
			return true;
		}
		for (const Segment &segment : segments) {
			const bool mine = bone.part == segment.part && bone.side == segment.side;
			const bool close = mine || bone.side == segment.side || bone.part == PART_HIPS;
			if (!close) {
				continue;
			}
			const float t = along_segment(at, segment.from, segment.to);
			if (to_segment(at, segment.from, segment.to) < segment.radius || (covered && at.distance_to(segment.from) < segment.joint)) {
				return true;
			}
			if (mine && covered && segment.part == PART_FOREARM && t > 0.8f) {
				return true;
			}
			// The shin lies right under the skin.
			if (mine && covered && segment.part == PART_CALF && (t > 0.8f || at.z > Math::lerp(segment.from.z, segment.to.z, CLAMP(t, 0.0f, 1.0f)) + 0.008f * unit)) {
				return true;
			}
		}
		if (bone.part == PART_SHOULDER) {
			return depth > 0.015f * unit;
		}
		if (bone.part == PART_NECK && head >= 0) {
			return to_segment(at, bone.rest, bones[head].rest) < 0.035f * unit;
		}
		if (bone.part == PART_HEAD && head >= 0) {
			// The skull lies right under the skin, except in the cheeks.
			const float up = (at.y - bones[head].rest.y) / MAX(crown - bones[head].rest.y, 1e-6f);
			const float aside = Math::abs(at.x - bones[head].rest.x);
			const bool cheek = up > -0.1f && up < 0.42f && aside > 0.02f * unit && at.z > bones[head].rest.z;
			return depth > (cheek ? 0.024f : (aside < 0.02f * unit ? 0.004f : 0.008f)) * unit;
		}
		if (is_trunk(bone.part)) {
			// Ribs, spine and hip bones, as ovals that follow the outline of the trunk.
			const Slice &slice = slices[cell_of(p_index).y / 2];
			const float half = (slice.right - slice.left) * 0.5f;
			const float middle = (slice.right + slice.left) * 0.5f;
			float wide = 0.62f * half;
			float deep = 0.32f * half;
			float z = slice.back + 0.045f * unit + deep;
			if (ribs >= 0 && at.y > bones[ribs].rest.y + 0.05f * unit) {
				// The skin in the middle is tied to the breastbone. Under clothes that span the hollow, nothing else would part the two sides.
				if (bone.part == PART_CHEST && at.z > slice.back + 0.015f * unit + RIBS_DEEP * half && Math::abs(at.x - middle) < 0.013f * unit && depth > 0.02f * unit) {
					return true;
				}
				return over_ribs(at) < 0.0f;
			} else if (hips >= 0 && at.y > bones[hips].rest.y + 0.06f * unit) {
				wide = 0.035f * unit;
				deep = 0.03f * unit;
				z = slice.back + 0.045f * unit;
			}
			return Math::pow((at.x - middle) / wide, 2.0f) + Math::pow((at.z - z) / deep, 2.0f) < 1.0f;
		}
		return false;
	};

	// ---- The cage: cubes of eight small cells.
	const Vector3i ps = size + Vector3i(1, 1, 1);
	point_at.resize(ps.x * ps.y * ps.z);
	for (int32_t &one : point_at) {
		one = -1;
	}
	LocalVector<int32_t> cell_at;
	cell_at.resize(size.x * size.y * size.z);
	for (int32_t &one : cell_at) {
		one = -1;
	}
	struct Extra {
		Weights weights;
		float full = 0.0f;
		float held = 0.0f;
		float breast = 0.0f;
	};
	LocalVector<Extra> extra;
	LocalVector<Vector3i> coarse;
	for (const uint32_t i : body) {
		const Vector3i cell = cell_of(i) / 2;
		int32_t &which = cell_at[(cell.x * size.y + cell.y) * size.z + cell.z];
		if (which < 0) {
			which = cells.size();
			cells.push_back(Cell());
			extra.push_back(Extra());
			coarse.push_back(cell);
		}
		// The surface runs through the cells of the shell, so they are about half full.
		const float full = (shell_of[i] >= 0 ? 0.5f : 1.0f) / 8.0f;
		const Weights &weights = shell[nearest[i]].weights;
		const float softer = get_softer(i);
		float stiffness = 0.0f;
		for (int b = 0; b < 4; b++) {
			const Part part = bones[weights.bones[b]].part;
			cells[which].stiffness[part] += STIFFNESS[part] * weights.weights[b] * full * (part == PART_CHEST ? softer : 1.0f);
			stiffness += STIFFNESS[part] * weights.weights[b] * full;
		}
		extra[which].weights.add(weights, full);
		extra[which].full += full;
		extra[which].breast += full * (1.0f - softer) / (1.0f - CHEST_SOFTER);
		if (is_core(i)) {
			extra[which].held += stiffness;
		}
	}
	LocalVector<float> soft_mass;
	for (uint32_t c = 0; c < cells.size(); c++) {
		cells[c].full = extra[c].full;
		for (int k = 0; k < 8; k++) {
			const Vector3i at = coarse[c] + Vector3i(k >> 2 & 1, k >> 1 & 1, k & 1);
			int32_t &which = point_at[(at.x * ps.y + at.y) * ps.z + at.z];
			if (which < 0) {
				which = points.size();
				points.push_back(Point());
				points[which].at = corner + Vector3(at) * cell_size;
				// Distance from the skin, by the small cells that meet here.
				const Vector3i around = (at * 2).clamp(Vector3i(1, 1, 1), fs - Vector3i(1, 1, 1));
				float apart = 1e10f;
				bool in = false;
				for (int n = 0; n < 8; n++) {
					const uint32_t part_cell = index_of(around - Vector3i(n >> 2 & 1, n >> 1 & 1, n & 1));
					if (nearest[part_cell] >= 0) {
						const Shell &one = shell[nearest[part_cell]];
						apart = MIN(apart, points[which].at.distance_to(one.sum / one.samples));
					}
					in = in || (state[part_cell] != AIR && shell_of[part_cell] < 0);
				}
				points[which].outside = in ? -apart : apart;
				points[which].near_skin = apart < MAX(cell_size * 1.3f, height * 0.0115f); // In very small cells a thinner layer would let single points poke through.
			}
			Point &point = points[which];
			cells[c].points[k] = which;
			point.weights.add(extra[c].weights, 1.0f);
			point.mass += extra[c].full * DENSITY * cell_size * cell_size * cell_size / 8.0f;
			point.hold += HOLD * extra[c].held * cell_size / 8.0f;
			soft_mass.resize_initialized(points.size());
			soft_mass[which] += extra[c].breast * DENSITY * cell_size * cell_size * cell_size / 8.0f;
		}
	}
	if (points.size() > MAX_POINTS) {
		return "The cage has too many points. Make the cells larger.";
	}
	for (uint32_t i = 0; i < points.size(); i++) {
		points[i].weights.normalize();
		points[i].muscle = 1.0f - CLAMP(soft_mass[i] / MAX(points[i].mass, 1e-12f), 0.0f, 1.0f);
	}
	_make_limbs(p_skin);
	_skip_limbs();
	return String();
}

// Rounded shapes in place of the skin, for touch between parts of the body.
void MathdotFleshBody::_make_limbs(const LocalVector<Skin> &p_skin) {
	const auto measure = [&](int p_bone, const Vector3 &p_from, const Vector3 &p_to, float p_tuck) {
		// Mean distance of the skin from the bone, near its start and near its end.
		double sum[2] = {};
		double total[2] = {};
		for (const Skin &skin : p_skin) {
			float weight = 0.0f;
			for (int i = 0; i < 8; i++) {
				weight += bones[skin.bones[i]].part == bones[p_bone].part && bones[skin.bones[i]].side == bones[p_bone].side && (bones[p_bone].part != PART_FIRM || skin.bones[i] == p_bone) ? skin.weights[i] : 0.0f;
			}
			const float t = along_segment(skin.at, p_from, p_to);
			if (weight < 0.6f || t < 0.0f || t > 1.0f) {
				continue;
			}
			sum[t > 0.5f] += to_segment(skin.at, p_from, p_to);
			total[t > 0.5f] += 1.0;
		}
		if (total[0] + total[1] < 3.0 || limbs.size() >= 32) {
			return;
		}
		Limb limb;
		limb.bone = p_bone;
		limb.bone_to = p_bone;
		limb.radius_from = (total[0] > 0.0 ? sum[0] / total[0] : sum[1] / total[1]) * 0.95;
		limb.radius_to = (total[1] > 0.0 ? sum[1] / total[1] : sum[0] / total[0]) * 0.95;
		const Vector3 way = (p_to - p_from).normalized();
		limb.from = p_from + way * MIN(limb.radius_from * p_tuck, p_from.distance_to(p_to) * 0.4f);
		limb.to = p_to - way * MIN(limb.radius_to * p_tuck, p_from.distance_to(p_to) * 0.4f);
		limbs.push_back(limb);
	};
	// A hand: rods side by side for the palm, and one for each finger.
	const auto make_hand = [&](int p_hand) {
		const uint32_t first = limbs.size();
		for (uint32_t i = p_hand + 1; i < bones.size(); i++) {
			if (bones[i].parent != p_hand) {
				continue;
			}
			int last = i;
			for (uint32_t j = i + 1; j < bones.size(); j++) {
				if (bones[j].parent == last) {
					last = j;
				}
			}
			if (last == int(i)) {
				continue; // A place to hold a sword, or the like.
			}
			Limb palm;
			palm.bone = p_hand;
			palm.bone_to = p_hand;
			palm.from = bones[p_hand].rest.lerp(bones[i].rest, 0.3f);
			palm.to = bones[i].rest;
			Limb finger;
			finger.bone = i;
			finger.bone_to = last;
			finger.from = bones[i].rest;
			finger.to = bones[last].rest + (bones[last].rest - bones[bones[last].parent].rest) * 0.7f; // Up to the tip.
			limbs.push_back(palm);
			limbs.push_back(finger);
		}
		// How thick each of them is. The nearest rod gets each point of the skin.
		LocalVector<LocalVector<float>> distances; // Two for each: near its start and near its end.
		distances.resize((limbs.size() - first) * 2);
		LocalVector<bool> own;
		own.resize_initialized(bones.size());
		own[p_hand] = true;
		for (uint32_t i = p_hand + 1; i < bones.size(); i++) {
			own[i] = bones[i].parent >= 0 && own[bones[i].parent];
		}
		for (const Skin &skin : p_skin) {
			float weight = 0.0f;
			for (int i = 0; i < 8; i++) {
				weight += own[skin.bones[i]] ? skin.weights[i] : 0.0f;
			}
			if (weight < 0.9f) {
				continue;
			}
			float nearest = 1e10f;
			int which = -1;
			for (uint32_t i = first; i < limbs.size(); i++) {
				const float t = along_segment(skin.at, limbs[i].from, limbs[i].to);
				const float distance = to_segment(skin.at, limbs[i].from, limbs[i].to);
				if (distance < nearest && t > -0.15f && t < 1.0f) {
					nearest = distance;
					which = (i - first) * 2 + (t > 0.5f);
				}
			}
			if (which >= 0) {
				distances[which].push_back(nearest);
			}
		}
		float longest = 0.0f;
		for (uint32_t i = first; i < limbs.size(); i += 2) {
			longest = MAX(longest, limbs[i].from.distance_to(limbs[i].to));
		}
		uint32_t kept = first;
		const uint32_t rods = limbs.size() - first;
		for (uint32_t i = 0; i < rods; i++) {
			Limb limb = limbs[first + i];
			if (i % 2 == 0 && limb.from.distance_to(limb.to) < longest * 0.6f) {
				continue; // The root of the thumb lies in the palm.
			}
			LocalVector<float> &start = distances[i * 2];
			LocalVector<float> &end = distances[i * 2 + 1];
			if (start.size() + end.size() < 4 || kept >= 29) { // The trunk needs the last three.
				continue;
			}
			// Palms are wider than thick, so the thin half counts.
			const float share = i % 2 == 0 ? 0.5f : 0.7f;
			start.sort();
			end.sort();
			limb.radius_from = start.is_empty() ? end[uint32_t(end.size() * share)] : start[uint32_t(start.size() * share)];
			limb.radius_to = end.is_empty() ? limb.radius_from : end[uint32_t(end.size() * share)];
			// Skin of a neighbor can lie beside the end of a bent finger.
			limb.radius_to = MIN(limb.radius_to, limb.radius_from);
			limb.radius_from = MIN(limb.radius_from, limb.radius_to * 1.5f);
			limbs[kept++] = limb;
		}
		limbs.resize(kept);
	};
	LocalVector<int> hands;
	for (uint32_t i = 0; i < bones.size(); i++) {
		const Part part = bones[i].part;
		if ((part == PART_UPPER_ARM || part == PART_FOREARM || part == PART_THIGH || part == PART_CALF) && int(i) == _find(part, bones[i].side) && bones[i].side != 0) {
			// To the first bone of the next part.
			for (uint32_t j = i + 1; j < bones.size(); j++) {
				if (bones[j].side == bones[i].side && bones[j].part != part && bones[j].parent >= 0 && bones[bones[j].parent].part == part && bones[bones[j].parent].side == bones[i].side) {
					if (part == PART_FOREARM) {
						hands.push_back(j);
					}
					const uint32_t before = limbs.size();
					measure(i, bones[i].rest, bones[j].rest, 0.0f);
					if (part == PART_UPPER_ARM && limbs.size() > before) {
						// Skinning already folds the armpit. A rod up to the shoulder would crease it a second time.
						Limb &limb = limbs[before];
						limb.from = limb.from.lerp(limb.to, 0.4f);
						limb.radius_from = Math::lerp(limb.radius_from, limb.radius_to, 0.4f);
					}
					break;
				}
			}
		} else if (part == PART_FIRM && bones[i].side != 0 && bones[i].parent >= 0 && bones[bones[i].parent].part == PART_CALF) {
			// A foot, with its toes.
			for (uint32_t j = i + 1; j < bones.size(); j++) {
				if (bones[j].parent == int(i)) {
					measure(i, bones[i].rest, bones[j].rest + (bones[j].rest - bones[i].rest) * 0.8f, 1.0f);
					break;
				}
			}
		}
	}
	for (const int hand : hands) {
		make_hand(hand);
	}
	// The trunk: capsules that lie across.
	const Part trunk[3] = { PART_CHEST, PART_BELLY, PART_HIPS };
	for (const Part part : trunk) {
		const int bone = _find(part, 0);
		if (bone < 0 || limbs.size() >= 32) {
			continue;
		}
		// The belly blends into its neighbors, and little skin belongs to it alone. So take what lies between it and the bone above.
		float top = bones[bone].rest.y;
		for (uint32_t i = bone + 1; i < bones.size() && part == PART_BELLY; i++) {
			if (bones[i].side == 0 && bones[i].part != PART_BELLY) {
				top = bones[i].rest.y;
				break;
			}
		}
		AABB box;
		uint32_t count = 0;
		for (const Skin &skin : p_skin) {
			float weight = 0.0f;
			for (int i = 0; i < 8; i++) {
				const Part of = bones[skin.bones[i]].part;
				const bool belongs = part == PART_BELLY ? of >= PART_CHEST && of <= PART_HIPS && skin.at.y > bones[bone].rest.y && skin.at.y < top : of == part;
				weight += belongs ? skin.weights[i] : 0.0f;
			}
			if (weight < 0.7f) {
				continue;
			}
			if (count++ > 0) {
				box.expand_to(skin.at);
			} else {
				box = AABB(skin.at, Vector3());
			}
		}
		if (count < 8) {
			continue;
		}
		Limb limb;
		limb.bone = bone;
		limb.bone_to = bone;
		const float radius = box.size.z * 0.5f * 0.9f;
		const Vector3 middle = box.get_center();
		const float reach = MAX(box.size.x * 0.5f * 0.92f - radius, 0.0f);
		limb.from = middle - Vector3(reach, 0, 0);
		limb.to = middle + Vector3(reach, 0, 0);
		limb.radius_from = radius;
		limb.radius_to = radius;
		limbs.push_back(limb);
	}
}

// A limb never presses on itself, nor on the part that it grows from.
void MathdotFleshBody::_skip_limbs() {
	const auto touches = [&](const Bone &p_a, const Bone &p_b) {
		if (p_a.part == p_b.part && p_a.side == p_b.side) {
			return false;
		}
		if (p_a.side * p_b.side < 0) {
			return true;
		}
		const Bone *pair[2] = { &p_a, &p_b };
		for (int i = 0; i < 2; i++) {
			const Part a = pair[i]->part;
			const Part b = pair[1 - i]->part;
			if ((a == PART_UPPER_ARM && (b == PART_FOREARM || b == PART_SHOULDER)) || (a == PART_FIRM && (b == PART_FOREARM || b == PART_CALF)) || (a == PART_THIGH && (b == PART_HIPS || b == PART_CALF))) {
				return false;
			}
			if (a == PART_NECK && (b == PART_HEAD || b == PART_CHEST || b == PART_SHOULDER)) {
				return false;
			}
		}
		const auto trunk = [](Part p_part) { return p_part >= PART_NECK && p_part <= PART_HIPS; };
		return !(trunk(p_a.part) && trunk(p_b.part));
	};
	for (Point &point : points) {
		point.skip = 0;
		const Bone &bone = bones[point.weights.strongest()];
		for (uint32_t i = 0; i < limbs.size(); i++) {
			if (!touches(bone, bones[limbs[i].bone])) {
				point.skip |= 1u << i;
			}
		}
	}
}

void MathdotFleshBody::sort(float p_firm) {
	// Any subsequent sort can reorder the private fixture support indices.
	conforming_slab_active = false;
	struct Order {
		uint64_t key;
		uint32_t which;
		bool operator<(const Order &p_other) const { return key < p_other.key; }
	};
	// Blocks of 4 x 4 x 4 lie together, and so do blocks of blocks.
	const auto key_of = [&](const Point &p_point, bool p_still) {
		const Vector3i at = Vector3i((p_point.at / cell_size).round()) - low;
		uint64_t key = p_still ? uint64_t(1) << 40 : 0;
		for (int bit = 0; bit < 9; bit++) {
			for (int axis = 0; axis < 3; axis++) {
				key |= uint64_t(at[axis] >> bit & 1) << (bit * 3 + axis);
			}
		}
		return key;
	};
	const auto is_firm = [&](const Point &p_point) { return p_point.hold >= p_point.mass * p_firm; };
	// The skin of hands and feet hardly moves by itself, but gives way when it presses on something.
	const auto is_still = [&](const Point &p_point) { return is_firm(p_point) && !(p_point.near_skin && bones[p_point.weights.strongest()].part == PART_FIRM); };
	LocalVector<Order> order;
	moving_points = 0;
	for (uint32_t i = 0; i < points.size(); i++) {
		const bool still = is_still(points[i]);
		moving_points += !still;
		order.push_back({ key_of(points[i], still), i });
	}
	order.sort();
	LocalVector<uint32_t> place;
	place.resize(points.size());
	LocalVector<Point> sorted_points;
	for (uint32_t i = 0; i < order.size(); i++) {
		place[order[i].which] = i;
		sorted_points.push_back(points[order[i].which]);
	}
	SWAP(points, sorted_points);
	for (int32_t &one : point_at) {
		one = one >= 0 ? int32_t(place[one]) : -1;
	}
	order.clear();
	moving_cells = 0;
	for (uint32_t i = 0; i < cells.size(); i++) {
		bool still = true;
		cells[i].loose = false;
		for (uint32_t &point : cells[i].points) {
			point = place[point];
			still = still && point >= moving_points;
			cells[i].loose = cells[i].loose || !is_firm(points[point]);
		}
		moving_cells += !still;
		order.push_back({ key_of(points[cells[i].points[0]], still), i });
	}
	order.sort();
	LocalVector<Cell> sorted_cells;
	for (const Order &one : order) {
		sorted_cells.push_back(cells[one.which]);
	}
	SWAP(cells, sorted_cells);
}

// Smooth shares of the points around (quadratic B-splines), so that the skin shows no edges of cells.
void MathdotFleshBody::follow(const Vector3 &p_at, LocalVector<Follow> &r_follow) const {
	r_follow.clear();
	const Vector3 at = p_at / cell_size - Vector3(low);
	const Vector3i ps = size + Vector3i(1, 1, 1);
	const Vector3i base = Vector3i(at.round()) - Vector3i(1, 1, 1);
	float share[3][3];
	float slope[3][3];
	for (int axis = 0; axis < 3; axis++) {
		const float f = at[axis] - Math::round(at[axis]); // -0.5 to 0.5
		share[axis][0] = 0.5f * (0.5f - f) * (0.5f - f);
		share[axis][1] = 0.75f - f * f;
		share[axis][2] = 0.5f * (0.5f + f) * (0.5f + f);
		slope[axis][0] = f - 0.5f;
		slope[axis][1] = -2.0f * f;
		slope[axis][2] = f + 0.5f;
	}
	float sum = 0.0f;
	Vector3 slope_sum;
	for (int n = 0; n < 27; n++) {
		const int i[3] = { n / 9, n / 3 % 3, n % 3 };
		const Vector3i cell = base + Vector3i(i[0], i[1], i[2]);
		if (cell.x < 0 || cell.y < 0 || cell.z < 0 || cell.x >= ps.x || cell.y >= ps.y || cell.z >= ps.z) {
			continue;
		}
		const int32_t which = point_at[(cell.x * ps.y + cell.y) * ps.z + cell.z];
		if (which < 0) {
			continue;
		}
		Follow one;
		one.point = which;
		one.share = share[0][i[0]] * share[1][i[1]] * share[2][i[2]];
		one.slope = Vector3(slope[0][i[0]] * share[1][i[1]] * share[2][i[2]], share[0][i[0]] * slope[1][i[1]] * share[2][i[2]], share[0][i[0]] * share[1][i[1]] * slope[2][i[2]]) / cell_size;
		sum += one.share;
		slope_sum += one.slope;
		r_follow.push_back(one);
	}
	if (sum < 0.05f) {
		r_follow.clear();
		return;
	}
	for (Follow &one : r_follow) {
		one.share /= sum;
		one.slope = (one.slope - slope_sum * one.share) / sum;
	}
}

// The regular generated neutral slab is deliberately not a special case of
// build(): shell half-occupancy and shared voxel addresses cannot certify its
// actual full-volume, independently owned interface.
String MathdotFleshBody::_build_conforming_slab(const ConformingSlabFixture &p_fixture, const LocalVector<Skin> &p_skin, const LocalVector<uint32_t> &p_triangles, float p_firm, ConformingSlabSupport &r_support) {
	const Vector3i n = p_fixture.divisions;
	const float h = p_fixture.h;
	if (conforming_slab_generation == ~uint64_t(0)) {
		return "Conforming slab fixture generation exhausted.";
	}
	if (n.x < 1 || n.x > 2 || n.y < 1 || n.y > 2 || n.z < 1 || n.z > 2 || !Math::is_finite(h) || h <= 0.0f || !Math::is_finite(p_firm) || p_firm <= 0.0f || !Math::is_finite(p_fixture.mount_stiffness_per_area) || p_fixture.mount_stiffness_per_area <= 0.0f) {
		return "Invalid conforming slab dimensions or test stiffness.";
	}
	const Vector3 extent = Vector3(n) * h;
	if (!extent.is_finite() || p_fixture.soft_owner == 0 || p_fixture.holder_owner == 0 || p_fixture.soft_owner == p_fixture.holder_owner || p_fixture.bone < 0 || uint32_t(p_fixture.bone) >= bones.size() || bones[p_fixture.bone].part <= PART_FIRM || bones[p_fixture.bone].part >= PART_MAX) {
		return "Invalid independent slab owner or bone.";
	}
	if (!p_fixture.holder_min.is_finite() || !p_fixture.holder_max.is_finite() || p_fixture.holder_min.x > 0 || p_fixture.holder_min.y > 0 || p_fixture.holder_min.z >= 0 || p_fixture.holder_max.x < extent.x || p_fixture.holder_max.y < extent.y || p_fixture.holder_max.z != 0) {
		return "The actual holder box must contain the complete flat slab base.";
	}
	// Generated exact box: eight ordered corners, single soft rigid-frame bone,
	// exactly two consistently outward Godot-clockwise triangles on each side.
	if (p_skin.size() != 8 || p_triangles.size() != 36) {
		return "Only the exact generated eight-corner slab mesh is supported.";
	}
	for (int i = 0; i < 8; i++) {
		const Vector3 expected((i & 4) ? extent.x : 0, (i & 2) ? extent.y : 0, (i & 1) ? extent.z : 0);
		const Skin &v = p_skin[i];
		if (p_fixture.vertex_owner[i] != p_fixture.soft_owner || v.at != expected || v.bones[0] != p_fixture.bone || v.weights[0] != 1.0f) {
			return "The generated slab corner ownership, position or bone is invalid.";
		}
		for (int b = 1; b < 8; b++) {
			if (v.weights[b] != 0.0f) {
				return "The generated slab cannot blend independent bones.";
			}
		}
	}
	uint32_t face_masks[6] = {};
	uint32_t face_counts[6] = {};
	for (uint32_t t = 0; t < p_triangles.size(); t += 3) {
		const uint32_t a = p_triangles[t], b = p_triangles[t + 1], c = p_triangles[t + 2];
		if (a >= 8 || b >= 8 || c >= 8 || a == b || a == c || b == c) {
			return "Invalid generated slab triangle.";
		}
		int axis = -1;
		int side = -1;
		for (int j = 0; j < 3; j++) {
			const uint32_t bit = 4u >> j;
			if ((a & bit) == (b & bit) && (a & bit) == (c & bit)) {
				if (axis >= 0) {
					return "Degenerate generated slab side.";
				}
				axis = j;
				side = (a & bit) ? 1 : 0;
			}
		}
		if (axis < 0) {
			return "A slab triangle is not on a box face.";
		}
		const Vector3 normal = (p_skin[b].at - p_skin[a].at).cross(p_skin[c].at - p_skin[a].at);
		if (!normal.is_finite() || !(normal[axis] * (side ? 1.0f : -1.0f) < 0.0f)) {
			return "A generated slab triangle is not outward clockwise.";
		}
		const int face = axis * 2 + side;
		const uint32_t mask = (1u << a) | (1u << b) | (1u << c);
		if (++face_counts[face] > 2) {
			return "The slab side contains extra triangles.";
		}
		if (face_counts[face] == 1) {
			face_masks[face] = mask;
		} else {
			const uint32_t common = face_masks[face] & mask;
			int first = -1, second = -1;
			for (int i = 0; i < 8; i++) {
				if (common & (1u << i)) {
					if (first < 0) {
						first = i;
					} else if (second < 0) {
						second = i;
					} else {
						return "Repeated generated slab triangle.";
					}
				}
			}
			const int diagonal = first ^ second;
			if (first < 0 || second < 0 || (diagonal != 3 && diagonal != 5 && diagonal != 6)) {
				return "The generated slab faces do not share a true diagonal.";
			}
		}
	}
	for (uint32_t count : face_counts) {
		if (count != 2) {
			return "The generated slab is not closed.";
		}
	}
	const float cell_mass = DENSITY * h * h * h;
	const float cell_area = h * h;
	const float mass_share = cell_mass / 8.0f;
	const float area_share = cell_area / 4.0f;
	if (!Math::is_finite(cell_mass) || !Math::is_finite(cell_area) || !Math::is_finite(mass_share) || mass_share < 1e-9f || area_share <= 0.0f) {
		return "The conforming slab cannot represent its physical mass.";
	}
	// Transactional setup: only a successful, entirely fresh, conforming
	// owner-only cage replaces the destination. The separate holder has no DOFs.
	MathdotFleshBody candidate;
	candidate.bones = bones;
	candidate.cell_size = h;
	candidate.height = extent.y;
	candidate.low = Vector3i();
	candidate.size = n;
	const Vector3i ps = n + Vector3i(1, 1, 1);
	const auto index_of = [&](const Vector3i &p_at) -> uint32_t { return (p_at.x * ps.y + p_at.y) * ps.z + p_at.z; };
	const uint32_t point_count = ps.x * ps.y * ps.z;
	if (point_count > MAX_POINTS) {
		return "The conforming slab exceeds the native point limit.";
	}
	candidate.point_at.resize(point_count);
	LocalVector<ConformingSlabSupport::Node> by_grid;
	by_grid.resize_initialized(point_count);
	for (int x = 0; x < ps.x; x++) {
		for (int y = 0; y < ps.y; y++) {
			for (int z = 0; z < ps.z; z++) {
				const uint32_t i = index_of(Vector3i(x, y, z));
				Point point;
				point.at = Vector3(x, y, z) * h;
				point.weights.add(p_fixture.bone, 1.0f);
				const float depth = MIN(MIN(point.at.x, extent.x - point.at.x), MIN(MIN(point.at.y, extent.y - point.at.y), MIN(point.at.z, extent.z - point.at.z)));
				point.outside = -depth;
				point.near_skin = depth < MAX(h * 1.3f, extent.y * 0.0115f);
				candidate.point_at[i] = candidate.points.size();
				candidate.points.push_back(point);
				by_grid[i].owner = p_fixture.soft_owner;
			}
		}
	}
	for (int x = 0; x < n.x; x++) {
		for (int y = 0; y < n.y; y++) {
			for (int z = 0; z < n.z; z++) {
				Cell cell;
				cell.full = 1.0f;
				cell.stiffness[bones[p_fixture.bone].part] = STIFFNESS[bones[p_fixture.bone].part];
				for (int k = 0; k < 8; k++) {
					// Match the existing native cage corner order, x bit2/z bit0.
					const Vector3i at(x + (k >> 2 & 1), y + (k >> 1 & 1), z + (k & 1));
					const uint32_t grid = index_of(at);
					const uint32_t i = candidate.point_at[grid];
					cell.points[k] = i;
					candidate.points[i].mass += mass_share;
					by_grid[grid].adjacent_cells++;
					if (at.z == 0) {
						by_grid[grid].area += area_share;
					}
				}
				candidate.cells.push_back(cell);
			}
		}
	}
	for (uint32_t i = 0; i < point_count; i++) {
		Point &point = candidate.points[candidate.point_at[i]];
		point.hold = by_grid[i].area * p_fixture.mount_stiffness_per_area;
		if (!Math::is_finite(point.mass) || !Math::is_finite(point.hold) || point.mass < 1e-9f || !Math::is_finite(point.mass * p_firm) || point.hold >= point.mass * p_firm) {
			return "Conforming slab nodes must remain naturally moving under the unchanged sort.";
		}
	}
	candidate.sort(p_firm);
	if (candidate.moving_points != point_count || candidate.moving_cells != candidate.cells.size()) {
		return "The explicit slab must not promote still points.";
	}
	ConformingSlabSupport support;
	support.soft_owner = p_fixture.soft_owner;
	support.holder_owner = p_fixture.holder_owner;
	support.divisions = n;
	support.h = h;
	support.holder_min = p_fixture.holder_min;
	support.holder_max = p_fixture.holder_max;
	support.nodes.resize_initialized(point_count);
	for (uint32_t i = 0; i < point_count; i++) {
		support.nodes[candidate.point_at[i]] = by_grid[i];
	}
	candidate.conforming_slab_active = true;
	candidate.conforming_slab_generation = conforming_slab_generation + 1;
	support.source = this;
	support.generation = candidate.conforming_slab_generation;
	*this = std::move(candidate);
	r_support = std::move(support);
	return String();
}

// Owner-specific Q1 interpolation for this generated cage only. Do not
// change follow() or use this on arbitrary meshes or mixed owner cages.
bool MathdotFleshBody::_follow_conforming_slab(const ConformingSlabSupport &p_support, const Vector3 &p_at, LocalVector<Follow> &r_follow) const {
	if (!conforming_slab_active || p_support.source != this || p_support.generation != conforming_slab_generation || !p_at.is_finite() || p_support.soft_owner == 0 || p_support.holder_owner == 0 || p_support.soft_owner == p_support.holder_owner || p_support.h != cell_size || !Math::is_finite(cell_size) || cell_size <= 0.0f || low != Vector3i() || p_support.divisions != size || p_support.nodes.size() != points.size() || size.x < 1 || size.y < 1 || size.z < 1 || size.x > 2 || size.y > 2 || size.z > 2) {
		return false;
	}
	const Vector3 extent = Vector3(size) * cell_size;
	Vector3 f;
	Vector3i base;
	for (int j = 0; j < 3; j++) {
		if (p_at[j] < 0 || p_at[j] > extent[j]) {
			return false;
		}
		const float p = p_at[j] / cell_size;
		base[j] = MIN(int(Math::floor(p)), size[j] - 1);
		f[j] = p_at[j] == extent[j] ? 1.0f : (p_at[j] - base[j] * cell_size) / cell_size;
		if (base[j] < 0 || !Math::is_finite(f[j]) || f[j] < 0 || f[j] > 1) {
			return false;
		}
	}
	const Vector3i ps = size + Vector3i(1, 1, 1);
	if (point_at.size() != uint32_t(ps.x * ps.y * ps.z)) {
		return false;
	}
	LocalVector<Follow> result;
	for (int k = 0; k < 8; k++) {
		const Vector3i bit(k >> 2 & 1, k >> 1 & 1, k & 1);
		const Vector3i at = base + bit;
		const int32_t i = point_at[(at.x * ps.y + at.y) * ps.z + at.z];
		if (i < 0 || uint32_t(i) >= points.size() || p_support.nodes[i].owner != p_support.soft_owner || points[i].at != Vector3(at) * cell_size) {
			return false;
		}
		const Vector3 share(bit.x ? f.x : 1.0f - f.x, bit.y ? f.y : 1.0f - f.y, bit.z ? f.z : 1.0f - f.z);
		const Vector3 sign(bit.x ? 1.0f : -1.0f, bit.y ? 1.0f : -1.0f, bit.z ? 1.0f : -1.0f);
		Follow one;
		one.point = i;
		one.share = share.x * share.y * share.z;
		one.slope = Vector3(sign.x * share.y * share.z, sign.y * share.x * share.z, sign.z * share.x * share.y) / cell_size;
		// Keep derivative-only opposite-face nodes; their share is exactly zero.
		result.push_back(one);
	}
	r_follow = std::move(result);
	return true;
}
