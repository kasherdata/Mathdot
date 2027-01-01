/**************************************************************************/
/*  detail_gi.cpp                                                               */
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

#include "detail_gi.h"

#include "core/config/project_settings.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/storage_rd/texture_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"
#include "servers/rendering/rendering_server_globals.h"

using namespace RendererRD;

// Along each side of a cascade of SDFGI. The same as in detail_gi_blocks_inc.glsl.
static const uint32_t VOXEL_BLOCKS = 64;
// Rays for the light that arrives at the voxels, in each frame. The first cascade is what the camera sees most of.
static const uint32_t BOUNCE_ROW = 128;
static const uint32_t BOUNCE_RAYS[3] = { BOUNCE_ROW * 128, BOUNCE_ROW * 64, BOUNCE_ROW * 32 }; // The last one is for all that follow too.
static const uint32_t BOUNCE_HISTORY = 40; // At most 63.

// The names of the textures. Those with two entries swap their roles in every frame.
static const char *const NEW_LIGHT = "new_light";
static const char *const NEW_CHANGE = "new_change";
static const char *const NEW_GUIDE = "new_guide";
static const char *const HISTORY_LIGHT[2] = { "history_light_0", "history_light_1" };
static const char *const HISTORY_CHANGE[2] = { "history_change_0", "history_change_1" };
static const char *const HISTORY_GUIDE[2] = { "history_guide_0", "history_guide_1" };
static const char *const FILTER_LIGHT[2] = { "filter_light_0", "filter_light_1" };
static const char *const FILTER_CHANGE[2] = { "filter_change_0", "filter_change_1" };

void DetailGI::RenderBuffers::free_data() {
	for (RID &ubo : scene_ubo) {
		if (ubo.is_valid()) {
			RD::get_singleton()->free_rid(ubo);
			ubo = RID();
		}
	}
	size = Size2i();
}

void DetailGI::read_settings() {
	quality = Quality(CLAMP(int(GLOBAL_GET("rendering/global_illumination/gi/mathdot_detailed_bounce")), int(QUALITY_DISABLED), int(QUALITY_ULTRA)));
	max_history = CLAMP(int(GLOBAL_GET("rendering/global_illumination/gi/mathdot_detailed_bounce_frames")), 1, 128);
}

RID DetailGI::create_blocks(uint32_t p_cascade_count) {
	RD::TextureFormat format;
	format.format = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
	format.texture_type = RD::TEXTURE_TYPE_3D;
	format.width = VOXEL_BLOCKS * 6; // For the six directions that a voxel can face.
	format.height = VOXEL_BLOCKS;
	format.depth = VOXEL_BLOCKS * p_cascade_count;
	format.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
	RID texture = RD::get_singleton()->texture_create(format, RD::TextureView());
	RD::get_singleton()->set_resource_name(texture, "Detailed Bounced Light Voxel Blocks");
	RD::get_singleton()->texture_clear(texture, Color(0, 0, 0, 0), 0, 1, 0, 1);
	return texture;
}

void DetailGI::init(bool p_sky_is_array) {
	sky_is_array = p_sky_is_array;
	if (!is_enabled()) {
		return;
	}

	Vector<String> modes;
	modes.push_back("\n#define MODE_TRACE\n");
	modes.push_back("\n#define MODE_TEMPORAL\n");
	modes.push_back("\n#define MODE_FILTER\n");
	modes.push_back("\n#define MODE_RESOLVE\n");
	modes.push_back("\n#define MODE_BOUNCE\n");
	String defines;
	if (sky_is_array) {
		defines += "\n#define USE_RADIANCE_OCTMAP_ARRAY\n";
	}
	if (RD::get_singleton()->get_device_type() == RenderingDeviceEnums::DEVICE_TYPE_CPU) {
		defines += "\n#define CONSTANT_CASCADES\n"; // The software driver doesn't read textures right by an index that differs between neighbors.
	}
	shader.initialize(modes, defines);
	shader_version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i].create_compute_pipeline(shader.version_get_shader(shader_version, i));
	}
}

void DetailGI::free() {
	if (shader_version.is_valid()) {
		for (PipelineDeferredRD &pipeline : pipelines) {
			pipeline.free();
		}
		shader.version_free(shader_version);
		shader_version = RID();
	}
}

void DetailGI::render(Ref<RenderSceneBuffersRD> p_render_buffers, const Volumes &p_volumes, const Sky &p_sky, const RID *p_normal_roughness_slices, const RID *p_ambient_slices, const RID *p_reflection_slices, const RID *p_last_frame_slices, const RID *p_last_motion_slices, uint32_t p_view_count, const Projection *p_projections, const Transform3D &p_cam_transform) {
	ERR_FAIL_COND(!is_enabled() || p_render_buffers.is_null());
	TextureStorage *texture_storage = TextureStorage::get_singleton();
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	UniformSetCacheRD *cache = UniformSetCacheRD::get_singleton();
	RenderingDevice *rd = RD::get_singleton();

	Ref<RenderBuffers> data;
	if (p_render_buffers->has_custom_data(RB_SCOPE_DETAIL_GI)) {
		data = p_render_buffers->get_custom_data(RB_SCOPE_DETAIL_GI);
	} else {
		data.instantiate();
		p_render_buffers->set_custom_data(RB_SCOPE_DETAIL_GI, data);
	}

	const Size2i screen_size = p_render_buffers->get_internal_size();
	const uint32_t scale = quality == QUALITY_HALF ? 2 : 1;
	const Size2i size = Size2i((screen_size.x + scale - 1) / scale, (screen_size.y + scale - 1) / scale);

	if (data->size != size || data->scale != scale || !p_render_buffers->has_texture(RB_SCOPE_DETAIL_GI, NEW_LIGHT)) {
		p_render_buffers->clear_context(RB_SCOPE_DETAIL_GI);
		data->size = size;
		data->scale = scale;
		data->frame = 0;
		for (uint32_t v = 0; v < p_view_count; v++) {
			data->last_projection[v] = p_projections[v];
		}
		data->last_transform = p_cam_transform;

		const uint32_t usage = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
		const char *names[] = { NEW_LIGHT, NEW_CHANGE, NEW_GUIDE, HISTORY_LIGHT[0], HISTORY_LIGHT[1], HISTORY_CHANGE[0], HISTORY_CHANGE[1], HISTORY_GUIDE[0], HISTORY_GUIDE[1], FILTER_LIGHT[0], FILTER_LIGHT[1], FILTER_CHANGE[0], FILTER_CHANGE[1] };
		for (const char *name : names) {
			RID texture = p_render_buffers->create_texture(RB_SCOPE_DETAIL_GI, name, RD::DATA_FORMAT_R16G16B16A16_SFLOAT, usage, RD::TEXTURE_SAMPLES_1, size, p_view_count);
			rd->texture_clear(texture, Color(0, 0, 0, 0), 0, 1, 0, p_view_count);
		}
	}

	rd->draw_command_begin_label("Detailed Bounced Light");

	const uint32_t now = data->frame & 1;
	const uint32_t before = now ^ 1;
	RID linear = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);
	RID linear_mipmaps = material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED);

	RID sky_radiance = p_sky.mode == Sky::MODE_SKY ? p_sky.radiance : RID();
	if (sky_radiance.is_null()) {
		sky_radiance = texture_storage->texture_rd_get_default(sky_is_array ? TextureStorage::DEFAULT_RD_TEXTURE_2D_ARRAY_BLACK : TextureStorage::DEFAULT_RD_TEXTURE_BLACK);
	}

	Projection correction;
	correction.set_depth_correction(true);
	Transform3D rotation(p_cam_transform.basis, Vector3());

	for (uint32_t v = 0; v < p_view_count; v++) {
		SceneData scene;
		Projection projection = correction * p_projections[v];
		Projection reprojection = correction * data->last_projection[v] * Projection(data->last_transform.affine_inverse() * p_cam_transform);
		MaterialStorage::store_camera(projection, scene.projection);
		MaterialStorage::store_camera(projection.inverse(), scene.inv_projection);
		MaterialStorage::store_transform(rotation, scene.cam_transform);
		MaterialStorage::store_camera(reprojection, scene.reprojection);
		scene.screen_size[0] = screen_size.x;
		scene.screen_size[1] = screen_size.y;
		scene.size[0] = size.x;
		scene.size[1] = size.y;
		scene.frame = data->frame;
		scene.scale = scale;
		scene.max_history = max_history;
		scene.ray_count = quality == QUALITY_ULTRA ? 4 : 1;
		scene.sky_quaternion[0] = p_sky.orientation.x;
		scene.sky_quaternion[1] = p_sky.orientation.y;
		scene.sky_quaternion[2] = p_sky.orientation.z;
		scene.sky_quaternion[3] = p_sky.orientation.w;
		scene.sky_mode = p_sky.mode;
		scene.sky_energy = p_sky.energy;
		scene.sky_border_size[0] = p_sky.border_size;
		scene.sky_border_size[1] = 1.0f - p_sky.border_size * 2.0f;
		scene.sky_color[0] = p_sky.color.r;
		scene.sky_color[1] = p_sky.color.g;
		scene.sky_color[2] = p_sky.color.b;
		scene.max_radiance = 64.0f;
		scene.has_last_frame = p_last_frame_slices != nullptr && data->frame > 0;
		scene.has_motion = p_last_motion_slices != nullptr && data->frame > 0;
		scene.pad2 = 0;
		scene.spell_count = 0;
		for (const LocalVector<SpellBounce::Light> *lights : { p_volumes.spell_lights, p_volumes.last_spell_lights }) {
			for (uint32_t i = 0; lights && i < lights->size(); i++) {
				const SpellBounce::Light &light = (*lights)[i];
				float *to = scene.spells[scene.spell_count++];
				const Vector3 position = light.position - p_cam_transform.origin;
				to[0] = position.x;
				to[1] = position.y;
				to[2] = position.z;
				to[3] = light.color.dot(Vector3(0.2126, 0.7152, 0.0722));
				to[4] = light.range;
				to[5] = light.decay;
				to[6] = to[7] = 0.0;
			}
		}

		if (data->scene_ubo[v].is_null()) {
			data->scene_ubo[v] = rd->uniform_buffer_create(sizeof(SceneData));
		}
		rd->buffer_update(data->scene_ubo[v], 0, sizeof(SceneData), &scene);

		auto slice = [&](const char *p_name) -> RID {
			return p_render_buffers->get_texture_slice(RB_SCOPE_DETAIL_GI, p_name, v, 0);
		};
		auto texture = [](uint32_t p_binding, RID p_texture) -> RD::Uniform {
			return RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, p_binding, p_texture);
		};
		auto image = [](uint32_t p_binding, RID p_texture) -> RD::Uniform {
			return RD::Uniform(RD::UNIFORM_TYPE_IMAGE, p_binding, p_texture);
		};

		RID last_frame = scene.has_last_frame ? p_last_frame_slices[v] : texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_BLACK);

		RD::ComputeListID list = rd->compute_list_begin();

		auto begin = [&](Mode p_mode) -> RID {
			RID mode_shader = shader.version_get_shader(shader_version, p_mode);
			rd->compute_list_bind_compute_pipeline(list, pipelines[p_mode].get_rid());
			RID common = cache->get_cache(mode_shader, 0,
					RD::Uniform(RD::UNIFORM_TYPE_SAMPLER, 0, linear),
					texture(1, p_render_buffers->get_depth_texture(v)),
					texture(2, p_normal_roughness_slices[v]),
					RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 3, data->scene_ubo[v]));
			rd->compute_list_bind_uniform_set(list, common, 0);
			return mode_shader;
		};

		// What rays need to find light in the distance.
		auto add_volumes = [&](LocalVector<RD::Uniform> &r_uniforms) {
			r_uniforms.push_back(texture(4, sky_radiance));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER, 5, linear_mipmaps));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 6, p_volumes.sdf));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 7, p_volumes.light));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 8, p_volumes.aniso0));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 9, p_volumes.aniso1));
			r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 10, p_volumes.sdfgi_ubo));
		};

		// Find out how much light arrives at the voxels. SDFGI uses that in the next frame.
		if (v == 0) {
			RID mode_shader = begin(MODE_BOUNCE);
			for (uint32_t i = 0; i < p_volumes.voxels.size(); i++) {
				LocalVector<RD::Uniform> uniforms;
				uniforms.push_back(image(0, p_volumes.blocks));
				uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 1, p_volumes.voxel_counts[i]));
				uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, 2, p_volumes.voxels[i]));
				add_volumes(uniforms);
				rd->compute_list_bind_uniform_set(list, cache->get_cache_vec(mode_shader, 1, uniforms), 1);
				BouncePushConstant push_constant = {};
				push_constant.cascade = i;
				const uint32_t rays = BOUNCE_RAYS[MIN(i, 2u)];
				push_constant.rays = rays;
				push_constant.row = BOUNCE_ROW;
				push_constant.max_history = BOUNCE_HISTORY;
				rd->compute_list_set_push_constant(list, &push_constant, sizeof(BouncePushConstant));
				rd->compute_list_dispatch_threads(list, BOUNCE_ROW, rays / BOUNCE_ROW, 1);
			}
		}

		// Send the rays.
		{
			RID mode_shader = begin(MODE_TRACE);
			LocalVector<RD::Uniform> uniforms;
			uniforms.push_back(image(0, slice(NEW_LIGHT)));
			uniforms.push_back(image(1, slice(NEW_CHANGE)));
			uniforms.push_back(image(2, slice(NEW_GUIDE)));
			uniforms.push_back(texture(3, last_frame));
			add_volumes(uniforms);
			rd->compute_list_bind_uniform_set(list, cache->get_cache_vec(mode_shader, 1, uniforms), 1);
			rd->compute_list_dispatch_threads(list, size.x, size.y, 1);
			rd->compute_list_add_barrier(list);
		}

		// Average over time.
		{
			RID mode_shader = begin(MODE_TEMPORAL);
			LocalVector<RD::Uniform> uniforms;
			uniforms.push_back(texture(0, slice(NEW_LIGHT)));
			uniforms.push_back(texture(1, slice(NEW_CHANGE)));
			uniforms.push_back(texture(2, slice(NEW_GUIDE)));
			uniforms.push_back(texture(3, slice(HISTORY_LIGHT[before])));
			uniforms.push_back(texture(4, slice(HISTORY_CHANGE[before])));
			uniforms.push_back(texture(5, slice(HISTORY_GUIDE[before])));
			uniforms.push_back(image(6, slice(HISTORY_LIGHT[now])));
			uniforms.push_back(image(7, slice(HISTORY_CHANGE[now])));
			uniforms.push_back(image(8, slice(HISTORY_GUIDE[now])));
			uniforms.push_back(texture(9, scene.has_motion ? p_last_motion_slices[v] : texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_BLACK)));
			rd->compute_list_bind_uniform_set(list, cache->get_cache_vec(mode_shader, 1, uniforms), 1);
			rd->compute_list_dispatch_threads(list, size.x, size.y, 1);
			rd->compute_list_add_barrier(list);
		}

		// Average over neighbors, further apart each time.
		RID light = slice(HISTORY_LIGHT[now]);
		RID change = slice(HISTORY_CHANGE[now]);
		const RID guide = slice(HISTORY_GUIDE[now]);
		{
			RID mode_shader = begin(MODE_FILTER);
			const int filters = 5;
			for (int i = 0; i < filters; i++) {
				RID to_light = slice(FILTER_LIGHT[i & 1]);
				RID to_change = slice(FILTER_CHANGE[i & 1]);
				LocalVector<RD::Uniform> uniforms;
				uniforms.push_back(texture(0, light));
				uniforms.push_back(texture(1, change));
				uniforms.push_back(texture(2, guide));
				uniforms.push_back(image(3, to_light));
				uniforms.push_back(image(4, to_change));
				rd->compute_list_bind_uniform_set(list, cache->get_cache_vec(mode_shader, 1, uniforms), 1);
				FilterPushConstant push_constant = {};
				push_constant.step = 1 << i;
				rd->compute_list_set_push_constant(list, &push_constant, sizeof(FilterPushConstant));
				rd->compute_list_dispatch_threads(list, size.x, size.y, 1);
				rd->compute_list_add_barrier(list);
				light = to_light;
				change = to_change;
			}
		}

		// Give every pixel its light.
		{
			RID mode_shader = begin(MODE_RESOLVE);
			RID uniform_set = cache->get_cache(mode_shader, 1,
					texture(0, light),
					texture(1, change),
					texture(2, guide),
					image(3, p_ambient_slices[v]),
					image(4, p_reflection_slices[v]));
			rd->compute_list_bind_uniform_set(list, uniform_set, 1);
			rd->compute_list_dispatch_threads(list, screen_size.x, screen_size.y, 1);
		}

		rd->compute_list_end();

		data->last_projection[v] = p_projections[v];
	}

	data->last_transform = p_cam_transform;
	data->frame++;

	rd->draw_command_end_label();
}
