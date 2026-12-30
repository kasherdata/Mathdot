/**************************************************************************/
/*  traced_reflections.h                                                  */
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

#include "servers/rendering/renderer_rd/environment/gi.h"
#include "servers/rendering/renderer_rd/pipeline_deferred_rd.h"
#include "servers/rendering/renderer_rd/shaders/effects/traced_reflections_filter.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/traced_reflections_resolve.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/traced_reflections_temporal.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/traced_reflections_trace.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"
#include "servers/rendering/renderer_scene_render.h"

#define RB_SCOPE_TRACED_REFLECTIONS SNAME("rb_traced_reflections")

namespace RendererRD {

// Reflections that go on where the screen ends. Rays follow the depth buffer
// first, then SDFGI's distance fields, then the sky. See
// mathdot/research/traced-reflections/README.md.
class TracedReflections {
public:
	struct Settings {
		// Screen-space inputs, made by SSEffects. Their size sets the number of rays.
		Size2i trace_size;
		int mipmaps = 1;
		bool half_size = true;
		int max_steps = 64;
		float fade_in = 0.0;
		float fade_out = 0.0;
		float depth_tolerance = 0.5;

		float max_roughness = 0.8;

		const RID *normal_roughness_slices = nullptr;
		const Projection *projections = nullptr;
		const Projection *reprojections = nullptr;
		const Vector3 *eye_offsets = nullptr;
		Transform3D cam_transform;
		Transform3D prev_cam_transform;

		// What rays see that leave the distance fields.
		enum SkyMode {
			SKY_UNKNOWN,
			SKY_COLOR,
			SKY_TEXTURE,
		};
		SkyMode sky_mode = SKY_UNKNOWN;
		Color sky_color;
		float sky_energy = 1.0;
		RID sky_radiance;
		Basis sky_orientation;
		float sky_border_size = 0.0;
	};

	// The result, in the size of the frame. Light is multiplied by alpha, like in SSEffects' reflections.
	static bool has_result(Ref<RenderSceneBuffersRD> p_render_buffers);
	static RID get_result(Ref<RenderSceneBuffersRD> p_render_buffers);

	void process(Ref<RenderSceneBuffersRD> p_render_buffers, const GI &p_gi, const Settings &p_settings);

	TracedReflections(uint32_t p_roughness_layers, bool p_using_radiance_octmap_array);
	~TracedReflections();

private:
	struct SceneData {
		float projection[2][16];
		float inv_projection[2][16];
		float reprojection[2][16];
		float view_to_prev_view[16];
		float view_to_world[16];
		float view_to_sky[16];
		float eye_offset[2][4];

		float sky_color[4];
		float sky_border_size[2];
		uint32_t sky_mode;
		float sky_max_lod;

		int32_t full_size[2];
		int32_t trace_size[2];

		int32_t mipmaps;
		int32_t num_steps;
		float depth_tolerance;
		float max_roughness;

		uint32_t frame;
		float distance_fade;
		float curve_fade_in;
		uint32_t history_valid;
	};

	struct PushConstant {
		int32_t view_index;
		int32_t step_size;
		uint32_t orthogonal;
		int32_t last_pass;
	};

	class TracedReflectionsHistory : public RenderBufferCustomDataRD {
		GDCLASS(TracedReflectionsHistory, RenderBufferCustomDataRD);

	public:
		RID ubo;
		uint64_t last_frame = 0;
		uint32_t frame = 0;
		int current = 0;
		bool half_size = false;
		bool valid = false;

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override;
		~TracedReflectionsHistory();
	};

	enum TraceMode {
		TRACE_MODE_SCREEN,
		TRACE_MODE_SDFGI,
		TRACE_MODE_MAX,
	};

	TracedReflectionsTraceShaderRD trace_shader;
	RID trace_version;
	PipelineDeferredRD trace_pipelines[TRACE_MODE_MAX];

	TracedReflectionsResolveShaderRD resolve_shader;
	RID resolve_version;
	PipelineDeferredRD resolve_pipeline;

	TracedReflectionsTemporalShaderRD temporal_shader;
	RID temporal_version;
	PipelineDeferredRD temporal_pipeline;

	TracedReflectionsFilterShaderRD filter_shader;
	RID filter_version;
	PipelineDeferredRD filter_pipeline;

	float sky_max_lod = 0.0;
	bool using_radiance_octmap_array = false;
};

} // namespace RendererRD
