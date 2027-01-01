/**************************************************************************/
/*  phase_vocoder.cpp                                                     */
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

#include "phase_vocoder.h"

#include "core/math/math_funcs.h"
#include "core/templates/sort_array.h"

static double wrap_phase(double p_phase) {
	return p_phase - Math::TAU * Math::round(p_phase / Math::TAU);
}

void PhaseVocoder::setup(int p_size) {
	size = p_size;
	bins = size / 2 + 1;
	pitch = 0.0;
	filled = 0;
	elapsed = 0;
	hop = 1;
	started = false;
	input.clear();
	output.clear();
	weight.clear();
	ready.clear();
	input.resize_initialized(size);
	output.resize_initialized(size);
	weight.resize_initialized(size);
	ready.resize_initialized(size);
	window.resize(size);
	out_window.resize(size);
	out_weight.resize(size);
	for (int i = 0; i < size; i++) {
		window[i] = 0.5 - 0.5 * Math::cos(Math::TAU * i / size);
	}
	twiddles.resize(size);
	for (int i = 0; i < size; i++) {
		// For the larger of the two transforms, which has twice the size.
		twiddles[i].re = Math::cos(Math::PI * i / size);
		twiddles[i].im = -Math::sin(Math::PI * i / size);
	}
	spectrum.resize(size);
	stretched.resize(size * 2);
	waiting.resize(bins);
	for (Channel &channel : channels) {
		channel = Channel();
		channel.loudness.resize_initialized(bins);
		channel.last_loudness.resize_initialized(bins);
		channel.phases.resize_initialized(bins);
		channel.last_phases.resize_initialized(bins);
		channel.speeds.resize_initialized(bins);
		channel.last_speeds.resize_initialized(bins);
		channel.result.resize_initialized(bins);
		channel.last_result.resize_initialized(bins);
	}
}

void PhaseVocoder::_set_pitch(double p_pitch) {
	if (pitch == p_pitch) {
		return;
	}
	pitch = p_pitch;
	// A piece gets shorter if it is played faster. If it gets longer, only its middle is used.
	const double length = MIN((double)size, size / pitch);
	for (int i = 0; i < size; i++) {
		const double place = i - size / 2;
		if (Math::abs(place) < length * 0.5) {
			out_window[i] = 0.5 + 0.5 * Math::cos(Math::TAU * place / length);
			out_weight[i] = out_window[i] * (0.5 + 0.5 * Math::cos(Math::TAU * place * pitch / size));
		} else {
			out_window[i] = 0.0f;
			out_weight[i] = 0.0f;
		}
	}
}

// A fast Fourier transform. The number of values must be a power of 2, and at most twice that of the twiddles.
void PhaseVocoder::_transform(LocalVector<Complex> &r_data, const LocalVector<Complex> &p_twiddles) {
	const uint32_t count = r_data.size();
	Complex *data = r_data.ptr();
	for (uint32_t i = 1, j = 0; i < count; i++) {
		uint32_t bit = count >> 1;
		for (; j & bit; bit >>= 1) {
			j ^= bit;
		}
		j ^= bit;
		if (i < j) {
			SWAP(data[i], data[j]);
		}
	}
	for (uint32_t half = 1; half < count; half *= 2) {
		const uint32_t step = p_twiddles.size() / half;
		for (uint32_t i = 0; i < count; i += half * 2) {
			for (uint32_t j = 0; j < half; j++) {
				const Complex turn = p_twiddles[j * step];
				Complex &a = data[i + j];
				Complex &b = data[i + j + half];
				const float re = b.re * turn.re - b.im * turn.im;
				const float im = b.re * turn.im + b.im * turn.re;
				b.re = a.re - re;
				b.im = a.im - im;
				a.re += re;
				a.im += im;
			}
		}
	}
}

// Finds the phases of the stretched piece. They have to fit to the last piece and to the bins next to them.
// Both isn't possible for all, so the loudest bins come first, and the quieter ones follow them.
void PhaseVocoder::_spread_phases(Channel &r_channel) {
	const float *loudness = r_channel.loudness.ptr();
	float loudest = 0.0f;
	for (int i = 0; i < bins; i++) {
		loudest = MAX(loudest, MAX(loudness[i], r_channel.last_loudness[i]));
	}
	const float limit = MAX(loudest * 1e-6f, 1e-12f);

	SortArray<Bin> sorter;
	heap.clear();
	int left = 0;
	for (int i = 0; i < bins; i++) {
		waiting[i] = loudness[i] > limit;
		left += waiting[i];
		r_channel.result[i] = r_channel.phases[i];
		if (r_channel.last_loudness[i] > limit) {
			heap.push_back({ r_channel.last_loudness[i], bins + i });
		}
	}
	sorter.make_heap(0, heap.size(), heap.ptr());
	auto reach = [&](int p_bin, double p_phase) {
		r_channel.result[p_bin] = p_phase;
		waiting[p_bin] = false;
		left--;
		const Bin bin = { loudness[p_bin], p_bin };
		heap.push_back(bin);
		sorter.push_heap(0, heap.size() - 1, 0, bin, heap.ptr());
	};
	const double stretched_hop = elapsed * pitch;
	while (left > 0) {
		if (heap.is_empty()) {
			// Something new that isn't connected to anything. Start with its loudest bin.
			int start = -1;
			for (int i = 0; i < bins; i++) {
				if (waiting[i] && (start < 0 || loudness[i] > loudness[start])) {
					start = i;
				}
			}
			reach(start, r_channel.phases[start]);
		}
		const int index = heap[0].index;
		sorter.pop_heap(0, heap.size(), heap.ptr());
		heap.resize(heap.size() - 1);
		if (index >= bins) {
			const int bin = index - bins;
			if (waiting[bin]) {
				reach(bin, r_channel.last_result[bin] + stretched_hop * r_channel.speeds[bin]);
			}
			continue;
		}
		if (index + 1 < bins && waiting[index + 1]) {
			reach(index + 1, r_channel.result[index] + pitch * wrap_phase(r_channel.phases[index + 1] - r_channel.phases[index]));
		}
		if (index > 0 && waiting[index - 1]) {
			reach(index - 1, r_channel.result[index] - pitch * wrap_phase(r_channel.phases[index] - r_channel.phases[index - 1]));
		}
	}
	for (int i = 0; i < bins; i++) {
		r_channel.result[i] = wrap_phase(r_channel.result[i]);
	}
}

void PhaseVocoder::_process_piece() {
	// Both channels fit into one transform, one as the real part and one as the imaginary part.
	for (int i = 0; i < size; i++) {
		// Starting in the middle, so that phases are measured there.
		const int from = (i + size / 2) % size;
		spectrum[i].re = input[from].left * window[from];
		spectrum[i].im = input[from].right * window[from];
	}
	_transform(spectrum, twiddles);
	for (int i = 0; i < bins; i++) {
		const Complex a = spectrum[i];
		const Complex b = spectrum[(size - i) % size];
		const Complex parts[2] = {
			{ (a.re + b.re) * 0.5f, (a.im - b.im) * 0.5f },
			{ (a.im + b.im) * 0.5f, (b.re - a.re) * 0.5f },
		};
		const double expected = Math::TAU * i / size;
		for (int j = 0; j < 2; j++) {
			Channel &channel = channels[j];
			channel.loudness[i] = Math::sqrt(parts[j].re * parts[j].re + parts[j].im * parts[j].im);
			channel.phases[i] = Math::atan2((double)parts[j].im, (double)parts[j].re);
			channel.speeds[i] = expected + wrap_phase(channel.phases[i] - channel.last_phases[i] - expected * elapsed) / elapsed;
		}
	}
	for (Complex &value : stretched) {
		value = Complex();
	}
	for (int j = 0; j < 2; j++) {
		Channel &channel = channels[j];
		if (started) {
			_spread_phases(channel);
		} else {
			channel.result = channel.phases;
		}
		for (int i = 0; i < bins && i * pitch < bins - 1; i++) {
			// Frequencies that would get too high to be played are left out.
			const float re = channel.loudness[i] * Math::cos(channel.result[i]);
			const float im = i > 0 ? channel.loudness[i] * Math::sin(channel.result[i]) : 0.0;
			// The transform goes in the other direction with the imaginary part negated.
			Complex &a = stretched[i];
			Complex &b = stretched[(size * 2 - i) % (size * 2)];
			if (j == 0) {
				a.re += re;
				a.im -= im;
				if (i > 0) {
					b.re += re;
					b.im += im;
				}
			} else {
				a.re -= im;
				a.im -= re;
				if (i > 0) {
					b.re += im;
					b.im -= re;
				}
			}
		}
		SWAP(channel.last_loudness, channel.loudness);
		SWAP(channel.last_phases, channel.phases);
		SWAP(channel.last_result, channel.result);
	}
	started = true;
	_transform(stretched, twiddles);

	// Play it faster. The transform gave two values for each sample, and six of them are used for each one here.
	const int mask = size * 2 - 1;
	const float scale = 1.0f / size;
	for (int i = 0; i < size; i++) {
		if (out_window[i] == 0.0f) {
			continue;
		}
		const double place = (i - size / 2) * pitch * 2.0;
		const double whole = Math::floor(place);
		const float x = place - whole;
		const int first = (int)whole;
		// Lagrange's polynomial through the points -2, -1, 0, 1, 2 and 3.
		const float a = x + 2.0f;
		const float b = x + 1.0f;
		const float d = x - 1.0f;
		const float e = x - 2.0f;
		const float f = x - 3.0f;
		const float factors[6] = {
			b * x * d * e * f * (-1.0f / 120.0f),
			a * x * d * e * f * (1.0f / 24.0f),
			a * b * d * e * f * (-1.0f / 12.0f),
			a * b * x * e * f * (1.0f / 12.0f),
			a * b * x * d * f * (-1.0f / 24.0f),
			a * b * x * d * e * (1.0f / 120.0f),
		};
		float left = 0.0f;
		float right = 0.0f;
		for (int j = 0; j < 6; j++) {
			const Complex &value = stretched[(first + j - 2) & mask];
			left += value.re * factors[j];
			right -= value.im * factors[j];
		}
		output[i].left += left * out_window[i] * scale;
		output[i].right += right * out_window[i] * scale;
		weight[i] += out_weight[i];
	}
}

void PhaseVocoder::process(double p_pitch, int p_oversampling, const AudioFrame *p_src_frames, AudioFrame *p_dst_frames, int p_frame_count) {
	for (int i = 0; i < p_frame_count; i++) {
		// Read before writing, because both can be the same.
		const AudioFrame in = p_src_frames[i];
		p_dst_frames[i] = ready[filled];
		input[size - hop + filled] = in;
		filled++;
		if (filled < hop) {
			continue;
		}
		_set_pitch(p_pitch);
		elapsed = hop;
		_process_piece();

		// Shorter pieces need more of them to overlap.
		hop = CLAMP((int)MIN((double)size / p_oversampling, size / (4.0 * pitch)), MAX(1, size / 128), size / 2);
		for (int j = 0; j < hop; j++) {
			// Without this limit, a place that hardly gets any sound would be too loud.
			ready[j] = output[j] * (1.0f / MAX(weight[j], 0.05f));
		}
		for (int j = 0; j < size - hop; j++) {
			input[j] = input[j + hop];
			output[j] = output[j + hop];
			weight[j] = weight[j + hop];
		}
		for (int j = size - hop; j < size; j++) {
			output[j] = AudioFrame(0, 0);
			weight[j] = 0.0f;
		}
		filled = 0;
	}
}
