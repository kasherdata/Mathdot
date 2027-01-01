/**************************************************************************/
/*  mathdot_flesh_body.h                                                  */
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

#include "core/math/aabb.h"
#include "core/math/transform_3d.h"
#include "core/string/ustring.h"
#include "core/templates/local_vector.h"
#include "core/variant/variant.h"

// Fills a figure with flesh and bones: a cage of cubes, each with its stiffness, that hangs on the skeleton at rest.
// Needs no graphics card.
class MathdotFleshBody {
public:
	static constexpr uint32_t MAX_POINTS = (1 << 18) - 1; // The skin counts them with 18 bits.

	enum Part {
		PART_FIRM, // Hands, feet and everything unknown. Doesn't move.
		PART_HEAD,
		PART_NECK,
		PART_SHOULDER,
		PART_CHEST, // From the ribs to the collarbones.
		PART_RIBS, // The lower ribs.
		PART_BELLY,
		PART_HIPS,
		PART_UPPER_ARM,
		PART_FOREARM,
		PART_THIGH,
		PART_CALF,
		PART_MAX,
	};

	struct Bone {
		String name;
		int parent = -1;
		Vector3 rest; // Where it starts, in the space of the skeleton.
		Part part = PART_FIRM;
		int side = 0; // 1 left, -1 right.
	};

	// A point of the skin with the bones that move it.
	struct Skin {
		Vector3 at;
		int bones[8] = {};
		float weights[8] = {};
	};

	struct Weights {
		int bones[4] = {};
		float weights[4] = {};

		void add(int p_bone, float p_weight);
		void add(const Weights &p_other, float p_share);
		void normalize();
		int strongest() const;
	};

	struct Point {
		Vector3 at;
		Weights weights;
		float mass = 0.0f; // Kilograms at a scale of 1 meter for each unit.
		float hold = 0.0f; // Stiffness of the bone's hold, before the division by the mass.
		float muscle = 1.0f; // How much of its flesh can be muscle. 0 in the breasts.
		float outside = 0.0f; // Distance from the skin, in units of the skeleton.
		bool near_skin = false;
		uint32_t skip = 0;
	};

	struct Cell {
		uint32_t points[8] = {};
		float stiffness[PART_MAX] = {}; // Pascals from each part, so that parts can be made softer later.
		float full = 0.0f; // How much of it lies in the body.
		bool loose = true; // Whether bone leaves any of its points free. Known after sort().
	};

	// A limb as others feel it.
	struct Limb {
		Vector3 from;
		Vector3 to;
		float radius_from = 0.0f;
		float radius_to = 0.0f;
		int bone = 0;
		int bone_to = 0; // Moves the other end. The same bone, except for fingers.
	};

	// One thing that a point of a mesh follows.
	struct Follow {
		uint32_t point = 0;
		float share = 0.0f;
		Vector3 slope;
	};

	LocalVector<Bone> bones;
	LocalVector<Point> points;
	LocalVector<Cell> cells;
	LocalVector<Limb> limbs;
	float cell_size = 0.0f;
	float height = 0.0f;
	uint32_t moving_points = 0; // These come first. Bone holds the others still, and nothing presses on them.
	uint32_t moving_cells = 0; // The same for cells: these have a point that moves.

	static Part part_of(const String &p_name, int &r_side);
	static float get_default_stiffness(Part p_part);
	void name_parts(const Dictionary &p_own);
	// The turn, in steps of 90 degrees, after which the figure looks along positive Z. Judged by its feet.
	Basis find_front() const;
	// Guesses the build from the shape of arms and legs: 0 is lean and muscular, 0.5 average, 1 heavy.
	float guess_fat(const LocalVector<Skin> &p_skin) const;
	// An empty text, or what is wrong.
	String build(const LocalVector<Skin> &p_skin, const LocalVector<uint32_t> &p_triangles, float p_cell_size);
	// Puts neighbors side by side, and what bone holds more firmly than this (for each kilogram) at the end.
	void sort(float p_firm);
	void follow(const Vector3 &p_at, LocalVector<Follow> &r_follow) const;

private:
	// Internal generated neutral fixture only. Not script-bound or selected by
	// the ordinary mesh/cage path. A caller must establish actual mesh/collider
	// ownership and the co-moving rigid frame before constructing this record.
	friend class MathdotFlesh3D;
	friend struct MathdotFleshConformingSlabTest;
	struct ConformingSlabFixture {
		Vector3i divisions; // deliberately restricted to 1 or 2 on each axis
		float h = 0.0f;
		float mount_stiffness_per_area = 0.0f; // N/m^3, explicit test spring
		uint64_t soft_owner = 0;
		uint64_t holder_owner = 0;
		uint64_t vertex_owner[8] = {};
		Vector3 holder_min;
		Vector3 holder_max; // top exactly z=0; separate actual rigid box
		int bone = -1;
	};
	struct ConformingSlabSupport {
		struct Node {
			uint64_t owner = 0;
			float area = 0.0f; // actual mounted base area associated with this sorted point
			uint32_t adjacent_cells = 0;
		};
		const MathdotFleshBody *source = nullptr;
		uint64_t generation = 0;
		uint64_t soft_owner = 0;
		uint64_t holder_owner = 0;
		Vector3i divisions;
		float h = 0.0f;
		Vector3 holder_min;
		Vector3 holder_max;
		LocalVector<Node> nodes; // sorted point indices
	};
	String _build_conforming_slab(const ConformingSlabFixture &p_fixture, const LocalVector<Skin> &p_skin, const LocalVector<uint32_t> &p_triangles, float p_firm, ConformingSlabSupport &r_support);
	bool _follow_conforming_slab(const ConformingSlabSupport &p_support, const Vector3 &p_at, LocalVector<Follow> &r_follow) const;

	bool conforming_slab_active = false;
	uint64_t conforming_slab_generation = 0;
	Vector3i low; // First cell of the coarse grid.
	Vector3i size;
	LocalVector<int32_t> point_at; // For each corner of the coarse grid.

	int _find(Part p_part, int p_side) const;
	void _make_limbs(const LocalVector<Skin> &p_skin);
	void _skip_limbs();
};
