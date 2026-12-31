/**************************************************************************/
/*  mathdot_scent_tracker.h                                               */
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

// A game-object hypothesis map for sparse, intermittent clues.
class MathdotScentTracker : public RefCounted {
	GDCLASS(MathdotScentTracker, RefCounted);

	PackedFloat64Array belief;

protected:
	static void _bind_methods();

public:
	bool set_prior(const PackedFloat64Array &p_weights);
	PackedFloat64Array get_belief() const { return belief; }
	double get_entropy() const;
	int get_most_likely() const;
	bool observe(const PackedFloat64Array &p_likelihoods, int p_ruled_out = -1);
	double score_action(const PackedFloat64Array &p_distances, const PackedFloat64Array &p_outcome_likelihoods, int p_inspected = -1, bool p_distance_aware = true) const;
	static PackedFloat64Array make_count_likelihoods(const PackedFloat64Array &p_means);
};
