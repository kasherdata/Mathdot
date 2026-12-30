/**************************************************************************/
/*  mathdot_media.h                                                       */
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

#include "core/io/image.h"
#include "core/object/ref_counted.h"
#include "scene/resources/audio/audio_stream_wav.h"

// The sound of bars, planks and pipes, from their size and material.
class MathdotSound : public RefCounted {
	GDCLASS(MathdotSound, RefCounted);

protected:
	static void _bind_methods();

public:
	static double get_bar_note(double p_length, double p_thickness, double p_stiffness, double p_density);
	static Ref<AudioStreamWAV> make_bar_sound(double p_note, double p_ring_time, double p_strike, int p_mix_rate);
};

// Large floors and walls from one texture, without visible repeats and without getting gray.
class MathdotTexture : public RefCounted {
	GDCLASS(MathdotTexture, RefCounted);

protected:
	static void _bind_methods();

public:
	static constexpr int TABLE_WIDTH = 256;

	static Dictionary prepare(const Ref<Image> &p_image, bool p_color);
	static String get_shader_code();
	static Dictionary height_from_normal(const Ref<Image> &p_normal, bool p_flip_y = false);
	static PackedInt64Array parabolic_erode(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x = false, bool p_wrap_y = false);
	static PackedInt64Array parabolic_dilate(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x = false, bool p_wrap_y = false);
	static PackedInt64Array parabolic_open(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x = false, bool p_wrap_y = false);
	static PackedInt64Array parabolic_close(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x = false, bool p_wrap_y = false);
	static PackedInt64Array distance_squared(const PackedByteArray &p_mask, int64_t p_width, int64_t p_height, bool p_wrap_x = false, bool p_wrap_y = false);
	static Dictionary nearest_site(const PackedByteArray &p_mask, int64_t p_width, int64_t p_height, bool p_wrap_x = false, bool p_wrap_y = false, int64_t p_weight_x = 1, int64_t p_weight_y = 1);
};
