/**************************************************************************/
/*  sorted_layers.h                                                       */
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
#include "servers/rendering/renderer_rd/shaders/effects/sorted_layers.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_buffer_custom_data_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"

#define RB_SCOPE_SORTED_LAYERS SNAME("rb_sorted_layers")

namespace RendererRD {

// Keeps the see-through layers of every pixel in a list and lays them over the picture in the right order.
// See mathdot/research/sorted-layers/README.md.
class SortedLayers {
public:
	// The lists of one viewport. They grow with what is on the screen.
	class Lists : public RenderBufferCustomDataRD {
		GDCLASS(Lists, RenderBufferCustomDataRD);

		friend class SortedLayers;

		RID layers;
		uint32_t limit = 0;
		uint32_t wanted = 0;
		bool reading = false;
		bool solid_motion_kept = false;
		RenderSceneBuffersRD *render_buffers = nullptr;

		void _counted(const Vector<uint8_t> &p_data);

	public:
		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override;
		virtual void free_data() override;
		~Lists();
	};

	// Whether the project uses this at all. Shaders need to know when they are compiled, so it can't change while running.
	static bool is_enabled();

	// Empties the lists. Returns false if there is no memory for them.
	bool begin(Ref<RenderSceneBuffersRD> p_render_buffers, int p_samples);
	RID get_heads(Ref<RenderSceneBuffersRD> p_render_buffers) const;
	RID get_layers(Ref<RenderSceneBuffersRD> p_render_buffers) const;
	RID get_default_heads();
	RID get_default_layers();

	// The nearest surface that bends the view, for each pixel.
	RID get_bent_framebuffer(Ref<RenderSceneBuffersRD> p_render_buffers);
	static RD::FramebufferFormatID get_bent_framebuffer_format();

	// Writes p_source with all layers behind the surfaces in the bent framebuffer to p_dest.
	void lay_behind(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_source, RID p_dest, const Rect2i &p_region, const Projection &p_projection);
	// Lays all layers over the picture. With p_motion, pixels that mostly show layers get their motion.
	void lay_over(Ref<RenderSceneBuffersRD> p_render_buffers, RID p_color, RID p_motion);

	// The motion of the solid things alone, where the layers have changed the motion buffer. Nothing if they haven't.
	static RID ensure_solid_motion(Ref<RenderSceneBuffersRD> p_render_buffers);
	static void set_solid_motion_kept(Ref<RenderSceneBuffersRD> p_render_buffers, bool p_kept);
	static RID get_solid_motion(Ref<RenderSceneBuffersRD> p_render_buffers);

	SortedLayers();
	~SortedLayers();

private:
	struct PushConstant {
		int32_t from[2];
		int32_t size[2];
		float unproject[4];
	};

	enum Mode {
		MODE_OVER,
		MODE_OVER_WITH_MOTION,
		MODE_BEHIND,
		MODE_CHOOSE,
		MODE_MAX,
	};

	SortedLayersShaderRD shader;
	RID version;
	PipelineDeferredRD pipelines[MODE_MAX];
	RID default_heads;
	RID default_layers;
};

} // namespace RendererRD
