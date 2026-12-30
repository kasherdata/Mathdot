/**************************************************************************/
/*  final_picture.h                                                         */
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

#include "servers/rendering/renderer_rd/pipeline_deferred_rd.h"
#include "servers/rendering/renderer_rd/shaders/effects/final_picture.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"
#include "servers/rendering/storage/environment_storage.h"

#define RB_SCOPE_FINAL_PICTURE SNAME("mathdot_final_picture")

namespace RendererRD {

// Mathdot: metering, local exposure, glow, tone curve and grading in one chain of compute
// passes between the lit scene and the regular tone mapping pass. Off by default.
class FinalPicture {
public:
	enum Look {
		LOOK_OFF,
		LOOK_FILM,
		LOOK_PAINTED,
	};

	// The project settings times those of the Environment. 1 is what the look was made with.
	struct Settings {
		Look look = LOOK_OFF;
		float metering = 1.0;
		float local_exposure = 1.0;
		float glow = 1.0;
		float grading = 1.0;
		float contrast = 1.0;
		float warmth = 0.0; // 0 is neutral, -1 to 1.
		uint64_t place = 0; // Another place: the exposure is there at once.
	};

	static Settings get_settings(const RendererEnvironmentStorage::MathdotLook &p_environment, RID p_place);

	FinalPicture();
	~FinalPicture();

	// Returns a texture of the same size as p_color, tone mapped but still linear.
	RID process(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, const Size2i &p_size, const Settings &p_settings, float p_exposure, float p_output_max, float p_time_step);

private:
	enum Mode {
		MODE_GRID,
		MODE_GRID_BLUR,
		MODE_METER,
		MODE_GLOW_FIRST,
		MODE_GLOW_DOWN,
		MODE_GLOW_UP,
		MODE_COMPOSITE,
		MODE_MAX
	};

	static constexpr int GRID_HEIGHT = 34;
	static constexpr int GRID_BINS = 32;
	static constexpr int GLOW_LEVELS = 7;

	// Matches the uniform block in final_picture.glsl.
	struct SettingsUBO {
		float pixel_size[2];
		int32_t grid_tiles[2];

		float exposure;
		float meter_strength;
		float meter_min_log;
		float meter_max_log;

		float adapt_up;
		float adapt_down;
		float meter_key_log;
		float local_shadows;

		float local_highlights;
		float local_coarse;
		float glow_amount;
		float glow_threshold;

		float curve_power;
		float curve_knee;
		float curve_scale;
		float hue_keep;

		float white_balance[3];
		float saturation;

		float shadow_tint[3];
		float vignette;

		float highlight_tint[3];
		float output_max;

		uint32_t look;
		float aspect;
		float local_max_lift;
		float color_keep;
	};
	static_assert(sizeof(SettingsUBO) % 16 == 0);

	struct GlowPushConstant {
		float source_pixel[2];
		int32_t size[2];
		float small_share;
		float own_share;
		float pad[2];
	};

	class Buffers : public RenderBufferCustomDataRD {
		GDCLASS(Buffers, RenderBufferCustomDataRD);

	public:
		Size2i size;
		Size2i grid_tiles;
		Look look = LOOK_OFF;
		bool adapted = false;
		uint64_t place = 0;
		RID settings;
		RID grid;
		RID grid_smooth;
		RID coarse;
		RID metered;
		RID output;
		Size2i glow_size[GLOW_LEVELS];
		RID glow_down[GLOW_LEVELS];
		RID glow_up[GLOW_LEVELS - 1];

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override;
		void create(const Size2i &p_size);
	};

	FinalPictureShaderRD shader;
	RID shader_version;
	PipelineDeferredRD pipelines[MODE_MAX];

	template <typename... Args>
	void _dispatch(RD::ComputeListID p_list, Mode p_mode, const GlowPushConstant *p_push, const Vector3i &p_threads, Args... p_uniforms);
};

} // namespace RendererRD
