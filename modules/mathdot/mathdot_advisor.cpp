/**************************************************************************/
/*  mathdot_advisor.cpp                                                   */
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

#include "mathdot_advisor.h"

#include "core/config/project_settings.h"
#include "core/object/class_db.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/decal.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/3d/reflection_probe.h"
#include "scene/3d/world_environment.h"
#include "scene/main/node.h"
#include "scene/main/viewport.h"

namespace {

enum FeatureId {
	SSIL_SAMPLES,
	CONTACT_SHADOWS,
	LAMPS,
	SUN_READS,
	SUN_BLEND,
	DECALS,
	CLUSTER,
	FOG_FILTER,
	MSAA_RESOLVE,
	BONE_BOUNDS,
	SHEARED_OBJECTS,
	REFLECTION_BLUR,
	SDFGI_DIRECTIONS,
	SDFGI_SKY,
	MULTIMESH_PAGES,
	LOOT_TABLE,
	SCHEDULE,
	CROWD_FLOW,
};

struct Feature {
	FeatureId id;
	const char *name; // A project setting, or a class or method to call.
	bool is_setting;
	bool changes_picture;
	double suggested; // Settings only.
	const char *effect;
	const char *fits_when;
	const char *cost;
};

const Feature FEATURES[] = {
	{ SSIL_SAMPLES, "rendering/mathdot/speed/skip_empty_ssil_samples", true, false, 1,
			"Screen-space indirect light skips texture reads for samples that add no light.",
			"An environment uses SSIL. Best with smooth walls and floors.",
			"One comparison per sample. Dense foliage might not gain." },
	{ CONTACT_SHADOWS, "rendering/mathdot/speed/skip_lit_contact_shadow_groups", true, false, 1,
			"Contact shadows skip the search for pixels that are certainly lit.",
			"Contact shadows are on in the project and on a DirectionalLight3D. Best with smooth ground.",
			"A lowest and highest depth per group of 64 pixels. Busy ground might not gain." },
	{ LAMPS, "rendering/mathdot/speed/skip_lamps_facing_away", true, false, 1,
			"Lamps are skipped on surfaces that face away from them, with their shadow.",
			"Omni or spot lights with shadows shine on walls and characters.",
			"One comparison per pixel and lamp. Strong normal maps can make it slower." },
	{ SUN_READS, "rendering/mathdot/speed/skip_unused_sun_shadow_reads", true, false, 1,
			"Sun shadow reads without weight are skipped.",
			"A shadowed DirectionalLight3D blends its splits and has no light size, or much of the view lies beyond its shadow distance.",
			"One comparison per pixel." },
	{ SUN_BLEND, "rendering/mathdot/soft_sun_shadow_blend", true, true, 0.1,
			"Soft sun shadows read one shadow map instead of two on most pixels, and are sharper near the camera.",
			"A shadowed DirectionalLight3D has a light size and blends its splits.",
			"Changes the picture a little. Check that no line shows where the shadow maps meet." },
	{ DECALS, "rendering/mathdot/speed/skip_invisible_decal_maps", true, false, 1,
			"Decals skip their normal and ORM textures where they are see-through.",
			"Many decals with normal or ORM textures overlap on the screen.",
			"One comparison per decal and pixel." },
	{ CLUSTER, "rendering/mathdot/speed/exact_cluster_range", true, false, 1,
			"Pixels visit fewer lights, decals and probes that don't reach them.",
			"More than 32 lamps, decals or reflection probes are in view at once.",
			"Practically nothing. No gain with fewer." },
	{ FOG_FILTER, "rendering/mathdot/speed/grouped_volumetric_fog_filter", true, false, 1,
			"The blur of volumetric fog needs a quarter of its texture reads.",
			"An environment uses volumetric fog, and its filter is on in the project.",
			"Some shared memory on the graphics card. Very small fog volumes might not gain." },
	{ MSAA_RESOLVE, "rendering/mathdot/speed/single_compare_msaa_resolve", true, false, 1,
			"Fewer comparisons when MSAA is combined with screen-space effects or bounced light.",
			"MSAA 4x or 8x together with SSAO, SSIL, SSR or SDFGI.",
			"Nothing. The gain is expected to be very small." },
	{ BONE_BOUNDS, "rendering/mathdot/rd_static_bone_bounds", true, false, 1,
			"The processor finds the bounds of animated characters with less work.",
			"Many characters are animated and only a few of their bones move, such as faces, hands or tails.",
			"A little memory per mesh. Saves processor time only." },
	{ SHEARED_OBJECTS, "rendering/mathdot/correct_sheared_objects", true, true, 1,
			"Objects whose axes aren't at right angles are lit from the right side.",
			"A turned object sits below a parent that is stretched in one direction.",
			"Changes the light on such objects only. Practically nothing." },
	{ REFLECTION_BLUR, "rendering/mathdot/even_reflection_blur", true, true, 1,
			"Rough screen-space reflections are blurred alike across and down, with less arithmetic.",
			"An environment uses SSR and has rough reflecting surfaces.",
			"Changes the edges of reflections a little." },
	{ SDFGI_DIRECTIONS, "rendering/global_illumination/sdfgi/mathdot_correct_directions", true, true, 1,
			"Bounced light (SDFGI) comes from the right directions.",
			"An environment uses SDFGI.",
			"Changes the picture. No extra time measured." },
	{ SDFGI_SKY, "rendering/global_illumination/sdfgi/mathdot_correct_sky_energy", true, true, 1,
			"Bounced light (SDFGI) takes the right amount of light from the sky.",
			"An environment uses SDFGI and reads light from the sky.",
			"Changes the picture. No extra time measured." },
	{ MULTIMESH_PAGES, "MathdotTerrain.spatial_pages()", false, false, 0,
			"Splits one large MultiMesh into nearby groups, so groups out of view aren't drawn.",
			"A MultiMesh with thousands of copies covers more ground than the camera sees.",
			"More separate draws." },
	{ LOOT_TABLE, "MathdotLootTable", false, false, 0,
			"Draws from a weighted table in the same time, however long it is.",
			"A table has hundreds of entries and is drawn from often. No gain with fewer than about 10.",
			"Changes which items a given seed gives." },
	{ SCHEDULE, "MathdotSchedule", false, false, 0,
			"Spreads repeated work, such as enemies thinking, evenly over frames.",
			"Many objects do the same work at the same moment and frames stutter.",
			"Each object's work starts a few frames earlier or later." },
	{ CROWD_FLOW, "MathdotCrowdFlow", false, false, 0,
			"One map of directions leads a whole crowd to its goals.",
			"Dozens or more characters walk to the same few places.",
			"The map is computed again when the ground or the goals change." },
};

struct Counts {
	int lamps = 0;
	int shadowed_lamps = 0;
	int soft_blended_suns = 0;
	int hard_blended_suns = 0;
	int contact_shadow_suns = 0;
	int decals = 0;
	int decals_with_maps = 0;
	int probes = 0;
	int skinned_meshes = 0;
	int big_multimeshes = 0;
	int sheared = 0;
	int ssil = 0;
	int ssr = 0;
	int screen_effects = 0;
	int volumetric_fog = 0;
	int sdfgi = 0;
	int sdfgi_with_sky = 0;
};

void count_environment(const Ref<Environment> &p_environment, HashSet<ObjectID> &r_seen, Counts &r_counts) {
	if (p_environment.is_null() || r_seen.has(p_environment->get_instance_id())) {
		return;
	}
	r_seen.insert(p_environment->get_instance_id());
	r_counts.ssil += p_environment->is_ssil_enabled();
	r_counts.ssr += p_environment->is_ssr_enabled();
	r_counts.volumetric_fog += p_environment->is_volumetric_fog_enabled();
	r_counts.sdfgi += p_environment->is_sdfgi_enabled();
	r_counts.sdfgi_with_sky += p_environment->is_sdfgi_enabled() && p_environment->is_sdfgi_reading_sky_light();
	r_counts.screen_effects += p_environment->is_ssao_enabled() || p_environment->is_ssil_enabled() || p_environment->is_ssr_enabled() || p_environment->is_sdfgi_enabled();
}

bool is_sheared(const Basis &p_basis) {
	const Vector3 x = p_basis.get_column(0).normalized();
	const Vector3 y = p_basis.get_column(1).normalized();
	const Vector3 z = p_basis.get_column(2).normalized();
	return MAX(Math::abs(x.dot(y)), MAX(Math::abs(y.dot(z)), Math::abs(z.dot(x)))) > 0.01;
}

void count_nodes(Node *p_root, Counts &r_counts) {
	HashSet<ObjectID> seen;
	LocalVector<Node *> open;
	open.push_back(p_root);
	while (!open.is_empty()) {
		Node *node = open[open.size() - 1];
		open.resize(open.size() - 1);
		for (int i = 0; i < node->get_child_count(true); i++) {
			open.push_back(node->get_child(i, true));
		}

		if (DirectionalLight3D *sun = Object::cast_to<DirectionalLight3D>(node)) {
			if (sun->has_shadow()) {
				if (sun->is_blend_splits_enabled() && sun->get_shadow_mode() != DirectionalLight3D::SHADOW_ORTHOGONAL) {
					const bool soft = sun->get_param(Light3D::PARAM_SIZE) > 0.0 && sun->get_param(Light3D::PARAM_SHADOW_BLUR) > 0.0;
					(soft ? r_counts.soft_blended_suns : r_counts.hard_blended_suns)++;
				}
				r_counts.contact_shadow_suns += sun->get_allow_contact_shadows();
			}
		} else if (Object::cast_to<OmniLight3D>(node) || Object::cast_to<SpotLight3D>(node)) {
			r_counts.lamps++;
			r_counts.shadowed_lamps += Object::cast_to<Light3D>(node)->has_shadow();
		} else if (Decal *decal = Object::cast_to<Decal>(node)) {
			r_counts.decals++;
			r_counts.decals_with_maps += decal->get_texture(Decal::TEXTURE_NORMAL).is_valid() || decal->get_texture(Decal::TEXTURE_ORM).is_valid();
		} else if (Object::cast_to<ReflectionProbe>(node)) {
			r_counts.probes++;
		} else if (MeshInstance3D *mesh_instance = Object::cast_to<MeshInstance3D>(node)) {
			r_counts.skinned_meshes += mesh_instance->get_skin().is_valid();
			r_counts.sheared += mesh_instance->is_inside_tree() && is_sheared(mesh_instance->get_global_basis());
		} else if (MultiMeshInstance3D *copies = Object::cast_to<MultiMeshInstance3D>(node)) {
			const Ref<MultiMesh> multimesh = copies->get_multimesh();
			r_counts.big_multimeshes += multimesh.is_valid() && multimesh->get_instance_count() >= 2000;
		} else if (WorldEnvironment *world_environment = Object::cast_to<WorldEnvironment>(node)) {
			count_environment(world_environment->get_environment(), seen, r_counts);
		} else if (Camera3D *camera = Object::cast_to<Camera3D>(node)) {
			count_environment(camera->get_environment(), seen, r_counts);
		}
	}
}

Dictionary describe(const Feature &p_feature) {
	Dictionary entry;
	entry["name"] = p_feature.name;
	entry["kind"] = p_feature.is_setting ? "setting" : "class";
	entry["changes_picture"] = p_feature.changes_picture;
	entry["effect"] = p_feature.effect;
	entry["fits_when"] = p_feature.fits_when;
	entry["cost"] = p_feature.cost;
	if (p_feature.is_setting) {
		const Variant current = ProjectSettings::get_singleton()->get_setting_with_override(p_feature.name);
		entry["current"] = current;
		entry["suggested"] = current.get_type() == Variant::FLOAT ? Variant(p_feature.suggested) : Variant(p_feature.suggested != 0.0);
	}
	return entry;
}

} // namespace

TypedArray<Dictionary> MathdotAdvisor::get_features() {
	TypedArray<Dictionary> result;
	for (const Feature &feature : FEATURES) {
		result.push_back(describe(feature));
	}
	return result;
}

TypedArray<Dictionary> MathdotAdvisor::scan(Node *p_root) {
	TypedArray<Dictionary> result;
	ERR_FAIL_NULL_V(p_root, result);

	Counts counts;
	count_nodes(p_root, counts);

	const ProjectSettings *settings = ProjectSettings::get_singleton();
	const bool forward_plus = String(settings->get_setting_with_override("rendering/renderer/rendering_method")) == "forward_plus";
	const bool contact_shadows = settings->get_setting_with_override("rendering/lights_and_shadows/contact_shadow/enabled");
	const bool fog_filter = int(settings->get_setting_with_override("rendering/environment/volumetric_fog/use_filter")) != 0;
	int msaa = settings->get_setting_with_override("rendering/anti_aliasing/quality/msaa_3d");
	if (p_root->is_inside_tree()) {
		msaa = p_root->get_viewport()->get_msaa_3d();
	}

	for (const Feature &feature : FEATURES) {
		bool fits = false;
		String found;
		switch (feature.id) {
			case SSIL_SAMPLES: {
				fits = counts.ssil > 0;
				found = vformat("%d environments with SSIL", counts.ssil);
			} break;
			case CONTACT_SHADOWS: {
				fits = contact_shadows && counts.contact_shadow_suns > 0;
				found = vformat("%d suns allow contact shadows, project setting %s", counts.contact_shadow_suns, contact_shadows ? "on" : "off");
			} break;
			case LAMPS: {
				fits = counts.shadowed_lamps > 0;
				found = vformat("%d of %d lamps with shadows", counts.shadowed_lamps, counts.lamps);
			} break;
			case SUN_READS: {
				fits = counts.hard_blended_suns > 0;
				found = vformat("%d suns without a light size blend their splits", counts.hard_blended_suns);
			} break;
			case SUN_BLEND: {
				fits = counts.soft_blended_suns > 0;
				found = vformat("%d suns with a light size blend their splits", counts.soft_blended_suns);
			} break;
			case DECALS: {
				fits = counts.decals_with_maps > 0;
				found = vformat("%d of %d decals with a normal or ORM texture", counts.decals_with_maps, counts.decals);
			} break;
			case CLUSTER: {
				fits = counts.lamps > 32 || counts.decals > 32 || counts.probes > 32;
				found = vformat("%d lamps, %d decals, %d reflection probes", counts.lamps, counts.decals, counts.probes);
			} break;
			case FOG_FILTER: {
				fits = fog_filter && counts.volumetric_fog > 0;
				found = vformat("%d environments with volumetric fog, filter %s", counts.volumetric_fog, fog_filter ? "on" : "off");
			} break;
			case MSAA_RESOLVE: {
				fits = msaa >= Viewport::MSAA_4X && counts.screen_effects > 0;
				found = vformat("%d environments with such effects, MSAA %dx", counts.screen_effects, 1 << msaa);
			} break;
			case BONE_BOUNDS: {
				fits = counts.skinned_meshes > 0;
				found = vformat("%d skinned meshes", counts.skinned_meshes);
			} break;
			case SHEARED_OBJECTS: {
				fits = counts.sheared > 0;
				found = vformat("%d meshes whose axes aren't at right angles", counts.sheared);
			} break;
			case REFLECTION_BLUR: {
				fits = counts.ssr > 0;
				found = vformat("%d environments with SSR", counts.ssr);
			} break;
			case SDFGI_DIRECTIONS: {
				fits = counts.sdfgi > 0;
				found = vformat("%d environments with SDFGI", counts.sdfgi);
			} break;
			case SDFGI_SKY: {
				fits = counts.sdfgi_with_sky > 0;
				found = vformat("%d environments with SDFGI that reads the sky", counts.sdfgi_with_sky);
			} break;
			case MULTIMESH_PAGES: {
				fits = counts.big_multimeshes > 0;
				found = vformat("%d MultiMeshes with 2,000 copies or more", counts.big_multimeshes);
			} break;
			default: {
				// Depends on what the scripts do, which can't be seen in the nodes.
				continue;
			}
		}
		if (feature.is_setting && !forward_plus) {
			fits = false;
			found += ", but the project doesn't use Forward+";
		}

		Dictionary entry = describe(feature);
		entry["fits"] = fits;
		entry["found"] = found;
		result.push_back(entry);
	}
	return result;
}

void MathdotAdvisor::_bind_methods() {
	ClassDB::bind_static_method("MathdotAdvisor", D_METHOD("get_features"), &MathdotAdvisor::get_features);
	ClassDB::bind_static_method("MathdotAdvisor", D_METHOD("scan", "root"), &MathdotAdvisor::scan);
}
