/**************************************************************************/
/*  clean_edges.cpp                                                       */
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

#include "clean_edges.h"

#include "core/config/project_settings.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"

using namespace RendererRD;

#define RB_CE_COLOR(m_index) ((m_index) ? SNAME("color_1") : SNAME("color_0"))
#define RB_CE_GUIDE(m_index) ((m_index) ? SNAME("guide_1") : SNAME("guide_0"))

bool CleanEdges::is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers) {
	return p_render_buffers.is_valid() && p_render_buffers->get_use_taa() && p_render_buffers->get_view_count() == 1 && bool(GLOBAL_GET_CACHED(bool, "rendering/mathdot/clean_edges/enabled"));
}

CleanEdges::CleanEdges() {
	Vector<String> modes;
	modes.push_back("\n#define MODE_RESOLVE\n");
	modes.push_back("\n#define MODE_FINISH\n");
	shader.initialize(modes);
	shader_version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].create_compute_pipeline(shader.version_get_shader(shader_version, i));
	}
}

CleanEdges::~CleanEdges() {
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].free();
	}
	shader.version_free(shader_version);
}

void CleanEdges::process(Ref<RenderSceneBuffersRD> p_render_buffers, const Projection &p_projection, const Transform3D &p_transform, const Projection &p_prev_projection, const Transform3D &p_prev_transform, const Vector2 &p_jitter) {
	ERR_FAIL_COND(p_render_buffers.is_null() || !p_render_buffers->has_velocity_buffer(false));
	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();
	ERR_FAIL_NULL(uniform_set_cache);
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	ERR_FAIL_NULL(material_storage);

	const Size2i size = p_render_buffers->get_internal_size();
	PushConstant push_constant = {};

	if (!p_render_buffers->has_custom_data(RB_SCOPE_CLEAN_EDGES)) {
		Ref<CleanEdgesHistory> fresh;
		fresh.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_CLEAN_EDGES, fresh);
	}
	Ref<CleanEdgesHistory> history = p_render_buffers->get_custom_data(RB_SCOPE_CLEAN_EDGES);
	if (!p_render_buffers->has_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_COLOR(0))) {
		const uint32_t usage = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;
		for (int i = 0; i < 2; i++) {
			p_render_buffers->create_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_COLOR(i), RD::DATA_FORMAT_R16G16B16A16_SFLOAT, usage, RD::TEXTURE_SAMPLES_1, size);
			p_render_buffers->create_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_GUIDE(i), RD::DATA_FORMAT_R16G16B16A16_SFLOAT, usage, RD::TEXTURE_SAMPLES_1, size);
		}
		push_constant.flags |= FLAG_RESET;
	}
	const int last = history->newest;
	history->newest = 1 - last;

	{
		// From a pixel and one over its distance to where that point was a frame ago. Worked out by hand and
		// with doubles: the inverse of a projection matrix loses the digits that count here.
		const Projection &now = p_projection;
		const Transform3D back = p_prev_transform.affine_inverse() * p_transform;
		const bool orthogonal = now.is_orthogonal();
		// The point in front of the camera is seen.x * x + seen.y * y + seen.z, at a distance of one,
		// and its position one over the distance times that; without perspective, the last two change places.
		const double sx = 1.0 / now.columns[0][0];
		const double sy = 1.0 / now.columns[1][1];
		const double ox = orthogonal ? -now.columns[3][0] * sx : now.columns[2][0] * sx;
		const double oy = orthogonal ? -now.columns[3][1] * sy : now.columns[2][1] * sy;
		double view[3][4]; // The point in the last frame's view, for (x, y, 1, one over the distance) or (x, y, distance, 1).
		for (int i = 0; i < 3; i++) {
			const double bx = back.basis.rows[i][0];
			const double by = back.basis.rows[i][1];
			const double bz = back.basis.rows[i][2];
			view[i][0] = bx * sx;
			view[i][1] = by * sy;
			view[i][2] = orthogonal ? -bz : bx * ox + by * oy - bz;
			view[i][3] = orthogonal ? bx * ox + by * oy + back.origin[i] : double(back.origin[i]);
		}
		float *rows[3] = { push_constant.camera_x, push_constant.camera_y, push_constant.camera_w };
		const int row_of[3] = { 0, 1, 3 };
		for (int r = 0; r < 3; r++) {
			const int row = row_of[r];
			for (int k = 0; k < 4; k++) {
				double sum = 0.0;
				for (int i = 0; i < 3; i++) {
					sum += double(p_prev_projection.columns[i][row]) * view[i][k];
				}
				// The constant part of the projection counts once for each point.
				if (k == 3) {
					sum += double(p_prev_projection.columns[3][row]);
				}
				rows[r][k] = sum;
			}
		}
	}
	push_constant.size[0] = size.x;
	push_constant.size[1] = size.y;
	push_constant.jitter[0] = -0.5f * p_jitter.x * size.x;
	push_constant.jitter[1] = -0.5f * p_jitter.y * size.y;
	const float z_near = p_projection.get_z_near();
	const float z_far = p_projection.get_z_far();
	if (p_projection.is_orthogonal()) {
		push_constant.flags |= FLAG_ORTHOGONAL;
		push_constant.depth_scale = z_near - z_far;
		push_constant.depth_offset = z_far;
	} else {
		push_constant.depth_scale = 1.0f / z_near - 1.0f / z_far;
		push_constant.depth_offset = 1.0f / z_far;
	}
	push_constant.longest = CLAMP(float(GLOBAL_GET_CACHED(float, "rendering/mathdot/clean_edges/frames")), 2.0f, 64.0f);
	push_constant.sharpness = CLAMP(float(GLOBAL_GET_CACHED(float, "rendering/mathdot/clean_edges/sharpness")), 0.0f, 2.0f);

	const RID nearest = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID linear = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	const RID picture = p_render_buffers->get_internal_texture();
	const RID new_color = p_render_buffers->get_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_COLOR(1 - last));

	rd->draw_command_begin_label("Clean Edges");
	RD::ComputeListID compute_list = rd->compute_list_begin();
	{
		RID rid = shader.version_get_shader(shader_version, MODE_RESOLVE);
		RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 0, Vector<RID>{ nearest, picture });
		RD::Uniform u_depth(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 1, Vector<RID>{ nearest, p_render_buffers->get_depth_texture() });
		RD::Uniform u_velocity(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest, p_render_buffers->get_velocity_buffer(false) });
		RD::Uniform u_last_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ linear, p_render_buffers->get_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_COLOR(last)) });
		RD::Uniform u_last_guide(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 4, Vector<RID>{ nearest, p_render_buffers->get_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_GUIDE(last)) });
		RD::Uniform u_new_color(RD::UNIFORM_TYPE_IMAGE, 5, new_color);
		RD::Uniform u_new_guide(RD::UNIFORM_TYPE_IMAGE, 6, p_render_buffers->get_texture(RB_SCOPE_CLEAN_EDGES, RB_CE_GUIDE(1 - last)));
		rd->compute_list_bind_compute_pipeline(compute_list, pipelines[MODE_RESOLVE].get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(rid, 0, u_color, u_depth, u_velocity, u_last_color, u_last_guide, u_new_color, u_new_guide), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
	}
	rd->compute_list_add_barrier(compute_list);
	{
		RID rid = shader.version_get_shader(shader_version, MODE_FINISH);
		RD::Uniform u_color(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 0, Vector<RID>{ nearest, new_color });
		RD::Uniform u_dest(RD::UNIFORM_TYPE_IMAGE, 1, picture);
		rd->compute_list_bind_compute_pipeline(compute_list, pipelines[MODE_FINISH].get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(rid, 0, u_color, u_dest), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
	}
	rd->compute_list_end();
	rd->draw_command_end_label();
}
