/**************************************************************************/
/*  fire_walls.h                                                          */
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

#include "core/math/transform_3d.h"
#include "core/templates/hash_map.h"
#include "core/templates/local_vector.h"
#include "core/templates/rid.h"
#include "core/variant/variant.h"

class Node;

// The solid things around a box of gas, taken from the physics world, because that is where
// games already say what can't be walked through.
class MathdotFireWalls {
public:
	static constexpr int MAX_WALLS = 64;
	static constexpr int MAX_POINTS = 6144;
	static constexpr int BYTES = 16 + MAX_WALLS * 96 + MAX_POINTS * 16;

	// Looks for shapes that touch the box. Only allowed while physics is being processed.
	void find(const RID &p_space, const Transform3D &p_box, const Vector3 &p_half, uint32_t p_mask, const Node *p_self, double p_delta);
	// What the graphics card needs, or nothing if it already has that.
	PackedByteArray pack(const Transform3D &p_world_to_box, float p_cell);
	bool is_known() const { return known; }
	bool is_cut() const { return cut; }
	int get_count() const { return walls.size(); }
	void clear();

private:
	enum Kind {
		KIND_BALL,
		KIND_BOX,
		KIND_CAPSULE,
		KIND_CYLINDER,
		KIND_PLANES,
		KIND_TRIANGLES,
	};

	// A shape as the shader wants it, kept as long as the shape is near.
	struct Shape {
		Kind kind = KIND_BALL;
		Vector3 size;
		float narrowest = 0.0;
		bool usable = false;
		bool is_mesh = false;
		LocalVector<Plane> planes;
		PackedVector3Array faces;
		LocalVector<Vector3> near_faces;
		AABB near_for;
		uint64_t used = 0;
	};

	struct Wall {
		RID shape;
		Transform3D place;
		Vector3 speed;
	};

	struct Body {
		Vector3 origin;
		uint64_t used = 0;
	};

	LocalVector<Wall> walls;
	HashMap<RID, Shape> shapes;
	HashMap<RID, Body> bodies;
	PackedByteArray last;
	RID query;
	Vector3 query_half;
	uint64_t round = 0;
	bool known = false;
	bool cut = false;

	static void _read(const RID &p_shape, Shape &r_shape);

public:
	MathdotFireWalls() {}
	~MathdotFireWalls();
	MathdotFireWalls(const MathdotFireWalls &) = delete;
	void operator=(const MathdotFireWalls &) = delete;
};
