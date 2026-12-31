/**************************************************************************/
/*  mathdot_graphs.h                                                      */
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

#include "core/object/ref_counted.h"
#include "core/templates/local_vector.h"
#include "core/variant/typed_array.h"

// Networks and maps: circuits, choke points, crowds, routes and formations.
class MathdotGraphs : public RefCounted {
	GDCLASS(MathdotGraphs, RefCounted);

protected:
	static void _bind_methods();

public:
	static Dictionary nearest_labels(int p_point_count, const PackedInt32Array &p_links, const PackedInt64Array &p_costs, const PackedInt32Array &p_seed_points, const PackedInt32Array &p_seed_labels, int p_count, const PackedInt64Array &p_seed_costs);
	static PackedFloat64Array solve_circuit(int p_point_count, const PackedInt32Array &p_wires, const PackedFloat64Array &p_ohms, const Dictionary &p_supplies, const Dictionary &p_loads);
	static PackedFloat64Array link_importance(int p_point_count, const PackedInt32Array &p_links, const PackedFloat64Array &p_weights);
	static PackedFloat64Array balanced_traffic(int p_point_count, const PackedInt32Array &p_roads, const PackedFloat64Array &p_times, const PackedFloat64Array &p_capacities, const PackedFloat64Array &p_travelers, const PackedInt32Array &p_exits, int p_rounds);

	static PackedInt32Array smallest_blockade(const Vector2i &p_size, const PackedInt32Array &p_costs, const Vector2i &p_from, const Vector2i &p_to);
	static TypedArray<PackedVector2Array> different_routes(const Vector2i &p_size, const PackedByteArray &p_walls, const Vector2i &p_from, const Vector2i &p_to, int p_count);

	static PackedInt32Array assign_places(const PackedVector3Array &p_units, const PackedVector3Array &p_places);
	static PackedInt32Array choose_spots(const TypedArray<PackedInt32Array> &p_seen, int p_count, const PackedFloat64Array &p_weights);
	static PackedInt32Array connect_rooms(const PackedInt32Array &p_doors, uint64_t p_seed, bool p_one_piece);
	static TypedArray<Vector2i> find_tour(const Vector2i &p_size, const PackedByteArray &p_walls, uint64_t p_seed);
	static PackedInt32Array find_dodge_spots(int p_point_count, const PackedInt32Array &p_links);
	static Dictionary test_frame(int p_corner_count, const PackedInt32Array &p_beams);
	static Dictionary topple(const Vector2i &p_size, const PackedInt32Array &p_amounts);
};

// A crowd that is so large that it flows. Jams form and clear on their own.
class MathdotCrowdFlow : public RefCounted {
	GDCLASS(MathdotCrowdFlow, RefCounted);

	Vector2i size;
	double cell_size = 1.0;
	double speed = 1.4;
	double jam_density = 5.0;
	PackedByteArray walls;
	PackedFloat64Array density;
	PackedInt32Array exits;
	LocalVector<double> distance; // To the nearest exit.
	LocalVector<bool> is_exit;
	bool distance_dirty = true;
	double left = 0.0;

	void _update_distance();
	void _step(double p_delta);

protected:
	static void _bind_methods();

public:
	void setup(const Vector2i &p_size, double p_cell_size, const PackedByteArray &p_walls, const PackedInt32Array &p_exits);
	void set_speed(double p_speed);
	double get_speed() const { return speed; }
	void set_jam_density(double p_density);
	double get_jam_density() const { return jam_density; }
	void set_density(const PackedFloat64Array &p_density);
	PackedFloat64Array get_density() const { return density; }
	double get_people() const;
	double get_people_left() const { return left; }
	void advance(double p_delta);
};
