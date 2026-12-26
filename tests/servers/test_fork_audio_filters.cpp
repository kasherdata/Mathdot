/**************************************************************************/
/*  test_fork_audio_filters.cpp                                           */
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

TEST_FORCE_LINK(test_fork_audio_filters)

#include "core/config/project_settings.h"
#include "core/math/random_pcg.h"
#include "servers/audio/audio_server.h"
#include "servers/audio/effects/audio_effect_distortion.h"
#include "servers/audio/effects/audio_effect_eq.h"
#include "servers/audio/effects/audio_effect_filter.h"

namespace TestForkAudioFilters {

struct Setting {
	const String name;
	const Variant previous = ProjectSettings::get_singleton()->get_setting(name);

	Setting(const String &p_name) :
			name(p_name) { ProjectSettings::get_singleton()->set_setting(name, true); }
	~Setting() { ProjectSettings::get_singleton()->set_setting(name, previous); }
};

// Plays a click through an effect, which shows what it does to every frequency.
struct Response {
	LocalVector<AudioFrame> frames;

	Response(const Ref<AudioEffect> &p_effect, int p_length = 1 << 17) {
		LocalVector<AudioFrame> click;
		click.resize(p_length);
		frames.resize(p_length);
		for (AudioFrame &frame : click) {
			frame = AudioFrame(0, 0);
		}
		click[0] = AudioFrame(1, 0.5);
		Ref<AudioEffectInstance> instance = p_effect->instantiate();
		for (int i = 0; i < p_length; i += 512) {
			instance->process(click.ptr() + i, frames.ptr() + i, 512);
		}
	}

	double get_db(double p_frequency) const {
		const double angle = Math::TAU * p_frequency / AudioServer::get_singleton()->get_mix_rate();
		double x = 0.0;
		double y = 0.0;
		for (uint32_t i = 0; i < frames.size(); i++) {
			x += frames[i].left * std::cos(angle * i);
			y += frames[i].left * std::sin(angle * i);
		}
		return 10.0 * std::log10(x * x + y * y);
	}
};

TEST_CASE("[Fork][Audio] Low-pass and high-pass filters lose 3 dB at the cutoff and are as steep as they say") {
	Setting setting("audio/effects/exact_filters");
	for (int high = 0; high < 2; high++) {
		for (int poles = 1; poles <= 4; poles++) {
			Ref<AudioEffectFilter> filter;
			if (high) {
				filter = Ref<AudioEffectFilter>(memnew(AudioEffectHighPassFilter));
			} else {
				filter = Ref<AudioEffectFilter>(memnew(AudioEffectLowPassFilter));
			}
			filter->set_cutoff(1000);
			filter->set_db(AudioEffectFilter::FilterDB(poles - 1));
			const Response response(filter, 1 << 14);
			CAPTURE(high);
			CAPTURE(poles);
			CHECK(response.get_db(1000) == doctest::Approx(-3.01).epsilon(0.01));
			CHECK(response.get_db(high ? 10000 : 50) == doctest::Approx(0.0).epsilon(0.05));
			const double slope = high ? response.get_db(250) - response.get_db(125) : response.get_db(2000) - response.get_db(4000);
			CHECK(Math::abs(slope - 6.02 * poles) < 1.0);
		}
	}
}

TEST_CASE("[Fork][Audio] Band-limit filters weaken the sound around the cutoff only") {
	Setting setting("audio/effects/exact_filters");
	Ref<AudioEffectBandLimitFilter> filter;
	filter.instantiate();
	const Response response(filter, 1 << 14);
	CHECK(response.get_db(2000) < -40.0);
	CHECK(response.get_db(1500) < -10.0);
	CHECK(response.get_db(60) > -0.1);
	CHECK(response.get_db(21000) > -0.1);
}

TEST_CASE("[Fork][Audio] Equalizers set to 0 dB don't change the sound") {
	Setting setting("audio/effects/exact_equalizers");
	RandomPCG random(1);
	for (int preset = 0; preset <= EQ::PRESET_31_BANDS; preset++) {
		Ref<AudioEffectEQ> effect = memnew(AudioEffectEQ(EQ::Preset(preset)));
		Ref<AudioEffectInstance> instance = effect->instantiate();
		int different = 0;
		for (int block = 0; block < 8; block++) {
			AudioFrame in[512];
			AudioFrame out[512];
			for (AudioFrame &frame : in) {
				frame = AudioFrame(random.randf() - 0.5, random.randf() - 0.5);
			}
			instance->process(in, out, 512);
			for (int i = 0; i < 512; i++) {
				different += in[i].left != out[i].left || in[i].right != out[i].right;
			}
		}
		CHECK(different == 0);
	}
}

TEST_CASE("[Fork][Audio] The bands of an equalizer get the gains that are set") {
	Setting setting("audio/effects/exact_equalizers");
	RandomPCG random(2);
	const Vector<float> frequencies[2] = { { 32, 100, 320, 1e3, 3200, 10e3 }, { 31.25, 62.5, 125, 250, 500, 1e3, 2e3, 4e3, 8e3, 16e3 } };
	for (int test = 0; test < 6; test++) {
		Ref<AudioEffectEQ> effect = memnew(AudioEffectEQ(test % 2 ? EQ::PRESET_10_BANDS : EQ::PRESET_6_BANDS));
		REQUIRE(effect->get_band_count() == frequencies[test % 2].size());
		for (int i = 0; i < effect->get_band_count(); i++) {
			effect->set_band_gain_db(i, random.random(-12.0f, 12.0f));
		}
		const Response response(effect);
		for (int i = 0; i < effect->get_band_count(); i++) {
			CHECK(Math::abs(response.get_db(frequencies[test % 2][i]) - effect->get_band_gain_db(i)) < 0.1);
		}
	}
	// Even when one band is as good as muted.
	Ref<AudioEffectEQ> effect = memnew(AudioEffectEQ(EQ::PRESET_10_BANDS));
	effect->set_band_gain_db(5, -60);
	const Response response(effect);
	CHECK(Math::abs(response.get_db(1000) + 60.0) < 1.0);
	CHECK(Math::abs(response.get_db(500)) < 1.0);
}

TEST_CASE("[Fork][Audio] An equalizer doesn't click when it starts to change the sound") {
	Setting setting("audio/effects/exact_equalizers");
	Ref<AudioEffectEQ> effect = memnew(AudioEffectEQ(EQ::PRESET_10_BANDS));
	Ref<AudioEffectInstance> instance = effect->instantiate();
	AudioFrame in[4096];
	AudioFrame out[4096];
	for (int i = 0; i < 4096; i++) {
		in[i] = AudioFrame(1, 1) * (float)std::sin(i * 0.02);
	}
	instance->process(in, out, 2048);
	effect->set_band_gain_db(9, 1.0);
	instance->process(in + 2048, out + 2048, 2048);
	double largest_jump = 0.0;
	for (int i = 1; i < 4096; i++) {
		largest_jump = MAX(largest_jump, Math::abs((double)out[i].left - out[i - 1].left));
	}
	CHECK(largest_jump < 0.021);
}

// Distorts a tone that repeats a whole number of times, and returns how loud everything is that isn't one of its overtones.
static double get_false_tones_db(AudioEffectDistortion::Mode p_mode, bool p_smooth) {
	const String name = "audio/effects/smooth_distortion";
	const Variant previous = ProjectSettings::get_singleton()->get_setting(name);
	ProjectSettings::get_singleton()->set_setting(name, p_smooth);
	Ref<AudioEffectDistortion> effect;
	effect.instantiate();
	effect->set_mode(p_mode);
	effect->set_drive(0.8);
	const int length = 2048;
	const int periods = 113;
	AudioFrame in[length];
	AudioFrame out[length];
	for (int i = 0; i < length; i++) {
		in[i] = AudioFrame(1, 1) * (0.7f * (float)std::sin(Math::TAU * i * periods / length));
	}
	Ref<AudioEffectInstance> instance = effect->instantiate();
	instance->process(in, out, length);
	instance->process(in, out, length);
	ProjectSettings::get_singleton()->set_setting(name, previous);
	double right = 0.0;
	double wrong = 0.0;
	for (int k = 1; k < length / 2; k++) {
		double x = 0.0;
		double y = 0.0;
		for (int i = 0; i < length; i++) {
			x += out[i].left * std::cos(Math::TAU * k * i / length);
			y += out[i].left * std::sin(Math::TAU * k * i / length);
		}
		(k % periods == 0 ? right : wrong) += x * x + y * y;
	}
	return 10.0 * std::log10(wrong / right);
}

TEST_CASE("[Fork][Audio] Smooth distortion has fewer false tones") {
	for (AudioEffectDistortion::Mode mode : { AudioEffectDistortion::MODE_CLIP, AudioEffectDistortion::MODE_ATAN, AudioEffectDistortion::MODE_OVERDRIVE, AudioEffectDistortion::MODE_WAVESHAPE }) {
		const double usual = get_false_tones_db(mode, false);
		const double smooth = get_false_tones_db(mode, true);
		CAPTURE((int)mode);
		CAPTURE(usual);
		CHECK(smooth < usual - 5.0);
	}
	CHECK(get_false_tones_db(AudioEffectDistortion::MODE_LOFI, true) == get_false_tones_db(AudioEffectDistortion::MODE_LOFI, false));
}

} // namespace TestForkAudioFilters
