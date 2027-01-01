/**************************************************************************/
/*  sorted_layers.cpp                                                     */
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

#include "sorted_layers.h"

#include "core/config/project_settings.h"
#include "core/object/callable_mp.h"
#include "servers/rendering/renderer_rd/framebuffer_cache_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"

using namespace RendererRD;

#define RB_SL_HEADS SNAME("heads")
#define RB_SL_BENT SNAME("bent")
#define RB_SL_PARTS SNAME("parts")
#define RB_SL_SOLID_MOTION SNAME("solid_motion")

// The same as in sorted_layers_inc.glsl.
constexpr uint32_t LAYER_BYTES = 24;
constexpr uint32_t HEADER_BYTES = 16;
constexpr uint32_t BENT_USAGE = RD::TEXTURE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT | RD::TEXTURE_USAGE_SAMPLING_BIT;

bool SortedLayers::is_enabled() {
	static const bool enabled = bool(GLOBAL_GET("rendering/mathdot/sorted_layers/enabled"));
	return enabled;
}

void SortedLayers::Lists::configure(RenderSceneBuffersRD *p_render_buffers) {
	render_buffers = p_render_buffers;
}

void SortedLayers::Lists::free_data() {
	if (layers.is_valid()) {
		RD::get_singleton()->free_rid(layers);
		layers = RID();
	}
	limit = 0;
	render_buffers = nullptr;
}

SortedLayers::Lists::~Lists() {
	free_data();
}

void SortedLayers::Lists::_counted(const Vector<uint8_t> &p_data) {
	reading = false;
	if (p_data.size() >= 4) {
		wanted = *reinterpret_cast<const uint32_t *>(p_data.ptr());
	}
}

SortedLayers::SortedLayers() {
	Vector<String> modes;
	modes.push_back("\n");
	modes.push_back("\n#define MODE_MOTION\n");
	modes.push_back("\n#define MODE_BEHIND\n");
	modes.push_back("\n#define MODE_CHOOSE\n");
	shader.initialize(modes);
	version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].create_compute_pipeline(shader.version_get_shader(version, i));
	}
}

SortedLayers::~SortedLayers() {
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].free();
	}
	shader.version_free(version);
	if (default_heads.is_valid()) {
		RD::get_singleton()->free_rid(default_heads);
	}
	if (default_layers.is_valid()) {
		RD::get_singleton()->free_rid(default_layers);
	}
}

RID SortedLayers::get_default_heads() {
	if (default_heads.is_null()) {
		RD::TextureFormat format;
		format.format = RD::DATA_FORMAT_R32_UINT;
		format.width = 4;
		format.height = 4;
		format.usage_bits = RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_STORAGE_ATOMIC_BIT;
		default_heads = RD::get_singleton()->texture_create(format, RD::TextureView());
	}
	return default_heads;
}

RID SortedLayers::get_default_layers() {
	if (default_layers.is_null()) {
		const uint32_t nothing[(HEADER_BYTES + LAYER_BYTES) / 4] = {};
		default_layers = RD::get_singleton()->storage_buffer_create(sizeof(nothing), Span<uint8_t>(reinterpret_cast<const uint8_t *>(nothing), sizeof(nothing)));
	}
	return default_layers;
}

bool SortedLayers::begin(Ref<RenderSceneBuffersRD> p_render_buffers, int p_samples) {
	ERR_FAIL_COND_V(p_render_buffers.is_null(), false);
	RD *rd = RD::get_singleton();

	Ref<Lists> lists;
	if (p_render_buffers->has_custom_data(RB_SCOPE_SORTED_LAYERS)) {
		lists = p_render_buffers->get_custom_data(RB_SCOPE_SORTED_LAYERS);
	} else {
		lists.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_SORTED_LAYERS, lists);
	}
	const Size2i size = p_render_buffers->get_internal_size();

	// Start with room for one layer in each pixel. Then make room for what was there, and a half more.
	const uint64_t most_bytes = uint64_t(MAX(int(GLOBAL_GET_CACHED(int, "rendering/mathdot/sorted_layers/memory_limit_mb")), 16)) << 20;
	const uint32_t most = MIN(uint64_t(0x0FFFFFF0), (most_bytes - HEADER_BYTES) / LAYER_BYTES);
	uint32_t want = MAX(uint32_t(size.x * size.y), lists->limit);
	if (lists->wanted > uint32_t(uint64_t(lists->limit) * 9 / 10)) {
		want = MAX(uint64_t(want), uint64_t(lists->wanted) * 3 / 2);
	}
	want = MIN(want, most);
	if (lists->layers.is_null() || want > lists->limit) {
		if (lists->layers.is_valid()) {
			rd->free_rid(lists->layers);
		}
		lists->layers = rd->storage_buffer_create(HEADER_BYTES + want * LAYER_BYTES);
		lists->limit = lists->layers.is_valid() ? want : 0;
		ERR_FAIL_COND_V(lists->layers.is_null(), false);
	}

	if (!p_render_buffers->has_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_HEADS)) {
		p_render_buffers->create_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_HEADS, RD::DATA_FORMAT_R32_UINT, RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_STORAGE_ATOMIC_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT, RD::TEXTURE_SAMPLES_1, size);
	}
	rd->texture_clear(p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_HEADS), Color(0, 0, 0, 0), 0, 1, 0, 1);

	struct Header {
		uint32_t count = 0;
		uint32_t limit = 0;
		float one_sample = 1.0f;
		float pad = 0.0f;
	} header;
	header.limit = lists->limit;
	header.one_sample = 1.0f / MAX(p_samples, 1);
	rd->buffer_update(lists->layers, 0, sizeof(header), &header);
	return true;
}

RID SortedLayers::get_heads(Ref<RenderSceneBuffersRD> p_render_buffers) const {
	return p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_HEADS);
}

RID SortedLayers::get_layers(Ref<RenderSceneBuffersRD> p_render_buffers) const {
	Ref<Lists> lists = p_render_buffers->get_custom_data(RB_SCOPE_SORTED_LAYERS);
	ERR_FAIL_COND_V(lists.is_null(), RID());
	return lists->layers;
}

RID SortedLayers::get_bent_framebuffer(Ref<RenderSceneBuffersRD> p_render_buffers) {
	if (!p_render_buffers->has_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_BENT)) {
		p_render_buffers->create_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_BENT, RD::DATA_FORMAT_D32_SFLOAT, BENT_USAGE, RD::TEXTURE_SAMPLES_1, p_render_buffers->get_internal_size());
	}
	return FramebufferCacheRD::get_singleton()->get_cache(p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_BENT));
}

RD::FramebufferFormatID SortedLayers::get_bent_framebuffer_format() {
	RD::AttachmentFormat depth;
	depth.format = RD::DATA_FORMAT_D32_SFLOAT;
	depth.usage_flags = BENT_USAGE;
	return RD::get_singleton()->framebuffer_format_create({ depth });
}

void SortedLayers::lay_behind(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_source, RID p_dest, const Rect2i &p_region, const Projection &p_projection) {
	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();
	const RID nearest = MaterialStorage::get_singleton()->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);

	Projection correction;
	correction.set_depth_correction(false, true, true);
	const Projection unproject = (correction * p_projection).inverse();
	PushConstant push_constant = {};
	push_constant.from[0] = p_region.position.x;
	push_constant.from[1] = p_region.position.y;
	push_constant.size[0] = p_region.size.x;
	push_constant.size[1] = p_region.size.y;
	push_constant.unproject[0] = unproject.columns[2][2];
	push_constant.unproject[1] = unproject.columns[3][2];
	push_constant.unproject[2] = unproject.columns[2][3];
	push_constant.unproject[3] = unproject.columns[3][3];

	RID shader_rid = shader.version_get_shader(version, MODE_BEHIND);
	RD::Uniform u_heads(RD::UNIFORM_TYPE_IMAGE, 0, get_heads(p_render_buffers));
	RD::Uniform u_layers(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, get_layers(p_render_buffers));
	RD::Uniform u_source(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 2, Vector<RID>{ nearest, p_source });
	RD::Uniform u_bent(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 3, Vector<RID>{ nearest, p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_BENT) });
	RD::Uniform u_dest(RD::UNIFORM_TYPE_IMAGE, 4, p_dest);

	RD::ComputeListID compute_list = rd->compute_list_begin();
	rd->compute_list_bind_compute_pipeline(compute_list, pipelines[MODE_BEHIND].get_rid());
	rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader_rid, 0, u_heads, u_layers, u_source, u_bent, u_dest), 0);
	rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
	rd->compute_list_dispatch_threads(compute_list, p_region.size.x, p_region.size.y, 1);
	rd->compute_list_end();
}

void SortedLayers::lay_over(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, RID p_motion) {
	RD *rd = RD::get_singleton();
	UniformSetCacheRD *uniform_set_cache = UniformSetCacheRD::get_singleton();

	const Size2i size = p_render_buffers->get_internal_size();
	PushConstant push_constant = {};
	push_constant.size[0] = size.x;
	push_constant.size[1] = size.y;

	const Mode mode = p_motion.is_valid() ? MODE_OVER_WITH_MOTION : MODE_OVER;
	RID shader_rid = shader.version_get_shader(version, mode);
	RD::Uniform u_heads(RD::UNIFORM_TYPE_IMAGE, 0, get_heads(p_render_buffers));
	RD::Uniform u_layers(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, get_layers(p_render_buffers));
	RD::Uniform u_color(RD::UNIFORM_TYPE_IMAGE, 2, p_color);
	RID uniform_set;
	RID parts;
	if (p_motion.is_valid()) {
		if (!p_render_buffers->has_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_PARTS)) {
			p_render_buffers->create_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_PARTS, RD::DATA_FORMAT_R16G16B16A16_SFLOAT, RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_SAMPLING_BIT, RD::TEXTURE_SAMPLES_1, size);
		}
		parts = p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_PARTS);
		RD::Uniform u_parts(RD::UNIFORM_TYPE_IMAGE, 3, parts);
		uniform_set = uniform_set_cache->get_cache(shader_rid, 0, u_heads, u_layers, u_color, u_parts);
	} else {
		uniform_set = uniform_set_cache->get_cache(shader_rid, 0, u_heads, u_layers, u_color);
	}

	RD::ComputeListID compute_list = rd->compute_list_begin();
	rd->compute_list_bind_compute_pipeline(compute_list, pipelines[mode].get_rid());
	rd->compute_list_bind_uniform_set(compute_list, uniform_set, 0);
	rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
	rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);

	if (p_motion.is_valid()) {
		const RID nearest = MaterialStorage::get_singleton()->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_NEAREST, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
		RD::Uniform u_parts(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 0, Vector<RID>{ nearest, parts });
		RD::Uniform u_motion(RD::UNIFORM_TYPE_IMAGE, 1, p_motion);
		rd->compute_list_add_barrier(compute_list);
		rd->compute_list_bind_compute_pipeline(compute_list, pipelines[MODE_CHOOSE].get_rid());
		rd->compute_list_bind_uniform_set(compute_list, uniform_set_cache->get_cache(shader.version_get_shader(version, MODE_CHOOSE), 0, u_parts, u_motion), 0);
		rd->compute_list_set_push_constant(compute_list, &push_constant, sizeof(PushConstant));
		rd->compute_list_dispatch_threads(compute_list, size.x, size.y, 1);
	}
	rd->compute_list_end();

	Ref<Lists> lists = p_render_buffers->get_custom_data(RB_SCOPE_SORTED_LAYERS);
	if (!lists->reading) {
		lists->reading = rd->buffer_get_data_async(lists->layers, callable_mp(lists.ptr(), &Lists::_counted), 0, 4) == OK;
	}
}

RID SortedLayers::ensure_solid_motion(Ref<RenderSceneBuffersRD> p_render_buffers) {
	if (!p_render_buffers->has_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_SOLID_MOTION)) {
		p_render_buffers->create_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_SOLID_MOTION, RD::DATA_FORMAT_R16G16B16A16_SFLOAT, RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_SAMPLING_BIT, RD::TEXTURE_SAMPLES_1, p_render_buffers->get_internal_size());
	}
	return p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_SOLID_MOTION);
}

void SortedLayers::set_solid_motion_kept(Ref<RenderSceneBuffersRD> p_render_buffers, bool p_kept) {
	if (p_render_buffers->has_custom_data(RB_SCOPE_SORTED_LAYERS)) {
		Ref<Lists> lists = p_render_buffers->get_custom_data(RB_SCOPE_SORTED_LAYERS);
		lists->solid_motion_kept = p_kept;
	}
}

RID SortedLayers::get_solid_motion(Ref<RenderSceneBuffersRD> p_render_buffers) {
	if (!p_render_buffers->has_custom_data(RB_SCOPE_SORTED_LAYERS) || !p_render_buffers->has_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_SOLID_MOTION)) {
		return RID();
	}
	Ref<Lists> lists = p_render_buffers->get_custom_data(RB_SCOPE_SORTED_LAYERS);
	return lists->solid_motion_kept ? p_render_buffers->get_texture(RB_SCOPE_SORTED_LAYERS, RB_SL_SOLID_MOTION) : RID();
}
