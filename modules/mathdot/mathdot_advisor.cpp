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

#include "mathdot_stained_glass.h"

#include "core/config/project_settings.h"
#include "core/object/class_db.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/decal.h"
#include "scene/3d/gpu_particles_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/3d/reflection_probe.h"
#include "scene/3d/world_environment.h"
#include "scene/main/node.h"
#include "scene/main/viewport.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/material.h"

namespace {

enum FeatureId {
	SSIL_SAMPLES,
	LAMPS,
	SUN_READS,
	SUN_BLEND,
	DECALS,
	CLUSTER,
	BONE_BOUNDS,
	SHEARED_OBJECTS,
	REFLECTION_BLUR,
	SDFGI_DIRECTIONS,
	SDFGI_SKY,
	DETAILED_BOUNCE,
	MULTIMESH_PAGES,
	LOOT_TABLE,
	SCHEDULE,
	CROWD_FLOW,
	BENT_NORMALS,
	COLOR_LUT,
	TAA_OFFSCREEN,
	CUTOUT_COVERAGE,
	CUTOUT_AREA,
	PRIMITIVE_NORMALS,
	SHADER_TILING,
	SHADER_HEIGHT_BLEND,
	SHADER_TRIPLANAR,
	SHADER_GRASS,
	SHADER_SHEEN,
	SHADER_WET,
	SHADER_FILM,
	SHADER_LEAF,
	SHADER_RELIEF,
	SHADER_EYE,
	TREE_SWAY,
	STAINED_GLASS,
	FOG_PROJECTORS,
	AREA_PICTURES,
	LIVING_CLOTHING,
	FLESH,
	ANISOTROPY_FLOW,
	CLEARCOAT_PROBES,
	LAMP_SIZE_REFLECTIONS,
	DECAL_MIPMAPS,
	FINAL_PICTURE,
	HALF_SIZE_EFFECTS,
	AREA_LIGHT_ANGLES,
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
			"Screen-space indirect light skips texture reads for samples that add no light. On by default: 9 percent less in a test scene, 1.5 percent in a real game.",
			"An environment uses SSIL. Best with smooth walls and floors.",
			"One comparison per sample. Dense foliage might not gain." },
	{ LAMPS, "rendering/mathdot/speed/skip_lamps_facing_away", true, false, 1,
			"Lamps are skipped on surfaces that face away from them, with their shadow. 3 to 4 percent less in a test scene, nothing in a real game with 44 lamps.",
			"Omni or spot lights with shadows shine on walls and characters.",
			"One comparison per pixel and lamp. Strong normal maps can make it slower." },
	{ SUN_READS, "rendering/mathdot/speed/skip_unused_sun_shadow_reads", true, false, 1,
			"Sun shadow reads without weight are skipped. On by default: nearly 2 percent less in a test scene.",
			"A shadowed DirectionalLight3D blends its splits and has no light size, or much of the view lies beyond its shadow distance.",
			"One comparison per pixel." },
	{ SUN_BLEND, "rendering/mathdot/soft_sun_shadow_blend", true, true, 0.1,
			"Soft sun shadows read one shadow map instead of two on most pixels, and are sharper near the camera. 9 to 12 percent less in a test scene, 3 percent in a real game.",
			"A shadowed DirectionalLight3D has a light size and blends its splits.",
			"Changes the picture a little. Check that no line shows where the shadow maps meet." },
	{ DECALS, "rendering/mathdot/speed/skip_invisible_decal_maps", true, false, 1,
			"Decals skip their normal and ORM textures where they are see-through. Half a percent less in a scene full of decals.",
			"Many decals with normal or ORM textures overlap on the screen.",
			"One comparison per decal and pixel." },
	{ CLUSTER, "rendering/mathdot/speed/exact_cluster_range", true, false, 1,
			"Pixels visit fewer lights, decals and probes that don't reach them. The measured gain is within the noise.",
			"More than 32 lamps, decals or reflection probes are in view at once.",
			"Practically nothing. No gain with fewer." },
	{ FINAL_PICTURE, "rendering/mathdot/final_picture/look", true, true, 1,
			"One finished look in place of tone curve, glow and auto exposure. 1 is Film: dark rooms and bright windows both stay visible. 2 is Painted: toon colors stay as painted.",
			"Rooms are too dark, windows are plain white, or painted colors come out grey. Better set for each level: Environment, group Mathdot Look.",
			"3 to 6 percent of the frame in a real game at 1080p, 3 to 4 percent at 4K. Levels need their exposure, contrast and saturation set again." },
	{ HALF_SIZE_EFFECTS, "rendering/mathdot/half_size_effects/mode", true, true, 1,
			"Smoke, fire and spells are drawn at half size and put back with clean edges, so a quarter of their pixels are worked out. 1 does so only while they cover much of the screen, 2 always.",
			"Fights fill the screen with layers of smoke and magic, and the graphics card is the limit. Easy to offer to players as \"Reduced spell effects in heavy combat\".",
			"Effects get a little softer. Not timed on a graphics card yet. Sparks and other particles that look small stay sharp; GeometryInstance3D.mathdot_effect_resolution overrules that." },
	{ BENT_NORMALS, "rendering/mathdot/exact_bent_normal_occlusion", true, true, 1,
			"Reflections in creases darken by the exact amount instead of an estimate.",
			"Materials use bent normal maps, for example on armor, skin and carved walls.",
			"Changes such reflections by up to 15 percent. About the same work." },
	{ COLOR_LUT, "rendering/mathdot/exact_color_lut", true, true, 1,
			"Color grading reads its table at the right place, so a neutral table changes nothing.",
			"An environment uses a color correction texture. Matters most with 3D tables of 17 or 33 steps.",
			"Changes the picture a little: today's darkest and brightest tones are cut off. A look that was tuned with that needs another check." },
	{ TAA_OFFSCREEN, "rendering/mathdot/taa_reset_offscreen", true, true, 1,
			"TAA leaves no ghosts at the edge of the screen when the camera turns.",
			"The project or a viewport uses TAA.",
			"The newest pixels at the edge aren't smoothed for one frame. Nothing else." },
	{ CUTOUT_COVERAGE, "rendering/mathdot/correct_cutout_coverage", true, true, 1,
			"Leaves and fences keep the right thickness far away.",
			"Textures are imported with Preserve Alpha Test Coverage, for leaves, grass or fences with alpha scissor.",
			"Nothing in the game. Import those textures again after switching it on." },
	{ CUTOUT_AREA, "rendering/mathdot/match_filtered_cutout_area", true, true, 1,
			"Leaves, grass and fences keep their visible area far away, more exactly than with correct_cutout_coverage, which it replaces.",
			"Textures are imported with Preserve Alpha Test Coverage, for leaves, grass or fences with alpha scissor.",
			"Nothing in the game. Import those textures again after switching it on. The very smallest mipmaps can still be all or nothing." },
	{ PRIMITIVE_NORMALS, "rendering/mathdot/correct_primitive_normals", true, true, 1,
			"Half spheres get a sharp edge at the bottom, and tapered trails are lit by their real shape.",
			"SphereMesh is used as a hemisphere, or TubeTrailMesh has a curve.",
			"One more ring of vertices for half spheres." },
	{ ANISOTROPY_FLOW, "rendering/mathdot/correct_anisotropy_flow", true, true, 1,
			"Brushed metal and hair follow their flow map with negative anisotropy too, and a flow map without a direction doesn't break the light.",
			"Materials combine anisotropy with a flow map.",
			"Changes such highlights only. Nothing." },
	{ CLEARCOAT_PROBES, "rendering/mathdot/correct_clearcoat_probes", true, true, 1,
			"Clearcoat reflects the room through reflection probes where the environment has no sky.",
			"Indoor scenes with reflection probes and materials with clearcoat, and an environment without sky reflections.",
			"Practically nothing." },
	{ LAMP_SIZE_REFLECTIONS, "rendering/mathdot/correct_lamp_size_reflections", true, true, 1,
			"Lamps with a size are mirrored in polished floors as big and as bright as a real glowing ball. Godot draws them twice as wide and far too bright.",
			"Omni or spot lights have a light_size and shine on polished stone, metal or wet ground.",
			"Dims such reflections: lamps that were tuned with the old ones need another look. A few more operations per pixel and lamp with a size." },
	{ AREA_LIGHT_ANGLES, "rendering/mathdot/correct_area_light_angles", true, true, 1,
			"Reflections of area lights sit where they belong and have the right width. Godot reads its table at an angle up to 4 degrees off.",
			"AreaLight3D shines on polished floors, metal or wet ground.",
			"Changes such reflections a little. A square root instead of an arc cosine." },
	{ DECAL_MIPMAPS, "rendering/mathdot/correct_decal_mipmaps", true, true, 1,
			"Decals and lamp pictures keep their brightness far away.",
			"Decals or light projectors with fine, high-contrast pictures are seen from afar.",
			"A few more copies whenever the set of decal textures changes. Nothing per frame." },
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
	{ DETAILED_BOUNCE, "rendering/global_illumination/gi/mathdot_detailed_bounce", true, true, 1,
			"Bounced light with detail: dark corners, colors on what is next to them, the right brightness deep inside rooms. 1 looks nearly like 2 and 3.",
			"An environment uses SDFGI and the renderer is Forward+. Best with rooms, courtyards and lamps.",
			"Turn SSAO and SSIL off and set the environment's SDFGI bounce feedback to 1. Setting 1 then took 0.4 to 0.5 ms less than SDFGI with both at 1080p on Direct3D 12, and about the same on Vulkan. Restart after a change." },
	{ SHADER_TILING, "MathdotShaders.get_include(\"random_tiling\")", false, true, 0,
			"Hides the repeats of a tiled texture, and keeps its contrast.",
			"Ground, rock, sand, moss, plaster or leather covers a large area. Not for bricks, planks, patterns or writing.",
			"Four texture reads instead of one, for each texture." },
	{ SHADER_HEIGHT_BLEND, "MathdotShaders.get_include(\"height_blend\")", false, true, 0,
			"Blends two ground materials by their height, with bumps along the border.",
			"Sand, snow, moss or mud lies on stone or dirt, and both materials have a height texture.",
			"The reads of both materials and a little arithmetic." },
	{ SHADER_TRIPLANAR, "MathdotShaders.get_include(\"triplanar_normal\")", false, true, 0,
			"Puts a normal map on objects without UVs, with the bumps facing the right way on slanted sides.",
			"Rocks, cliffs and caves use a triplanar material and their bumps are strong.",
			"Three texture reads, as in StandardMaterial3D, and a little more arithmetic." },
	{ SHADER_GRASS, "MathdotShaders.get_include(\"bending_grass\")", false, true, 0,
			"Bends grass and reeds in the wind without stretching them, and lights them to match.",
			"Grass, reeds, stalks or ribbons that stand on their own and have 4 or more segments.",
			"Four sine and cosine pairs per vertex." },
	{ SHADER_SHEEN, "MathdotShaders.get_include(\"cloth_sheen\")", false, true, 0,
			"Adds the soft bright edge of velvet, wool and other fuzzy cloth.",
			"Robes, curtains, carpets and cushions seen up close.",
			"A light() function, so the material can't use the engine's own light model as well." },
	{ SHADER_WET, "MathdotShaders.get_include(\"wet_ground\")", false, true, 0,
			"Makes ground wet: it darkens as real wet stone does, and puddles fill its low places.",
			"Rain, shores, cellars and caves, on ground with a height texture. One number raises or dries the water.",
			"A little arithmetic, and one height texture read if the material has none yet. 9 percent more in a test scene filled with it." },
	{ SHADER_FILM, "MathdotShaders.get_include(\"thin_film\")", false, true, 0,
			"The shifting colors of soap bubbles, oil on water, beetle shells and heated steel.",
			"Bubbles, oil puddles, shells, tempered blades, pearls or magic crystals.",
			"Nine cosines and exponentials of three numbers. No texture." },
	{ SHADER_LEAF, "MathdotShaders.get_include(\"backlit_leaf\")", false, true, 0,
			"Leaves, petals, paper and sails glow when the light is behind them, by the right amount.",
			"Foliage, banners, paper lamps and tents with thin surfaces. BACKLIGHT glows the same from every angle; this doesn't.",
			"A light() function, so the material can't use the engine's own light model as well." },
	{ SHADER_RELIEF, "MathdotShaders.get_include(\"deep_relief\")", false, true, 0,
			"Gives flat walls and floors real depth from a height texture, without steps or missed edges. Shadows can bend over it.",
			"Brick, carvings, cobbles and scales seen up close at a slant.",
			"Two texel reads per texel that the view passes, up to 48. It doubled the time of a test scene filled with it. Use it near the camera only." },
	{ SHADER_EYE, "MathdotShaders.get_include(\"eye_iris\")", false, true, 0,
			"Eyes whose iris lies behind a clear, bent front, so it stays deep and alive from the side.",
			"Characters whose faces fill a good part of the screen.",
			"A little arithmetic. No extra texture read." },
	{ TREE_SWAY, "MathdotTreeSway", false, true, 0,
			"Trees sway in the wind by their own natural vibrations: the trunk slowly, twigs fast, and a gust rings out.",
			"Trees near the camera whose branches are known, for example from a tree generator or a skeleton. Far away, a simple wind shader looks the same.",
			"A few microseconds of processor time per tree and frame, and four texel reads per vertex with the shader piece \"swaying_tree\"." },
	{ STAINED_GLASS, "MathdotStainedGlass", false, true, 0,
			"Sunlight takes on the colors of a window and throws its picture on the floor, in the right place and size.",
			"The sun shines through stained glass, a painted screen or a patterned grille into a room.",
			"One spot light with a shadow for a whole row of equal windows, however many. Its shadow map is drawn again while the sun moves. The soft light of the sky (follow_daylight) adds one area light." },
	{ FOG_PROJECTORS, "rendering/mathdot/projectors_in_volumetric_fog", true, true, 1,
			"Spot lights color the haze with the picture they project. Godot leaves the haze white.",
			"Volumetric fog is on, and stained glass or a spot light with a projector shines through it.",
			"One texture read for each cell of the fog that such a light reaches." },
	{ AREA_PICTURES, "rendering/mathdot/correct_area_light_pictures", true, true, 1,
			"Area lights with a picture give as much light, and in the right average color, as the picture has. Godot makes pictures with dark parts two to three times too dim.",
			"An AreaLight3D has a texture, or a MathdotStainedGlass follows the daylight. Lights that were made brighter by hand have to be turned down.",
			"Nothing while the game runs, only when a picture is added." },
	{ LIVING_CLOTHING, "MathdotLivingClothing3D", false, true, 0,
			"Clothes that live: leaves and flowers grow, wither and regrow on them, turn to the sun and sway. Leaves that are modeled into the clothes can do it too. Bark can grow where a strike is about to land.",
			"A few characters near the camera wear plants or wooden armor.",
			"Grown plants: about 0.4 ms on a graphics card and 0.7 ms on the processor for one character with 2,400 leaves. Modeled leaves: 0.1 ms on the processor." },
	{ FLESH, "MathdotFlesh3D", false, true, 0,
			"Bodies of flesh instead of plastic: arms, thighs, belly and cheeks wobble after a sudden movement, sag, and give way where they are touched.",
			"Characters seen up close in talks and cutscenes. Not for robots, armor or skeletons, and not worth it for a view from far above.",
			"About 0.1 ms on a Radeon RX 9060 XT for one body with the usual cage, several times that with fine cells at a touch, and about 0.1 ms of processor time per body. Nothing out of sight or beyond a set distance. A cell_size of 0.05 needs about a tenth." },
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
	int decals = 0;
	int decals_with_maps = 0;
	int probes = 0;
	int skinned_meshes = 0;
	int big_multimeshes = 0;
	int sheared = 0;
	int ssil = 0;
	int ssr = 0;
	int sdfgi = 0;
	int sdfgi_with_sky = 0;
	int color_tables = 0;
	int bent_normals = 0;
	int cutouts = 0;
	int triplanar_bumps = 0;
	int odd_primitives = 0;
	int flow_materials = 0;
	int clearcoats = 0;
	int skyless = 0;
	int projectors = 0;
	int sized_lamps = 0;
	int particle_systems = 0;
	int spot_projectors = 0;
	int stained_glass = 0;
	int area_pictures = 0;
	int volumetric_fog = 0;
	int area_lights = 0;
};

void count_environment(const Ref<Environment> &p_environment, HashSet<ObjectID> &r_seen, Counts &r_counts) {
	if (p_environment.is_null() || r_seen.has(p_environment->get_instance_id())) {
		return;
	}
	r_seen.insert(p_environment->get_instance_id());
	r_counts.volumetric_fog += p_environment->is_volumetric_fog_enabled();
	r_counts.ssil += p_environment->is_ssil_enabled();
	const Environment::ReflectionSource reflections = p_environment->get_reflection_source();
	const bool sky = reflections == Environment::REFLECTION_SOURCE_SKY || (reflections == Environment::REFLECTION_SOURCE_BG && p_environment->get_background() == Environment::BG_SKY);
	r_counts.skyless += !sky;
	r_counts.ssr += p_environment->is_ssr_enabled();
	r_counts.sdfgi += p_environment->is_sdfgi_enabled();
	r_counts.sdfgi_with_sky += p_environment->is_sdfgi_enabled() && p_environment->is_sdfgi_reading_sky_light();
	r_counts.color_tables += p_environment->is_adjustment_enabled() && p_environment->get_adjustment_color_correction().is_valid();
}

void count_material(const Ref<Material> &p_material, HashSet<ObjectID> &r_seen, Counts &r_counts) {
	const Ref<BaseMaterial3D> material = p_material;
	if (material.is_null() || r_seen.has(material->get_instance_id())) {
		return;
	}
	r_seen.insert(material->get_instance_id());
	r_counts.bent_normals += material->get_feature(BaseMaterial3D::FEATURE_BENT_NORMAL_MAPPING) && material->get_texture(BaseMaterial3D::TEXTURE_BENT_NORMAL).is_valid();
	r_counts.flow_materials += material->get_feature(BaseMaterial3D::FEATURE_ANISOTROPY) && material->get_texture(BaseMaterial3D::TEXTURE_FLOWMAP).is_valid();
	r_counts.clearcoats += material->get_feature(BaseMaterial3D::FEATURE_CLEARCOAT);
	r_counts.cutouts += material->get_transparency() == BaseMaterial3D::TRANSPARENCY_ALPHA_SCISSOR;
	r_counts.triplanar_bumps += material->get_flag(BaseMaterial3D::FLAG_UV1_USE_TRIPLANAR) && material->get_feature(BaseMaterial3D::FEATURE_NORMAL_MAPPING);
}

void count_primitive(const Ref<Mesh> &p_mesh, HashSet<ObjectID> &r_seen, Counts &r_counts) {
	const Ref<SphereMesh> sphere = p_mesh;
	const Ref<TubeTrailMesh> tube = p_mesh;
	if ((sphere.is_null() || !sphere->get_is_hemisphere()) && (tube.is_null() || tube->get_curve().is_null())) {
		return;
	}
	if (!r_seen.has(p_mesh->get_instance_id())) {
		r_seen.insert(p_mesh->get_instance_id());
		r_counts.odd_primitives++;
	}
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
			}
		} else if (AreaLight3D *area = Object::cast_to<AreaLight3D>(node)) {
			r_counts.area_lights++;
			r_counts.area_pictures += area->get_area_texture().is_valid();
		} else if (Object::cast_to<OmniLight3D>(node) || Object::cast_to<SpotLight3D>(node)) {
			r_counts.lamps++;
			r_counts.spot_projectors += Object::cast_to<SpotLight3D>(node) && Object::cast_to<Light3D>(node)->has_shadow() && Object::cast_to<Light3D>(node)->get_projector().is_valid();
			r_counts.projectors += Object::cast_to<Light3D>(node)->get_projector().is_valid();
			r_counts.shadowed_lamps += Object::cast_to<Light3D>(node)->has_shadow();
			r_counts.sized_lamps += Object::cast_to<Light3D>(node)->get_param(Light3D::PARAM_SIZE) > 0.0 && Object::cast_to<Light3D>(node)->get_param(Light3D::PARAM_SPECULAR) > 0.0;
		} else if (Decal *decal = Object::cast_to<Decal>(node)) {
			r_counts.decals++;
			r_counts.decals_with_maps += decal->get_texture(Decal::TEXTURE_NORMAL).is_valid() || decal->get_texture(Decal::TEXTURE_ORM).is_valid();
		} else if (Object::cast_to<MathdotStainedGlass>(node)) {
			r_counts.stained_glass++;
			r_counts.area_pictures += Object::cast_to<MathdotStainedGlass>(node)->is_following_daylight();
		} else if (Object::cast_to<ReflectionProbe>(node)) {
			r_counts.probes++;
		} else if (MeshInstance3D *mesh_instance = Object::cast_to<MeshInstance3D>(node)) {
			r_counts.skinned_meshes += mesh_instance->get_skin().is_valid();
			r_counts.sheared += mesh_instance->is_inside_tree() && is_sheared(mesh_instance->get_global_basis());
			for (int i = 0; i < mesh_instance->get_surface_override_material_count(); i++) {
				count_material(mesh_instance->get_active_material(i), seen, r_counts);
			}
			count_primitive(mesh_instance->get_mesh(), seen, r_counts);
		} else if (GPUParticles3D *particles = Object::cast_to<GPUParticles3D>(node)) {
			r_counts.particle_systems++;
			for (int i = 0; i < particles->get_draw_passes(); i++) {
				count_primitive(particles->get_draw_pass_mesh(i), seen, r_counts);
			}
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
		switch (current.get_type()) {
			case Variant::FLOAT:
				entry["suggested"] = p_feature.suggested;
				break;
			case Variant::INT:
				entry["suggested"] = int(p_feature.suggested);
				break;
			default:
				entry["suggested"] = p_feature.suggested != 0.0;
		}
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
	const String rendering_method = settings->get_setting_with_override("rendering/renderer/rendering_method");
	const bool forward_plus = rendering_method == "forward_plus";
	bool taa = settings->get_setting_with_override("rendering/anti_aliasing/quality/use_taa");
	if (p_root->is_inside_tree()) {
		taa = p_root->get_viewport()->is_using_taa();
	}

	for (const Feature &feature : FEATURES) {
		bool fits = false;
		String found;
		switch (feature.id) {
			case HALF_SIZE_EFFECTS: {
				fits = counts.particle_systems >= 4;
				found = vformat("%d particle systems", counts.particle_systems);
			} break;
			case SSIL_SAMPLES: {
				fits = counts.ssil > 0;
				found = vformat("%d environments with SSIL", counts.ssil);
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
			case BENT_NORMALS: {
				fits = counts.bent_normals > 0;
				found = vformat("%d materials with a bent normal map", counts.bent_normals);
			} break;
			case COLOR_LUT: {
				fits = counts.color_tables > 0;
				found = vformat("%d environments with a color correction texture", counts.color_tables);
			} break;
			case TAA_OFFSCREEN: {
				fits = taa;
				found = vformat("TAA is %s", taa ? "on" : "off");
			} break;
			case CUTOUT_COVERAGE: {
				fits = counts.cutouts > 0;
				found = vformat("%d materials with alpha scissor. Check how their textures are imported", counts.cutouts);
			} break;
			case CUTOUT_AREA: {
				fits = counts.cutouts > 0;
				found = vformat("%d materials with alpha scissor. Check how their textures are imported", counts.cutouts);
			} break;
			case PRIMITIVE_NORMALS: {
				fits = counts.odd_primitives > 0;
				found = vformat("%d such meshes", counts.odd_primitives);
			} break;
			case ANISOTROPY_FLOW: {
				fits = counts.flow_materials > 0;
				found = vformat("%d materials with anisotropy and a flow map", counts.flow_materials);
			} break;
			case CLEARCOAT_PROBES: {
				fits = counts.clearcoats > 0 && counts.probes > 0 && counts.skyless > 0;
				found = vformat("%d materials with clearcoat, %d reflection probes, %d environments without sky reflections", counts.clearcoats, counts.probes, counts.skyless);
			} break;
			case LAMP_SIZE_REFLECTIONS: {
				fits = counts.sized_lamps > 0;
				found = vformat("%d lamps with a size", counts.sized_lamps);
			} break;
			case AREA_LIGHT_ANGLES: {
				fits = counts.area_lights > 0;
				found = vformat("%d area lights", counts.area_lights);
			} break;
			case DECAL_MIPMAPS: {
				fits = counts.decals > 0 || counts.projectors > 0;
				found = vformat("%d decals, %d lamps with a picture", counts.decals, counts.projectors);
			} break;
			case AREA_PICTURES: {
				fits = counts.area_pictures > 0;
				found = vformat("%d area lights with a picture", counts.area_pictures);
			} break;
			case FOG_PROJECTORS: {
				fits = counts.volumetric_fog > 0 && counts.stained_glass + counts.spot_projectors > 0;
				found = vformat("%d environments with volumetric fog, %d MathdotStainedGlass, %d spot lights with a picture and a shadow", counts.volumetric_fog, counts.stained_glass, counts.spot_projectors);
			} break;
			case SHADER_TRIPLANAR: {
				fits = counts.triplanar_bumps > 0;
				found = vformat("%d triplanar materials with a normal map", counts.triplanar_bumps);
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
			case DETAILED_BOUNCE: {
				fits = counts.sdfgi > 0;
				found = vformat("%d environments with SDFGI", counts.sdfgi);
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
		const bool any_renderer = feature.id == CUTOUT_COVERAGE || feature.id == CUTOUT_AREA || feature.id == PRIMITIVE_NORMALS || ((feature.id == COLOR_LUT || feature.id == DECAL_MIPMAPS) && rendering_method == "mobile");
		if (feature.is_setting && !forward_plus && !any_renderer) {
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
