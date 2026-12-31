/**************************************************************************/
/*  lamp_shadows.cpp                                                      */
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

#include "lamp_shadows.h"

#include "core/config/project_settings.h"
#include "servers/rendering/renderer_compositor.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/storage_rd/texture_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"
#include "servers/rendering/rendering_server_globals.h"

using namespace RendererRD;

#define RB_LS_RATIO SNAME("ratio")
#define RB_LS_HISTORY_0 SNAME("history_0")
#define RB_LS_HISTORY_1 SNAME("history_1")
#define RB_LS_DISTANCE_0 SNAME("distance_0")
#define RB_LS_DISTANCE_1 SNAME("distance_1")
#define RB_LS_SMOOTH SNAME("smooth")
#define RB_LS_TILES SNAME("tiles")
#define RB_LS_RESULT SNAME("result")

void LampShadows::History::free_data() {
	if (ubo.is_valid()) {
		RD::get_singleton()->free_rid(ubo);
		ubo = RID();
	}
	valid = false;
}

LampShadows::History::~History() {
	free_data();
}

bool LampShadows::is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers.is_valid() && p_render_buffers->get_view_count() == 1 && bool(GLOBAL_GET_CACHED(bool, "rendering/mathdot/lamp_shadows/enabled"));
}

bool LampShadows::has_result(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers.is_valid() && p_render_buffers->has_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RESULT);
}

RID LampShadows::get_result(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RESULT);
}

LampShadows::LampShadows() {
	Vector<String> modes;
	modes.push_back("\n");

	trace_shader.initialize(modes);
	trace_version = trace_shader.version_create();
	trace_pipeline.create_compute_pipeline(trace_shader.version_get_shader(trace_version, 0));

	temporal_shader.initialize(modes);
	temporal_version = temporal_shader.version_create();
	temporal_pipeline.create_compute_pipeline(temporal_shader.version_get_shader(temporal_version, 0));

	filter_shader.initialize(modes);
	filter_version = filter_shader.version_create();
	filter_pipeline.create_compute_pipeline(filter_shader.version_get_shader(filter_version, 0));

	enlarge_shader.initialize(modes);
	enlarge_version = enlarge_shader.version_create();
	enlarge_pipeline.create_compute_pipeline(enlarge_shader.version_get_shader(enlarge_version, 0));
}

LampShadows::~LampShadows() {
	trace_pipeline.free();
	temporal_pipeline.free();
	filter_pipeline.free();
	enlarge_pipeline.free();

	trace_shader.version_free(trace_version);
	temporal_shader.version_free(temporal_version);
	filter_shader.version_free(filter_version);
	enlarge_shader.version_free(enlarge_version);
}

void LampShadows::process(Ref<RenderSceneBuffersRD> p_render_buffers, const Settings &p_settings) {
	ERR_FAIL_COND(p_render_buffers.is_null());
	ERR_FAIL_COND(p_settings.normal_roughness.is_null() || p_settings.cluster_buffer.is_null());

	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();
	ERR_FAIL_NULL(uniform_set_cache);
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	ERR_FAIL_NULL(material_storage);

	const Size2i full_size = p_render_buffers->get_internal_size();
	const int scale = p_settings.half_size ? 2 : 1;
	const Size2i size = Size2i(Math::division_round_up(full_size.x, scale), Math::division_round_up(full_size.y, scale));

	// Textures are freed with the render buffers when the size of the frame changes.
	Ref<History> history;
	if (p_render_buffers->has_custom_data(RB_SCOPE_LAMP_SHADOWS)) {
		history = p_render_buffers->get_custom_data(RB_SCOPE_LAMP_SHADOWS);
	} else {
		history.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_LAMP_SHADOWS, history);
	}

	if (has_result(p_render_buffers) && history->half_size != p_settings.half_size) {
		p_render_buffers->clear_context(RB_SCOPE_LAMP_SHADOWS);
	}
	if (!has_result(p_render_buffers)) {
		history->half_size = p_settings.half_size;
		const uint32_t usage = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;
		const RD::DataFormat color = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RATIO, color, usage, RD::TEXTURE_SAMPLES_1, size);
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_HISTORY_0, color, usage, RD::TEXTURE_SAMPLES_1, size);
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_HISTORY_1, color, usage, RD::TEXTURE_SAMPLES_1, size);
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_DISTANCE_0, RD::DATA_FORMAT_R32_SFLOAT, usage, RD::TEXTURE_SAMPLES_1, size);
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_DISTANCE_1, RD::DATA_FORMAT_R32_SFLOAT, usage, RD::TEXTURE_SAMPLES_1, size);
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RESULT, color, usage, RD::TEXTURE_SAMPLES_1, full_size);
		if (p_settings.half_size) {
			p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_SMOOTH, color, usage, RD::TEXTURE_SAMPLES_1, size);
		}
		p_render_buffers->create_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_TILES, RD::DATA_FORMAT_R8_UNORM, usage, RD::TEXTURE_SAMPLES_1, Size2i(Math::division_round_up(size.x, 8), Math::division_round_up(size.y, 8)));
		history->valid = false;
	}

	const uint64_t frame_number = RSG::rasterizer->get_frame_number();
	if (frame_number > history->last_frame + 1) {
		history->valid = false; // The effect was off in between.
	}

	Projection correction;
	correction.set_depth_correction(true);
	const Projection projection = correction * p_settings.projection;

	// Frame data.
	{
		if (history->ubo.is_null()) {
			history->ubo = rd->uniform_buffer_create(sizeof(SceneData));
		}

		SceneData scene_data = {};
		MaterialStorage::store_camera(projection, scene_data.projection);
		MaterialStorage::store_camera(projection.inverse(), scene_data.inv_projection);
		MaterialStorage::store_transform(history->cam_transform.affine_inverse() * p_settings.cam_transform, scene_data.view_to_prev_view);
		MaterialStorage::store_camera(history->valid ? history->projection : projection, scene_data.prev_projection);

		// The same numbers as in the forward pass.
		const uint32_t cluster_columns = Math::division_round_up((uint32_t)full_size.width, p_settings.cluster_size);
		const uint32_t cluster_rows = Math::division_round_up((uint32_t)full_size.height, p_settings.cluster_size);
		scene_data.screen_size[0] = size.x;
		scene_data.screen_size[1] = size.y;
		scene_data.cluster_shift = Math::get_shift_from_power_of_2(p_settings.cluster_size);
		scene_data.cluster_width = cluster_columns;
		scene_data.max_cluster_element_count_div_32 = p_settings.max_cluster_elements / 32;
		scene_data.cluster_type_size = cluster_columns * cluster_rows * (scene_data.max_cluster_element_count_div_32 + 32);
		scene_data.z_far = p_settings.projection.get_z_far();
		scene_data.frame = history->frame;

		scene_data.rays = CLAMP(p_settings.rays, 1, 4);
		scene_data.steps = CLAMP(p_settings.steps, 4, 128);
		scene_data.thickness = p_settings.thickness;
		scene_data.lamp_size = p_settings.lamp_size;

		scene_data.orthogonal = p_settings.projection.is_orthogonal();
		scene_data.pixel_size = 2.0f / (Math::abs(p_settings.projection.columns[1][1]) * full_size.y);
		scene_data.history_valid = history->valid;
		scene_data.scale = scale;
		scene_data.full_size[0] = full_size.x;
		scene_data.full_size[1] = full_size.y;
		if (scale == 2) {
			// Another one of the four in each frame.
			const int turns[4][2] = { { 0, 0 }, { 1, 1 }, { 1, 0 }, { 0, 1 } };
			scene_data.offset[0] = turns[history->frame % 4][0];
			scene_data.offset[1] = turns[history->frame % 4][1];
		}

		rd->buffer_update(history->ubo, 0, sizeof(SceneData), &scene_data);
	}

	const RID sampler = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);

	const bool first = history->current == 0;
	const RID depth = p_render_buffers->get_depth_texture();
	const RID ratio = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RATIO);
	const RID history_in = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, first ? RB_LS_HISTORY_0 : RB_LS_HISTORY_1);
	const RID history_out = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, first ? RB_LS_HISTORY_1 : RB_LS_HISTORY_0);
	const RID distance_in = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, first ? RB_LS_DISTANCE_0 : RB_LS_DISTANCE_1);
	const RID distance_out = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, first ? RB_LS_DISTANCE_1 : RB_LS_DISTANCE_0);
	const RID result = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_RESULT);

	const RID tiles = p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_TILES);

	RD::Uniform u_scene_data(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, history->ubo);
	RD::Uniform u_depth(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ sampler, depth });
	RD::Uniform u_normal_roughness(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ sampler, p_settings.normal_roughness });

	PushConstant push_constant = {};
	push_constant.step_size = 1;

	rd->draw_command_begin_label("Lamp Shadows");

	// Pick lamps and send the rays.
	{
		RID shader = trace_shader.version_get_shader(trace_version, 0);
		RD::Uniform u_ratio(RD::UNIFORM_TYPE_IMAGE, 3, ratio);
		RD::Uniform u_tiles_out(RD::UNIFORM_TYPE_IMAGE, 4, tiles);
		RD::Uniform u_omni(RD::UNIFORM_TYPE_STORAGE_BUFFER, 0, p_settings.omni_light_buffer);
		RD::Uniform u_spot(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, p_settings.spot_light_buffer);
		RD::Uniform u_cluster(RD::UNIFORM_TYPE_STORAGE_BUFFER, 2, p_settings.cluster_buffer);

		const RID shadow_atlas = p_settings.shadow_atlas.is_valid() ? p_settings.shadow_atlas : TextureStorage::get_singleton()->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_BLACK);
		RD::Uniform u_shadow_atlas(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ sampler, shadow_atlas });

		RD::ComputeListID compute_list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(compute_list, trace_pipeline.get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_depth, u_normal_roughness, u_ratio, u_tiles_out), 0);
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 1, u_omni, u_spot, u_cluster, u_shadow_atlas), 1);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
		rd->compute_list_end();
	}

	RD::Uniform u_tiles(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 7, Vector<RID>{ sampler, tiles });

	// Blend with the last frames.
	{
		RID shader = temporal_shader.version_get_shader(temporal_version, 0);
		RD::Uniform u_ratio(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ sampler, ratio });
		RD::Uniform u_history(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ sampler, history_in });
		RD::Uniform u_history_distance(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 4, Vector<RID>{ sampler, distance_in });
		RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 5, history_out);
		RD::Uniform u_out_distance(RD::UNIFORM_TYPE_IMAGE, 6, distance_out);

		RD::ComputeListID compute_list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(compute_list, temporal_pipeline.get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_depth, u_ratio, u_history, u_history_distance, u_out, u_out_distance, u_tiles), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
		rd->compute_list_end();
	}

	// Smooth what is left. Each step is twice as wide as the one before. At half the size, two are as wide as
	// three, and the last is the way back to the full size.
	{
		RID shader = filter_shader.version_get_shader(filter_version, 0);
		const RID smooth = p_settings.half_size ? p_render_buffers->get_texture(RB_SCOPE_LAMP_SHADOWS, RB_LS_SMOOTH) : result;
		const RID sources[3] = { history_out, smooth, ratio };
		const RID targets[3] = { smooth, ratio, smooth };

		for (int i = 0; i < (p_settings.half_size ? 2 : 3); i++) {
			RD::Uniform u_source(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ sampler, sources[i] });
			RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 4, targets[i]);
			push_constant.step_size = 1 << i;

			RD::ComputeListID compute_list = rd->compute_list_begin();
			rd->compute_list_bind_compute_pipeline(compute_list, filter_pipeline.get_rid());
			rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_depth, u_normal_roughness, u_source, u_out, u_tiles), 0);
			rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
			rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
			rd->compute_list_end();
		}
	}

	if (p_settings.half_size) {
		RID shader = enlarge_shader.version_get_shader(enlarge_version, 0);
		RD::Uniform u_source(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ sampler, ratio });
		RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 4, result);

		RD::ComputeListID compute_list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(compute_list, enlarge_pipeline.get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_depth, u_normal_roughness, u_source, u_out, u_tiles), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, full_size.x, full_size.y, 1);
		rd->compute_list_end();
	}

	rd->draw_command_end_label();

	history->projection = projection;
	history->cam_transform = p_settings.cam_transform;
	history->current = 1 - history->current;
	history->last_frame = frame_number;
	history->frame++;
	history->valid = true;
}
