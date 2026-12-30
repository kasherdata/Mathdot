/**************************************************************************/
/*  traced_reflections.cpp                                                */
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

#include "traced_reflections.h"

#include "servers/rendering/renderer_rd/effects/ss_effects.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/storage_rd/texture_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"
#include "servers/rendering/rendering_server_globals.h"

using namespace RendererRD;

#define RB_TR_RAY_COLOR SNAME("ray_color")
#define RB_TR_RAY SNAME("ray")
#define RB_TR_RESOLVED SNAME("resolved")
#define RB_TR_RESOLVED_INFO SNAME("resolved_info")
#define RB_TR_HISTORY_0 SNAME("history_0")
#define RB_TR_HISTORY_1 SNAME("history_1")
#define RB_TR_HISTORY_INFO_0 SNAME("history_info_0")
#define RB_TR_HISTORY_INFO_1 SNAME("history_info_1")
#define RB_TR_RESULT SNAME("result")

void TracedReflections::TracedReflectionsHistory::free_data() {
	if (ubo.is_valid()) {
		RD::get_singleton()->free_rid(ubo);
		ubo = RID();
	}
	valid = false;
}

TracedReflections::TracedReflectionsHistory::~TracedReflectionsHistory() {
	free_data();
}

bool TracedReflections::has_result(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers.is_valid() && p_render_buffers->has_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESULT);
}

RID TracedReflections::get_result(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers->get_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESULT);
}

TracedReflections::TracedReflections(uint32_t p_roughness_layers, bool p_using_radiance_octmap_array) {
	sky_max_lod = float(p_roughness_layers) - 1.0f;
	using_radiance_octmap_array = p_using_radiance_octmap_array;

	{
		Vector<String> modes;
		modes.push_back("\n"); // TRACE_MODE_SCREEN
		modes.push_back("\n#define USE_SDFGI\n"); // TRACE_MODE_SDFGI
		String defines;
		if (using_radiance_octmap_array) {
			defines += "\n#define USE_RADIANCE_OCTMAP_ARRAY\n";
		}
		trace_shader.initialize(modes, defines);
		trace_version = trace_shader.version_create();
		for (int i = 0; i < TRACE_MODE_MAX; i++) {
			trace_pipelines[i].create_compute_pipeline(trace_shader.version_get_shader(trace_version, i));
		}
	}

	Vector<String> modes;
	modes.push_back("\n");

	resolve_shader.initialize(modes);
	resolve_version = resolve_shader.version_create();
	resolve_pipeline.create_compute_pipeline(resolve_shader.version_get_shader(resolve_version, 0));

	temporal_shader.initialize(modes);
	temporal_version = temporal_shader.version_create();
	temporal_pipeline.create_compute_pipeline(temporal_shader.version_get_shader(temporal_version, 0));

	filter_shader.initialize(modes);
	filter_version = filter_shader.version_create();
	filter_pipeline.create_compute_pipeline(filter_shader.version_get_shader(filter_version, 0));
}

TracedReflections::~TracedReflections() {
	for (int i = 0; i < TRACE_MODE_MAX; i++) {
		trace_pipelines[i].free();
	}
	resolve_pipeline.free();
	temporal_pipeline.free();
	filter_pipeline.free();

	trace_shader.version_free(trace_version);
	resolve_shader.version_free(resolve_version);
	temporal_shader.version_free(temporal_version);
	filter_shader.version_free(filter_version);
}

void TracedReflections::process(Ref<RenderSceneBuffersRD> p_render_buffers, const GI &p_gi, const Settings &p_settings) {
	ERR_FAIL_COND(p_render_buffers.is_null());

	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();
	ERR_FAIL_NULL(uniform_set_cache);
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	ERR_FAIL_NULL(material_storage);
	TextureStorage *texture_storage = TextureStorage::get_singleton();
	ERR_FAIL_NULL(texture_storage);

	const uint32_t view_count = p_render_buffers->get_view_count();
	const Size2i full_size = p_render_buffers->get_internal_size();

	// Textures are freed with the render buffers when the size of the frame changes.
	Ref<TracedReflectionsHistory> history;
	if (p_render_buffers->has_custom_data(RB_SCOPE_TRACED_REFLECTIONS)) {
		history = p_render_buffers->get_custom_data(RB_SCOPE_TRACED_REFLECTIONS);
	} else {
		history.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_TRACED_REFLECTIONS, history);
	}

	if (history->half_size != p_settings.half_size && has_result(p_render_buffers)) {
		p_render_buffers->clear_context(RB_SCOPE_TRACED_REFLECTIONS);
	}
	if (!has_result(p_render_buffers)) {
		const uint32_t usage = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;
		const RD::DataFormat format = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RAY_COLOR, format, usage, RD::TEXTURE_SAMPLES_1, p_settings.trace_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RAY, format, usage, RD::TEXTURE_SAMPLES_1, p_settings.trace_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESOLVED, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESOLVED_INFO, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_HISTORY_0, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_HISTORY_1, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_HISTORY_INFO_0, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_HISTORY_INFO_1, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		p_render_buffers->create_texture(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESULT, format, usage, RD::TEXTURE_SAMPLES_1, full_size, view_count);
		history->half_size = p_settings.half_size;
		history->valid = false;
	}

	const uint64_t frame_number = RSG::rasterizer->get_frame_number();
	if (frame_number > history->last_frame + 1) {
		history->valid = false; // The effect was off in between.
	}

	Ref<GI::SDFGI> sdfgi;
	if (p_render_buffers->has_custom_data(RB_SCOPE_SDFGI)) {
		sdfgi = p_render_buffers->get_custom_data(RB_SCOPE_SDFGI);
	}

	// Frame data.
	{
		if (history->ubo.is_null()) {
			history->ubo = rd->uniform_buffer_create(sizeof(SceneData));
		}

		SceneData scene_data = {};

		Projection correction;
		correction.set_depth_correction(true);
		for (uint32_t v = 0; v < view_count; v++) {
			Projection projection = correction * p_settings.projections[v];
			MaterialStorage::store_camera(projection, scene_data.projection[v]);
			MaterialStorage::store_camera(projection.inverse(), scene_data.inv_projection[v]);
			MaterialStorage::store_camera(p_settings.reprojections[v], scene_data.reprojection[v]);
			scene_data.eye_offset[v][0] = p_settings.eye_offsets[v].x;
			scene_data.eye_offset[v][1] = p_settings.eye_offsets[v].y;
			scene_data.eye_offset[v][2] = p_settings.eye_offsets[v].z;
		}

		MaterialStorage::store_transform(p_settings.prev_cam_transform.affine_inverse() * p_settings.cam_transform, scene_data.view_to_prev_view);
		MaterialStorage::store_transform(Transform3D(p_settings.cam_transform.basis, Vector3()), scene_data.view_to_world);
		MaterialStorage::store_transform(Transform3D(p_settings.sky_orientation.inverse() * p_settings.cam_transform.basis, Vector3()), scene_data.view_to_sky);

		scene_data.sky_color[0] = p_settings.sky_color.r;
		scene_data.sky_color[1] = p_settings.sky_color.g;
		scene_data.sky_color[2] = p_settings.sky_color.b;
		scene_data.sky_color[3] = p_settings.sky_energy;
		scene_data.sky_border_size[0] = p_settings.sky_border_size;
		scene_data.sky_border_size[1] = 1.0f - p_settings.sky_border_size * 2.0f;
		scene_data.sky_mode = p_settings.sky_mode;
		scene_data.sky_max_lod = sky_max_lod;

		scene_data.full_size[0] = full_size.x;
		scene_data.full_size[1] = full_size.y;
		scene_data.trace_size[0] = p_settings.trace_size.x;
		scene_data.trace_size[1] = p_settings.trace_size.y;

		scene_data.mipmaps = p_settings.mipmaps;
		scene_data.num_steps = p_settings.max_steps;
		scene_data.depth_tolerance = p_settings.depth_tolerance;
		scene_data.max_roughness = p_settings.max_roughness;

		scene_data.frame = history->frame;
		scene_data.distance_fade = p_settings.fade_out;
		scene_data.curve_fade_in = p_settings.fade_in;
		scene_data.history_valid = history->valid;

		rd->buffer_update(history->ubo, 0, sizeof(SceneData), &scene_data);
	}

	const RID linear_sampler = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID linear_sampler_mipmaps = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID nearest_sampler = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);

	const StringName history_names[2] = { RB_TR_HISTORY_0, RB_TR_HISTORY_1 };
	const StringName history_info_names[2] = { RB_TR_HISTORY_INFO_0, RB_TR_HISTORY_INFO_1 };
	const int previous = history->current;
	const int current = 1 - previous;

	const TraceMode trace_mode = sdfgi.is_valid() ? TRACE_MODE_SDFGI : TRACE_MODE_SCREEN;

	rd->draw_command_begin_label("Traced Reflections");

	for (uint32_t v = 0; v < view_count; v++) {
		RID last_frame = p_render_buffers->get_texture_slice(RB_SCOPE_SSLF, RB_LAST_FRAME, v, 0);
		if (p_settings.half_size && rd->texture_size(last_frame) != p_settings.trace_size) {
			// Screen-space indirect light keeps more sizes of it.
			last_frame = p_render_buffers->get_texture_slice(RB_SCOPE_SSLF, RB_LAST_FRAME, v, 1);
		}
		const RID hiz = p_render_buffers->get_texture_slice(RB_SCOPE_SSR, RB_HIZ, v, 0, 1, p_settings.mipmaps);
		const RID hiz_base = p_render_buffers->get_texture_slice(RB_SCOPE_SSR, RB_HIZ, v, 0);
		const RID full_normal_roughness = p_settings.normal_roughness_slices[v];
		const RID trace_normal_roughness = p_settings.half_size ? p_render_buffers->get_texture_slice(RB_SCOPE_SSR, RB_NORMAL_ROUGHNESS, v, 0) : full_normal_roughness;
		const RID depth = p_render_buffers->get_depth_texture(v);

		const RID ray_color = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RAY_COLOR, v, 0);
		const RID ray = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RAY, v, 0);
		const RID resolved = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESOLVED, v, 0);
		const RID resolved_info = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESOLVED_INFO, v, 0);
		const RID history_in = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, history_names[previous], v, 0);
		const RID history_out = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, history_names[current], v, 0);
		const RID history_info_in = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, history_info_names[previous], v, 0);
		const RID history_info_out = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, history_info_names[current], v, 0);
		const RID result = p_render_buffers->get_texture_slice(RB_SCOPE_TRACED_REFLECTIONS, RB_TR_RESULT, v, 0);

		RD::Uniform u_scene_data(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, history->ubo);

		PushConstant push_constant = {};
		push_constant.view_index = v;
		push_constant.step_size = 1;
		push_constant.orthogonal = p_settings.projections[v].is_orthogonal();

		// Send the rays.
		{
			RID shader = trace_shader.version_get_shader(trace_version, trace_mode);

			RD::Uniform u_last_frame(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ linear_sampler, last_frame });
			RD::Uniform u_hiz(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest_sampler, hiz });
			RD::Uniform u_normal_roughness(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ nearest_sampler, trace_normal_roughness });
			RD::Uniform u_color(RD::UNIFORM_TYPE_IMAGE, 4, ray_color);
			RD::Uniform u_ray(RD::UNIFORM_TYPE_IMAGE, 5, ray);

			RD::ComputeListID compute_list = rd->compute_list_begin();
			rd->compute_list_bind_compute_pipeline(compute_list, trace_pipelines[trace_mode].get_rid());
			rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_last_frame, u_hiz, u_normal_roughness, u_color, u_ray), 0);

			if (trace_mode == TRACE_MODE_SDFGI) {
				const RID empty = texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_3D_WHITE);
				RD::Uniform u_sdf, u_light, u_aniso0, u_aniso1;
				RD::Uniform *uniforms[4] = { &u_sdf, &u_light, &u_aniso0, &u_aniso1 };
				for (int i = 0; i < 4; i++) {
					uniforms[i]->uniform_type = RD::UNIFORM_TYPE_TEXTURE;
					uniforms[i]->binding = i + 1;
				}
				for (uint32_t i = 0; i < GI::SDFGI::MAX_CASCADES; i++) {
					const bool exists = i < sdfgi->cascades.size();
					u_sdf.append_id(exists ? sdfgi->cascades[i].sdf_tex : empty);
					u_light.append_id(exists ? sdfgi->cascades[i].light_tex : empty);
					u_aniso0.append_id(exists ? sdfgi->cascades[i].light_aniso_0_tex : empty);
					u_aniso1.append_id(exists ? sdfgi->cascades[i].light_aniso_1_tex : empty);
				}

				RID sky = p_settings.sky_radiance;
				if (sky.is_null()) {
					sky = texture_storage->texture_rd_get_default(using_radiance_octmap_array ? TextureStorage::DEFAULT_RD_TEXTURE_2D_ARRAY_BLACK : TextureStorage::DEFAULT_RD_TEXTURE_BLACK);
				}

				RD::Uniform u_linear(RD::UNIFORM_TYPE_SAMPLER, 5, linear_sampler);
				RD::Uniform u_sdfgi(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 6, p_gi.sdfgi_ubo);
				RD::Uniform u_sky(RD::UNIFORM_TYPE_TEXTURE, 7, sky);
				RD::Uniform u_linear_mipmaps(RD::UNIFORM_TYPE_SAMPLER, 8, linear_sampler_mipmaps);
				rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 1, u_sdf, u_light, u_aniso0, u_aniso1, u_linear, u_sdfgi, u_sky, u_linear_mipmaps), 1);
			}

			rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
			rd->compute_list_dispatch_threads(compute_list, p_settings.trace_size.x, p_settings.trace_size.y, 1);
			rd->compute_list_end();
		}

		RD::Uniform u_depth(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 5, Vector<RID>{ nearest_sampler, depth });

		// Share them between neighbors.
		{
			RID shader = resolve_shader.version_get_shader(resolve_version, 0);

			RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest_sampler, ray_color });
			RD::Uniform u_ray(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest_sampler, ray });
			RD::Uniform u_trace_depth(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ nearest_sampler, hiz_base });
			RD::Uniform u_trace_normal_roughness(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 4, Vector<RID>{ nearest_sampler, trace_normal_roughness });
			RD::Uniform u_normal_roughness(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 6, Vector<RID>{ nearest_sampler, full_normal_roughness });
			RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 7, resolved);
			RD::Uniform u_out_info(RD::UNIFORM_TYPE_IMAGE, 8, resolved_info);

			RD::ComputeListID compute_list = rd->compute_list_begin();
			rd->compute_list_bind_compute_pipeline(compute_list, resolve_pipeline.get_rid());
			rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_color, u_ray, u_trace_depth, u_trace_normal_roughness, u_depth, u_normal_roughness, u_out, u_out_info), 0);
			rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
			rd->compute_list_dispatch_threads(compute_list, full_size.x, full_size.y, 1);
			rd->compute_list_end();
		}

		// Blend with the last frames.
		{
			RID shader = temporal_shader.version_get_shader(temporal_version, 0);

			RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest_sampler, resolved });
			RD::Uniform u_info(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest_sampler, resolved_info });
			RD::Uniform u_history(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ nearest_sampler, history_in });
			RD::Uniform u_history_info(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 4, Vector<RID>{ nearest_sampler, history_info_in });
			RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 6, history_out);
			RD::Uniform u_out_info(RD::UNIFORM_TYPE_IMAGE, 7, history_info_out);

			RD::ComputeListID compute_list = rd->compute_list_begin();
			rd->compute_list_bind_compute_pipeline(compute_list, temporal_pipeline.get_rid());
			rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_color, u_info, u_history, u_history_info, u_depth, u_out, u_out_info), 0);
			rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
			rd->compute_list_dispatch_threads(compute_list, full_size.x, full_size.y, 1);
			rd->compute_list_end();
		}

		// Smooth the rest: history to result, result to resolved (free by now), and back.
		{
			RID shader = filter_shader.version_get_shader(filter_version, 0);
			const RID sources[3] = { history_out, result, resolved };
			const RID targets[3] = { result, resolved, result };

			RD::Uniform u_info(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest_sampler, history_info_out });
			RD::Uniform u_filter_depth(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ nearest_sampler, depth });
			RD::Uniform u_normal_roughness(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 4, Vector<RID>{ nearest_sampler, full_normal_roughness });

			for (int i = 0; i < 3; i++) {
				RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest_sampler, sources[i] });
				RD::Uniform u_out(RD::UNIFORM_TYPE_IMAGE, 5, targets[i]);
				push_constant.step_size = 1 << i;
				push_constant.last_pass = i == 2;

				RD::ComputeListID compute_list = rd->compute_list_begin();
				rd->compute_list_bind_compute_pipeline(compute_list, filter_pipeline.get_rid());
				rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_scene_data, u_color, u_info, u_filter_depth, u_normal_roughness, u_out), 0);
				rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
				rd->compute_list_dispatch_threads(compute_list, full_size.x, full_size.y, 1);
				rd->compute_list_end();
			}
		}
	}

	rd->draw_command_end_label();

	history->current = current;
	history->last_frame = frame_number;
	history->frame++;
	history->valid = true;
}
