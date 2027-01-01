/**************************************************************************/
/*  detail_gi.h                                                                 */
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

#include "servers/rendering/renderer_rd/environment/sky.h"
#include "servers/rendering/renderer_rd/environment/spell_bounce.h"
#include "servers/rendering/renderer_rd/pipeline_deferred_rd.h"
#include "servers/rendering/renderer_rd/shaders/environment/detail_gi.glsl.gen.h"
#include "servers/rendering/renderer_rd/storage_rd/render_buffer_custom_data_rd.h"
#include "servers/rendering/renderer_rd/storage_rd/render_scene_buffers_rd.h"
#include "servers/rendering/renderer_scene_render.h"

#define RB_SCOPE_DETAIL_GI SNAME("detail_gi")

namespace RendererRD {

// Replaces the light that SDFGI's probes give to a surface with light from rays that each pixel sends.
// The shader explains how it works.
class DetailGI {
public:
	enum Quality {
		QUALITY_DISABLED,
		QUALITY_HALF, // One ray for every fourth pixel in each frame.
		QUALITY_FULL, // One ray for every pixel in each frame.
		QUALITY_ULTRA, // Four rays for every pixel in each frame.
	};

	// What the rays find in the sky, as SDFGI last read it.
	struct Sky {
		enum Mode {
			MODE_BLACK,
			MODE_COLOR,
			MODE_SKY,
		};
		Mode mode = MODE_BLACK;
		RID radiance;
		Color color;
		Quaternion orientation;
		float energy = 1.0;
		float border_size = 0.0;
	};

	// One texture for each cascade of SDFGI, filled up with a default texture.
	struct Volumes {
		Vector<RID> sdf;
		Vector<RID> light;
		Vector<RID> aniso0;
		Vector<RID> aniso1;
		RID sdfgi_ubo;

		// For each cascade in use, the voxels that aren't empty and their number.
		Vector<RID> voxels;
		Vector<RID> voxel_counts;
		RID blocks; // See `create_blocks()`.

		// Lights that bounce on their own, now and in the last frame. Their light must not get into the average over time.
		const LocalVector<SpellBounce::Light> *spell_lights = nullptr;
		const LocalVector<SpellBounce::Light> *last_spell_lights = nullptr;
	};

	class RenderBuffers : public RenderBufferCustomDataRD {
		GDCLASS(RenderBuffers, RenderBufferCustomDataRD)

	public:
		Size2i size;
		uint32_t scale = 0;
		uint32_t frame = 0;
		RID scene_ubo[RendererSceneRender::MAX_RENDER_VIEWS];
		Projection last_projection[RendererSceneRender::MAX_RENDER_VIEWS];
		Transform3D last_transform;

		virtual void configure(RenderSceneBuffersRD *p_render_buffers) override {}
		virtual void free_data() override;
	};

private:
	enum Mode {
		MODE_TRACE,
		MODE_TEMPORAL,
		MODE_FILTER,
		MODE_RESOLVE,
		MODE_BOUNCE,
		MODE_MAX
	};

	struct SceneData {
		float projection[16];
		float inv_projection[16];
		float cam_transform[16];
		float reprojection[16];

		int32_t screen_size[2];
		int32_t size[2];

		uint32_t frame;
		uint32_t scale;
		uint32_t max_history;
		uint32_t ray_count;

		float sky_quaternion[4];

		uint32_t sky_mode;
		float sky_energy;
		float sky_border_size[2];

		float sky_color[3];
		float max_radiance;

		uint32_t has_last_frame;
		uint32_t spell_count;
		uint32_t has_motion;
		uint32_t pad2;

		float spells[SpellBounce::MAX_LIGHTS * 2][8]; // Position and strength, range and decay.
	};

	struct FilterPushConstant {
		int32_t step;
		uint32_t pad[3];
	};

	struct BouncePushConstant {
		uint32_t cascade;
		uint32_t rays;
		uint32_t row;
		uint32_t max_history;
	};

	Quality quality = QUALITY_DISABLED;
	uint32_t max_history = 32;
	bool sky_is_array = false;

	DetailGiShaderRD shader;
	RID shader_version;
	PipelineDeferredRD pipelines[MODE_MAX];

public:
	bool is_enabled() const { return quality != QUALITY_DISABLED; }

	void init(bool p_sky_is_array);
	void free();

	// Reads the settings. Shaders that depend on them are compiled after this.
	void read_settings();

	// The texture in which the light that arrives at SDFGI's voxels is kept from frame to frame.
	static RID create_blocks(uint32_t p_cascade_count);

	// `p_last_frame_slices` can be null when the last frame's colors aren't kept, `p_last_motion_slices` when it has no motion vectors.
	void render(Ref<RenderSceneBuffersRD> p_render_buffers, const Volumes &p_volumes, const Sky &p_sky, const RID *p_normal_roughness_slices, const RID *p_ambient_slices, const RID *p_reflection_slices, const RID *p_last_frame_slices, const RID *p_last_motion_slices, uint32_t p_view_count, const Projection *p_projections, const Transform3D &p_cam_transform);
};

} // namespace RendererRD
