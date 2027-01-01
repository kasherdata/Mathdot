/**************************************************************************/
/*  spell_bounce.h                                                              */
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
#include "servers/rendering/renderer_rd/shaders/environment/spell_bounce.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_buffer_custom_data_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"
#include "servers/rendering/renderer_scene_render.h"

#define RB_SCOPE_SPELL_BOUNCE SNAME("spell_bounce")

namespace RendererRD {

// The bounced light of lights whose bake mode is Instant: fireballs, explosions, flashes.
// It is worked out anew in each frame, so it never lags behind the light. The shader explains how.
class SpellBounce {
public:
	static const uint32_t MAX_LIGHTS = 8; // The same as in spell_bounce.glsl and detail_gi.glsl.
	static const uint32_t MAX_CASCADES = 8;

	// A light in the world. Color and energy are multiplied, and adjusted to the exposure.
	struct Light {
		Vector3 position;
		Vector3 direction;
		Vector3 color;
		float range = 0.0;
		float decay = 1.0;
		float cos_cone = -2.0; // -2 for a light that shines everywhere.
		float cone_decay = 1.0;
	};

	struct Volumes {
		Vector<RID> sdf; // One for each possible cascade, filled up with a default texture.
		Vector<RID> colors; // The same for the colors of the voxels.
		RID sdfgi_ubo;
		float cell_size = 0.1; // Of the finest cascade.
	};

	class SpellBounceBuffers : public RenderBufferCustomDataRD {
		GDCLASS(SpellBounceBuffers, RenderBufferCustomDataRD)

	public:
		RID scene_ubo[RendererSceneRender::MAX_RENDER_VIEWS];
		RID patches;
		RID patch_light;
		RID views;
		uint32_t max_patches = 0;
		uint32_t max_lights = 0;
		Size2i size;

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override;
	};

private:
	enum Mode {
		MODE_COLORS,
		MODE_SEND,
		MODE_SEE,
		MODE_EXCHANGE,
		MODE_GATHER,
		MODE_APPLY,
		MODE_MAX
	};

	struct LightData {
		float position[3];
		float range;
		float color[3];
		float decay;
		float direction[3];
		float cos_cone;
		float cone_decay;
		uint32_t ray_count;
		uint32_t first_patch;
		uint32_t pad;
	};

	struct SceneData {
		float inv_projection[16];
		float cam_transform[16];

		int32_t screen_size[2];
		int32_t size[2];

		uint32_t scale;
		uint32_t light_count;
		uint32_t max_patches;
		float cell;

		LightData lights[MAX_LIGHTS];
	};

	struct PushConstant {
		uint32_t light;
		uint32_t read_offset;
		uint32_t write_offset;
		uint32_t pad;
	};

	uint32_t max_lights = 0;
	uint32_t rays = 0; // For all lights together.
	uint32_t max_patches = 0; // For one light.

	SpellBounceShaderRD shader;
	RID shader_version;
	PipelineDeferredRD pipelines[MODE_MAX];

public:
	bool is_enabled() const { return max_lights > 0; }
	uint32_t get_max_lights() const { return max_lights; }

	void init();
	void free();

	// Keeps the colors of a cascade's voxels in a texture, so that rays can look them up.
	static RID create_colors(uint32_t p_cascade_size);
	void update_colors(RID p_colors, RID p_voxels, RID p_voxel_count, RID p_dispatch);

	// Adds the bounced light to the ambient light and the reflections of SDFGI.
	void render(Ref<RenderSceneBuffersRD> p_render_buffers, const LocalVector<Light> &p_lights, const Volumes &p_volumes, const RID *p_normal_roughness_slices, const RID *p_ambient_slices, const RID *p_reflection_slices, uint32_t p_view_count, const Projection *p_projections, const Transform3D &p_cam_transform);
};

} // namespace RendererRD
