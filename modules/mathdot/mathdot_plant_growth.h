/**************************************************************************/
/*  mathdot_plant_growth.h                                                */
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

#include "core/math/random_pcg.h"
#include "core/math/vector2.h"
#include "core/math/vector3.h"
#include "core/math/vector3i.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"

// The surface of a garment, as modeled.
class MathdotGarmentSurface {
public:
	static constexpr int MOST_BONES = 8;

	// A place on the surface.
	struct Place {
		uint32_t triangle = 0;
		float b = 0.0f; // How much of the second and third corner is in it.
		float c = 0.0f;
	};

	struct Vertex {
		Vector3 rest;
		float plants = 1.0f; // How well plants grow here.
		float flowers = 1.0f;
		float bark = 1.0f;
		int bones[MOST_BONES] = {};
		float weights[MOST_BONES] = {};
		int bone_count = 0;
	};

	struct Triangle {
		uint32_t corners[3] = {};
		Vector3 normal;
		float side = 1.0f; // -1 if the outside is on the other side of the cross product.
		uint32_t part = 0; // Triangles that hang together have the same number.
	};

	LocalVector<Vertex> vertices;
	LocalVector<Triangle> triangles;

private:
	float cell = 0.05f;
	HashMap<Vector3i, LocalVector<uint32_t>> grid;

public:
	void clear();
	// Call it once all triangles are there. Leaves out those without an area.
	void finish();
	Vector3 get_point(const Place &p_place) const;
	// The closest place within p_reach. If p_part isn't UINT32_MAX, only on that part.
	bool find_closest(const Vector3 &p_point, const Vector3 &p_normal, uint32_t p_part, float p_reach, Place &r_place) const;
	// Even places, no two closer than p_spacing.
	void scatter(float p_spacing, RandomPCG &p_random, int p_most, LocalVector<Place> &r_places) const;
};

// How a plant grows over a garment, blooms, withers and closes its gaps. It knows nothing about drawing.
// Bare spots call the nearest shoot. A growing tip keeps the buds behind it asleep. All drink from one pool of sap.
class MathdotPlantGrowth {
public:
	static constexpr uint32_t NONE = UINT32_MAX;

	struct Spot {
		Vector3 position;
		Vector3 normal;
		uint32_t part = 0;
		float flowers = 0.0f;
		uint32_t nearest = NONE;
		float distance = 1e9f;
		int tries = 0;
		float wound = 0.0f;
	};

	// A piece of stem and the leaf at its end.
	struct Node {
		MathdotGarmentSurface::Place place;
		Vector3 position; // As modeled.
		Vector3 normal;
		Vector3 direction;
		Vector3 side_axis;
		Vector2 along; // The direction again, along the two edges of the triangle, so that it follows a garment that moves.
		uint32_t parent = NONE;
		uint32_t flower = NONE;
		uint32_t part = 0;
		int depth = 0;
		int kids = 0;
		float flowers = 0.0f;
		float seed = 0.0f;
		float side = 1.0f;
		float heart_distance = 0.0f;
		float born = 0.0f;
		float grown = 0.0f; // Of the leaf, and of the stem the first time.
		float stem = 0.0f;
		float wilt = 0.0f;
		float brown = 0.0f;
		float shock = 0.0f;
		float uneven = 0.0f; // How late it feels gloom.
		float hold = 1.0f;
		float load = 1.0f;
		float light = 0.5f; // What the leaf got lately.
		float fold = 0.0f;
		bool leaf = true;
		bool dead = false;

		// Where the leaf turned: along the side axis, the direction and the normal.
		Vector3 facing = Vector3(0, 0, 1);
		Vector3 sun; // In the same axes, from whoever draws.

		// How it shakes. In radians, in the world.
		Vector3 swing;
		Vector3 swing_speed;
		Vector3 last_position;
		Vector3 last_speed;
	};

	struct Flower {
		uint32_t node = 0;
		float grown = 0.0f;
		float open = 0.0f;
		float wilt = 0.0f;
		float age = 0.0f;
		float life = 60.0f;
		float lost = 0.0f; // The part of the petals that fell.
		float hip = 0.0f;
		float mood = 0.0f;
		float seed = 0.0f;
		float size = 0.04f;
		int petals = 13;
		bool gone = false;
		Vector3 facing = Vector3(0, 0, 1);
		Vector3 swing;
		Vector3 swing_speed;
	};

	enum FallenKind {
		FALLEN_LEAF,
		FALLEN_PETAL,
	};

	struct Fallen {
		FallenKind kind = FALLEN_LEAF;
		MathdotGarmentSurface::Place place;
		float size = 1.0f;
		float brown = 0.0f;
		float mood = 0.0f;
	};

	// What may be changed at any time.
	float step = 0.0235f;
	float reach = 0.1f;
	static constexpr float USUAL_PACE = 8.5f; // Steps in a second.
	float pace = USUAL_PACE;
	uint32_t most_nodes = 4600;
	uint32_t most_flowers = 200;
	float flower_amount = 1.0f;
	float flower_size = 0.04f;
	float flower_life = 60.0f;
	int petals = 0; // 0 for 13 or 21.
	float sap_rate = 0.04f;
	float joy_goal = 0.0f;
	float guard_goal = 0.0f;
	float gloom_goal = 0.0f;
	float wither_time = 30.0f; // Seconds in which all wither.
	float least_leaves = 0.85f; // The share of leaves that never fall by withering.
	float sun_follow = 1.0f;
	float sun_time = 4.0f;

	float sap = 1.0f;
	float joy = 0.0f;
	float guard = 0.0f;
	float gloom = 0.0f;
	float average_wilt = 0.0f;
	float time = 0.0f;
	int deepest = 1;

	const MathdotGarmentSurface *surface = nullptr;
	LocalVector<Spot> spots;
	LocalVector<Node> nodes;
	LocalVector<Flower> flowers;
	LocalVector<Fallen> fallen; // Whoever draws takes them out.

private:
	struct Call {
		Vector3 pull;
		float wound = 0.0f;
		LocalVector<uint32_t> spots;
	};

	struct Touch {
		Vector3 position;
		float time = 0.0f;
	};

	static constexpr float WAVE_SPEED = 0.55f;
	static constexpr float TOUCH_SPEED = 0.45f;
	static constexpr float TOUCH_REACH = 0.42f;
	static constexpr float TIP_HOLD = 0.87f;
	static constexpr float WAKE = 0.16f;
	static constexpr float NODE_COST = 0.00012f;

	RandomPCG random;
	Vector3 heart;
	LocalVector<uint32_t> roots;
	HashMap<Vector3i, LocalVector<uint32_t>> spot_grid;
	HashMap<Vector3i, LocalVector<uint32_t>> node_grid;
	LocalVector<Touch> touches;
	LocalVector<Vector2> log; // Joy and guard, 20 times a second.
	float log_debt = 0.0f;
	float debt = 0.0f;

	Vector3i _cell(const Vector3 &p_point) const { return Vector3i((p_point / reach).floor()); }
	template <typename F>
	void _around(const HashMap<Vector3i, LocalVector<uint32_t>> &p_grid, const Vector3 &p_point, F p_function) const;
	uint32_t _add_node(const Vector3 &p_position, const Vector3 &p_direction, const MathdotGarmentSurface::Place &p_place, uint32_t p_parent, float p_flowers);
	void _grow_flowers(float p_delta);
	void _run_hold();
	void _remove_dead();
	void _drop(const Node &p_node, FallenKind p_kind, const Flower *p_flower = nullptr);

public:
	void setup(const MathdotGarmentSurface *p_surface, const Vector3 &p_heart, float p_spacing, int p_roots, uint64_t p_seed);
	void restart();
	// Gloom spreads outward from the heart, in patches, and no two neighbors go together.
	static float get_uneven(const Vector3 &p_position, float p_seed, float p_far_out);
	float get_gloom(float p_uneven) const;
	float get_wither_step(float p_from, float p_to, float p_seed, float p_delta) const;
	float get_brown_step(float p_wilt, float p_brown, float p_seed, float p_delta) const;
	bool is_staying(float p_seed) const { return Math::fposmod(p_seed * 57.31f, 1.0f) < least_leaves; }
	Vector3 get_heart() const { return heart; }
	int grow_step();
	void advance(float p_delta, bool p_growing = true);
	void touch(const Vector3 &p_position);
	int cut(const Vector3 &p_position, float p_radius);
	// What a place knows by now of the mood that spreads from the heart.
	Vector2 get_heard(float p_heart_distance) const;
	float get_fold(const Vector3 &p_position) const;
	float get_coverage() const;

	// A direction on the surface along the two edges of a triangle.
	static Vector2 get_along(const MathdotGarmentSurface &p_surface, uint32_t p_triangle, const Vector3 &p_direction);

	// Turns a blade or flower toward the sun by the sine law of phototropism: the pull is strongest from the side.
	static void turn_to_sun(Vector3 &r_facing, const Vector3 &p_rest, const Vector3 &p_sun, float p_light, float p_follow, float p_time, float p_delta);
};
