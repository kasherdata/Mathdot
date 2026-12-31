/**************************************************************************/
/*  lamp_shadows.h                                                        */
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
#include "servers/rendering/renderer_rd/shaders/effects/lamp_shadows_enlarge.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/lamp_shadows_filter.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/lamp_shadows_temporal.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/lamp_shadows_trace.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"

#define RB_SCOPE_LAMP_SHADOWS SNAME("rb_lamp_shadows")

namespace RendererRD {

// Shadows for all omni and spot lights without a shadow map, at one price for
// any number of them. See mathdot/research/lamp-shadows/README.md.
class LampShadows {
public:
	struct Settings {
		RID normal_roughness;
		Projection projection;
		Transform3D cam_transform;

		RID cluster_buffer;
		uint32_t cluster_size = 32;
		uint32_t max_cluster_elements = 512;
		RID omni_light_buffer;
		RID spot_light_buffer;
		RID shadow_atlas; // Optional, for small shadow maps.

		bool half_size = true;
		int rays = 1;
		int steps = 24;
		float thickness = 0.4;
		float lamp_size = 0.08;
	};

	// Whether the effect can and should run for these buffers.
	static bool is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers);

	static bool has_result(Ref<RenderSceneBuffersRD> p_render_buffers);
	static RID get_result(Ref<RenderSceneBuffersRD> p_render_buffers);

	void process(Ref<RenderSceneBuffersRD> p_render_buffers, const Settings &p_settings);

	LampShadows();
	~LampShadows();

private:
	struct SceneData {
		float projection[16];
		float inv_projection[16];
		float view_to_prev_view[16];
		float prev_projection[16];

		int32_t screen_size[2];
		uint32_t cluster_shift;
		uint32_t cluster_width;

		uint32_t cluster_type_size;
		uint32_t max_cluster_element_count_div_32;
		float z_far;
		uint32_t frame;

		uint32_t rays;
		uint32_t steps;
		float thickness;
		float lamp_size;

		float pixel_size;
		uint32_t history_valid;
		uint32_t orthogonal;
		int32_t scale;

		int32_t full_size[2];
		int32_t offset[2];
	};

	struct PushConstant {
		int32_t step_size;
		int32_t pad[3];
	};

	class History : public RenderBufferCustomDataRD {
		GDCLASS(History, RenderBufferCustomDataRD);

	public:
		RID ubo;
		Projection projection;
		Transform3D cam_transform;
		uint64_t last_frame = 0;
		uint32_t frame = 0;
		int current = 0;
		bool valid = false;
		bool half_size = false;

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override;
		~History();
	};

	LampShadowsTraceShaderRD trace_shader;
	RID trace_version;
	PipelineDeferredRD trace_pipeline;

	LampShadowsTemporalShaderRD temporal_shader;
	RID temporal_version;
	PipelineDeferredRD temporal_pipeline;

	LampShadowsFilterShaderRD filter_shader;
	RID filter_version;
	PipelineDeferredRD filter_pipeline;

	LampShadowsEnlargeShaderRD enlarge_shader;
	RID enlarge_version;
	PipelineDeferredRD enlarge_pipeline;
};

} // namespace RendererRD
