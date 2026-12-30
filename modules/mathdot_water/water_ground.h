/**************************************************************************/
/*  water_ground.h                                                        */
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
#include "core/math/face3.h"
#include "core/math/rect2.h"
#include "core/templates/local_vector.h"

// Looks at the ground under and around the water once, and works out what the surface needs to
// know about it: depth, distance to the shore, when swell arrives, how sheltered a place is, and
// where a river's current goes.
class MathdotWaterGround {
	int width = 0;
	int height = 0;
	float cell = 1.0;
	Vector2 corner;

	struct Column {
		float above = 1e20;
		float below = -1e20;
		bool above_faces_up = false;
	};
	LocalVector<Column> columns;
	LocalVector<float> level; // Height of the calm water, not a number where there is none.
	LocalVector<float> along; // 0 at the start of a river, 1 at its end.
	LocalVector<float> depth;
	LocalVector<float> shore;
	LocalVector<float> arrival;
	LocalVector<float> openness;
	LocalVector<Vector2> velocity;
	LocalVector<float> white;

	int _at(int p_x, int p_y) const { return p_y * width + p_x; }
	void _march(LocalVector<float> &r_time, const LocalVector<float> &p_slowness) const;

public:
	void setup(const Rect2 &p_area, int p_resolution);
	void set_flat_level() { level.clear(); }
	void add_river_face(const Vector3 p_points[3], const float p_along[3]);
	void add_face(const Face3 &p_face);

	void solve_depth(float p_default_depth, bool p_land_outside_level);
	void solve_shore();
	void solve_swell(const Vector2 &p_direction, float p_period);
	void solve_openness(const Vector2 &p_direction);
	void solve_flow(float p_speed);

	Vector4 get_rect() const;
	Ref<Image> get_bed_image() const;
	Ref<Image> get_flow_image() const;
	float get_depth_at(const Vector2 &p_point) const;
	Vector2 get_velocity_at(const Vector2 &p_point) const;
	bool is_empty() const { return depth.is_empty(); }
};

// A picture that repeats: ranked bubbles for foam, distance to cell borders, slow noise.
Ref<Image> mathdot_water_make_pattern(int p_size);
