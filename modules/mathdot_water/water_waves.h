/**************************************************************************/
/*  water_waves.h                                                         */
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

#include "core/math/vector4.h"
#include "core/object/ref_counted.h"
#include "core/variant/typed_array.h"

#ifdef RD_ENABLED
#include "servers/rendering/rendering_device.h"
#endif

struct MathdotWaveSettings {
	float wind_speed = 8.0;
	float wind_angle = 0.0; // Radians. 0 blows toward +X.
	float fetch = 50000.0;
	float depth = 20.0;
	float swell = 0.3;
	float height_scale = 1.0;
	uint64_t seed = 1;
};

// Three square tiles of waves on the graphics card, each for its own range of wave lengths,
// and the light that the smallest ones throw on the bottom.
class MathdotWaterWaves : public RefCounted {
	GDSOFTCLASS(MathdotWaterWaves, RefCounted);

public:
	static constexpr int SIZE = 256;
	static constexpr int TILES = 3;
	static constexpr int RAYS = 512;
	static constexpr float LOOP_TIME = 1024.0;
	static constexpr float GRAVITY = 9.81;

	struct Step {
		float time = 0.0;
		float delta = 0.0;
		float depth = 20.0;
		float choppiness = 1.0;
		float foam_level = 2.5;
		float foam_time = 3.0;
		float light_sharpness = 1.0;
		Vector3 sun = Vector3(0, -1, 0);
	};

	static Vector4 get_tile_lengths() { return Vector4(211.0, 47.0, 11.0, 0.0); }
	static Vector4 get_light_depths() { return Vector4(0.3, 0.9, 2.2, 5.0); }
	static PackedByteArray make_spectrum(const MathdotWaveSettings &p_settings, int p_tile, float *r_steepness = nullptr);
	static float get_foam_level(float p_wind_speed, float p_fetch, float p_amount);

	void start(RID p_material);
	void set_settings(const MathdotWaveSettings &p_settings);
	void step(const Step &p_step);

	~MathdotWaterWaves();

private:
	Vector4 steepness;

#ifdef RD_ENABLED
	enum Pass {
		PASS_SPECTRUM,
		PASS_FFT,
		PASS_RESOLVE,
		PASS_MIP,
		PASS_PHOTONS,
		PASS_LIGHT,
		PASS_MAX,
	};

	RID shaders[PASS_MAX];
	RID pipelines[PASS_MAX];
	RID sets[PASS_MAX];
	Vector<RID> mip_sets;
	RID sampler;
	RID rest_spectrum;
	RID moving_spectrum;
	RID foam;
	RID displacement;
	RID slopes;
	RID hits;
	RID pattern;
	RID material;
	Vector<RID> server_textures;
	bool ready = false;

	void _start(RID p_material);
	void _set_spectrum(int p_tile, const PackedByteArray &p_data);
	void _step(const Vector4 &p_time, const Vector4 &p_foam, const Vector4 &p_steepness, const Vector4 &p_sun);
	RID _make_texture(int p_format, int p_layers, int p_mipmaps);
	void _add_mips(RID p_texture, int p_layers);

	static void _start_static(const Ref<RefCounted> &p_waves, RID p_material);
	static void _set_spectrum_static(const Ref<RefCounted> &p_waves, int p_tile, const PackedByteArray &p_data);
	static void _step_static(const Ref<RefCounted> &p_waves, const Vector4 &p_time, const Vector4 &p_foam, const Vector4 &p_steepness, const Vector4 &p_sun);
	static void _free_static(const TypedArray<RID> &p_device, const TypedArray<RID> &p_server);
#endif
};
