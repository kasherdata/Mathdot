/**************************************************************************/
/*  atmosphere.cpp                                                                 */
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

#include "atmosphere.h"

#include "core/templates/hashfuncs.h"
#include "servers/rendering/renderer_rd/renderer_scene_render_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/light_storage.h"
#include "servers/rendering/renderer_rd/storage_rd/material_storage.h"
#include "servers/rendering/renderer_rd/storage_rd/render_data_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/texture_storage.h"
#include "servers/rendering/renderer_rd/uniform_set_cache_rd.h"
#include "servers/rendering/rendering_server_globals.h"

using namespace RendererRD;

#define RB_ATMOSPHERE SNAME("mathdot_atmosphere")

static constexpr float ATMOSPHERE_THICKNESS = 100.0f; // ATM_THICKNESS in the shader.

AtmosphereRD *AtmosphereRD::singleton = nullptr;

///////////////////////////////////////////////////////////////////////////////
// AtmosphereBuffers of one view

void AtmosphereRD::AtmosphereBuffers::configure(RenderSceneBuffersRD *p_render_buffers) {
	// Everything is made in update(), where the size is known.
	free_data();
}

void AtmosphereRD::AtmosphereBuffers::free_data() {
	RID *all[] = { &params_buffer, &transmittance, &multiscatter, &sky_table, &ambient, &cloud_share, &aerial, &cloud_shadow, &cloud_color[0], &cloud_color[1], &cloud_distance };
	for (RID *rid : all) {
		if (rid->is_valid()) {
			RD::get_singleton()->free_rid(*rid);
			*rid = RID();
		}
	}
	cloud_size = Size2i();
	medium_hash = 0;
	frames = 0;
	active = false;
}

///////////////////////////////////////////////////////////////////////////////

RID AtmosphereRD::_make_texture(RD::DataFormat p_format, int p_width, int p_height, int p_depth, const String &p_name) {
	RD::TextureFormat tf;
	tf.format = p_format;
	tf.width = p_width;
	tf.height = p_height;
	tf.depth = p_depth;
	tf.texture_type = p_depth > 1 ? RD::TEXTURE_TYPE_3D : RD::TEXTURE_TYPE_2D;
	tf.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT;
	RID texture = RD::get_singleton()->texture_create(tf, RD::TextureView());
	RD::get_singleton()->set_resource_name(texture, p_name);
	RD::get_singleton()->texture_clear(texture, Color(0, 0, 0, 0), 0, 1, 0, 1);
	return texture;
}

void AtmosphereRD::_append_inputs(LocalVector<RD::Uniform> &r_uniforms, const AtmosphereBuffers *p_buffers, RID p_written) {
	TextureStorage *texture_storage = TextureStorage::get_singleton();
	MaterialStorage *material_storage = MaterialStorage::get_singleton();
	const RID black = texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_BLACK);
	const RID black_3d = texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_3D_BLACK);

	// A pass can't read the texture that it writes, so it gets a black one there. It never samples that one.
	auto pick = [&](RID p_texture, bool p_is_3d) {
		return (p_texture.is_valid() && p_texture != p_written) ? p_texture : (p_is_3d ? black_3d : black);
	};

	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, p_buffers ? p_buffers->params_buffer : default_params_buffer));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER, 1, material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_DISABLED)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER, 2, material_storage->sampler_rd_get_default(RSE::CANVAS_ITEM_TEXTURE_FILTER_LINEAR, RSE::CANVAS_ITEM_TEXTURE_REPEAT_ENABLED)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 3, pick(p_buffers ? p_buffers->transmittance : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 4, pick(p_buffers ? p_buffers->multiscatter : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 5, pick(p_buffers ? p_buffers->sky_table : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 6, pick(p_buffers ? p_buffers->ambient : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 7, pick(p_buffers ? p_buffers->aerial : RID(), true)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 8, pick(shape_noise, true)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 9, pick(detail_noise, true)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 10, pick(weather_map, false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 11, pick(p_buffers ? p_buffers->cloud_shadow : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 12, pick(p_buffers ? p_buffers->cloud_color[p_buffers->current] : RID(), false)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 13, pick(p_buffers ? p_buffers->cloud_share : RID(), false)));
}

void AtmosphereRD::_dispatch(Mode p_mode, const AtmosphereBuffers *p_buffers, RID p_dest, const Vector3i &p_threads, RID p_history, RID p_dest_distance) {
	RID shader_rd = shader.version_get_shader(shader_version, p_mode);
	UniformSetCacheRD *cache = UniformSetCacheRD::get_singleton();

	RD::ComputeListID list = RD::get_singleton()->compute_list_begin();
	RD::get_singleton()->compute_list_bind_compute_pipeline(list, pipelines[p_mode]);
	if (p_buffers) { // The noises need no inputs.
		LocalVector<RD::Uniform> inputs;
		_append_inputs(inputs, p_buffers, p_dest);
		RD::get_singleton()->compute_list_bind_uniform_set(list, cache->get_cache_vec(shader_rd, 0, inputs), 0);
	}
	LocalVector<RD::Uniform> outputs;
	outputs.push_back(RD::Uniform(RD::UNIFORM_TYPE_IMAGE, 0, p_dest));
	if (p_history.is_valid()) {
		outputs.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 1, p_history));
		outputs.push_back(RD::Uniform(RD::UNIFORM_TYPE_IMAGE, 2, p_dest_distance));
	}
	RD::get_singleton()->compute_list_bind_uniform_set(list, cache->get_cache_vec(shader_rd, 1, outputs), 1);
	RD::get_singleton()->compute_list_dispatch_threads(list, p_threads.x, p_threads.y, p_threads.z);
	RD::get_singleton()->compute_list_end();
}

void AtmosphereRD::_initialize() {
	initialized = true;

	Vector<String> modes;
	modes.push_back("\n#define MODE_SHAPE_NOISE\n");
	modes.push_back("\n#define MODE_DETAIL_NOISE\n");
	modes.push_back("\n#define MODE_WEATHER\n");
	modes.push_back("\n#define MODE_TRANSMITTANCE\n");
	modes.push_back("\n#define MODE_MULTISCATTER\n");
	modes.push_back("\n#define MODE_SKY_TABLE\n");
	modes.push_back("\n#define MODE_AMBIENT\n");
	modes.push_back("\n#define MODE_CLOUD_SHARE\n");
	modes.push_back("\n#define MODE_AERIAL\n");
	modes.push_back("\n#define MODE_CLOUD_SHADOW\n");
	modes.push_back("\n#define MODE_CLOUDS\n");
	shader.initialize(modes);
	shader_version = shader.version_create();
	for (int i = 0; i < MODE_MAX; i++) {
		pipelines[i] = RD::get_singleton()->compute_pipeline_create(shader.version_get_shader(shader_version, i));
	}

	RD::get_singleton()->draw_command_begin_label("Atmosphere Noise");
	shape_noise = _make_texture(RD::DATA_FORMAT_R8G8B8A8_UNORM, 128, 128, 128, "Atmosphere Shape Noise");
	detail_noise = _make_texture(RD::DATA_FORMAT_R8G8B8A8_UNORM, 32, 32, 32, "Atmosphere Detail Noise");
	weather_map = _make_texture(RD::DATA_FORMAT_R8G8B8A8_UNORM, 512, 512, 1, "Atmosphere Weather Map");
	_dispatch(MODE_SHAPE_NOISE, nullptr, shape_noise, Vector3i(128, 128, 128));
	_dispatch(MODE_DETAIL_NOISE, nullptr, detail_noise, Vector3i(32, 32, 32));
	_dispatch(MODE_WEATHER, nullptr, weather_map, Vector3i(512, 512, 1));
	RD::get_singleton()->draw_command_end_label();
}

// The same sum as the shader's table, for the color of the scene's own light.
Color AtmosphereRD::_sun_transmittance(const ParamsUBO &p_params, float p_height, float p_mu) {
	const double R = p_params.ground[3];
	const double h = MAX((double)p_height, 0.0);
	const double r = R + h;
	const double cos_horizon = -Math::sqrt(MAX(1.0 - (R / r) * (R / r), 0.0));
	const double visible = Math::smoothstep(-0.0047, 0.0047, (double)p_mu - cos_horizon);
	if (visible <= 0.0) {
		return Color(0, 0, 0);
	}
	const double mu = MAX((double)p_mu, cos_horizon);
	const double q = r * mu;
	const double top = R + ATMOSPHERE_THICKNESS;
	const double length = -q + Math::sqrt(MAX(q * q + top * top - r * r, 0.0));
	double depth[3] = {};
	double t0 = 0.0;
	const int STEPS = 64;
	for (int i = 1; i <= STEPS; i++) {
		const double x = double(i) / STEPS;
		const double t = length * x * x;
		const double m = 0.5 * (t0 + t);
		const double hm = MAX(Math::sqrt(r * r + 2.0 * q * m + m * m) - R, 0.0);
		const double dr = Math::exp(-hm / p_params.rayleigh[3]);
		const double da = Math::exp(-hm / p_params.aerosol_scatter[3]);
		const double dh = Math::exp(-hm / p_params.haze_scatter[3]);
		const double doz = MAX(0.0, 1.0 - Math::abs(hm - 25.0) / 15.0);
		for (int c = 0; c < 3; c++) {
			depth[c] += (p_params.rayleigh[c] * dr + p_params.aerosol_extinction[c] * da + p_params.haze_extinction[c] * dh + p_params.ozone[c] * doz) * (t - t0);
		}
		t0 = t;
	}
	return Color(visible * Math::exp(-depth[0]), visible * Math::exp(-depth[1]), visible * Math::exp(-depth[2]));
}

static void store_vec4(float *r_to, float p_x, float p_y, float p_z, float p_w) {
	r_to[0] = p_x;
	r_to[1] = p_y;
	r_to[2] = p_z;
	r_to[3] = p_w;
}

bool AtmosphereRD::update(const RenderDataRD *p_render_data, RID p_material, const Projection &p_projection, float p_brightness) {
	Ref<RenderSceneBuffersRD> rb = p_render_data->render_buffers;
	ERR_FAIL_COND_V(rb.is_null(), false);
	LightStorage *light_storage = LightStorage::get_singleton();
	MaterialStorage *material_storage = MaterialStorage::get_singleton();

	if (!initialized) {
		_initialize();
	}

	Ref<AtmosphereBuffers> buffers;
	if (rb->has_custom_data(RB_ATMOSPHERE)) {
		buffers = rb->get_custom_data(RB_ATMOSPHERE);
	} else {
		buffers.instantiate();
		rb->set_custom_data(RB_ATMOSPHERE, buffers);
	}
	AtmosphereBuffers *b = buffers.ptr();

	const Size2i internal_size = rb->get_internal_size();
	const Size2i cloud_size = Size2i(MAX(internal_size.x / 2, 1), MAX(internal_size.y / 2, 1));
	if (b->params_buffer.is_null() || b->cloud_size != cloud_size) {
		b->free_data();
		b->params_buffer = RD::get_singleton()->uniform_buffer_create(sizeof(ParamsUBO));
		b->transmittance = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 256, 64, 1, "Atmosphere Transmittance");
		b->multiscatter = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 32, 32, 1, "Atmosphere Multiple Scattering");
		b->sky_table = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 256, 192, 1, "Atmosphere Sky Table");
		b->ambient = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 2, 1, 1, "Atmosphere Ambient");
		b->cloud_share = _make_texture(RD::DATA_FORMAT_R16_SFLOAT, 1, 1, 1, "Atmosphere Cloud Share");
		b->aerial = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, 64, 36, 64, "Atmosphere Haze Volume");
		b->cloud_shadow = _make_texture(RD::DATA_FORMAT_R16_SFLOAT, 512, 512, 1, "Atmosphere Cloud Shadow");
		b->cloud_color[0] = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, cloud_size.x, cloud_size.y, 1, "Atmosphere Clouds");
		b->cloud_color[1] = _make_texture(RD::DATA_FORMAT_R16G16B16A16_SFLOAT, cloud_size.x, cloud_size.y, 1, "Atmosphere Clouds Previous");
		b->cloud_distance = _make_texture(RD::DATA_FORMAT_R16_SFLOAT, cloud_size.x, cloud_size.y, 1, "Atmosphere Cloud Distance");
		b->cloud_size = cloud_size;
	}

	// Settings come from the material's parameters, so scenes need no new server calls.
	auto number = [&](const StringName &p_name, float p_default) -> float {
		Variant v = material_storage->material_get_param(p_material, p_name);
		return v.get_type() == Variant::NIL ? p_default : float(v);
	};
	auto linear_color = [&](const StringName &p_name, const Color &p_default) -> Color {
		Variant v = material_storage->material_get_param(p_material, p_name);
		return (v.get_type() == Variant::NIL ? p_default : Color(v)).srgb_to_linear();
	};

	ParamsUBO p = {};
	const float km = MAX(number(SNAME("meters_per_unit"), 1.0f), 0.0001f) * 0.001f;
	const float ground_level = number(SNAME("ground_level"), 0.0f);

	// Camera.
	const Transform3D &cam = p_render_data->scene_data->cam_transform;
	const Basis cam_basis = cam.basis.orthonormalized();
	for (int i = 0; i < 3; i++) {
		const Vector3 axis = cam_basis.get_column(i);
		store_vec4(p.cam_basis[i], axis.x, axis.y, axis.z, 0.0f);
	}
	store_vec4(p.projection, p_projection.columns[2][0], p_projection.columns[0][0], p_projection.columns[2][1], p_projection.columns[1][1]);
	store_vec4(p.camera, cam.origin.x * km, (cam.origin.y - ground_level) * km, cam.origin.z * km, km);

	// The sun is the first directional light that the sky may show.
	Vector3 sun_direction = Vector3(0, 1, 0);
	Color sun_color = Color(0, 0, 0);
	bool found = false;
	const PagedArray<RID> &lights = *p_render_data->lights;
	const bool physical_units = RendererSceneRenderRD::get_singleton()->is_using_physical_light_units();
	for (int i = 0; i < (int)lights.size() && !found; i++) {
		if (!light_storage->owns_light_instance(lights[i])) {
			continue;
		}
		RID base = light_storage->light_instance_get_base_light(lights[i]);
		if (light_storage->light_get_type(base) != RSE::LIGHT_DIRECTIONAL || light_storage->light_directional_get_sky_mode(base) == RSE::LIGHT_DIRECTIONAL_SKY_MODE_LIGHT_ONLY) {
			continue;
		}
		found = true;
		sun_direction = light_storage->light_instance_get_base_transform(lights[i]).basis.xform(Vector3(0, 0, 1)).normalized();
		float energy = light_storage->light_get_param(base, RSE::LIGHT_PARAM_ENERGY);
		if (physical_units) {
			// The sky is multiplied by the background's intensity later, so take it out of the lux here.
			energy *= light_storage->light_get_param(base, RSE::LIGHT_PARAM_INTENSITY);
			energy /= MAX(RendererSceneRenderRD::get_singleton()->environment_get_bg_intensity(p_render_data->environment), 0.0001f);
		} else {
			energy *= Math::PI; // Godot's lights carry the pi of a white surface.
		}
		const Color c = light_storage->light_get_color(base).srgb_to_linear();
		sun_color = Color(c.r * energy, c.g * energy, c.b * energy);
	}
	const float disk_scale = number(SNAME("sun_disk_scale"), 1.0f);
	store_vec4(p.sun_direction, sun_direction.x, sun_direction.y, sun_direction.z, Math::cos(0.00465f * MAX(disk_scale, 0.0f)));
	store_vec4(p.sun_illuminance, sun_color.r, sun_color.g, sun_color.b, disk_scale > 0.0f ? number(SNAME("sun_disk_brightness"), 60.0f) : 0.0f);

	// Air. The Earth's values are those of Hillaire's paper.
	const float rayleigh = number(SNAME("air_density"), 1.0f);
	store_vec4(p.rayleigh, 0.005802f * rayleigh, 0.013558f * rayleigh, 0.0331f * rayleigh, 8.0f);
	const float aerosol = number(SNAME("dust_density"), 1.0f);
	store_vec4(p.aerosol_scatter, 0.003996f * aerosol, 0.003996f * aerosol, 0.003996f * aerosol, 1.2f);
	store_vec4(p.aerosol_extinction, 0.00444f * aerosol, 0.00444f * aerosol, 0.00444f * aerosol, CLAMP(number(SNAME("dust_forward"), 0.8f), 0.0f, 0.95f));
	const float ozone = number(SNAME("ozone_density"), 1.0f);
	store_vec4(p.ozone, 0.00065f * ozone, 0.001881f * ozone, 0.000085f * ozone, ground_level);
	const float haze = MAX(number(SNAME("haze_density"), 0.03f), 0.0f);
	const Color haze_color = linear_color(SNAME("haze_color"), Color(0.97, 0.98, 1.0));
	store_vec4(p.haze_scatter, haze * haze_color.r, haze * haze_color.g, haze * haze_color.b, MAX(number(SNAME("haze_height"), 300.0f), 1.0f) * 0.001f);
	store_vec4(p.haze_extinction, haze, haze, haze, CLAMP(number(SNAME("haze_forward"), 0.6f), 0.0f, 0.95f));
	const Color ground = linear_color(SNAME("ground_color"), Color(0.42, 0.4, 0.36));
	store_vec4(p.ground, ground.r, ground.g, ground.b, 6360.0f);

	// Clouds.
	const float cloud_base = MAX(number(SNAME("cloud_height"), 1400.0f), 10.0f) * 0.001f;
	const float cloud_thickness = MAX(number(SNAME("cloud_thickness"), 2200.0f), 10.0f) * 0.001f;
	const float cloud_size_scale = MAX(number(SNAME("cloud_size"), 1.0f), 0.01f);
	const float coverage = CLAMP(number(SNAME("cloud_coverage"), 0.45f), 0.0f, 1.0f);
	store_vec4(p.cloud_layer, cloud_base, cloud_base + cloud_thickness, coverage, MAX(number(SNAME("cloud_density"), 1.0f), 0.0f) * 30.0f);
	const float weather_size = 28.0f * cloud_size_scale;
	store_vec4(p.cloud_shape, 4.2f * cloud_size_scale, weather_size, CLAMP(number(SNAME("cloud_detail"), 0.5f), 0.0f, 0.95f), 0.9f * cloud_size_scale);

	const double time = p_render_data->scene_data->time;
	if (b->last_time >= 0.0 && time > b->last_time && time - b->last_time < 10.0) {
		const float dt = float(time - b->last_time) * 0.001f;
		b->wind_offset -= Vector2(number(SNAME("wind_x"), 12.0f), number(SNAME("wind_z"), 5.0f)) * dt;
		// The noises and the map repeat after different lengths, so wrap only after both do.
		const float wrap = weather_size * 3.0f; // 28 * 3 = 84 = 4.2 * 20.
		b->wind_offset = Vector2(Math::fmod(b->wind_offset.x, wrap), Math::fmod(b->wind_offset.y, wrap));
	}
	b->last_time = time;
	const float farthest = 70.0f;
	const Vector2 start = Vector2(number(SNAME("cloud_offset_x"), 0.0f), number(SNAME("cloud_offset_z"), 0.0f)) * 0.001f;
	store_vec4(p.cloud_motion, b->wind_offset.x + start.x, farthest, b->wind_offset.y + start.y, CLAMP(number(SNAME("cloud_growth"), 0.6f), 0.0f, 1.0f));

	// The shadow map moves in whole texels, so its edges don't crawl.
	const float shadow_half = MAX(number(SNAME("cloud_shadow_distance"), 6000.0f), 100.0f) * 0.001f;
	const float texel = shadow_half * 2.0f / 512.0f;
	store_vec4(p.cloud_shadow, Math::floor(p.camera[0] / texel) * texel, shadow_half, Math::floor(p.camera[2] / texel) * texel, CLAMP(number(SNAME("cloud_shadow_strength"), 1.0f), 0.0f, 1.0f));

	// Reflection probes draw six short-lived views, so they march through the clouds without a buffer.
	const bool cloud_buffer = p_render_data->scene_data->view_count == 1 && coverage > 0.0f && p_render_data->reflection_probe.is_null();
	store_vec4(p.aerial, 100.0f, p_brightness, cloud_buffer ? 1.0f : 0.0f, 1.0f);

	// The same faint light that AtmosphereSkyMaterial draws behind the air at night.
	const float night = number(SNAME("night_glow"), 1.0f) * (found ? Math::smoothstep(0.03f, -0.12f, (float)sun_direction.y) : 1.0f);
	store_vec4(p.night, 0.012f * night, 0.019f * night, 0.04f * night, 0.0f);

	// How much of the new picture of the clouds to take. A still camera may average for longer.
	bool still = b->frames > 0;
	for (int i = 0; i < 3 && still; i++) {
		for (int j = 0; j < 3; j++) {
			still = still && Math::abs(p.cam_basis[i][j] - b->params.cam_basis[i][j]) < 1e-5f;
		}
	}
	b->still_frames = still ? MIN(b->still_frames + 1, 1000u) : 0;
	const float share = b->frames == 0 ? 1.0f : MAX(1.0f / float(b->still_frames + 4), 0.06f);
	store_vec4(p.frame, float(b->frames % 1024), share, CLAMP(number(SNAME("cloud_steps"), 64.0f), 8.0f, 256.0f), 6.0f);

	const ParamsUBO &before = b->frames == 0 ? p : b->params;
	memcpy(p.prev_cam_basis, before.cam_basis, sizeof(p.cam_basis));
	memcpy(p.prev_projection, before.projection, sizeof(p.projection));
	memcpy(p.prev_camera, before.camera, sizeof(p.camera));

	b->params = p;
	b->active = true;
	RD::get_singleton()->buffer_update(b->params_buffer, 0, sizeof(ParamsUBO), &p);

	RD::get_singleton()->draw_command_begin_label("Atmosphere");
	const uint32_t medium_hash = hash_murmur3_buffer(p.rayleigh, sizeof(float) * 4 * 7);
	if (medium_hash != b->medium_hash || b->frames == 0) {
		b->medium_hash = medium_hash;
		_dispatch(MODE_TRANSMITTANCE, b, b->transmittance, Vector3i(256, 64, 1));
		_dispatch(MODE_MULTISCATTER, b, b->multiscatter, Vector3i(32, 32, 1));
	}
	_dispatch(MODE_CLOUD_SHADOW, b, b->cloud_shadow, Vector3i(512, 512, 1));
	_dispatch(MODE_CLOUD_SHARE, b, b->cloud_share, Vector3i(1, 1, 1));
	_dispatch(MODE_SKY_TABLE, b, b->sky_table, Vector3i(256, 192, 1));
	_dispatch(MODE_AMBIENT, b, b->ambient, Vector3i(2, 1, 1));
	_dispatch(MODE_AERIAL, b, b->aerial, Vector3i(64, 36, 1));
	if (cloud_buffer) {
		b->current = 1 - b->current;
		_dispatch(MODE_CLOUDS, b, b->cloud_color[b->current], Vector3i(cloud_size.x, cloud_size.y, 1), b->cloud_color[1 - b->current], b->cloud_distance);
	}
	RD::get_singleton()->draw_command_end_label();

	// Each directional light takes the color that the air gives it at the camera's height.
	if (bool(number(SNAME("color_sun_light"), 1.0f))) {
		for (int i = 0; i < (int)lights.size(); i++) {
			if (!light_storage->owns_light_instance(lights[i])) {
				continue;
			}
			RID base = light_storage->light_instance_get_base_light(lights[i]);
			if (light_storage->light_get_type(base) == RSE::LIGHT_DIRECTIONAL) {
				const Vector3 direction = light_storage->light_instance_get_base_transform(lights[i]).basis.xform(Vector3(0, 0, 1)).normalized();
				light_storage->light_set_atmosphere_tint(base, _sun_transmittance(p, p.camera[1], direction.y));
			}
		}
	}

	// The light that the sky gives the scene is costly to draw, so do it again only after a real change.
	uint32_t radiance_hash = hash_murmur3_buffer(p.sun_direction, sizeof(float) * 4 * 9, medium_hash);
	radiance_hash = hash_murmur3_buffer(p.cloud_layer, sizeof(float) * 4 * 2, radiance_hash);
	radiance_hash = hash_murmur3_one_float(p.cloud_motion[3], radiance_hash);
	radiance_hash = hash_murmur3_buffer(p.night, sizeof(p.night), radiance_hash);
	const bool redraw = radiance_hash != b->radiance_hash || b->frames == 1 || b->wind_offset.distance_to(b->radiance_wind_offset) > 0.05f * cloud_size_scale;
	if (redraw) {
		b->radiance_hash = radiance_hash;
		b->radiance_wind_offset = b->wind_offset;
	}
	b->frames++;
	return redraw;
}

void AtmosphereRD::deactivate(Ref<RenderSceneBuffersRD> p_render_buffers) {
	if (p_render_buffers.is_valid() && p_render_buffers->has_custom_data(RB_ATMOSPHERE)) {
		Ref<AtmosphereBuffers> buffers = p_render_buffers->get_custom_data(RB_ATMOSPHERE);
		buffers->active = false;
	}
}

RID AtmosphereRD::get_sky_uniform_set(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_shader, uint32_t p_set) {
	Ref<AtmosphereBuffers> buffers;
	if (p_render_buffers.is_valid() && p_render_buffers->has_custom_data(RB_ATMOSPHERE)) {
		buffers = p_render_buffers->get_custom_data(RB_ATMOSPHERE);
	}
	LocalVector<RD::Uniform> uniforms;
	_append_inputs(uniforms, (buffers.is_valid() && buffers->active) ? buffers.ptr() : nullptr, RID());
	return UniformSetCacheRD::get_singleton()->get_cache_vec(p_shader, p_set, uniforms);
}

void AtmosphereRD::append_scene_uniforms(LocalVector<RD::Uniform> &r_uniforms, Ref<RenderSceneBuffersRD> p_render_buffers) {
	Ref<AtmosphereBuffers> buffers;
	if (p_render_buffers.is_valid() && p_render_buffers->has_custom_data(RB_ATMOSPHERE)) {
		buffers = p_render_buffers->get_custom_data(RB_ATMOSPHERE);
	}
	const bool active = buffers.is_valid() && buffers->active;
	TextureStorage *texture_storage = TextureStorage::get_singleton();
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 48, active ? buffers->params_buffer : default_params_buffer));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 49, active ? buffers->aerial : texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_3D_BLACK)));
	r_uniforms.push_back(RD::Uniform(RD::UNIFORM_TYPE_TEXTURE, 50, active ? buffers->cloud_shadow : texture_storage->texture_rd_get_default(TextureStorage::DEFAULT_RD_TEXTURE_WHITE)));
}

AtmosphereRD::AtmosphereRD() {
	singleton = this;
	ParamsUBO zero = {};
	default_params_buffer = RD::get_singleton()->uniform_buffer_create(sizeof(ParamsUBO), Span<uint8_t>((const uint8_t *)&zero, sizeof(ParamsUBO)));
}

AtmosphereRD::~AtmosphereRD() {
	if (initialized) {
		RD::get_singleton()->free_rid(shape_noise);
		RD::get_singleton()->free_rid(detail_noise);
		RD::get_singleton()->free_rid(weather_map);
		shader.version_free(shader_version);
	}
	RD::get_singleton()->free_rid(default_params_buffer);
	singleton = nullptr;
}
