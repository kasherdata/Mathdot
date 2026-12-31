/**************************************************************************/
/*  mathdot_media.cpp                                                     */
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


#include "mathdot_media.h"

#include "mathdot_periodic_edt.h"

#include "core/math/basis.h"
#include "core/object/class_db.h"
#include "core/templates/local_vector.h"

double MathdotSound::get_bar_note(double p_length, double p_thickness, double p_stiffness, double p_density) {
	ERR_FAIL_COND_V(!(p_length > 0.0) || !(p_thickness > 0.0) || !(p_stiffness > 0.0) || !(p_density > 0.0), 0.0);
	return 22.3732854 / (Math::TAU * p_length * p_length) * Math::sqrt(p_stiffness * p_thickness * p_thickness / (12.0 * p_density));
}

Ref<AudioStreamWAV> MathdotSound::make_bar_sound(double p_note, double p_ring_time, double p_strike, int p_mix_rate) {
	ERR_FAIL_COND_V(p_mix_rate < 1000 || p_mix_rate > 192000, Ref<AudioStreamWAV>());
	ERR_FAIL_COND_V_MSG(!(p_note > 0.0) || p_note >= p_mix_rate * 0.5, Ref<AudioStreamWAV>(), "The note must be above 0, and below half the mix rate.");
	ERR_FAIL_COND_V_MSG(!(p_ring_time > 0.0) || p_ring_time > 60.0, Ref<AudioStreamWAV>(), "The sound can ring for up to 60 seconds.");
	// Where the free ends of a bar let it vibrate: the solutions of cosh(x) * cos(x) = 1.
	static constexpr double SHAPES[6] = { 4.730040744862704, 7.853204624095838, 10.995607838001671, 14.137165491257464, 17.278759657399480, 20.420352245626059 };
	const double strike = CLAMP(p_strike, 0.0, 1.0);
	const int count = (int)Math::ceil(p_ring_time * p_mix_rate);
	LocalVector<double> sound;
	sound.resize_initialized(count);
	double largest = 0.0;
	for (const double shape : SHAPES) {
		const double ratio = shape * shape / (SHAPES[0] * SHAPES[0]);
		const double note = p_note * ratio;
		if (note >= p_mix_rate * 0.45) {
			break;
		}
		// How much the bar moves in this way where it is struck. Where it doesn't move, this note stays silent.
		const double sigma = (Math::cosh(shape) - Math::cos(shape)) / (Math::sinh(shape) - Math::sin(shape));
		const double x = shape * strike;
		const double loudness = Math::cosh(x) + Math::cos(x) - sigma * (Math::sinh(x) + Math::sin(x));
		// High notes lose the same share of their strength in each swing, so they fade sooner. ln(1000) is 60 dB.
		const double fade = 6.907755 * ratio / p_ring_time;
		for (int i = 0; i < count; i++) {
			const double time = (double)i / p_mix_rate;
			sound[i] += loudness * Math::exp(-fade * time) * Math::sin(Math::TAU * note * time);
		}
	}
	for (const double value : sound) {
		largest = MAX(largest, Math::abs(value));
	}
	PackedByteArray data;
	data.resize(count * 2);
	uint8_t *w = data.ptrw();
	for (int i = 0; i < count; i++) {
		const int16_t value = (int16_t)Math::round(sound[i] * (largest > 1e-9 ? 29000.0 / largest : 0.0));
		w[i * 2] = value & 255;
		w[i * 2 + 1] = (value >> 8) & 255;
	}
	Ref<AudioStreamWAV> stream;
	stream.instantiate();
	stream->set_format(AudioStreamWAV::FORMAT_16_BITS);
	stream->set_mix_rate(p_mix_rate);
	stream->set_stereo(false);
	stream->set_data(data);
	return stream;
}

void MathdotSound::_bind_methods() {
	ClassDB::bind_static_method("MathdotSound", D_METHOD("get_bar_note", "length", "thickness", "stiffness", "density"), &MathdotSound::get_bar_note);
	ClassDB::bind_static_method("MathdotSound", D_METHOD("make_bar_sound", "note", "ring_time", "strike", "mix_rate"), &MathdotSound::make_bar_sound, DEFVAL(0.3), DEFVAL(44100));
}

// MathdotTexture

// How far along a bell curve a share of 0 to 1 is, in deviations. (The method of Acklam, with one step of Halley's.)
static double inverse_bell(double p_share) {
	double x;
	if (p_share < 0.02425 || p_share > 1.0 - 0.02425) {
		const double q = Math::sqrt(-2.0 * Math::log(MIN(p_share, 1.0 - p_share)));
		x = (((((-7.784894002430293e-03 * q - 3.223964580411365e-01) * q - 2.400758277161838e+00) * q - 2.549732539343734e+00) * q + 4.374664141464968e+00) * q + 2.938163982698783e+00) / ((((7.784695709041462e-03 * q + 3.224671290700398e-01) * q + 2.445134137142996e+00) * q + 3.754408661907416e+00) * q + 1.0);
		return p_share < 0.5 ? x : -x;
	}
	const double q = p_share - 0.5;
	const double r = q * q;
	return (((((-3.969683028665376e+01 * r + 2.209460984245205e+02) * r - 2.759285104469687e+02) * r + 1.383577518672690e+02) * r - 3.066479806614716e+01) * r + 2.506628277459239e+00) * q / (((((-5.447609879822406e+01 * r + 1.615858368580409e+02) * r - 1.556989798598866e+02) * r + 6.680131188771972e+01) * r - 1.328068155288572e+01) * r + 1.0);
}

Dictionary MathdotTexture::prepare(const Ref<Image> &p_image, bool p_color) {
	Dictionary result;
	ERR_FAIL_COND_V(p_image.is_null() || p_image->is_empty(), result);
	Ref<Image> image = p_image->duplicate();
	if (image->is_compressed()) {
		ERR_FAIL_COND_V(image->decompress() != OK, result);
	}
	image->clear_mipmaps();
	const int width = image->get_width();
	const int height = image->get_height();
	const int count = width * height;
	ERR_FAIL_COND_V_MSG(count < 16, result, "The image is too small.");
	LocalVector<Vector3> colors;
	colors.resize(count);
	Vector3 center;
	for (int i = 0; i < count; i++) {
		Color color = image->get_pixel(i % width, i / width);
		if (p_color) {
			color = color.srgb_to_linear();
		}
		colors[i] = Vector3(color.r, color.g, color.b);
		center += colors[i] / count;
	}
	// Turn the colors so that the three channels don't depend on each other.
	Basis spread(0, 0, 0, 0, 0, 0, 0, 0, 0);
	for (const Vector3 &color : colors) {
		const Vector3 away = color - center;
		for (int i = 0; i < 3; i++) {
			spread.rows[i] += away * away[i] / count;
		}
	}
	const real_t scale = spread.rows[0][0] + spread.rows[1][1] + spread.rows[2][2];
	Basis axes;
	if (scale > 1e-12) {
		spread.scale(Vector3(1, 1, 1) / scale);
		axes = spread.diagonalize().transposed().orthonormalized();
	}
	// Bend each channel so that its values form a bell curve around 0.5. Such curves can be mixed without losing contrast.
	struct Entry {
		float value;
		int pixel;
		bool operator<(const Entry &p_other) const { return value != p_other.value ? value < p_other.value : pixel < p_other.pixel; }
	};
	LocalVector<Entry> sorted[3];
	LocalVector<Vector3> even;
	even.resize(count);
	for (int channel = 0; channel < 3; channel++) {
		sorted[channel].resize(count);
		for (int i = 0; i < count; i++) {
			sorted[channel][i] = { (float)axes.get_column(channel).dot(colors[i] - center), i };
		}
		sorted[channel].sort();
		for (int i = 0; i < count; i++) {
			even[sorted[channel][i].pixel][channel] = 0.5 + inverse_bell((i + 0.5) / count) / 6.0;
		}
	}
	Ref<Image> even_image = Image::create_empty(width, height, false, Image::FORMAT_RGB8);
	for (int i = 0; i < count; i++) {
		even_image->set_pixel(i % width, i / width, Color(even[i].x, even[i].y, even[i].z).clamp());
	}
	even_image->generate_mipmaps();
	// The table leads back. It has a row for each size of the texture. Small ones have lost some of their contrast, so
	// for them it holds the average of what was there.
	const int levels = even_image->get_mipmap_count() + 1;
	Ref<Image> table = Image::create_empty(TABLE_WIDTH * 3, levels, false, Image::FORMAT_RGBF);
	Ref<Image> small = even_image->duplicate();
	small->clear_mipmaps();
	small->convert(Image::FORMAT_RGBF);
	for (int level = 0; level < levels; level++) {
		if (level > 0) {
			small->resize(MAX(1, small->get_width() / 2), MAX(1, small->get_height() / 2), Image::INTERPOLATE_BILINEAR);
		}
		const int pixels = small->get_width() * small->get_height();
		for (int channel = 0; channel < 3; channel++) {
			double sum = 0.0;
			double squares = 0.0;
			for (int i = 0; i < pixels; i++) {
				const double value = small->get_pixel(i % small->get_width(), i / small->get_width())[channel] - 0.5;
				sum += value;
				squares += value * value;
			}
			const double left = squares / pixels - (sum / pixels) * (sum / pixels);
			const double lost = level == 0 ? 0.0 : Math::sqrt(MAX(0.0, 1.0 / 36.0 - left));
			const Vector3 axis = axes.get_column(channel);
			for (int x = 0; x < TABLE_WIDTH; x++) {
				const double place = (double)x / (TABLE_WIDTH - 1);
				double value = 0.0;
				double weights = 0.0;
				const int samples = lost > 0.001 ? 32 : 0;
				for (int i = -samples; i <= samples; i++) {
					const double away = samples ? i * 3.0 / samples : 0.0;
					const double weight = Math::exp(-0.5 * away * away);
					const double share = 0.5 * (1.0 + std::erf((place + away * lost - 0.5) * 6.0 / Math::SQRT2));
					const double at = CLAMP(share * count - 0.5, 0.0, count - 1.0);
					const int low = MIN((int)at, count - 2);
					value += weight * Math::lerp((double)sorted[channel][low].value, (double)sorted[channel][low + 1].value, at - low);
					weights += weight;
				}
				const Vector3 color = axis * (value / weights) + center / 3.0;
				table->set_pixel(channel * TABLE_WIDTH + x, level, Color(color.x, color.y, color.z));
			}
		}
	}
	result["texture"] = even_image;
	result["table"] = table;
	return result;
}

String MathdotTexture::get_shader_code() {
	return R"(// Covers any area with a texture from MathdotTexture.prepare(), without visible repeats.
// Set both textures without the source_color hint. The result is a linear color.
//
// uniform sampler2D even_texture : repeat_enable, filter_linear_mipmap_anisotropic;
// uniform sampler2D even_table : repeat_disable, filter_linear;
// ALBEDO = mathdot_no_repeat(even_texture, even_table, UV * 20.0);

vec2 mathdot_offset(ivec2 corner) {
	uvec2 v = uvec2(corner) * 1664525u + 1013904223u;
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> 16u;
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> 16u;
	return vec2(v >> 8u) / 16777216.0;
}

vec3 mathdot_no_repeat(sampler2D shape, sampler2D table, vec2 uv) {
	// Three corners of a grid of triangles, each with its own piece of the texture.
	vec2 skewed = mat2(vec2(3.4641016, 0.0), vec2(-2.0, 4.0)) * uv;
	ivec2 cell = ivec2(floor(skewed));
	vec3 place = vec3(fract(skewed), 0.0);
	place.z = 1.0 - place.x - place.y;
	ivec2 corner_a;
	ivec2 corner_b;
	ivec2 corner_c;
	vec3 weights;
	if (place.z > 0.0) {
		weights = vec3(place.z, place.y, place.x);
		corner_a = cell;
		corner_b = cell + ivec2(0, 1);
		corner_c = cell + ivec2(1, 0);
	} else {
		weights = vec3(-place.z, 1.0 - place.y, 1.0 - place.x);
		corner_a = cell + ivec2(1, 1);
		corner_b = cell + ivec2(1, 0);
		corner_c = cell + ivec2(0, 1);
	}
	vec2 dx = dFdx(uv);
	vec2 dy = dFdy(uv);
	vec3 even = weights.x * (textureGrad(shape, uv + mathdot_offset(corner_a), dx, dy).rgb - 0.5);
	even += weights.y * (textureGrad(shape, uv + mathdot_offset(corner_b), dx, dy).rgb - 0.5);
	even += weights.z * (textureGrad(shape, uv + mathdot_offset(corner_c), dx, dy).rgb - 0.5);
	even = clamp(even / length(weights) + 0.5, 0.0, 1.0);
	// The table has 256 numbers for each channel, and a row for each size of the texture.
	vec2 size = vec2(textureSize(shape, 0));
	vec2 wide = dx * size;
	vec2 high = dy * size;
	float level = max(0.0, 0.5 * log2(max(dot(wide, wide), dot(high, high))));
	float row = (level + 0.5) / float(textureSize(table, 0).y);
	vec3 column = (even * 255.0 + 0.5 + vec3(0.0, 256.0, 512.0)) / 768.0;
	return textureLod(table, vec2(column.x, row), 0.0).rgb + textureLod(table, vec2(column.y, row), 0.0).rgb + textureLod(table, vec2(column.z, row), 0.0).rgb;
}
)";
}

PackedInt64Array MathdotTexture::distance_squared(const PackedByteArray &p_mask, int64_t p_width, int64_t p_height, bool p_wrap_x, bool p_wrap_y) {
	ERR_FAIL_COND_V_MSG(!MathdotPeriodicEDT::valid_dimensions(p_width, p_height, p_mask.size()), PackedInt64Array(), "Mask dimensions must be 1 to 8192 with at most 4194304 pixels, and exactly match the byte count.");
	PackedInt64Array result;
	ERR_FAIL_COND_V(result.resize(p_width * p_height) != OK, PackedInt64Array());
	MathdotPeriodicEDT::transform(p_mask.ptr(), p_width, p_height, p_wrap_x, p_wrap_y, result.ptrw());
	return result;
}

Dictionary MathdotTexture::nearest_site(const PackedByteArray &p_mask, int64_t p_width, int64_t p_height, bool p_wrap_x, bool p_wrap_y, int64_t p_weight_x, int64_t p_weight_y) {
	ERR_FAIL_COND_V_MSG(!MathdotPeriodicEDT::valid_dimensions(p_width, p_height, p_mask.size()), Dictionary(), "Mask dimensions must be 1 to 8192 with at most 4194304 pixels, and exactly match the byte count.");
	ERR_FAIL_COND_V_MSG(!MathdotPeriodicEDT::valid_step_weights(p_weight_x, p_weight_y), Dictionary(), "Both step weights must be between 1 and 1000000000.");
	const int64_t count = p_width * p_height;
	PackedInt32Array sites;
	PackedInt32Array offset_x;
	PackedInt32Array offset_y;
	PackedInt64Array distance_squared;
	ERR_FAIL_COND_V(sites.resize(count) != OK || offset_x.resize(count) != OK || offset_y.resize(count) != OK || distance_squared.resize(count) != OK, Dictionary());
	MathdotPeriodicEDT::transform_features(p_mask.ptr(), p_width, p_height, p_wrap_x, p_wrap_y, p_weight_x, p_weight_y, sites.ptrw(), offset_x.ptrw(), offset_y.ptrw(), distance_squared.ptrw());
	Dictionary result;
	result["sites"] = sites;
	result["offset_x"] = offset_x;
	result["offset_y"] = offset_y;
	result["distance_squared"] = distance_squared;
	return result;
}

namespace {
enum class ParabolicOperation { ERODE, DILATE, OPEN, CLOSE };
PackedInt64Array parabolic_transform(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y, ParabolicOperation p_operation) {
	ERR_FAIL_COND_V_MSG(!MathdotPeriodicEDT::valid_dimensions(p_width, p_height, p_values.size()), PackedInt64Array(), "Array dimensions must be 1 to 8192 with at most 4194304 values, and exactly match the count.");
	ERR_FAIL_COND_V_MSG(!MathdotPeriodicEDT::valid_weighted_field(p_values.ptr(), p_values.size(), p_curvature_x, p_curvature_y), PackedInt64Array(), "Values must be between -1000000000000 and 1000000000000; both curvatures must be between 1 and 1000000000.");
	PackedInt64Array result;
	ERR_FAIL_COND_V(result.resize(p_width * p_height) != OK, PackedInt64Array());
	int64_t *dest = result.ptrw();
	const bool first_dilate = p_operation == ParabolicOperation::DILATE || p_operation == ParabolicOperation::CLOSE;
	MathdotPeriodicEDT::transform_values(p_values.ptr(), p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, first_dilate, dest);
	if (p_operation == ParabolicOperation::OPEN || p_operation == ParabolicOperation::CLOSE) {
		MathdotPeriodicEDT::transform_values(dest, p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, p_operation == ParabolicOperation::OPEN, dest);
	}
	return result;
}
} // namespace

PackedInt64Array MathdotTexture::parabolic_erode(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y) {
	return parabolic_transform(p_values, p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, ParabolicOperation::ERODE);
}

PackedInt64Array MathdotTexture::parabolic_dilate(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y) {
	return parabolic_transform(p_values, p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, ParabolicOperation::DILATE);
}

PackedInt64Array MathdotTexture::parabolic_open(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y) {
	return parabolic_transform(p_values, p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, ParabolicOperation::OPEN);
}

PackedInt64Array MathdotTexture::parabolic_close(const PackedInt64Array &p_values, int64_t p_width, int64_t p_height, int64_t p_curvature_x, int64_t p_curvature_y, bool p_wrap_x, bool p_wrap_y) {
	return parabolic_transform(p_values, p_width, p_height, p_curvature_x, p_curvature_y, p_wrap_x, p_wrap_y, ParabolicOperation::CLOSE);
}

void MathdotTexture::_bind_methods() {
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("prepare", "image", "color"), &MathdotTexture::prepare, DEFVAL(true));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("get_shader_code"), &MathdotTexture::get_shader_code);
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("parabolic_erode", "values", "width", "height", "curvature_x", "curvature_y", "wrap_x", "wrap_y"), &MathdotTexture::parabolic_erode, DEFVAL(false), DEFVAL(false));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("parabolic_dilate", "values", "width", "height", "curvature_x", "curvature_y", "wrap_x", "wrap_y"), &MathdotTexture::parabolic_dilate, DEFVAL(false), DEFVAL(false));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("parabolic_open", "values", "width", "height", "curvature_x", "curvature_y", "wrap_x", "wrap_y"), &MathdotTexture::parabolic_open, DEFVAL(false), DEFVAL(false));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("parabolic_close", "values", "width", "height", "curvature_x", "curvature_y", "wrap_x", "wrap_y"), &MathdotTexture::parabolic_close, DEFVAL(false), DEFVAL(false));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("distance_squared", "mask", "width", "height", "wrap_x", "wrap_y"), &MathdotTexture::distance_squared, DEFVAL(false), DEFVAL(false));
	ClassDB::bind_static_method("MathdotTexture", D_METHOD("nearest_site", "mask", "width", "height", "wrap_x", "wrap_y", "weight_x", "weight_y"), &MathdotTexture::nearest_site, DEFVAL(false), DEFVAL(false), DEFVAL(1), DEFVAL(1));
}
