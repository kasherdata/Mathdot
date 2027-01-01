/**************************************************************************/
/*  spell_bounce.cpp                                                            */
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

#include "spell_bounce.h"

#include "core/config/project_settings.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"

using namespace RendererRD;

// The same as in spell_bounce.glsl.
static const uint32_t TILE = 16;
static const uint32_t TILES_IN_ROW = 32;

// One pixel of SCALE x SCALE gathers light.
static const uint32_t SCALE = 4;
// No light gets more rays than this, even if it is the only one.
static const uint32_t MAX_PATCHES = 256;
static const uint32_t MIN_PATCHES = 32;

// How often the patches pass light on to each other. An even number, so that the result ends up in the first half of the buffer.
static const uint32_t EXCHANGES = 4;

static const char *const GATHERED_LIGHT = "light";
static const char *const GATHERED_CHANGE = "change";
static const char *const GATHERED_SHINE = "shine";

void SpellBounce::SpellBounceBuffers::free_data() {
	for (RID &ubo : scene_ubo) {
		if (ubo.is_valid()) {
			RD::get_singleton()->free_rid(ubo);
			ubo = RID();
		}
	}
	for (RID *rid : { &patches, &patch_light, &views }) {
		if (rid->is_valid()) {
			RD::get_singleton()->free_rid(*rid);
			*rid = RID();
		}
	}
	max_patches = 0;
	max_lights = 0;
	size = Size2i();
}

void SpellBounce::init() {
	max_lights = bool(GLOBAL_GET("rendering/mathdot/spell_bounce/enabled")) ? CLAMP(int(GLOBAL_GET("rendering/mathdot/spell_bounce/max_lights")), 1, int(MAX_LIGHTS)) : 0;
	rays = CLAMP(int(GLOBAL_GET("rendering/mathdot/spell_bounce/rays")), 64, 2048);
	max_patches = MIN(rays & ~31u, MAX_PATCHES);
	if (!is_enabled()) {
		return;
	}

	Vector<String> modes;
	modes.push_back("\n#define MODE_COLORS\n");
	modes.push_back("\n#define MODE_SEND\n");
	modes.push_back("\n#define MODE_SEE\n");
	modes.push_back("\n#define MODE_EXCHANGE\n");
	modes.push_back("\n#define MODE_GATHER\n");
	modes.push_back("\n#define MODE_APPLY\n");
	shader.initialize(modes);
	shader_version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].create_compute_pipeline(shader.version_get_shader(shader_version, i));
	}
}

void SpellBounce::free() {
	if (shader_version.is_valid()) {
		for (PipelineDeferredRD &pipeline : pipelines) {
			pipeline.free();
		}
		shader.version_free(shader_version);
		shader_version = RID();
	}
}

RID SpellBounce::create_colors(uint32_t p_cascade_size) {
	RD::TextureFormat format;
	format.format = RD::DATA_FORMAT_R16_UINT;
	format.texture_type = RD::TEXTURE_TYPE_3D;
	format.width = p_cascade_size;
	format.height = p_cascade_size;
	format.depth = p_cascade_size;
	format.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
	RID texture = RD::get_singleton()->texture_create(format, RD::TextureView());
	RD::get_singleton()->set_resource_name(texture, "Spell Bounce Voxel Colors");
	return texture;
}

void SpellBounce::update_colors(RID p_colors, RID p_voxels, RID p_voxel_count, RID p_dispatch) {
	ERR_FAIL_COND(!is_enabled());
	RenderingDevice *rd = RD::get_singleton();
	rd->texture_clear(p_colors, Color(0, 0, 0, 0), 0, 1, 0, 1);
	rd->buffer_copy(p_voxel_count, p_dispatch, 0, 0, sizeof(uint32_t) * 4);

	RD::ComputeListID list = rd->compute_list_begin();
	rd->compute_list_bind_compute_pipeline(list, pipelines[MODE_COLORS].get_rid());
	RID uniform_set = UniformSetCacheRD::get_singleton()->get_cache(shader.version_get_shader(shader_version, MODE_COLORS), 0,
			RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 0, p_voxel_count),
			RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, p_voxels),
			RD::Uniform(RD::UNIFORM_TYPE_IMAGE, 2, p_colors));
	rd->compute_list_bind_uniform_set(list, uniform_set, 0);
	rd->compute_list_dispatch_indirect(list, p_dispatch, 0);
	rd->compute_list_end();
}

void SpellBounce::render(Ref<RenderSceneBuffersRD> p_render_buffers, const LocalVector<Light> &p_lights, const Volumes &p_volumes, const RID *p_normal_roughness_slices, const RID *p_ambient_slices, const RID *p_reflection_slices, uint32_t p_view_count, const Projection *p_projections, const Transform3D &p_cam_transform) {
	ERR_FAIL_COND(!is_enabled() || p_render_buffers.is_null() || p_lights.is_empty());
	UniformSetCacheRD *cache = UniformSetCacheRD::get_singleton();
	RenderingDevice *rd = RD::get_singleton();

	Ref<SpellBounceBuffers> data;
	if (p_render_buffers->has_custom_data(RB_SCOPE_SPELL_BOUNCE)) {
		data = p_render_buffers->get_custom_data(RB_SCOPE_SPELL_BOUNCE);
	} else {
		data.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_SPELL_BOUNCE, data);
	}

	if (data->max_lights != max_lights || data->max_patches != max_patches) {
		data->free_data();
		data->max_lights = max_lights;
		data->max_patches = max_patches;
		const uint32_t all = max_lights * max_patches;
		data->patches = rd->storage_buffer_create(all * sizeof(float) * 16);
		data->patch_light = rd->storage_buffer_create((all * 2 + MAX_LIGHTS) * sizeof(float) * 4);
		RD::TextureFormat format;
		format.format = RD::DATA_FORMAT_R16_SFLOAT;
		format.width = TILES_IN_ROW * TILE;
		format.height = Math::division_round_up(all, TILES_IN_ROW) * TILE;
		format.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT;
		data->views = rd->texture_create(format, RD::TextureView());
		rd->set_resource_name(data->views, "Spell Bounce Views");
	}

	const Size2i screen_size = p_render_buffers->get_internal_size();
	const Size2i size = Size2i(Math::division_round_up(screen_size.x, int(SCALE)), Math::division_round_up(screen_size.y, int(SCALE)));
	if (data->size != size || !p_render_buffers->has_texture(RB_SCOPE_SPELL_BOUNCE, GATHERED_LIGHT)) {
		p_render_buffers->clear_context(RB_SCOPE_SPELL_BOUNCE);
		data->size = size;
		for (const char *name : { GATHERED_LIGHT, GATHERED_CHANGE, GATHERED_SHINE }) {
			p_render_buffers->create_texture(RB_SCOPE_SPELL_BOUNCE, name, RD::DATA_FORMAT_R16G16B16A16_SFLOAT, RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT, RD::TEXTURE_SAMPLES_1, size, p_view_count);
		}
	}

	rd->draw_command_begin_label("Spell Bounce");

	const uint32_t light_count = MIN(p_lights.size(), max_lights);
	const uint32_t all_patches = light_count * max_patches;
	const uint32_t ray_count = CLAMP((rays / light_count) & ~31u, MIN_PATCHES, max_patches);
	RID linear = MaterialStorage::get_singleton()->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);

	Projection correction;
	correction.set_depth_correction(true);

	SceneData scene = {};
	scene.screen_size[0] = screen_size.x;
	scene.screen_size[1] = screen_size.y;
	scene.size[0] = size.x;
	scene.size[1] = size.y;
	scene.scale = SCALE;
	scene.light_count = light_count;
	scene.max_patches = max_patches;
	scene.cell = p_volumes.cell_size;
	for (uint32_t i = 0; i < light_count; i++) {
		const Light &from = p_lights[i];
		LightData &to = scene.lights[i];
		const Vector3 position = from.position - p_cam_transform.origin;
		for (int j = 0; j < 3; j++) {
			to.position[j] = position[j];
			to.color[j] = from.color[j];
			to.direction[j] = from.direction[j];
		}
		to.range = from.range;
		to.decay = from.decay;
		to.cos_cone = from.cos_cone;
		to.cone_decay = from.cone_decay;
		to.ray_count = ray_count;
		to.first_patch = i * max_patches;
	}
	MaterialStorage::store_transform(Transform3D(p_cam_transform.basis, Vector3()), scene.cam_transform);

	for (uint32_t v = 0; v < p_view_count; v++) {
		MaterialStorage::store_camera((correction * p_projections[v]).inverse(), scene.inv_projection);
		if (data->scene_ubo[v].is_null()) {
			data->scene_ubo[v] = rd->uniform_buffer_create(sizeof(SceneData));
		}
		rd->buffer_update(data->scene_ubo[v], 0, sizeof(SceneData), &scene);
	}

	auto texture = [](uint32_t p_binding, RID p_texture) -> RD::Uniform {
		return RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, p_binding, p_texture);
	};
	auto image = [](uint32_t p_binding, RID p_texture) -> RD::Uniform {
		return RD::Uniform(RD::UNIFORM_TYPE_IMAGE, p_binding, p_texture);
	};

	RD::ComputeListID list = rd->compute_list_begin();

	auto begin = [&](Mode p_mode, uint32_t p_view) -> RID {
		RID mode_shader = shader.version_get_shader(shader_version, p_mode);
		rd->compute_list_bind_compute_pipeline(list, pipelines[p_mode].get_rid());
		RID common = cache->get_cache(mode_shader, 0,
				RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, data->scene_ubo[p_view]),
				RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, data->patches),
				RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 2, data->patch_light),
				RD::Uniform(RD::UNIFORM_TYPE_SAMPLER, 3, linear));
		rd->compute_list_bind_uniform_set(list, common, 0);
		return mode_shader;
	};
	auto bind_voxels = [&](RID p_shader) {
		rd->compute_list_bind_uniform_set(list, cache->get_cache(p_shader, 2, RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 0, p_volumes.sdf), RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 1, p_volumes.colors), RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 2, p_volumes.sdfgi_ubo)), 2);
	};
	auto push = [&](uint32_t p_light, uint32_t p_read, uint32_t p_write) {
		PushConstant push_constant = {};
		push_constant.light = p_light;
		push_constant.read_offset = p_read;
		push_constant.write_offset = p_write;
		rd->compute_list_set_push_constant(list, &push_constant, sizeof(PushConstant));
	};

	{
		RID mode_shader = begin(MODE_SEND, 0);
		bind_voxels(mode_shader);
		for (uint32_t i = 0; i < light_count; i++) {
			push(i, 0, 0);
			rd->compute_list_dispatch_threads(list, ray_count, 1, 1);
		}
		rd->compute_list_add_barrier(list);
	}
	{
		RID mode_shader = begin(MODE_SEE, 0);
		rd->compute_list_bind_uniform_set(list, cache->get_cache(mode_shader, 1, image(0, data->views)), 1);
		bind_voxels(mode_shader);
		push(0, 0, 0);
		rd->compute_list_dispatch_threads(list, TILES_IN_ROW * TILE, Math::division_round_up(all_patches, TILES_IN_ROW) * TILE, 1);
		rd->compute_list_add_barrier(list);
	}
	{
		RID mode_shader = begin(MODE_EXCHANGE, 0);
		rd->compute_list_bind_uniform_set(list, cache->get_cache(mode_shader, 1, texture(0, data->views)), 1);
		const uint32_t half = max_lights * max_patches;
		for (uint32_t round = 0; round < EXCHANGES; round++) {
			for (uint32_t i = 0; i < light_count; i++) {
				push(i, (round & 1) ? half : 0, (round & 1) ? 0 : half);
				rd->compute_list_dispatch_threads(list, ray_count, 1, 1);
			}
			rd->compute_list_add_barrier(list);
		}
	}
	for (uint32_t v = 0; v < p_view_count; v++) {
		RID light = p_render_buffers->get_texture_slice(RB_SCOPE_SPELL_BOUNCE, GATHERED_LIGHT, v, 0);
		RID change = p_render_buffers->get_texture_slice(RB_SCOPE_SPELL_BOUNCE, GATHERED_CHANGE, v, 0);
		RID shine = p_render_buffers->get_texture_slice(RB_SCOPE_SPELL_BOUNCE, GATHERED_SHINE, v, 0);
		RID depth = p_render_buffers->get_depth_texture(v);

		RID mode_shader = begin(MODE_GATHER, v);
		rd->compute_list_bind_uniform_set(list, cache->get_cache(mode_shader, 1, texture(0, data->views), texture(1, depth), texture(2, p_normal_roughness_slices[v]), image(3, light), image(4, change), image(5, shine)), 1);
		bind_voxels(mode_shader);
		push(0, 0, 0);
		rd->compute_list_dispatch_threads(list, size.x, size.y, 1);
		rd->compute_list_add_barrier(list);

		mode_shader = begin(MODE_APPLY, v);
		rd->compute_list_bind_uniform_set(list, cache->get_cache(mode_shader, 1, texture(0, data->views), texture(1, depth), texture(2, p_normal_roughness_slices[v]), image(3, p_ambient_slices[v]), image(4, p_reflection_slices[v]), texture(5, light), texture(6, change), texture(7, shine)), 1);
		bind_voxels(mode_shader);
		push(0, 0, 0);
		const Size2i to_size = rd->texture_size(p_ambient_slices[v]);
		rd->compute_list_dispatch_threads(list, to_size.x, to_size.y, 1);
	}
	rd->compute_list_end();

	rd->draw_command_end_label();
}
