/**************************************************************************/
/*  water_waves.cpp                                                       */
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

#include "water_waves.h"

#include "core/math/random_pcg.h"
#include "core/object/callable_mp.h"
#include "core/variant/typed_array.h"
#include "servers/rendering/rendering_server.h"
#include "water_shaders.gen.h"

// Each tile takes over where the next larger one stops, so no wave is counted twice.
static const float BANDS[MathdotWaterWaves::TILES + 1] = { 0.0, 0.67, 2.86, 135.0 };

static float _wave_energy(float p_k, float p_omega, float p_cos_half_power_norm, float p_s, float p_half_cos, const MathdotWaveSettings &p, float p_peak, float p_alpha) {
	const float g = MathdotWaterWaves::GRAVITY;
	// JONSWAP: Hasselmann and others 1973.
	float width = p_omega <= p_peak ? 0.07 : 0.09;
	float r = Math::exp(-Math::pow(p_omega - p_peak, 2.0f) / (2.0f * width * width * p_peak * p_peak));
	float energy = p_alpha * g * g / Math::pow(p_omega, 5.0f) * Math::exp(-1.25f * Math::pow(p_peak / p_omega, 4.0f)) * Math::pow(3.3f, r);
	// Shallow water takes energy out: Kitaigorodskii 1975, simplified by Thompson and Vincent 1983.
	float wh = p_omega * Math::sqrt(p.depth / g);
	energy *= wh <= 1.0f ? 0.5f * wh * wh : (wh < 2.0f ? 1.0f - 0.5f * Math::pow(2.0f - wh, 2.0f) : 1.0f);
	// Spread around the wind's direction: Hasselmann, Dunckel, Ewing 1980.
	float spread = p_cos_half_power_norm * Math::pow(Math::abs(p_half_cos), 2.0f * p_s);
	// From frequency to wave number.
	float kd = MIN(p_k * p.depth, 20.0f);
	float t = Math::tanh(kd);
	float speed = g * (t + kd * (1.0f - t * t)) / (2.0f * p_omega);
	return energy * spread * speed / p_k * Math::exp(-p_k * p_k * 0.012f * 0.012f);
}

PackedByteArray MathdotWaterWaves::make_spectrum(const MathdotWaveSettings &p_settings, int p_tile, float *r_steepness) {
	const float length = get_tile_lengths()[p_tile];
	const float dk = Math::TAU / length;
	const float g = GRAVITY;
	const float wind = MAX(p_settings.wind_speed, 0.5f);
	const float fetch = MAX(p_settings.fetch, 10.0f);
	const float peak = 22.0f * Math::pow(g * g / (wind * fetch), 1.0f / 3.0f);
	const float alpha = 0.076f * Math::pow(wind * wind / (fetch * g), 0.22f);
	const Vector2 wind_dir = Vector2(Math::cos(p_settings.wind_angle), Math::sin(p_settings.wind_angle));

	double steepness_squared = 0.0;
	LocalVector<Vector2> rest;
	rest.resize(SIZE * SIZE);
	RandomPCG random(p_settings.seed * 3 + p_tile);
	for (int y = 0; y < SIZE; y++) {
		for (int x = 0; x < SIZE; x++) {
			Vector2 noise = Vector2(random.randfn(0.0, 1.0), random.randfn(0.0, 1.0));
			Vector2 k = Vector2(x < SIZE / 2 ? x : x - SIZE, y < SIZE / 2 ? y : y - SIZE) * dk;
			float kl = k.length();
			Vector2 value;
			if (kl > BANDS[p_tile] && kl <= BANDS[p_tile + 1] && kl > 0.0f) {
				float omega = Math::sqrt(g * kl * Math::tanh(MIN(kl * p_settings.depth, 20.0f)));
				float ratio = omega / peak;
				float s = ratio <= 1.0f ? 6.97f * Math::pow(ratio, 4.06f) : 9.77f * Math::pow(ratio, -2.33f - 1.45f * (wind * peak / g - 1.17f));
				// Horvath 2015 adds swell by narrowing the spread.
				s += 16.0f * Math::tanh(1.0f / ratio) * p_settings.swell * p_settings.swell;
				s = CLAMP(s, 0.3f, 60.0f);
				float norm = Math::exp((2.0f * s - 1.0f) * Math::log(2.0f) + 2.0f * std::lgamma(s + 1.0f) - std::lgamma(2.0f * s + 1.0f)) / Math::PI;
				float cos_angle = CLAMP(k.dot(wind_dir) / kl, -1.0f, 1.0f);
				float half_cos = Math::sqrt(MAX(0.0f, 0.5f * (1.0f + cos_angle)));
				float energy = _wave_energy(kl, omega, norm, s, half_cos, p_settings, peak, alpha);
				steepness_squared += double(energy) * kl * kl * dk * dk;
				value = noise * 0.5f * Math::sqrt(MAX(energy, 0.0f)) * dk * p_settings.height_scale;
			}
			rest[y * SIZE + x] = value;
		}
	}

	if (r_steepness) {
		*r_steepness = Math::sqrt(steepness_squared) * p_settings.height_scale;
	}
	PackedByteArray bytes;
	bytes.resize(SIZE * SIZE * 16);
	float *w = (float *)bytes.ptrw();
	for (int y = 0; y < SIZE; y++) {
		for (int x = 0; x < SIZE; x++) {
			const Vector2 &a = rest[y * SIZE + x];
			const Vector2 &b = rest[((SIZE - y) % SIZE) * SIZE + (SIZE - x) % SIZE];
			*w++ = a.x;
			*w++ = a.y;
			*w++ = b.x;
			*w++ = -b.y;
		}
	}
	return bytes;
}

float MathdotWaterWaves::get_foam_level(float p_wind_speed, float p_fetch, float p_amount) {
	// How much of the sea is white in this wind: Monahan and O'Muircheartaigh 1980.
	double share = 3.84e-6 * Math::pow((double)p_wind_speed, 3.41) * p_amount * MIN(1.0, Math::sqrt(p_fetch / 5000.0));
	share = CLAMP(share, 1e-7, 0.45);
	// The level that a bell curve exceeds this often.
	double low = 0.0;
	double high = 6.0;
	for (int i = 0; i < 40; i++) {
		const double middle = 0.5 * (low + high);
		if (0.5 * std::erfc(middle / Math::SQRT2) > share) {
			low = middle;
		} else {
			high = middle;
		}
	}
	return low;
}

#ifdef RD_ENABLED

static int _mip_count() {
	return 9; // 256 down to 1.
}

RID MathdotWaterWaves::_make_texture(int p_format, int p_layers, int p_mipmaps) {
	RenderingDevice *rd = RenderingDevice::get_singleton();
	RD::TextureFormat tf;
	tf.format = RD::DataFormat(p_format);
	tf.width = SIZE;
	tf.height = SIZE;
	tf.array_layers = p_layers;
	tf.mipmaps = p_mipmaps;
	tf.texture_type = RD::TEXTURE_TYPE_2D_ARRAY;
	tf.usage_bits = RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_CAN_UPDATE_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
	if (p_format == RD::DATA_FORMAT_R32_UINT) {
		tf.usage_bits |= RD::TEXTURE_USAGE_STORAGE_ATOMIC_BIT;
	}
	// Start with zeros in the texture itself, not with texture_clear(): the passes write single mipmaps,
	// some of them for the first time long after the clear, and the engine then no longer waits for it.
	int pixels = 0;
	for (int i = 0; i < p_mipmaps; i++) {
		pixels += (SIZE >> i) * (SIZE >> i);
	}
	const int pixel_size = p_format == RD::DATA_FORMAT_R32G32B32A32_SFLOAT ? 16 : (p_format == RD::DATA_FORMAT_R16G16B16A16_SFLOAT ? 8 : 4);
	Vector<uint8_t> zeros;
	zeros.resize_initialized(pixels * pixel_size);
	Vector<Vector<uint8_t>> data;
	for (int i = 0; i < p_layers; i++) {
		data.push_back(zeros);
	}
	return rd->texture_create(tf, RD::TextureView(), data);
}

void MathdotWaterWaves::_add_mips(RID p_texture, int p_layers) {
	RenderingDevice *rd = RenderingDevice::get_singleton();
	RID larger = rd->texture_create_shared_from_slice(RD::TextureView(), p_texture, 0, 0, 1, RD::TEXTURE_SLICE_2D_ARRAY, p_layers);
	for (int i = 1; i < _mip_count(); i++) {
		RID smaller = rd->texture_create_shared_from_slice(RD::TextureView(), p_texture, 0, i, 1, RD::TEXTURE_SLICE_2D_ARRAY, p_layers);
		Vector<RD::Uniform> uniforms;
		uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_IMAGE, 0, larger));
		uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_IMAGE, 1, smaller));
		mip_sets.push_back(rd->uniform_set_create(uniforms, shaders[PASS_MIP], 0));
		larger = smaller;
	}
}

void MathdotWaterWaves::_start(RID p_material) {
	RenderingDevice *rd = RenderingDevice::get_singleton();
	if (rd == nullptr) {
		return; // The Compatibility renderer. The surface shader falls back to calm water.
	}
	material = p_material;

	const unsigned char *sources[PASS_MAX] = { waves_spectrum_glsl, waves_fft_glsl, waves_resolve_glsl, waves_mip_glsl, light_photons_glsl, light_resolve_glsl };
	const char *names[PASS_MAX] = { "waves_spectrum", "waves_fft", "waves_resolve", "waves_mip", "light_photons", "light_resolve" };
	for (int i = 0; i < PASS_MAX; i++) {
		RD::ShaderStageSPIRVData stage;
		stage.shader_stage = RD::SHADER_STAGE_COMPUTE;
		String error;
		stage.spirv = rd->shader_compile_spirv_from_source(RD::SHADER_STAGE_COMPUTE, String::utf8((const char *)sources[i]), RD::SHADER_LANGUAGE_GLSL, &error);
		ERR_FAIL_COND_MSG(stage.spirv.is_empty(), vformat("Water shader %s didn't compile: %s", names[i], error));
		Vector<RD::ShaderStageSPIRVData> stages;
		stages.push_back(stage);
		shaders[i] = rd->shader_create_from_spirv(stages, String("MathdotWater:") + names[i]);
		ERR_FAIL_COND(shaders[i].is_null());
		pipelines[i] = rd->compute_pipeline_create(shaders[i]);
	}

	RD::SamplerState ss;
	ss.min_filter = RD::SAMPLER_FILTER_LINEAR;
	ss.mag_filter = RD::SAMPLER_FILTER_LINEAR;
	ss.repeat_u = RD::SAMPLER_REPEAT_MODE_REPEAT;
	ss.repeat_v = RD::SAMPLER_REPEAT_MODE_REPEAT;
	sampler = rd->sampler_create(ss);

	rest_spectrum = _make_texture(RD::DATA_FORMAT_R32G32B32A32_SFLOAT, TILES, 1);
	moving_spectrum = _make_texture(RD::DATA_FORMAT_R32G32B32A32_SFLOAT, TILES * 2, 1);
	foam = _make_texture(RD::DATA_FORMAT_R32_SFLOAT, TILES, 1);
	displacement = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, TILES, _mip_count());
	slopes = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, TILES, _mip_count());
	hits = _make_texture(RD::DATA_FORMAT_R32_UINT, 4, 1);
	// One layer is enough, but the engine takes a layered texture only with two.
	pattern = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 2, _mip_count());

	RID displacement_top = rd->texture_create_shared_from_slice(RD::TextureView(), displacement, 0, 0, 1, RD::TEXTURE_SLICE_2D_ARRAY, TILES);
	RID slopes_top = rd->texture_create_shared_from_slice(RD::TextureView(), slopes, 0, 0, 1, RD::TEXTURE_SLICE_2D_ARRAY, TILES);
	RID pattern_top = rd->texture_create_shared_from_slice(RD::TextureView(), pattern, 0, 0, 1, RD::TEXTURE_SLICE_2D_ARRAY, 1);

	const RD::UniformType IMAGE = RD::UNIFORM_TYPE_IMAGE;
	const RD::UniformType TEXTURE = RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE;
	{
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(IMAGE, 0, rest_spectrum));
		u.push_back(RD::Uniform(IMAGE, 1, moving_spectrum));
		sets[PASS_SPECTRUM] = rd->uniform_set_create(u, shaders[PASS_SPECTRUM], 0);
	}
	{
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(IMAGE, 0, moving_spectrum));
		sets[PASS_FFT] = rd->uniform_set_create(u, shaders[PASS_FFT], 0);
	}
	{
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(IMAGE, 0, moving_spectrum));
		u.push_back(RD::Uniform(IMAGE, 1, foam));
		u.push_back(RD::Uniform(IMAGE, 2, displacement_top));
		u.push_back(RD::Uniform(IMAGE, 3, slopes_top));
		sets[PASS_RESOLVE] = rd->uniform_set_create(u, shaders[PASS_RESOLVE], 0);
	}
	{
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(TEXTURE, 0, Vector<RID>({ sampler, slopes })));
		u.push_back(RD::Uniform(TEXTURE, 1, Vector<RID>({ sampler, displacement })));
		u.push_back(RD::Uniform(IMAGE, 2, hits));
		sets[PASS_PHOTONS] = rd->uniform_set_create(u, shaders[PASS_PHOTONS], 0);
	}
	{
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(IMAGE, 0, hits));
		u.push_back(RD::Uniform(IMAGE, 1, pattern_top));
		sets[PASS_LIGHT] = rd->uniform_set_create(u, shaders[PASS_LIGHT], 0);
	}
	_add_mips(slopes, TILES);
	_add_mips(displacement, TILES);
	_add_mips(pattern, 1);

	RenderingServer *rs = RenderingServer::get_singleton();
	const StringName params[3] = { "displacement_map", "slope_map", "light_map" };
	const RID maps[3] = { displacement, slopes, pattern };
	for (int i = 0; i < 3; i++) {
		RID texture = rs->texture_rd_create(maps[i], RSE::TEXTURE_LAYERED_2D_ARRAY);
		server_textures.push_back(texture);
		rs->material_set_param(material, params[i], texture);
	}
	ready = true;
}

void MathdotWaterWaves::_set_spectrum(int p_tile, const PackedByteArray &p_data) {
	if (ready) {
		RenderingDevice::get_singleton()->texture_update(rest_spectrum, p_tile, p_data);
	}
}

void MathdotWaterWaves::_step(const Vector4 &p_time, const Vector4 &p_foam, const Vector4 &p_steepness, const Vector4 &p_sun) {
	if (!ready) {
		return;
	}
	RenderingDevice *rd = RenderingDevice::get_singleton();
	const Vector4 lengths = get_tile_lengths();
	const Vector4 depths = get_light_depths();
	const float delta = p_time.y;
	rd->draw_command_begin_label("Mathdot water");
	RD::ComputeListID list = rd->compute_list_begin();

	{
		float push[8] = { (float)lengths.x, (float)lengths.y, (float)lengths.z, 1.0f, (float)p_time.x, GRAVITY, (float)p_time.z, LOOP_TIME };
		rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_SPECTRUM]);
		rd->compute_list_bind_uniform_set(list, sets[PASS_SPECTRUM], 0);
		rd->compute_list_set_push_constant(list, push, sizeof(push));
		rd->compute_list_dispatch(list, SIZE / 8, SIZE / 8, TILES);
		rd->compute_list_add_barrier(list);
	}
	for (int vertical = 0; vertical < 2; vertical++) {
		int32_t push[4] = { vertical, 0, 0, 0 };
		rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_FFT]);
		rd->compute_list_bind_uniform_set(list, sets[PASS_FFT], 0);
		rd->compute_list_set_push_constant(list, push, sizeof(push));
		rd->compute_list_dispatch(list, 1, SIZE, TILES * 2);
		rd->compute_list_add_barrier(list);
	}
	{
		float push[8] = { (float)p_steepness.x, (float)p_steepness.y, (float)p_steepness.z, 1.0f, (float)p_time.w, (float)p_foam.x, Math::exp(-delta / MAX((float)p_foam.y, 0.05f)), 0.0f };
		rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_RESOLVE]);
		rd->compute_list_bind_uniform_set(list, sets[PASS_RESOLVE], 0);
		rd->compute_list_set_push_constant(list, push, sizeof(push));
		rd->compute_list_dispatch(list, SIZE / 8, SIZE / 8, TILES);
	}
	rd->compute_list_end();

	// The images change from written to read here, so these need their own lists.
	const int chain = _mip_count() - 1;
	const int layers[3] = { TILES, TILES, 1 };
	for (int part = 0; part < 2; part++) {
		if (part == 1) {
			list = rd->compute_list_begin();
			struct {
				float depths[4];
				float sun[4];
				float tile;
				float layer;
				int32_t rays;
				int32_t pad;
			} push;
			for (int i = 0; i < 4; i++) {
				push.depths[i] = depths[i];
				push.sun[i] = p_sun[i];
			}
			push.tile = lengths.z;
			push.layer = TILES - 1;
			push.rays = RAYS;
			push.pad = 0;
			rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_PHOTONS]);
			rd->compute_list_bind_uniform_set(list, sets[PASS_PHOTONS], 0);
			rd->compute_list_set_push_constant(list, &push, sizeof(push));
			rd->compute_list_dispatch(list, RAYS / 8, RAYS / 8, 1);
			rd->compute_list_end();

			list = rd->compute_list_begin();
			const float rays_per_cell = float(RAYS * RAYS) / float(SIZE * SIZE);
			float scale[4] = { 1.0f / (1024.0f * rays_per_cell), 0.0f, 0.0f, 0.0f };
			rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_LIGHT]);
			rd->compute_list_bind_uniform_set(list, sets[PASS_LIGHT], 0);
			rd->compute_list_set_push_constant(list, scale, sizeof(scale));
			rd->compute_list_dispatch(list, SIZE / 8, SIZE / 8, 1);
			rd->compute_list_end();
		}
		for (int texture = part * 2; texture < (part == 0 ? 2 : 3); texture++) {
			for (int i = 0; i < chain; i++) {
				const int size = SIZE >> (i + 1);
				const int groups = (size + 7) / 8;
				list = rd->compute_list_begin();
				rd->compute_list_bind_compute_pipeline(list, pipelines[PASS_MIP]);
				rd->compute_list_bind_uniform_set(list, mip_sets[texture * chain + i], 0);
				rd->compute_list_dispatch(list, groups, groups, layers[texture]);
				rd->compute_list_end();
			}
		}
	}
	rd->draw_command_end_label();
}

void MathdotWaterWaves::_start_static(const Ref<RefCounted> &p_waves, RID p_material) {
	static_cast<MathdotWaterWaves *>(p_waves.ptr())->_start(p_material);
}

void MathdotWaterWaves::_set_spectrum_static(const Ref<RefCounted> &p_waves, int p_tile, const PackedByteArray &p_data) {
	static_cast<MathdotWaterWaves *>(p_waves.ptr())->_set_spectrum(p_tile, p_data);
}

void MathdotWaterWaves::_step_static(const Ref<RefCounted> &p_waves, const Vector4 &p_time, const Vector4 &p_foam, const Vector4 &p_steepness, const Vector4 &p_sun) {
	static_cast<MathdotWaterWaves *>(p_waves.ptr())->_step(p_time, p_foam, p_steepness, p_sun);
}

void MathdotWaterWaves::_free_static(const TypedArray<RID> &p_device, const TypedArray<RID> &p_server) {
	for (int i = 0; i < p_server.size(); i++) {
		RenderingServer::get_singleton()->free_rid(p_server[i]);
	}
	RenderingDevice *rd = RenderingDevice::get_singleton();
	if (rd == nullptr) {
		return;
	}
	for (int i = 0; i < p_device.size(); i++) {
		RID rid = p_device[i];
		if (rid.is_valid()) {
			rd->free_rid(rid);
		}
	}
}

#endif // RD_ENABLED

void MathdotWaterWaves::start(RID p_material) {
#ifdef RD_ENABLED
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotWaterWaves::_start_static).bind(Ref<RefCounted>(this), p_material));
#endif
}

void MathdotWaterWaves::set_settings(const MathdotWaveSettings &p_settings) {
#ifdef RD_ENABLED
	if (RenderingDevice::get_singleton() == nullptr) {
		return;
	}
	for (int i = 0; i < TILES; i++) {
		float tile_steepness = 0.0;
		const PackedByteArray spectrum = make_spectrum(p_settings, i, &tile_steepness);
		steepness[i] = tile_steepness;
		RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotWaterWaves::_set_spectrum_static).bind(Ref<RefCounted>(this), i, spectrum));
	}
#endif
}

void MathdotWaterWaves::step(const Step &p_step) {
#ifdef RD_ENABLED
	if (RenderingDevice::get_singleton() == nullptr) {
		return;
	}
	const Vector4 time(p_step.time, p_step.delta, p_step.depth, p_step.choppiness);
	const Vector4 foam_settings(p_step.foam_level, p_step.foam_time, 0, 0);
	const Vector4 sun(p_step.sun.x, p_step.sun.y, p_step.sun.z, p_step.light_sharpness);
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotWaterWaves::_step_static).bind(Ref<RefCounted>(this), time, foam_settings, steepness, sun));
#endif
}

MathdotWaterWaves::~MathdotWaterWaves() {
#ifdef RD_ENABLED
	if (RenderingServer::get_singleton() == nullptr || !ready) {
		return;
	}
	// Freeing a texture or shader also frees the sets, slices and pipelines made from it.
	TypedArray<RID> device;
	for (RID texture : { rest_spectrum, moving_spectrum, foam, displacement, slopes, hits, pattern }) {
		device.push_back(texture);
	}
	device.push_back(sampler);
	for (RID shader : shaders) {
		device.push_back(shader);
	}
	TypedArray<RID> server;
	for (RID texture : server_textures) {
		server.push_back(texture);
	}
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotWaterWaves::_free_static).bind(device, server));
#endif
}
