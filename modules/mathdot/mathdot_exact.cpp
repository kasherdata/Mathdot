/**************************************************************************/
/*  mathdot_exact.cpp                                                     */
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


#include "mathdot_exact.h"

#include "core/object/class_db.h"

#include <cfloat>
#include <cmath>
#include <cstring>

// The math library of each system may round sin() and the like in its own way. IEEE 754 defines exactly what +, -, *, /
// and the square root return, so what is made from only those is the same everywhere. For that, the compiler must not
// join a multiplication and an addition into one step. Godot already builds with -ffp-contract=off for that reason.

// The numbers and formulas of the functions from here to log() come from fdlibm, which has this notice:
//
// ====================================================
// Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.
//
// Developed at SunPro, a Sun Microsystems, Inc. business.
// Permission to use, copy, modify, and distribute this
// software is freely granted, provided that this notice
// is preserved.
// ====================================================

static double kernel_sin(double p_x, double p_rest) {
	const double z = p_x * p_x;
	const double v = z * p_x;
	const double r = 8.33333333332248946124e-03 + z * (-1.98412698298579493134e-04 + z * (2.75573137070700676789e-06 + z * (-2.50507602534068634195e-08 + z * 1.58969099521155010221e-10)));
	return p_x - ((z * (0.5 * p_rest - v * r) - p_rest) - v * -1.66666666666666324348e-01);
}

static double kernel_cos(double p_x, double p_rest) {
	const double z = p_x * p_x;
	const double r = z * (4.16666666666666019037e-02 + z * (-1.38888888888741095749e-03 + z * (2.48015872894767294178e-05 + z * (-2.75573143513906633035e-07 + z * (2.08757232129817482790e-09 + z * -1.13596475577881948265e-11)))));
	const double half = 0.5 * z;
	const double w = 1.0 - half;
	return w + (((1.0 - w) - half) + (z * r - p_x * p_rest));
}

// Takes away quarter turns until the angle is between -45 and 45 degrees. Returns how many, from 0 to 3.
static int reduce_angle(double p_angle, double &r_x, double &r_rest) {
	double angle = p_angle;
	if (angle > 1e6 || angle < -1e6) {
		// Such an angle isn't good to more than a few digits anyway. The remainder is exact on all systems.
		angle = std::fmod(angle, Math::TAU);
	}
	const double turns = std::floor(angle * 6.36619772367581382433e-01 + 0.5);
	// A quarter turn in three parts, the first two of which have zeros at the end, so that the products are exact.
	double r = angle - turns * 1.57079632673412561417e+00;
	double w = turns * 6.07710050650619224932e-11;
	const double before = r;
	r_x = r - w;
	if (std::fabs(r_x) < 1e-4) {
		// Nearly a whole number of quarter turns. Use more digits.
		w = turns * 6.07710050630396597660e-11;
		r = before - w;
		w = turns * 2.02226624879595063154e-21 - ((before - r) - w);
		r_x = r - w;
	}
	r_rest = (r - r_x) - w;
	return (int)((int64_t)turns & 3);
}

double MathdotExact::sin(double p_angle) {
	if (!Math::is_finite(p_angle)) {
		return Math::NaN;
	}
	double x;
	double rest;
	switch (reduce_angle(p_angle, x, rest)) {
		case 0:
			return p_angle == 0.0 ? p_angle : kernel_sin(x, rest);
		case 1:
			return kernel_cos(x, rest);
		case 2:
			return -kernel_sin(x, rest);
		default:
			return -kernel_cos(x, rest);
	}
}

double MathdotExact::cos(double p_angle) {
	if (!Math::is_finite(p_angle)) {
		return Math::NaN;
	}
	double x;
	double rest;
	switch (reduce_angle(p_angle, x, rest)) {
		case 0:
			return kernel_cos(x, rest);
		case 1:
			return -kernel_sin(x, rest);
		case 2:
			return -kernel_cos(x, rest);
		default:
			return kernel_sin(x, rest);
	}
}

double MathdotExact::tan(double p_angle) {
	return sin(p_angle) / cos(p_angle);
}

static double positive_atan(double p_x) {
	static constexpr double HIGH[4] = { 4.63647609000806093515e-01, 7.85398163397448278999e-01, 9.82793723247329054082e-01, 1.57079632679489655800e+00 };
	static constexpr double LOW[4] = { 2.26987774529616870924e-17, 3.06161699786838301793e-17, 1.39033110312309984516e-17, 6.12323399573676603587e-17 };
	double x = p_x;
	int part = -1;
	if (x >= 2.4375) {
		part = 3;
		x = -1.0 / x;
	} else if (x >= 1.1875) {
		part = 2;
		x = (x - 1.5) / (1.0 + 1.5 * x);
	} else if (x >= 0.6875) {
		part = 1;
		x = (x - 1.0) / (x + 1.0);
	} else if (x >= 0.4375) {
		part = 0;
		x = (2.0 * x - 1.0) / (2.0 + x);
	}
	const double z = x * x;
	const double w = z * z;
	const double s1 = z * (3.33333333333329318027e-01 + w * (1.42857142725034663711e-01 + w * (9.09088713343650656196e-02 + w * (6.66107313738753120669e-02 + w * (4.97687799461593236017e-02 + w * 1.62858201153657823623e-02)))));
	const double s2 = w * (-1.99999999998764832476e-01 + w * (-1.11111104054623557880e-01 + w * (-7.69187620504482999495e-02 + w * (-5.83357013379057348645e-02 + w * -3.65315727442169155270e-02))));
	if (part < 0) {
		return x - x * (s1 + s2);
	}
	return HIGH[part] - ((x * (s1 + s2) - LOW[part]) - x);
}

double MathdotExact::atan2(double p_y, double p_x) {
	if (std::isnan(p_x) || std::isnan(p_y)) {
		return Math::NaN;
	}
	const bool left = std::signbit(p_x);
	const double y = std::fabs(p_y);
	const double x = std::fabs(p_x);
	double angle;
	if (y == 0.0) {
		angle = 0.0;
	} else if (x == 0.0) {
		angle = Math::PI / 2.0;
	} else if (std::isinf(x) && std::isinf(y)) {
		angle = Math::PI / 4.0;
	} else {
		angle = positive_atan(y / x);
	}
	if (left) {
		angle = Math::PI - (angle - 1.2246467991473531772e-16);
	}
	return std::signbit(p_y) ? -angle : angle;
}

// Multiplies by 2 to the power of p_power, also where one factor would be too large.
static double scale_by_power(double p_x, int p_power) {
	double x = p_x;
	int power = p_power;
	while (power != 0) {
		const int part = CLAMP(power, -1000, 1000);
		const uint64_t bits = (uint64_t)(part + 1023) << 52;
		double factor;
		memcpy(&factor, &bits, 8);
		x *= factor;
		power -= part;
	}
	return x;
}

double MathdotExact::exp(double p_x) {
	if (std::isnan(p_x)) {
		return p_x;
	}
	if (p_x > 7.09782712893383973096e+02) {
		return Math::INF;
	}
	if (p_x < -7.45133219101941108420e+02) {
		return 0.0;
	}
	const double k = std::floor(1.44269504088896338700e+00 * p_x + 0.5);
	const double high = p_x - k * 6.93147180369123816490e-01;
	const double low = k * 1.90821492927058770002e-10;
	const double x = high - low;
	const double t = x * x;
	const double c = x - t * (1.66666666666666019037e-01 + t * (-2.77777777770155933842e-03 + t * (6.61375632143793436117e-05 + t * (-1.65339022054652515390e-06 + t * 4.13813679705723846039e-08))));
	const double y = 1.0 - ((low - (x * c) / (2.0 - c)) - high);
	// The first step keeps the result in range, so that only the second one can round.
	return k < -1000.0 ? scale_by_power(scale_by_power(y, 100), (int)k - 100) : scale_by_power(y, (int)k);
}

double MathdotExact::log(double p_x) {
	if (std::isnan(p_x) || p_x < 0.0) {
		return Math::NaN;
	}
	if (p_x == 0.0) {
		return -Math::INF;
	}
	if (std::isinf(p_x)) {
		return p_x;
	}
	int k = 0;
	double x = p_x;
	if (x < DBL_MIN) {
		x *= 18014398509481984.0; // 2^54.
		k = -54;
	}
	uint64_t bits;
	memcpy(&bits, &x, 8);
	k += (int)(bits >> 52) - 1023;
	bits = (bits & 0xfffffffffffffULL) | 0x3ff0000000000000ULL;
	memcpy(&x, &bits, 8);
	if (x > Math::SQRT2) {
		x *= 0.5;
		k++;
	}
	const double f = x - 1.0;
	const double s = f / (2.0 + f);
	const double z = s * s;
	const double w = z * z;
	const double t1 = w * (3.999999999940941908e-01 + w * (2.222219843214978396e-01 + w * 1.531383769920937332e-01));
	const double t2 = z * (6.666666666666735130e-01 + w * (2.857142874366239149e-01 + w * (1.818357216161805012e-01 + w * 1.479819860511658591e-01)));
	const double r = t1 + t2;
	const double half = 0.5 * f * f;
	const double dk = k;
	return dk * 6.93147180369123816490e-01 - ((half - (s * (half + r) + dk * 1.90821492927058770002e-10)) - f);
}

double MathdotExact::pow(double p_base, double p_exponent) {
	if (p_exponent == 0.0) {
		return 1.0;
	}
	const bool whole = std::floor(p_exponent) == p_exponent;
	if (whole && std::fabs(p_exponent) <= 64.0) {
		// Whole powers by multiplying.
		double result = 1.0;
		double square = p_base;
		for (int n = (int)std::fabs(p_exponent); n > 0; n >>= 1) {
			if (n & 1) {
				result *= square;
			}
			square *= square;
		}
		return p_exponent < 0.0 ? 1.0 / result : result;
	}
	if (p_base == 0.0) {
		return p_exponent > 0.0 ? 0.0 : Math::INF;
	}
	if (p_base < 0.0) {
		if (!whole) {
			return Math::NaN;
		}
		const double result = exp(p_exponent * log(-p_base));
		return std::fmod(p_exponent, 2.0) == 0.0 ? result : -result;
	}
	return exp(p_exponent * log(p_base));
}

// Whole numbers don't round, so their order can't matter. They are kept in two halves, so that no sum gets too large.
struct ExactSum {
	int64_t high = 0;
	int64_t low = 0;

	bool add(double p_value, double p_unit) {
		const double units = std::floor(p_value / p_unit + 0.5);
		ERR_FAIL_COND_V_MSG(!(std::fabs(units) < 9.0e15), false, "A number is too large for this unit, or not a number.");
		const int64_t whole = (int64_t)units;
		high += whole >> 32;
		low += whole & 0xffffffff;
		return true;
	}
	double get(double p_unit) const {
		const int64_t carry = low >> 32;
		return ((double)(high + carry) * 4294967296.0 + (double)(low & 0xffffffff)) * p_unit;
	}
};

double MathdotExact::add_up(const PackedFloat64Array &p_values, double p_unit) {
	ERR_FAIL_COND_V_MSG(!(p_unit > 0.0), Math::NaN, "The unit must be above 0.");
	ExactSum sum;
	for (const double value : p_values) {
		if (!sum.add(value, p_unit)) {
			return Math::NaN;
		}
	}
	return sum.get(p_unit);
}

Vector3 MathdotExact::add_up_vectors(const PackedVector3Array &p_values, double p_unit) {
	const Vector3 invalid(Math::NaN, Math::NaN, Math::NaN);
	ERR_FAIL_COND_V_MSG(!(p_unit > 0.0), invalid, "The unit must be above 0.");
	ExactSum sums[3];
	for (const Vector3 &value : p_values) {
		for (int i = 0; i < 3; i++) {
			if (!sums[i].add(value[i], p_unit)) {
				return invalid;
			}
		}
	}
	return Vector3(sums[0].get(p_unit), sums[1].get(p_unit), sums[2].get(p_unit));
}

void MathdotExact::_bind_methods() {
	ClassDB::bind_static_method("MathdotExact", D_METHOD("sin", "angle"), &MathdotExact::sin);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("cos", "angle"), &MathdotExact::cos);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("tan", "angle"), &MathdotExact::tan);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("atan2", "y", "x"), &MathdotExact::atan2);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("exp", "x"), &MathdotExact::exp);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("log", "x"), &MathdotExact::log);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("pow", "base", "exponent"), &MathdotExact::pow);
	ClassDB::bind_static_method("MathdotExact", D_METHOD("add_up", "values", "unit"), &MathdotExact::add_up, DEFVAL(1.0 / 65536.0));
	ClassDB::bind_static_method("MathdotExact", D_METHOD("add_up_vectors", "values", "unit"), &MathdotExact::add_up_vectors, DEFVAL(1.0 / 65536.0));
}
