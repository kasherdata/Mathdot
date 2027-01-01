/**************************************************************************/
/*  test_fork_spectrum_analyzer.cpp                                       */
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

TEST_FORCE_LINK(test_fork_spectrum_analyzer)

#include "servers/audio/audio_server.h"
#include "servers/audio/effects/audio_effect_spectrum_analyzer.h"

namespace TestForkSpectrumAnalyzer {

const int FFT_SIZE = 1024;

Ref<AudioEffectSpectrumAnalyzerInstance> make_analyzer() {
	Ref<AudioEffectSpectrumAnalyzer> effect;
	effect.instantiate();
	effect->set_fft_size(AudioEffectSpectrumAnalyzer::FFT_SIZE_1024);
	return effect->instantiate();
}

// Plays the frames in small pieces, and returns the strongest reading after any of them.
float play(const Ref<AudioEffectSpectrumAnalyzerInstance> &p_analyzer, const LocalVector<AudioFrame> &p_frames, int p_piece = 128) {
	LocalVector<AudioFrame> out;
	out.resize(p_piece);
	float strongest = 0.0;
	for (uint32_t i = 0; i < p_frames.size(); i += p_piece) {
		p_analyzer->process(p_frames.ptr() + i, out.ptr(), MIN((uint32_t)p_piece, p_frames.size() - i));
		strongest = MAX(strongest, p_analyzer->get_magnitude_for_frequency_range(100.0, 10000.0).x);
	}
	return strongest;
}

LocalVector<AudioFrame> make_silence(int p_length) {
	LocalVector<AudioFrame> frames;
	frames.resize(p_length);
	for (AudioFrame &frame : frames) {
		frame = AudioFrame(0, 0);
	}
	return frames;
}

TEST_CASE("[Fork][Audio] Short sounds are seen whenever they are played") {
	float strongest = 0.0;
	float weakest = 1e10;
	for (int start = 0; start < FFT_SIZE * 4; start += 61) {
		LocalVector<AudioFrame> frames = make_silence(FFT_SIZE * 12);
		for (int i = 0; i < 16; i++) {
			frames[FFT_SIZE * 2 + start + i] = AudioFrame(1, 1) * (i % 8 < 4 ? 1.0f : -1.0f);
		}
		const float reading = play(make_analyzer(), frames);
		strongest = MAX(strongest, reading);
		weakest = MIN(weakest, reading);
	}
	CHECK(weakest > 0.45 * strongest);
}

TEST_CASE("[Fork][Audio] A steady tone reads the same as in official Godot") {
	// Exactly on one of the frequencies, at full volume on the left and half on the right.
	const int bin = 40;
	LocalVector<AudioFrame> frames = make_silence(FFT_SIZE * 8);
	for (uint32_t i = 0; i < frames.size(); i++) {
		const float value = Math::sin(Math::TAU * bin * i / (FFT_SIZE * 2.0));
		frames[i] = AudioFrame(value, value * 0.5f);
	}
	const double hz = (bin + 0.5) * AudioServer::get_singleton()->get_mix_rate() * 0.5 / FFT_SIZE;
	for (const int piece : { 100, 512, 3000 }) {
		Ref<AudioEffectSpectrumAnalyzerInstance> analyzer = make_analyzer();
		play(analyzer, frames, piece);
		const Vector2 reading = analyzer->get_magnitude_for_frequency_range(hz, hz);
		CHECK(reading.x == doctest::Approx(0.5).epsilon(0.001));
		CHECK(reading.y == doctest::Approx(0.25).epsilon(0.001));
	}
}

TEST_CASE("[Fork][Audio] The analyzer is silent before and after a sound, and doesn't change it") {
	Ref<AudioEffectSpectrumAnalyzerInstance> analyzer = make_analyzer();
	CHECK(play(analyzer, make_silence(FFT_SIZE * 4)) == 0.0);
	LocalVector<AudioFrame> frames = make_silence(FFT_SIZE * 4);
	for (AudioFrame &frame : frames) {
		frame = AudioFrame(0.25, -0.5);
	}
	LocalVector<AudioFrame> out = make_silence(FFT_SIZE * 4);
	analyzer->process(frames.ptr(), out.ptr(), out.size());
	for (const AudioFrame &frame : out) {
		REQUIRE(frame.left == 0.25f);
		REQUIRE(frame.right == -0.5f);
	}
	play(analyzer, make_silence(FFT_SIZE * 4));
	CHECK(analyzer->get_magnitude_for_frequency_range(0.0, 20000.0) == Vector2());
}

TEST_CASE("[Fork][Audio] The analyzer keeps the left and the right channel apart") {
	const Ref<AudioEffectSpectrumAnalyzerInstance> analyzer = make_analyzer();
	const float mix_rate = AudioServer::get_singleton()->get_mix_rate();
	LocalVector<AudioFrame> frames = make_silence(FFT_SIZE * 8);
	for (uint32_t i = 0; i < frames.size(); i++) {
		frames[i] = AudioFrame(std::sin(i * Math::TAU * 1000.0 / mix_rate), 0.5 * std::sin(i * Math::TAU * 5000.0 / mix_rate + 1.0));
	}
	play(analyzer, frames);
	const Vector2 low = analyzer->get_magnitude_for_frequency_range(900, 1100);
	const Vector2 high = analyzer->get_magnitude_for_frequency_range(4900, 5100);
	CHECK(low.x > 0.4);
	CHECK(low.y < 0.0001);
	CHECK(high.x < 0.0001);
	CHECK(high.y == doctest::Approx(low.x * 0.5).epsilon(0.1));
}

} // namespace TestForkSpectrumAnalyzer
