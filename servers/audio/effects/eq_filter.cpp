/**************************************************************************/
/*  eq_filter.cpp                                                         */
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

#include "eq_filter.h"

#include "core/error/error_macros.h"
#include "core/math/math_funcs.h"

#define POW2(v) ((v) * (v))

/* Helper */
static int solve_quadratic(double a, double b, double c, double *r1, double *r2) {
	//solves quadractic and returns number of roots

	double base = 2 * a;
	if (base == 0.0f) {
		return 0;
	}

	double squared = b * b - 4 * a * c;
	if (squared < 0.0) {
		return 0;
	}

	squared = Math::sqrt(squared);

	*r1 = (-b + squared) / base;
	*r2 = (-b - squared) / base;

	if (*r1 == *r2) {
		return 1;
	} else {
		return 2;
	}
}

EQ::BandProcess::BandProcess() {
	c1 = c2 = c3 = history.a1 = history.a2 = history.a3 = 0;
	history.b1 = history.b2 = history.b3 = 0;
}

void EQ::recalculate_band_coefficients() {
#define BAND_LOG(m_f) (Math::log((m_f)) / Math::log(2.))

	for (int i = 0; i < band.size(); i++) {
		double octave_size;

		double frq = band[i].freq;

		if (i == 0) {
			octave_size = BAND_LOG(band[1].freq) - BAND_LOG(frq);
		} else if (i == (band.size() - 1)) {
			octave_size = BAND_LOG(frq) - BAND_LOG(band[i - 1].freq);
		} else {
			double next = BAND_LOG(band[i + 1].freq) - BAND_LOG(frq);
			double prev = BAND_LOG(frq) - BAND_LOG(band[i - 1].freq);
			octave_size = (next + prev) / 2.0;
		}

		double frq_l = Math::round(frq / Math::pow(2.0, octave_size / 2.0));

		double side_gain2 = POW2(Math::SQRT12);
		double th = Math::TAU * frq / mix_rate;
		double th_l = Math::TAU * frq_l / mix_rate;

		double c2a = side_gain2 * POW2(Math::cos(th)) - 2.0 * side_gain2 * Math::cos(th_l) * Math::cos(th) + side_gain2 - POW2(Math::sin(th_l));

		double c2b = 2.0 * side_gain2 * POW2(Math::cos(th_l)) + side_gain2 * POW2(Math::cos(th)) - 2.0 * side_gain2 * Math::cos(th_l) * Math::cos(th) - side_gain2 + POW2(Math::sin(th_l));

		double c2c = 0.25 * side_gain2 * POW2(Math::cos(th)) - 0.5 * side_gain2 * Math::cos(th_l) * Math::cos(th) + 0.25 * side_gain2 - 0.25 * POW2(Math::sin(th_l));

		//printf("band %i, precoefs = %f,%f,%f\n",i,c2a,c2b,c2c);

		// Default initializing to silence compiler warning about potential uninitialized use.
		// Both variables are properly set in _solve_quadratic before use, or we continue if roots == 0.
		double r1 = 0, r2 = 0; //roots
		int roots = solve_quadratic(c2a, c2b, c2c, &r1, &r2);

		ERR_CONTINUE(roots == 0);

		band.write[i].c1 = 2.0 * ((0.5 - r1) / 2.0);
		band.write[i].c2 = 2.0 * r1;
		band.write[i].c3 = 2.0 * (0.5 + r1) * Math::cos(th);
		//printf("band %i, coefs = %f,%f,%f\n",i,(float)bands[i].c1,(float)bands[i].c2,(float)bands[i].c3);
	}
}

void EQ::set_preset_band_mode(Preset p_preset) {
	band.clear();

#define PUSH_BANDS(m_bands) \
	for (int i = 0; i < m_bands; i++) { \
		Band b; \
		b.freq = bands[i]; \
		b.c1 = b.c2 = b.c3 = 0; \
		band.push_back(b); \
	}

	switch (p_preset) {
		case PRESET_6_BANDS: {
			static const double bands[] = { 32, 100, 320, 1e3, 3200, 10e3 };
			PUSH_BANDS(6);

		} break;

		case PRESET_8_BANDS: {
			static const double bands[] = { 32, 72, 192, 512, 1200, 3000, 7500, 16e3 };

			PUSH_BANDS(8);
		} break;

		case PRESET_10_BANDS: {
			static const double bands[] = { 31.25, 62.5, 125, 250, 500, 1e3, 2e3, 4e3, 8e3, 16e3 };

			PUSH_BANDS(10);

		} break;

		case PRESET_21_BANDS: {
			static const double bands[] = { 22, 32, 44, 63, 90, 125, 175, 250, 350, 500, 700, 1e3, 1400, 2e3, 2800, 4e3, 5600, 8e3, 11e3, 16e3, 22e3 };
			PUSH_BANDS(21);

		} break;

		case PRESET_31_BANDS: {
			static const double bands[] = { 20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1e3, 1250, 1600, 2e3, 2500, 3150, 4e3, 5e3, 6300, 8e3, 10e3, 12500, 16e3, 20e3 };
			PUSH_BANDS(31);
		} break;
	};

	recalculate_band_coefficients();
}

int EQ::get_band_count() const {
	return band.size();
}

float EQ::get_band_frequency(int p_band) {
	ERR_FAIL_INDEX_V(p_band, band.size(), 0);
	return band[p_band].freq;
}

void EQ::set_bands(const Vector<float> &p_bands) {
	band.resize(p_bands.size());
	for (int i = 0; i < p_bands.size(); i++) {
		band.write[i].freq = p_bands[i];
	}

	recalculate_band_coefficients();
}

void EQ::set_mix_rate(float p_mix_rate) {
	mix_rate = p_mix_rate;
	recalculate_band_coefficients();
}

EQ::BandProcess EQ::get_band_processor(int p_band) const {
	EQ::BandProcess band_proc;

	ERR_FAIL_INDEX_V(p_band, band.size(), band_proc);

	band_proc.c1 = band[p_band].c1;
	band_proc.c2 = band[p_band].c2;
	band_proc.c3 = band[p_band].c3;

	return band_proc;
}

// The gain in dB of a peak filter, at a frequency where the square of the sine of half the angle is p_height.
double EQChain::_get_gain(const Band &p_filter, double p_gain, double p_height) const {
	const double amplitude = Math::pow(10.0, p_gain / 40.0);
	const double middle = p_height * (1.0 - p_height);
	const double center = p_filter.height - p_height; // Half the difference of the cosines.
	const double above = POW2(center) + middle * POW2(p_filter.alpha * amplitude);
	const double below = POW2(center) + middle * POW2(p_filter.alpha / amplitude);
	return 10.0 * Math::log(MAX(above, 1e-300) / MAX(below, 1e-300)) / Math::log(10.0);
}

void EQChain::set_bands(const Vector<float> &p_frequencies, float p_mix_rate) {
	const int count = p_frequencies.size();
	bands.clear();
	bands.resize(count);
	for (int i = 0; i < count; i++) {
		const double below = i > 0 ? Math::log2((double)p_frequencies[i] / p_frequencies[i - 1]) : 0.0;
		const double above = i < count - 1 ? Math::log2((double)p_frequencies[i + 1] / p_frequencies[i]) : 0.0;
		const double octaves = below > 0.0 && above > 0.0 ? (below + above) * 0.5 : below + above;
		const double angle = Math::TAU * MIN((double)p_frequencies[i] / p_mix_rate, 0.47);
		Band &band = bands[i];
		band.cosine = Math::cos(angle);
		band.height = 0.5 - 0.5 * band.cosine;
		band.alpha = Math::sin(angle) * Math::sinh(Math::LN2 * 0.5 * (octaves > 0.0 ? octaves : 1.0));
	}

	// Each filter also changes the bands around it. That is nearly in proportion to its own gain in dB, so it can be undone.
	LocalVector<double> matrix;
	matrix.resize(count * count);
	inverse.resize(count * count);
	for (int i = 0; i < count; i++) {
		for (int j = 0; j < count; j++) {
			matrix[i * count + j] = _get_gain(bands[j], 6.0, bands[i].height) / 6.0;
			inverse[i * count + j] = i == j ? 1.0 : 0.0;
		}
	}
	for (int column = 0; column < count; column++) {
		int pivot = column;
		for (int i = column + 1; i < count; i++) {
			if (Math::abs(matrix[i * count + column]) > Math::abs(matrix[pivot * count + column])) {
				pivot = i;
			}
		}
		const double divisor = matrix[pivot * count + column];
		ERR_FAIL_COND(divisor == 0.0);
		for (int j = 0; j < count; j++) {
			SWAP(matrix[pivot * count + j], matrix[column * count + j]);
			SWAP(inverse[pivot * count + j], inverse[column * count + j]);
			matrix[column * count + j] /= divisor;
			inverse[column * count + j] /= divisor;
		}
		for (int i = 0; i < count; i++) {
			const double factor = matrix[i * count + column];
			if (i != column && factor != 0.0) {
				for (int j = 0; j < count; j++) {
					matrix[i * count + j] -= factor * matrix[column * count + j];
					inverse[i * count + j] -= factor * inverse[column * count + j];
				}
			}
		}
	}
	_solve();
}

void EQChain::_solve() {
	const int count = bands.size();
	double lowest = 0.0;
	double highest = 0.0;
	LocalVector<double> gains;
	LocalVector<double> errors;
	for (const Band &band : bands) {
		lowest = MIN(lowest, (double)band.gain);
		highest = MAX(highest, (double)band.gain);
		gains.push_back(0.0);
		errors.push_back(band.gain);
	}
	if (lowest == 0.0 && highest == 0.0) {
		for (Band &band : bands) {
			band.inner_gain = 0.0;
		}
		return;
	}

	// Neighbors with very different gains can't be matched exactly, so keep the best try.
	double best = 1e300;
	double step = 1.0;
	for (int pass = 0; pass < 12; pass++) {
		for (int i = 0; i < count; i++) {
			double change = 0.0;
			for (int j = 0; j < count; j++) {
				change += inverse[i * count + j] * errors[j];
			}
			gains[i] = CLAMP(gains[i] + change * step, lowest - 30.0, highest + 30.0);
		}
		double worst = 0.0;
		for (int i = 0; i < count; i++) {
			errors[i] = bands[i].gain;
			for (int j = 0; j < count; j++) {
				errors[i] -= _get_gain(bands[j], gains[j], bands[i].height);
			}
			worst = MAX(worst, Math::abs(errors[i]));
		}
		if (worst < best) {
			best = worst;
			for (int i = 0; i < count; i++) {
				bands[i].inner_gain = gains[i];
			}
		} else {
			step *= 0.5;
		}
		if (worst < 0.01) {
			break;
		}
	}

	for (Band &band : bands) {
		const double amplitude = Math::pow(10.0, band.inner_gain / 40.0);
		const double a0 = 1.0 + band.alpha / amplitude;
		band.b0 = (1.0 + band.alpha * amplitude) / a0;
		band.b1 = -2.0 * band.cosine / a0;
		band.b2 = (1.0 - band.alpha * amplitude) / a0;
		band.a1 = band.b1;
		band.a2 = (1.0 - band.alpha / amplitude) / a0;
	}
}

void EQChain::set_gains(const float *p_gains) {
	bool changed = false;
	for (uint32_t i = 0; i < bands.size(); i++) {
		changed = changed || bands[i].gain != p_gains[i];
		bands[i].gain = p_gains[i];
	}
	if (changed) {
		_solve();
	}
}

void EQChain::process(const AudioFrame *p_src_frames, AudioFrame *p_dst_frames, int p_frame_count) {
	for (int i = 0; i < p_frame_count; i++) {
		p_dst_frames[i] = p_src_frames[i];
	}
	for (Band &band : bands) {
		for (int channel = 0; channel < 2; channel++) {
			double *in = band.in[channel];
			double *out = band.out[channel];
			if (band.inner_gain == 0.0) {
				// Nothing to change, but remember what was played in case that a gain changes.
				for (int i = MAX(0, p_frame_count - 2); i < p_frame_count; i++) {
					in[1] = in[0];
					in[0] = p_dst_frames[i][channel];
				}
				out[0] = in[0];
				out[1] = in[1];
				continue;
			}
			for (int i = 0; i < p_frame_count; i++) {
				const double sample = p_dst_frames[i][channel];
				const double result = band.b0 * sample + band.b1 * in[0] + band.b2 * in[1] - band.a1 * out[0] - band.a2 * out[1];
				in[1] = in[0];
				in[0] = sample;
				out[1] = out[0];
				out[0] = result;
				p_dst_frames[i][channel] = result;
			}
			// Numbers this small only slow the processor down.
			for (int i = 0; i < 2; i++) {
				if (Math::abs(out[i]) < 1e-30) {
					out[i] = 0.0;
				}
			}
		}
	}
}

EQ::EQ() {
	mix_rate = 44100;
}

EQ::~EQ() {
}
