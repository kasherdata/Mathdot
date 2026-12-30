/**************************************************************************/
/*  motion_blur.cpp                                                       */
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

#include "motion_blur.h"

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "servers/rendering/renderer_compositor.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"
#include "servers/rendering/rendering_server_globals.h"

using namespace RendererRD;

#define RB_MB_MOTION SNAME("motion")
#define RB_MB_TILES SNAME("tiles")
#define RB_MB_NEIGHBORS SNAME("neighbors")
#define RB_MB_RESULT SNAME("result")

bool MotionBlur::is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers.is_valid() && p_render_buffers->get_view_count() == 1 && bool(GLOBAL_GET_CACHED(bool, "rendering/mathdot/motion_blur/enabled")) && !Engine::get_singleton()->is_editor_hint();
}

MotionBlur::MotionBlur() {
	Vector<String> prepare_modes;
	prepare_modes.push_back("\n#define MODE_MOTION\n");
	prepare_modes.push_back("\n#define MODE_TILES\n");
	prepare_modes.push_back("\n#define MODE_NEIGHBORS\n");
	prepare_shader.initialize(prepare_modes);
	prepare_version = prepare_shader.version_create();
	for (int i = 0; i < PREPARE_MAX; i++) {
		prepare_pipelines[i].create_compute_pipeline(prepare_shader.version_get_shader(prepare_version, i));
	}

	Vector<String> modes;
	modes.push_back("\n");
	blur_shader.initialize(modes);
	blur_version = blur_shader.version_create();
	blur_pipeline.create_compute_pipeline(blur_shader.version_get_shader(blur_version, 0));
}

MotionBlur::~MotionBlur() {
	for (int i = 0; i < PREPARE_MAX; i++) {
		prepare_pipelines[i].free();
	}
	blur_pipeline.free();
	prepare_shader.version_free(prepare_version);
	blur_shader.version_free(blur_version);
}

RID MotionBlur::process(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, const Size2i &p_color_size, const Projection &p_projection, const Transform3D &p_transform, const Projection &p_prev_projection, const Transform3D &p_prev_transform, float p_time_step) {
	ERR_FAIL_COND_V(p_render_buffers.is_null(), RID());
	// The shutter is open for a part of a sixtieth of a second, at any frame rate.
	const float open = float(GLOBAL_GET_CACHED(float, "rendering/mathdot/motion_blur/shutter")) / 60.0f;
	if (p_time_step <= 0.0f || open <= 0.0f || !p_render_buffers->has_velocity_buffer(false)) {
		return RID();
	}

	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();
	ERR_FAIL_NULL_V(uniform_set_cache, RID());
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	ERR_FAIL_NULL_V(material_storage, RID());

	const Size2i source_size = p_render_buffers->get_internal_size();
	const float longest = CLAMP(float(GLOBAL_GET_CACHED(float, "rendering/mathdot/motion_blur/longest")) * p_color_size.y * 0.5f, 1.0f, 128.0f);
	// A tile is as large as the longest blur reaches, so that it only has to know its neighbors.
	const int tile_size = MAX(int(Math::ceil(longest * source_size.y / p_color_size.y)), 8);
	const Size2i tiles = Size2i(Math::division_round_up(source_size.x, tile_size), Math::division_round_up(source_size.y, tile_size));

	if (p_render_buffers->has_texture(RB_SCOPE_MOTION_BLUR, RB_MB_TILES) && p_render_buffers->get_texture_slice_size(RB_SCOPE_MOTION_BLUR, RB_MB_TILES, 0) != tiles) {
		p_render_buffers->clear_context(RB_SCOPE_MOTION_BLUR);
	}
	if (!p_render_buffers->has_texture(RB_SCOPE_MOTION_BLUR, RB_MB_RESULT)) {
		const uint32_t usage = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;
		const RD::DataFormat format = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
		p_render_buffers->create_texture(RB_SCOPE_MOTION_BLUR, RB_MB_MOTION, format, usage, RD::TEXTURE_SAMPLES_1, source_size);
		p_render_buffers->create_texture(RB_SCOPE_MOTION_BLUR, RB_MB_TILES, format, usage, RD::TEXTURE_SAMPLES_1, tiles);
		p_render_buffers->create_texture(RB_SCOPE_MOTION_BLUR, RB_MB_NEIGHBORS, format, usage, RD::TEXTURE_SAMPLES_1, tiles);
		p_render_buffers->create_texture(RB_SCOPE_MOTION_BLUR, RB_MB_RESULT, format, usage, RD::TEXTURE_SAMPLES_1, p_color_size);
	}

	PushConstant push_constant = {};
	{
		Projection correction;
		correction.set_depth_correction(true, true, false);
		const Projection reprojection = (correction * p_prev_projection) * p_prev_transform.affine_inverse() * p_transform * (correction * p_projection).inverse();
		MaterialStorage::store_camera(reprojection, push_constant.reprojection);

		// From the depth buffer to one over the distance, or to the distance itself.
		const float z_near = p_projection.get_z_near();
		const float z_far = p_projection.get_z_far();
		if (p_projection.is_orthogonal()) {
			push_constant.depth_scale = z_near - z_far;
			push_constant.depth_offset = z_far;
		} else {
			push_constant.depth_scale = 1.0f / z_near - 1.0f / z_far;
			push_constant.depth_offset = 1.0f / z_far;
		}
	}
	push_constant.size[0] = p_color_size.x;
	push_constant.size[1] = p_color_size.y;
	push_constant.source_size[0] = source_size.x;
	push_constant.source_size[1] = source_size.y;
	push_constant.tile_size = tile_size;
	push_constant.samples = CLAMP(int(GLOBAL_GET_CACHED(int, "rendering/mathdot/motion_blur/samples")), 4, 64);
	push_constant.exposure = 0.5f * open / p_time_step;
	push_constant.camera_motion = GLOBAL_GET_CACHED(float, "rendering/mathdot/motion_blur/camera_motion");
	push_constant.longest = longest;
	push_constant.frame = (RSG::rasterizer->get_frame_number() & 0xffff) | (p_projection.is_orthogonal() ? 0x80000000 : 0);

	const RID nearest = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID linear = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID motion = p_render_buffers->get_texture(RB_SCOPE_MOTION_BLUR, RB_MB_MOTION);
	const RID tiles_texture = p_render_buffers->get_texture(RB_SCOPE_MOTION_BLUR, RB_MB_TILES);
	const RID neighbors = p_render_buffers->get_texture(RB_SCOPE_MOTION_BLUR, RB_MB_NEIGHBORS);
	const RID result = p_render_buffers->get_texture(RB_SCOPE_MOTION_BLUR, RB_MB_RESULT);

	rd->draw_command_begin_label("Motion Blur");

	const RID sources[PREPARE_MAX] = { p_render_buffers->get_depth_texture(), motion, tiles_texture };
	const RID targets[PREPARE_MAX] = { motion, tiles_texture, neighbors };
	const Size2i sizes[PREPARE_MAX] = { source_size, tiles, tiles };
	for (int i = 0; i < PREPARE_MAX; i++) {
		RID shader = prepare_shader.version_get_shader(prepare_version, i);
		RD::Uniform u_source(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 0, Vector<RID>{ nearest, sources[i] });
		RD::Uniform u_dest(RD::UNIFORM_TYPE_IMAGE, 2, targets[i]);
		RID uniform_set;
		if (i == PREPARE_MOTION) {
			RD::Uniform u_velocity(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest, p_render_buffers->get_velocity_buffer(false) });
			uniform_set = uniform_set_cache->get_cache(shader, 0, u_source, u_velocity, u_dest);
		} else {
			uniform_set = uniform_set_cache->get_cache(shader, 0, u_source, u_dest);
		}
		RD::ComputeListID compute_list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(compute_list, prepare_pipelines[i].get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set, 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, sizes[i].x, sizes[i].y, 1);
		rd->compute_list_end();
	}

	{
		RID shader = blur_shader.version_get_shader(blur_version, 0);
		RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 0, Vector<RID>{ linear, p_color });
		RD::Uniform u_motion(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest, motion });
		RD::Uniform u_tiles(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest, neighbors });
		RD::Uniform u_dest(RD::UNIFORM_TYPE_IMAGE, 3, result);

		RD::ComputeListID compute_list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(compute_list, blur_pipeline.get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader, 0, u_color, u_motion, u_tiles, u_dest), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, p_color_size.x, p_color_size.y, 1);
		rd->compute_list_end();
	}

	rd->draw_command_end_label();
	return result;
}
