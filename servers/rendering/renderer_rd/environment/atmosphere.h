/**************************************************************************/
/*  atmosphere.h                                                                 */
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

#pragma once

#include "servers/rendering/renderer_rd/shaders/environment/atmosphere.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_buffer_custom_data_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"
#include "servers/rendering/rendering_device.h"

class RenderDataRD;

namespace RendererRD {

// Sky, clouds, haze over distance, cloud shadows and the sun's color from one model of the air.
// It runs only for skies whose shader has the render mode "use_atmosphere".
class AtmosphereRD {
public:
	// Must match atmosphere_params_inc.glsl.
	struct ParamsUBO {
		float cam_basis[3][4];
		float projection[4];
		float prev_cam_basis[3][4];
		float prev_projection[4];
		float camera[4];
		float prev_camera[4];
		float sun_direction[4];
		float sun_illuminance[4];
		float rayleigh[4];
		float aerosol_scatter[4];
		float aerosol_extinction[4];
		float haze_scatter[4];
		float haze_extinction[4];
		float ozone[4];
		float ground[4];
		float cloud_layer[4];
		float cloud_shape[4];
		float cloud_motion[4];
		float cloud_shadow[4];
		float aerial[4];
		float night[4];
		float frame[4];
	};

	class AtmosphereBuffers : public RenderBufferCustomDataRD {
		GDCLASS(AtmosphereBuffers, RenderBufferCustomDataRD);

	public:
		ParamsUBO params = {};
		RID params_buffer;
		RID transmittance;
		RID multiscatter;
		RID sky_table;
		RID ambient;
		RID cloud_share;
		RID aerial;
		RID cloud_shadow;
		RID cloud_color[2];
		RID cloud_distance;
		Size2i cloud_size;
		int current = 0;

		uint32_t medium_hash = 0;
		uint32_t frames = 0;
		uint32_t still_frames = 0;
		double last_time = -1.0;
		Vector2 wind_offset; // Kilometers.
		Vector2 radiance_wind_offset;
		uint32_t radiance_hash = 0;
		bool active = false;

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override;
		virtual void free_data() override;
	};

private:
	static AtmosphereRD *singleton;

	enum Mode {
		MODE_SHAPE_NOISE,
		MODE_DETAIL_NOISE,
		MODE_WEATHER,
		MODE_TRANSMITTANCE,
		MODE_MULTISCATTER,
		MODE_SKY_TABLE,
		MODE_AMBIENT,
		MODE_CLOUD_SHARE,
		MODE_AERIAL,
		MODE_CLOUD_SHADOW,
		MODE_CLOUDS,
		MODE_MAX
	};

	AtmosphereShaderRD shader;
	RID shader_version;
	RID pipelines[MODE_MAX];
	bool initialized = false;

	RID shape_noise;
	RID detail_noise;
	RID weather_map;

	RID default_params_buffer; // All zero, so the scene shader finds the haze switched off.

	void _initialize();
	RID _make_texture(RD::DataFormat p_format, int p_width, int p_height, int p_depth, const String &p_name);
	void _append_inputs(LocalVector<RD::Uniform> &r_uniforms, const AtmosphereBuffers *p_buffers, RID p_written);
	void _dispatch(Mode p_mode, const AtmosphereBuffers *p_buffers, RID p_dest, const Vector3i &p_threads, RID p_history = RID(), RID p_dest_distance = RID());

	static Color _sun_transmittance(const ParamsUBO &p_params, float p_height, float p_mu);

public:
	static AtmosphereRD *get_singleton() { return singleton; }

	// Runs the passes for one view. Returns true when the sky's light on the scene should be drawn again.
	bool update(const RenderDataRD *p_render_data, RID p_material, const Projection &p_projection, float p_brightness);
	void deactivate(Ref<RenderSceneBuffersRD> p_render_buffers);

	RID get_sky_uniform_set(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_shader, uint32_t p_set);
	void append_scene_uniforms(LocalVector<RD::Uniform> &r_uniforms, Ref<RenderSceneBuffersRD> p_render_buffers);

	AtmosphereRD();
	~AtmosphereRD();
};

} // namespace RendererRD
