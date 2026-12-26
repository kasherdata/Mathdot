/**************************************************************************/
/*  test_fork_pitch_shift.cpp                                             */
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

TEST_FORCE_LINK(test_fork_pitch_shift)

#include "core/os/os.h"
#include "servers/audio/audio_server.h"
#include "servers/audio/effects/audio_effect_pitch_shift.h"

namespace TestForkPitchShift {

static constexpr int LENGTH = 88200;
static constexpr int FFT_SIZE = 2048;

// A voice-like tone that wavers a little, with a pitch that was already changed.
static LocalVector<AudioFrame> make_voice(double p_pitch) {
	LocalVector<AudioFrame> voice;
	voice.resize(LENGTH);
	double phase = 0.0;
	for (int i = 0; i < LENGTH; i++) {
		phase += Math::TAU * 130.0 * (1.0 + 0.03 * Math::sin(Math::TAU * 5.0 * i / 44100.0)) / 44100.0;
		double sum = 0.0;
		for (int j = 1; j < 60 && j * 140.0 * p_pitch < 22050.0; j++) {
			const double low = (j * 130.0 - 600.0) / 150.0;
			const double middle = (j * 130.0 - 1200.0) / 200.0;
			const double high = (j * 130.0 - 2700.0) / 300.0;
			sum += (Math::exp(-low * low) + 0.6 * Math::exp(-middle * middle) + 0.3 * Math::exp(-high * high) + 0.01) * Math::cos(j * phase * p_pitch);
		}
		voice[i] = AudioFrame(sum * 0.1, sum * -0.05);
	}
	return voice;
}

static LocalVector<AudioFrame> shift(const LocalVector<AudioFrame> &p_sound, double p_pitch, bool p_keep_phases, int p_block = 512) {
	Ref<AudioEffectPitchShift> effect;
	effect.instantiate();
	effect->set_pitch_scale(p_pitch);
	effect->set_keep_phases(p_keep_phases);
	Ref<AudioEffectInstance> instance = effect->instantiate();
	LocalVector<AudioFrame> result;
	result.resize(p_sound.size());
	for (uint32_t i = 0; i < p_sound.size(); i += p_block) {
		instance->process(&p_sound[i], &result[i], MIN((uint32_t)p_block, p_sound.size() - i));
	}
	return result;
}

// How far the loudness of all frequencies over time is off, as a part of the whole sound.
static double get_error(const LocalVector<AudioFrame> &p_sound, const LocalVector<AudioFrame> &p_right, float AudioFrame::*p_channel) {
	static constexpr int WINDOW = 512;
	double wrong = 0.0;
	double all = 0.0;
	for (int start = FFT_SIZE * 2; start + WINDOW + FFT_SIZE * 2 < LENGTH; start += 1777) {
		for (int bin = 1; bin < 100; bin++) {
			double sums[4] = {};
			for (int i = 0; i < WINDOW; i++) {
				const double window = 0.5 - 0.5 * Math::cos(Math::TAU * i / WINDOW);
				const double c = Math::cos(Math::TAU * bin * i / WINDOW) * window;
				const double s = Math::sin(Math::TAU * bin * i / WINDOW) * window;
				const double a = p_sound[start + i + FFT_SIZE].*p_channel; // The effect has this delay.
				const double b = p_right[start + i].*p_channel;
				sums[0] += a * c;
				sums[1] += a * s;
				sums[2] += b * c;
				sums[3] += b * s;
			}
			const double a = Math::sqrt(sums[0] * sums[0] + sums[1] * sums[1]);
			const double b = Math::sqrt(sums[2] * sums[2] + sums[3] * sums[3]);
			wrong += (a - b) * (a - b);
			all += b * b;
		}
	}
	return Math::sqrt(wrong / all);
}

TEST_CASE("[Audio][Fork] Voices with a changed pitch stay clear") {
	const LocalVector<AudioFrame> voice = make_voice(1.0);
	for (const double pitch : { 0.8, 1.25, 1.5, 2.0 }) {
		const LocalVector<AudioFrame> right = make_voice(pitch);
		const double usual = get_error(shift(voice, pitch, false), right, &AudioFrame::left);
		const LocalVector<AudioFrame> kept = shift(voice, pitch, true);
		const double left = get_error(kept, right, &AudioFrame::left);
		MESSAGE("At ", pitch, " times the pitch, the usual method is off by ", usual * 100.0, "%, and this one by ", left * 100.0, "%.");
		CHECK(left < (pitch < 1.0 ? 0.25 : 0.06));
		CHECK(left < usual * 0.5);
		CHECK(get_error(kept, right, &AudioFrame::right) == doctest::Approx(left).epsilon(0.05));
	}
}

TEST_CASE("[Audio][Fork] Pitch shifting handles silence, clicks, changes and any block size") {
	LocalVector<AudioFrame> sound;
	sound.resize(30000);
	for (int i = 0; i < 30000; i++) {
		sound[i] = i < 6000 || i > 20000 ? AudioFrame(0, 0) : AudioFrame(Math::sin(i * 0.05) * 0.5, i % 3000 == 0 ? 1.0 : 0.0);
	}
	for (const double pitch : { 0.01, 0.5, 1.7, 16.0 }) {
		const LocalVector<AudioFrame> a = shift(sound, pitch, true);
		const LocalVector<AudioFrame> b = shift(sound, pitch, true, 37);
		bool valid = true;
		bool same = true;
		for (uint32_t i = 0; i < a.size(); i++) {
			valid = valid && Math::is_finite(a[i].left) && Math::is_finite(a[i].right) && Math::abs(a[i].left) < 2.0 && Math::abs(a[i].right) < 4.0;
			same = same && a[i].left == b[i].left && a[i].right == b[i].right;
		}
		CHECK(valid);
		CHECK(same);
		CHECK(a[3000].left == 0.0f);
		CHECK(Math::abs(a[29000].left) < 1e-4);
	}

	// The pitch may change at any time. It must not click.
	Ref<AudioEffectPitchShift> effect;
	effect.instantiate();
	effect->set_keep_phases(true);
	Ref<AudioEffectInstance> instance = effect->instantiate();
	float last = 0.0f;
	float largest_step = 0.0f;
	for (int i = 0; i < 400; i++) {
		AudioFrame block[256];
		for (int j = 0; j < 256; j++) {
			const float value = Math::sin((i * 256 + j) * 0.03) * 0.5;
			block[j] = AudioFrame(value, value);
		}
		effect->set_pitch_scale(1.5 + 0.45 * Math::sin(i * 0.05));
		instance->process(block, block, 256);
		for (int j = 0; j < 256 && i > 20; j++) {
			largest_step = MAX(largest_step, Math::abs(block[j].left - last));
			last = block[j].left;
		}
		last = block[255].left;
	}
	CHECK(largest_step < 0.5 * 0.03 * 1.95 * 1.3);
}

TEST_CASE("[Audio][Fork] Time of pitch shifting") {
	const LocalVector<AudioFrame> voice = make_voice(1.0);
	for (const double pitch : { 0.8, 1.25, 2.0 }) {
		uint64_t start = OS::get_singleton()->get_ticks_usec();
		shift(voice, pitch, false);
		const double usual = OS::get_singleton()->get_ticks_usec() - start;
		start = OS::get_singleton()->get_ticks_usec();
		shift(voice, pitch, true);
		const double kept = OS::get_singleton()->get_ticks_usec() - start;
		MESSAGE("At ", pitch, " times the pitch, one second of stereo sound takes ", usual / 2000.0, " ms, and ", kept / 2000.0, " ms with kept phases.");
	}
}

} // namespace TestForkPitchShift
