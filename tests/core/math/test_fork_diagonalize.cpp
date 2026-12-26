/**************************************************************************/
/*  test_fork_diagonalize.cpp                                             */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_diagonalize)

#include "core/math/basis.h"
#include "core/math/random_pcg.h"

namespace TestForkDiagonalize {

TEST_CASE("[Fork][Basis] The axes of a small matrix are as exact as those of a large one") {
	RandomPCG random(1);
	for (int power = -12; power <= 6; power += 3) {
		const double scale = Math::pow(10.0, (double)power);
		double worst = 0.0;
		double worst_turn = 0.0;
		for (int test = 0; test < 2000; test++) {
			// The inertia of a few random weights.
			double inertia[3][3] = {};
			for (int i = 0; i < 5; i++) {
				const double at[3] = { random.randfn(0.0, 1.0), random.randfn(0.0, 1.0), random.randfn(0.0, 1.0) };
				for (int a = 0; a < 3; a++) {
					for (int b = 0; b < 3; b++) {
						inertia[a][b] += (a == b ? at[0] * at[0] + at[1] * at[1] + at[2] * at[2] : 0.0) - at[a] * at[b];
					}
				}
			}
			Basis matrix;
			double size = 0.0;
			for (int a = 0; a < 3; a++) {
				for (int b = 0; b < 3; b++) {
					matrix.rows[a][b] = inertia[a][b] * scale;
					size += inertia[a][b] * inertia[a][b];
				}
			}
			const Basis turn = matrix.diagonalize();
			// The turn and what is on the diagonal must give the matrix again.
			double error = 0.0;
			for (int a = 0; a < 3; a++) {
				for (int b = 0; b < 3; b++) {
					double sum = 0.0;
					double product = 0.0;
					for (int c = 0; c < 3; c++) {
						sum += (double)turn.rows[c][a] * (matrix.rows[c][c] / scale) * turn.rows[c][b];
						product += (double)turn.rows[c][a] * turn.rows[c][b];
					}
					error += (sum - inertia[a][b]) * (sum - inertia[a][b]);
					worst_turn = MAX(worst_turn, Math::abs(product - (a == b)));
				}
			}
			worst = MAX(worst, Math::sqrt(error / size));
		}
		CAPTURE(power);
		CHECK(worst < 5e-6);
		CHECK(worst_turn < 5e-6);
	}
	Basis none(0, 0, 0, 0, 0, 0, 0, 0, 0);
	CHECK(none.diagonalize() == Basis());
}

} // namespace TestForkDiagonalize
