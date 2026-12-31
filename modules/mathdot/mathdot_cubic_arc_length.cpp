/**************************************************************************/
/*  mathdot_cubic_arc_length.cpp                                          */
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


#include "mathdot_cubic_arc_length.h"
#include "mathdot_cubic_arc_length_math.h"

#include "core/object/class_db.h"

void MathdotCubicArcLength::_bind_methods() {
	ClassDB::bind_method(D_METHOD("query", "points", "local_coordinates", "abs_tolerance", "relative_tolerance", "max_depth", "max_nodes", "projected"),
			&MathdotCubicArcLength::query, DEFVAL(0.0), DEFVAL(20), DEFVAL(20001), DEFVAL(true));
}
Dictionary MathdotCubicArcLength::query(const PackedFloat64Array &p_points, bool p_local_coordinates,
		double p_abs_tolerance, double p_relative_tolerance, int64_t p_max_depth, int64_t p_max_nodes, bool p_projected) const {
	using namespace mathdot_cubic_arc_length;
	Dictionary out;
	out["ok"] = false;
	out["status"] = "INVALID_INPUT";
	if (p_points.size() != 12 || p_max_depth < 0 || p_max_depth > 24 || p_max_nodes < 1 || p_max_nodes > 1000000) return out;
	Points p{};
	for (int i = 0; i < 12; ++i) p[i] = p_points[i];
	const ArcResult r = mathdot_cubic_arc_length::query(p, p_local_coordinates, p_abs_tolerance, p_relative_tolerance,
			static_cast<int>(p_max_depth), static_cast<int>(p_max_nodes), p_projected);
	switch (r.status) {
		case ArcStatus::INVALID_INPUT: return out;
		case ArcStatus::UNSUPPORTED_ARITHMETIC: out["status"] = "UNSUPPORTED_ARITHMETIC"; return out;
		case ArcStatus::REFUSED_TOLERANCE: out["status"] = "REFUSED_TOLERANCE"; break;
		case ArcStatus::OK: out["status"] = "OK"; out["ok"] = true; break;
	}
	out["lower"] = r.length.lo;
	out["upper"] = r.length.hi;
	out["midpoint"] = r.midpoint;
	out["radius"] = r.radius;
	out["nodes"] = r.nodes;
	out["max_depth"] = r.max_depth;
	out["projections"] = r.projections;
	out["valid_projections"] = r.valid_projections;
	out["cap"] = r.cap;
	out["line"] = r.line;
	out["point"] = r.point;
	return out;
}
