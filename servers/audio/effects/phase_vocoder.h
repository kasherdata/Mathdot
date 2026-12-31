/**************************************************************************/
/*  phase_vocoder.h                                                       */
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

#include "servers/audio/audio_frame.h"
#include "core/templates/local_vector.h"

// Changes the pitch of a sound without its speed, and keeps the frequencies next to each other in step.
// Each short piece is stretched first, and then played faster by as much.
class PhaseVocoder {
	struct Complex {
		float re = 0.0f;
		float im = 0.0f;
	};
	struct Bin {
		float loudness = 0.0f;
		int index = 0; // Bins of the last piece come after all those of the current one.
		bool operator<(const Bin &p_other) const { return loudness < p_other.loudness; }
	};
	struct Channel {
		LocalVector<float> loudness;
		LocalVector<float> last_loudness;
		LocalVector<double> phases; // As heard, measured in the middle of a piece.
		LocalVector<double> last_phases;
		LocalVector<double> speeds; // How far the phase moves for each sample.
		LocalVector<double> last_speeds;
		LocalVector<double> result;
		LocalVector<double> last_result;
	};

	int size = 0;
	int bins = 0;
	double pitch = 0.0;
	int filled = 0;
	int elapsed = 0;
	int hop = 0;
	bool started = false;

	LocalVector<AudioFrame> input;
	LocalVector<AudioFrame> output;
	LocalVector<float> weight; // Of all pieces that were added to the output.
	LocalVector<AudioFrame> ready;
	LocalVector<float> window;
	LocalVector<float> out_window;
	LocalVector<float> out_weight;
	LocalVector<Complex> twiddles;
	LocalVector<Complex> spectrum;
	LocalVector<Complex> stretched;
	LocalVector<Bin> heap;
	LocalVector<bool> waiting;
	Channel channels[2];

	void _set_pitch(double p_pitch);
	static void _transform(LocalVector<Complex> &r_data, const LocalVector<Complex> &p_twiddles);
	void _spread_phases(Channel &r_channel);
	void _process_piece();

public:
	void setup(int p_size);
	void process(double p_pitch, int p_oversampling, const AudioFrame *p_src_frames, AudioFrame *p_dst_frames, int p_frame_count);
};
