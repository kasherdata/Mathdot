/**************************************************************************/
/*  final_picture.cpp                                                       */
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

#include "final_picture.h"

#include "core/config/project_settings.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"

using namespace RendererRD;

FinalPicture::Settings FinalPicture::get_settings(const RendererEnvironmentStorage::MathdotLook &p_environment, RID p_place) {
	Settings settings;
	const int look = p_environment.look > 0 ? p_environment.look - 1 : GLOBAL_GET_CACHED(int, "rendering/mathdot/final_picture/look");
	settings.look = Look(CLAMP(look, 0, 2));
	if (settings.look != LOOK_OFF) {
		settings.metering = MAX(0.0f, p_environment.metering * GLOBAL_GET_CACHED(float, "rendering/mathdot/final_picture/metering"));
		settings.local_exposure = CLAMP(p_environment.local_exposure * GLOBAL_GET_CACHED(float, "rendering/mathdot/final_picture/local_exposure"), 0.0f, 2.0f);
		settings.glow = MAX(0.0f, p_environment.glow * GLOBAL_GET_CACHED(float, "rendering/mathdot/final_picture/glow"));
		settings.grading = CLAMP(p_environment.grading * GLOBAL_GET_CACHED(float, "rendering/mathdot/final_picture/grading"), 0.0f, 2.0f);
		settings.contrast = CLAMP(p_environment.contrast, 0.5f, 2.0f);
		settings.warmth = CLAMP(p_environment.warmth, -1.0f, 1.0f);
		settings.place = p_place.get_id();
	}
	return settings;
}

FinalPicture::FinalPicture() {
	Vector<String> modes;
	modes.push_back("\n#define MODE_GRID\n");
	modes.push_back("\n#define MODE_GRID_BLUR\n");
	modes.push_back("\n#define MODE_METER\n");
	modes.push_back("\n#define MODE_GLOW_FIRST\n");
	modes.push_back("\n#define MODE_GLOW_DOWN\n");
	modes.push_back("\n#define MODE_GLOW_UP\n");
	modes.push_back("\n#define MODE_COMPOSITE\n");
	shader.initialize(modes);
	shader_version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].create_compute_pipeline(shader.version_get_shader(shader_version, i));
	}
}

FinalPicture::~FinalPicture() {
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].free();
	}
	shader.version_free(shader_version);
}

void FinalPicture::Buffers::create(const Size2i &p_size) {
	size = p_size;
	grid_tiles = Size2i(CLAMP(int(Math::round(GRID_HEIGHT * float(size.x) / size.y)), 1, 256), GRID_HEIGHT);

	RD *rd = RD::get_singleton();
	settings = rd->uniform_buffer_create(sizeof(SettingsUBO));

	RD::TextureFormat tf;
	tf.format = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
	tf.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;

	tf.width = size.x;
	tf.height = size.y;
	output = rd->texture_create(tf, RD::TextureView());
	rd->set_resource_name(output, "Mathdot Final Picture");

	for (int i = 0; i < GLOW_LEVELS; i++) {
		glow_size[i] = Size2i(MAX(size.x >> (i + 1), 1), MAX(size.y >> (i + 1), 1));
		tf.width = glow_size[i].x;
		tf.height = glow_size[i].y;
		glow_down[i] = rd->texture_create(tf, RD::TextureView());
		if (i < GLOW_LEVELS - 1) {
			glow_up[i] = rd->texture_create(tf, RD::TextureView());
		}
	}

	tf.width = grid_tiles.x;
	tf.height = grid_tiles.y;
	coarse = rd->texture_create(tf, RD::TextureView());

	tf.texture_type = RD::TEXTURE_TYPE_3D;
	tf.depth = GRID_BINS;
	grid = rd->texture_create(tf, RD::TextureView());
	grid_smooth = rd->texture_create(tf, RD::TextureView());

	tf.texture_type = RD::TEXTURE_TYPE_2D;
	tf.format = RD::DATA_FORMAT_R32_SFLOAT;
	tf.usage_bits |= RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
	tf.width = 1;
	tf.height = 1;
	tf.depth = 1;
	metered = rd->texture_create(tf, RD::TextureView());
	rd->texture_clear(metered, Color(0, 0, 0, 0), 0, 1, 0, 1);
	adapted = false;
}

void FinalPicture::Buffers::free_data() {
	auto drop = [](RID &r_rid) {
		if (r_rid.is_valid()) {
			RD::get_singleton()->free_rid(r_rid);
			r_rid = RID();
		}
	};
	drop(settings);
	drop(grid);
	drop(grid_smooth);
	drop(coarse);
	drop(metered);
	drop(output);
	for (RID &r : glow_down) {
		drop(r);
	}
	for (RID &r : glow_up) {
		drop(r);
	}
	size = Size2i();
}

template <typename... Args>
void FinalPicture::_dispatch(RD::ComputeListID p_list, Mode p_mode, const GlowPushConstant *p_push, const Vector3i &p_threads, Args... p_uniforms) {
	RD *rd = RD::get_singleton();
	RID shader_rid = shader.version_get_shader(shader_version, p_mode);
	rd->compute_list_bind_compute_pipeline(p_list, pipelines[p_mode].get_rid());
	rd->compute_list_bind_uniform_set(p_list, UniformSetCacheRD::get_singleton()->get_cache(shader_rid, 0, p_uniforms...), 0);
	if (p_push) {
		rd->compute_list_set_push_constant(p_list, p_push, sizeof(GlowPushConstant));
	}
	rd->compute_list_dispatch_threads(p_list, p_threads.x, p_threads.y, p_threads.z);
	rd->compute_list_add_barrier(p_list);
}

RID FinalPicture::process(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, const Size2i &p_size, const Settings &p_settings, float p_exposure, float p_output_max, float p_time_step) {
	RD *rd = RD::get_singleton();
	MaterialStorage *material_storage = MaterialStorage::get_singleton();

	Ref<Buffers> buffers;
	if (p_render_buffers->has_custom_data(RB_SCOPE_FINAL_PICTURE)) {
		buffers = p_render_buffers->get_custom_data(RB_SCOPE_FINAL_PICTURE);
	} else {
		buffers.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_FINAL_PICTURE, buffers);
	}
	if (buffers->size != p_size) {
		buffers->free_data();
		buffers->create(p_size);
	}
	if (buffers->look != p_settings.look || buffers->place != p_settings.place) {
		buffers->look = p_settings.look;
		buffers->place = p_settings.place;
		buffers->adapted = false;
	}

	const bool painted = p_settings.look == LOOK_PAINTED;
	const float grading = p_settings.grading;

	SettingsUBO ubo;
	memset(&ubo, 0, sizeof(SettingsUBO));
	ubo.pixel_size[0] = 1.0 / p_size.x;
	ubo.pixel_size[1] = 1.0 / p_size.y;
	ubo.grid_tiles[0] = buffers->grid_tiles.x;
	ubo.grid_tiles[1] = buffers->grid_tiles.y;
	ubo.exposure = p_exposure;
	// The painted look keeps the brightness it was painted with.
	ubo.meter_strength = painted ? 0.0 : MIN(0.75f * p_settings.metering, 1.0f);
	ubo.meter_min_log = -10.0;
	ubo.meter_max_log = 6.0;
	// Eyes get used to bright places faster than to dark ones.
	ubo.adapt_up = buffers->adapted ? 1.0 - Math::exp(-p_time_step * 1.2) : 1.0;
	ubo.adapt_down = buffers->adapted ? 1.0 - Math::exp(-p_time_step * 3.0) : 1.0;
	ubo.meter_key_log = Math::log2(0.17f);
	ubo.local_shadows = painted ? 1.0 : CLAMP(1.0f - 0.36f * p_settings.local_exposure, 0.0f, 1.0f);
	ubo.local_highlights = painted ? 1.0 : CLAMP(1.0f - 0.55f * p_settings.local_exposure, 0.0f, 1.0f);
	ubo.local_coarse = 0.4;
	ubo.local_max_lift = 3.0;
	ubo.glow_amount = painted ? 0.8f * p_settings.glow : MIN(0.18f * p_settings.glow, 1.0f);
	ubo.glow_threshold = painted ? 1.0 : 0.0;

	// f(x) = scale * x^n / (x^n + knee), with 0.18 staying 0.18 and 16 reaching white.
	const float power = 1.4f * p_settings.contrast;
	const float white = Math::pow(16.0f, power);
	const float middle = Math::pow(0.18f, power);
	ubo.curve_power = power;
	ubo.curve_knee = 0.82f * middle / (0.18f - middle / white);
	ubo.curve_scale = (white + ubo.curve_knee) / white;
	ubo.hue_keep = 0.6;
	ubo.color_keep = 0.4;

	// From candle to moon: red against blue, brightness kept.
	float balance[3] = { Math::pow(2.0f, 0.35f * p_settings.warmth), 1.0f, Math::pow(2.0f, -0.55f * p_settings.warmth) };
	const float balance_luminance = balance[0] * 0.2126f + 0.7152f + balance[2] * 0.0722f;
	const float shadow_tint[3] = { 0.97, 1.0, 1.05 };
	const float highlight_tint[3] = { 1.02, 1.0, 0.97 };
	for (int i = 0; i < 3; i++) {
		ubo.white_balance[i] = balance[i] / balance_luminance;
		ubo.shadow_tint[i] = Math::lerp(1.0f, shadow_tint[i], grading);
		ubo.highlight_tint[i] = Math::lerp(1.0f, highlight_tint[i], grading);
	}
	ubo.saturation = 1.0f + 0.06f * grading;
	ubo.vignette = painted ? 0.0 : 0.3f * grading;
	ubo.output_max = MAX(p_output_max, 1.0f);
	ubo.look = p_settings.look;
	ubo.aspect = float(p_size.x) / p_size.y;
	rd->buffer_update(buffers->settings, 0, sizeof(SettingsUBO), &ubo);
	buffers->adapted = true;

	RID sampler = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	auto read = [&](int p_binding, RID p_texture) {
		return RD::Uniform(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, p_binding, Vector<RID>({ sampler, p_texture }));
	};
	auto write = [&](int p_binding, RID p_texture) {
		return RD::Uniform(RD::UNIFORM_TYPE_IMAGE, p_binding, p_texture);
	};
	const RD::Uniform u_settings(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, buffers->settings);
	const RD::Uniform u_color = read(1, p_color);
	const RD::Uniform u_grid = read(2, buffers->grid_smooth);
	const RD::Uniform u_coarse = read(3, buffers->coarse);
	const RD::Uniform u_metered = read(4, buffers->metered);
	const Size2i tiles = buffers->grid_tiles;

	RD::ComputeListID list = rd->compute_list_begin();

	_dispatch(list, MODE_GRID, nullptr, Vector3i(tiles.x * 8, tiles.y * 8, 1), u_settings, u_color, write(6, buffers->grid));
	_dispatch(list, MODE_GRID_BLUR, nullptr, Vector3i(tiles.x, tiles.y, GRID_BINS), u_settings, read(2, buffers->grid), write(6, buffers->grid_smooth), write(7, buffers->coarse));
	_dispatch(list, MODE_METER, nullptr, Vector3i(GRID_BINS, 1, 1), u_settings, read(2, buffers->grid), write(6, buffers->metered));

	// Glow: smaller and smaller copies, then back up. Each wider copy gets a fixed part of
	// the share before it, and all shares together are 1.
	const float scatter = 0.6;
	float shares[GLOW_LEVELS];
	float total = 0.0;
	for (int i = 0; i < GLOW_LEVELS; i++) {
		shares[i] = Math::pow(scatter, float(i));
		total += shares[i];
	}

	GlowPushConstant push;
	memset(&push, 0, sizeof(GlowPushConstant));
	for (int i = 0; i < GLOW_LEVELS; i++) {
		const Size2i from = i == 0 ? p_size : buffers->glow_size[i - 1];
		const Size2i to = buffers->glow_size[i];
		push.source_pixel[0] = 1.0 / from.x;
		push.source_pixel[1] = 1.0 / from.y;
		push.size[0] = to.x;
		push.size[1] = to.y;
		if (i == 0) {
			_dispatch(list, MODE_GLOW_FIRST, &push, Vector3i(to.x, to.y, 1), u_settings, u_color, u_grid, u_coarse, u_metered, write(6, buffers->glow_down[0]));
		} else {
			_dispatch(list, MODE_GLOW_DOWN, &push, Vector3i(to.x, to.y, 1), u_settings, read(1, buffers->glow_down[i - 1]), write(6, buffers->glow_down[i]));
		}
	}
	RID smaller = buffers->glow_down[GLOW_LEVELS - 1];
	for (int i = GLOW_LEVELS - 2; i >= 0; i--) {
		const Size2i from = buffers->glow_size[i + 1];
		const Size2i to = buffers->glow_size[i];
		push.source_pixel[0] = 1.0 / from.x;
		push.source_pixel[1] = 1.0 / from.y;
		push.size[0] = to.x;
		push.size[1] = to.y;
		push.small_share = i == GLOW_LEVELS - 2 ? shares[GLOW_LEVELS - 1] / total : 1.0f;
		push.own_share = shares[i] / total;
		_dispatch(list, MODE_GLOW_UP, &push, Vector3i(to.x, to.y, 1), u_settings, read(1, smaller), read(5, buffers->glow_down[i]), write(6, buffers->glow_up[i]));
		smaller = buffers->glow_up[i];
	}

	_dispatch(list, MODE_COMPOSITE, nullptr, Vector3i(p_size.x, p_size.y, 1), u_settings, u_color, u_grid, u_coarse, u_metered, read(5, smaller), write(6, buffers->output));

	rd->compute_list_end();
	return buffers->output;
}
