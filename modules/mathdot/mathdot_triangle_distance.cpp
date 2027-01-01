/**************************************************************************/
/*  mathdot_triangle_distance.cpp                                           */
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


#include "mathdot_triangle_distance.h"
#include "mathdot_triangle_distance_math.h"

#include "core/object/class_db.h"

void MathdotTriangleDistance::_bind_methods() {
	ClassDB::bind_method(D_METHOD("query", "points", "normalized_abs_tolerance", "relative_tolerance"), &MathdotTriangleDistance::query, DEFVAL(0.0));
}

Dictionary MathdotTriangleDistance::query(const PackedFloat64Array &p_points, double p_normalized_abs_tolerance, double p_relative_tolerance) const {
	using namespace mathdot_triangle_distance;
	Dictionary result;
	result["ok"] = false;
	result["feature"] = "UNCERTAIN";
	if (p_points.size() != 12) {
		result["status"] = "INVALID_INPUT";
		return result;
	}
	Points points{};
	for (int i = 0; i < 12; i++) {
		points[i] = p_points[i];
	}
	const Result got = mathdot_triangle_distance::query(points, p_normalized_abs_tolerance, p_relative_tolerance);
	switch (got.status) {
		case Status::INVALID_INPUT:
			result["status"] = "INVALID_INPUT";
			return result;
		case Status::UNSUPPORTED_ARITHMETIC:
			result["status"] = "UNSUPPORTED_ARITHMETIC";
			return result;
		case Status::REFUSED_TOLERANCE:
			result["status"] = "REFUSED_TOLERANCE";
			break;
		case Status::OK:
			result["status"] = "OK";
			break;
	}
	switch (got.feature) {
		case Feature::FACE: result["feature"] = "FACE"; break;
		case Feature::BOUNDARY: result["feature"] = "BOUNDARY"; break;
		case Feature::DEGENERATE: result["feature"] = "DEGENERATE"; break;
		default: break;
	}
	result["scale_exp"] = got.scale_exp;
	if (got.status != Status::OK) {
		return result;
	}
	result["ok"] = true;
	result["normalized_squared_lower"] = got.squared.lo;
	result["normalized_squared_upper"] = got.squared.hi;
	result["normalized_distance_lower"] = got.distance.lo;
	result["normalized_distance_upper"] = got.distance.hi;
	return result;
}
