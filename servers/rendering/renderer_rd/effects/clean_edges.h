/**************************************************************************/
/*  clean_edges.h                                                         */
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
#include "servers/rendering/renderer_rd/shaders/effects/clean_edges.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"

#define RB_SCOPE_CLEAN_EDGES SNAME("rb_clean_edges")

namespace RendererRD {

// Smooths edges over time, in place of the ordinary TAA.
// See mathdot/research/clean-edges/README.md.
class CleanEdges {
public:
	// Whether to use this for buffers that ask for TAA.
	static bool is_enabled(Ref<RenderSceneBuffersRD> p_render_buffers);

	void process(Ref<RenderSceneBuffersRD> p_render_buffers, const Projection &p_projection, const Transform3D &p_transform, const Projection &p_prev_projection, const Transform3D &p_prev_transform, const Vector2 &p_jitter);

	CleanEdges();
	~CleanEdges();

private:
	class CleanEdgesHistory : public RenderBufferCustomDataRD {
		GDCLASS(CleanEdgesHistory, RenderBufferCustomDataRD);

	public:
		int newest = 0; // Which of the two pairs of textures holds the last frame.

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override {}
	};

	struct PushConstant {
		float camera_x[4];
		float camera_y[4];
		float camera_w[4];

		int32_t size[2];
		float jitter[2];

		float depth_scale;
		float depth_offset;
		float longest;
		float sharpness;

		uint32_t flags;
		uint32_t pad[3];
	};

	enum Mode {
		MODE_RESOLVE,
		MODE_FINISH,
		MODE_MAX,
	};

	enum {
		FLAG_ORTHOGONAL = 1,
		FLAG_RESET = 2,
	};

	CleanEdgesShaderRD shader;
	RID shader_version;
	PipelineDeferredRD pipelines[MODE_MAX];
};

} // namespace RendererRD
