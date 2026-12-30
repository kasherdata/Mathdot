/**************************************************************************/
/*  motion_blur.h                                                         */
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
#include "servers/rendering/renderer_rd/shaders/effects/motion_blur.glsl.gen.h"
#include "servers/rendering/renderer_rd/shaders/effects/motion_blur_prepare.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"

#define RB_SCOPE_MOTION_BLUR SNAME("rb_motion_blur")

namespace RendererRD {

// Blurs what moves, as a camera with an open shutter does.
// See mathdot/research/motion-blur/README.md.
class MotionBlur {
public:
	// Whether the effect can and should run for these buffers.
	static bool is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers);

	// Returns the blurred picture, or nothing if there is no time between two frames.
	RID process(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, const Size2i &p_color_size, const Projection &p_projection, const Transform3D &p_transform, const Projection &p_prev_projection, const Transform3D &p_prev_transform, float p_time_step);

	MotionBlur();
	~MotionBlur();

private:
	struct PushConstant {
		float reprojection[16];

		int32_t size[2];
		int32_t source_size[2];

		int32_t tile_size;
		int32_t samples;
		float exposure;
		float camera_motion;

		float longest;
		float depth_scale;
		float depth_offset;
		uint32_t frame;
	};

	enum PrepareMode {
		PREPARE_MOTION,
		PREPARE_TILES,
		PREPARE_NEIGHBORS,
		PREPARE_MAX,
	};

	MotionBlurPrepareShaderRD prepare_shader;
	RID prepare_version;
	PipelineDeferredRD prepare_pipelines[PREPARE_MAX];

	MotionBlurShaderRD blur_shader;
	RID blur_version;
	PipelineDeferredRD blur_pipeline;
};

} // namespace RendererRD
