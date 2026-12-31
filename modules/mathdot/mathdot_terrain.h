/**************************************************************************/
/*  mathdot_terrain.h                                                     */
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

#include "core/io/image.h"
#include "core/object/ref_counted.h"
#include "core/templates/local_vector.h"
#include "core/variant/typed_array.h"

// Land with rivers, the real peaks of rough ground, small files for heights, and patterns for skins.
class MathdotTerrain : public RefCounted {
	GDCLASS(MathdotTerrain, RefCounted);

protected:
	static void _bind_methods();

public:
	static PackedFloat32Array carve_rivers(const Vector2i &p_size, const PackedFloat32Array &p_heights, int p_steps, double p_uplift, double p_strength, double p_softness, double p_cell_size);
	static PackedFloat32Array fill_hollows(const Vector2i &p_size, const PackedFloat32Array &p_heights);
	static PackedFloat32Array drained_cells(const Vector2i &p_size, const PackedFloat32Array &p_heights);
	static TypedArray<Dictionary> find_peaks(const Vector2i &p_size, const PackedFloat32Array &p_heights, double p_min_prominence);

	static PackedByteArray compress_heights(const Vector2i &p_size, const PackedFloat32Array &p_heights, double p_max_error);
	static Dictionary decompress_heights(const PackedByteArray &p_data, int p_level);

	static PackedFloat32Array skin_pattern(const Vector2i &p_size, double p_spacing, double p_stripes, uint64_t p_seed);
};

// Water on a map of heights. It flows down, makes waves, and stays still in a lake.
class MathdotWater : public RefCounted {
	GDCLASS(MathdotWater, RefCounted);

	struct Cell {
		double depth = 0.0;
		double flow[2] = {}; // Depth times speed.
	};

	Vector2i size;
	double cell_size = 1.0;
	double gravity = 9.8;
	double friction = 0.0;
	LocalVector<double> ground;
	LocalVector<Cell> cells;
	LocalVector<Cell> changes;

	void _flow_between(int p_a, int p_b, int p_axis);
	double _get_fastest() const;

protected:
	static void _bind_methods();

public:
	void setup(const Vector2i &p_size, double p_cell_size, const PackedFloat32Array &p_ground);
	void fill(double p_height);
	void add_water(const Vector2i &p_cell, double p_depth);
	void advance(double p_delta);
	double get_volume() const;
	PackedFloat32Array get_depths() const;
	void set_depths(const PackedFloat32Array &p_depths);
	PackedVector2Array get_velocities() const;
	void set_gravity(double p_gravity);
	double get_gravity() const { return gravity; }
	void set_friction(double p_friction);
	double get_friction() const { return friction; }
};

// Wind that goes around buildings.
class MathdotWind : public RefCounted {
	GDCLASS(MathdotWind, RefCounted);

	Vector2i size;
	double cell_size = 1.0;
	// How fast it blows through the right (or lower) side of each cell, for a wind of 1 along X, and for one along Y.
	// There is one more column and row than there are cells.
	LocalVector<double> across[2];
	LocalVector<double> down[2];

protected:
	static void _bind_methods();

public:
	void setup(const Vector2i &p_size, double p_cell_size, const PackedByteArray &p_walls);
	Vector2 sample(const Vector2 &p_position, const Vector2 &p_wind) const;
	Ref<Image> make_image() const;
};
