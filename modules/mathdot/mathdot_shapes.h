/**************************************************************************/
/*  mathdot_shapes.h                                                      */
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

#include "mathdot_sparse.h"

#include "core/object/ref_counted.h"
#include "core/variant/typed_array.h"

// Cables, knots, dice and tiles.
class MathdotShapes : public RefCounted {
	GDCLASS(MathdotShapes, RefCounted);

protected:
	static void _bind_methods();

public:
	static PackedVector3Array hanging_cable(const Vector3 &p_from, const Vector3 &p_to, double p_length, int p_point_count, const Vector3 &p_down);
	static int count_links(const PackedVector3Array &p_loop_a, const PackedVector3Array &p_loop_b);

	static int find_die_face(const PackedVector3Array &p_faces, const Basis &p_basis, const Vector3 &p_up);
	static Basis turn_die(const PackedVector3Array &p_faces, int p_landed, int p_wanted);

	static Dictionary simplify_tile(int p_neighbors, bool p_mirror);
	static Dictionary simplify_corners(int p_corners, bool p_mirror);
	static Dictionary canonical_tile_grid(const PackedInt32Array &p_cells, int p_side, bool p_mirror = true);
	static Dictionary canonical_wang_edges(const PackedInt32Array &p_edges, bool p_mirror = true);
	static Dictionary canonical_wang_corners(const PackedInt32Array &p_corners, bool p_mirror = true);
	static int64_t count_wang_orbits(int64_t p_colors, bool p_mirror = true);

	static Vector2 ring_to_tiles(const Vector2 &p_position, double p_inner_radius, int p_around, int p_spiral);
	static Vector2 tiles_to_ring(const Vector2 &p_tiles, double p_inner_radius, int p_around, int p_spiral);

	static Dictionary pack_rects(const PackedVector2Array &p_sizes);

	static PackedVector2Array get_spectre_outline();
	static TypedArray<Transform2D> place_spectres(const Rect2 &p_area, double p_edge);
};

// Walking distances over the surface of any mesh.
class MathdotSurface : public RefCounted {
	GDCLASS(MathdotSurface, RefCounted);

	LocalVector<int> welded; // Vertices at the same place count as one.
	LocalVector<Vector3> points;
	LocalVector<int> triangles;
	LocalVector<int> groups; // Which separate piece a point belongs to.
	LocalVector<double> areas;
	MathdotSparseSolver heat;
	MathdotSparseSolver potential;

protected:
	static void _bind_methods();

public:
	void setup(const PackedVector3Array &p_vertices, const PackedInt32Array &p_indices);
	PackedFloat32Array get_distances(const PackedInt32Array &p_from) const;
	PackedVector3Array get_directions(const PackedFloat32Array &p_distances) const;
};
