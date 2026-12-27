/**************************************************************************/
/*  mathdot_surface_flow.h                                                      */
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
#include "core/variant/variant.h"

#include "mathdot_surface_flow_math.h"

class MathdotSurfaceFlow : public RefCounted {
	GDCLASS(MathdotSurfaceFlow, RefCounted);

	MathdotSurfaceFlowMath::Flow flow;
	MathdotSurfaceFlowMath::Field spin, psi;

protected:
	static void _bind_methods();

public:
	bool setup(const PackedVector3Array &p_vertices, const PackedInt32Array &p_triangles, const PackedFloat64Array &p_spin);
	bool set_spin(const PackedFloat64Array &p_spin);
	bool step(double p_dt, double p_anticipated_vorticity = 0.0);
	PackedFloat64Array get_spin() const;
	PackedFloat64Array get_streamfunction() const;
	PackedVector3Array get_face_velocities() const;
	double get_energy() const;
	double get_enstrophy() const;
	double get_minimum_altitude() const;
};
