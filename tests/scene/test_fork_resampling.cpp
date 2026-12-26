/**************************************************************************/
/*  test_fork_resampling.cpp                                              */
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

TEST_FORCE_LINK(test_fork_resampling)

#include "core/config/project_settings.h"
#include "scene/resources/audio/audio_stream.h"
#include "servers/audio/audio_server.h"

namespace TestForkResampling {

class TonePlayback : public AudioStreamPlaybackResampled {
	GDSOFTCLASS(TonePlayback, AudioStreamPlaybackResampled);

public:
	double frequency = 0.0; // Of the sound's own sample rate.
	double rate = 0.0;
	int length = 1 << 30;
	int position = 0;

	virtual int _mix_internal(AudioFrame *p_buffer, int p_frames) override {
		int mixed = 0;
		for (int i = 0; i < p_frames; i++) {
			const bool plays = position < length;
			const float value = plays ? std::sin(Math::TAU * Math::fmod(frequency * position, 1.0) + 0.3) : 0.0;
			p_buffer[i] = AudioFrame(value, -value);
			position += plays ? 1 : 0;
			mixed += plays ? 1 : 0;
		}
		return mixed;
	}
	virtual float get_stream_sampling_rate() override { return rate; }
	void begin() {
		position = 0;
		begin_resample();
	}
};

struct Setting {
	const String name = "audio/general/clean_resampling";
	const Variant previous = ProjectSettings::get_singleton()->get_setting(name);
	Setting(bool p_enabled) { ProjectSettings::get_singleton()->set_setting(name, p_enabled); }
	~Setting() { ProjectSettings::get_singleton()->set_setting(name, previous); }
};

// Plays a tone and returns how loud everything but the tone is, or everything at all if the tone is too high to be played.
static double get_wrong_db(bool p_clean, double p_hz, double p_speed) {
	p_speed = Math::floor(p_speed * 65536.0) / 65536.0; // As the engine rounds it.
	const Setting setting(p_clean);
	const double mix_rate = AudioServer::get_singleton()->get_mix_rate();
	Ref<TonePlayback> playback;
	playback.instantiate();
	playback->rate = mix_rate;
	playback->frequency = p_hz / mix_rate;
	playback->begin();
	const int length = 8192;
	LocalVector<AudioFrame> out;
	out.resize(length + 512);
	playback->mix(out.ptr(), p_speed, out.size());
	const double step = Math::TAU * p_hz * p_speed / mix_rate;
	double sums[5] = {}; // The best fit of a sine and a cosine.
	double total = 0.0;
	for (int i = 0; i < length; i++) {
		const double value = out[i + 512].left;
		const double s = Math::sin(step * i);
		const double c = Math::cos(step * i);
		total += value * value;
		sums[0] += s * s;
		sums[1] += c * c;
		sums[2] += s * c;
		sums[3] += s * value;
		sums[4] += c * value;
		CHECK_FALSE(Math::is_nan(value));
	}
	double wrong = total;
	if (step < Math::PI) {
		const double determinant = sums[0] * sums[1] - sums[2] * sums[2];
		const double a = (sums[3] * sums[1] - sums[4] * sums[2]) / determinant;
		const double b = (sums[4] * sums[0] - sums[3] * sums[2]) / determinant;
		wrong -= a * sums[3] + b * sums[4];
		CHECK(Math::sqrt(a * a + b * b) > 0.7);
	}
	return 10.0 * std::log10(MAX(wrong, 1e-12) / (length * 0.5));
}

TEST_CASE("[Fork][Audio] Clean resampling has far fewer false tones") {
	const double half = AudioServer::get_singleton()->get_mix_rate() * 0.5;
	struct Case {
		double hz;
		double speed;
		double limit;
	};
	for (const Case &test : { Case{ 0.27 * half, 0.5, -70.0 }, Case{ 0.41 * half, 1.1, -65.0 }, Case{ 0.6 * half, 2.0, -65.0 }, Case{ 0.75 * half, 1.5, -30.0 }, Case{ 0.5 * half, 4.0, -65.0 }, Case{ 0.5 * half, 7.0, -40.0 } }) {
		CAPTURE(test.speed);
		const double usual = get_wrong_db(false, test.hz, test.speed);
		const double clean = get_wrong_db(true, test.hz, test.speed);
		CHECK(clean < test.limit);
		CHECK(clean < usual - 20.0);
	}
}

TEST_CASE("[Fork][Audio] Clean resampling starts and ends sounds at the right time") {
	const Setting setting(true);
	const double mix_rate = AudioServer::get_singleton()->get_mix_rate();
	for (const double speed : { 0.5, 1.0, 1.7, 3.0 }) {
		for (const int length : { 1, 50, 128, 200, 1000 }) {
			Ref<TonePlayback> playback;
			playback.instantiate();
			playback->rate = mix_rate;
			playback->frequency = 0.01;
			playback->length = length;
			playback->begin();
			LocalVector<AudioFrame> out;
			out.resize(4096);
			const int mixed = playback->mix(out.ptr(), speed, 1000);
			int total = mixed;
			while (total % 1000 == 0 && total > 0 && total < 4000) {
				const int more = playback->mix(out.ptr() + total, speed, 1000);
				if (more == 0) {
					break;
				}
				total += more;
			}
			CHECK(Math::abs(total - length / speed) <= 1.0);
			if (length == 1000) { // The first frames are in time as well.
				for (int i = 40; i < 60; i++) {
					CHECK(out[i].left == doctest::Approx(Math::sin(Math::TAU * 0.01 * i * speed + 0.3)).epsilon(0.01));
				}
			}
			if (speed == 1.0 && length > 5) {
				CHECK(out[5].left == (float)std::sin(Math::TAU * 0.05 + 0.3));
			}
		}
	}
}

} // namespace TestForkResampling
