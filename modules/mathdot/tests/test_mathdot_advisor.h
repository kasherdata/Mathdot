/**************************************************************************/
/*  test_mathdot_advisor.h                                                */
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

#include "../mathdot_advisor.h"
#include "../mathdot_stained_glass.h"

#include "core/config/project_settings.h"
#include "scene/3d/gpu_particles_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/node_3d.h"
#include "scene/3d/world_environment.h"
#include "tests/test_macros.h"

namespace TestMathdotAdvisor {

static bool fits(const TypedArray<Dictionary> &p_result, const String &p_name) {
	for (int i = 0; i < p_result.size(); i++) {
		const Dictionary entry = p_result[i];
		if (String(entry["name"]) == p_name) {
			return entry["fits"];
		}
	}
	FAIL("The scan has no entry for ", p_name);
	return false;
}

TEST_CASE("[Mathdot][Advisor] Every setting it names exists, and none that changes the picture starts on") {
	const TypedArray<Dictionary> features = MathdotAdvisor::get_features();
	CHECK(features.size() > 10);
	for (int i = 0; i < features.size(); i++) {
		const Dictionary entry = features[i];
		CHECK_FALSE(String(entry["effect"]).is_empty());
		CHECK_FALSE(String(entry["fits_when"]).is_empty());
		CHECK_FALSE(String(entry["cost"]).is_empty());
		if (String(entry["kind"]) == "setting") {
			CHECK_MESSAGE(ProjectSettings::get_singleton()->has_setting(entry["name"]), String(entry["name"]));
			if (entry["changes_picture"]) {
				CHECK_MESSAGE(entry["current"] != entry["suggested"], String(entry["name"]));
			}
		}
	}
}

TEST_CASE("[SceneTree][Mathdot][Advisor] Finds the conditions of a scene") {
	const String method = "rendering/renderer/rendering_method";
	const Variant method_before = ProjectSettings::get_singleton()->get_setting(method);
	ProjectSettings::get_singleton()->set_setting(method, "forward_plus");

	Node3D *root = memnew(Node3D);
	const String ssil = "rendering/mathdot/speed/skip_empty_ssil_samples";
	const String lamps = "rendering/mathdot/speed/skip_lamps_facing_away";
	const String cluster = "rendering/mathdot/speed/exact_cluster_range";
	const String soft_sun = "rendering/mathdot/soft_sun_shadow_blend";
	const String hard_sun = "rendering/mathdot/speed/skip_unused_sun_shadow_reads";

	TypedArray<Dictionary> result = MathdotAdvisor::scan(root);
	CHECK_FALSE(fits(result, ssil));
	CHECK_FALSE(fits(result, lamps));
	CHECK_FALSE(fits(result, cluster));
	CHECK_FALSE(fits(result, soft_sun));

	WorldEnvironment *world = memnew(WorldEnvironment);
	Ref<Environment> environment;
	environment.instantiate();
	environment->set_ssil_enabled(true);
	world->set_environment(environment);
	root->add_child(world);
	OmniLight3D *lamp = memnew(OmniLight3D);
	root->add_child(lamp);
	DirectionalLight3D *sun = memnew(DirectionalLight3D);
	sun->set_shadow(true);
	sun->set_blend_splits(true);
	root->add_child(sun);

	result = MathdotAdvisor::scan(root);
	CHECK(fits(result, ssil));
	CHECK_FALSE(fits(result, lamps)); // No shadow yet.
	CHECK(fits(result, hard_sun));
	CHECK_FALSE(fits(result, soft_sun));

	const String half_size = "rendering/mathdot/half_size_effects/mode";
	CHECK_FALSE(fits(result, half_size));
	for (int i = 0; i < 4; i++) {
		root->add_child(memnew(GPUParticles3D));
	}

	const String fog = "rendering/mathdot/projectors_in_volumetric_fog";
	environment->set_volumetric_fog_enabled(true);
	CHECK_FALSE(fits(MathdotAdvisor::scan(root), fog));
	const String pictures = "rendering/mathdot/correct_area_light_pictures";
	MathdotStainedGlass *glass = memnew(MathdotStainedGlass);
	root->add_child(glass);
	CHECK(fits(MathdotAdvisor::scan(root), fog));
	CHECK_FALSE(fits(MathdotAdvisor::scan(root), pictures));
	glass->set_follow_daylight(true);
	CHECK(fits(MathdotAdvisor::scan(root), pictures));

	lamp->set_shadow(true);
	sun->set_param(Light3D::PARAM_SIZE, 0.5);
	for (int i = 0; i < 32; i++) {
		root->add_child(memnew(OmniLight3D));
	}
	result = MathdotAdvisor::scan(root);
	CHECK(fits(result, lamps));
	CHECK(fits(result, cluster));
	CHECK(fits(result, half_size));
	CHECK(fits(result, soft_sun));
	CHECK_FALSE(fits(result, hard_sun));

	const String lamp_size = "rendering/mathdot/correct_lamp_size_reflections";
	CHECK_FALSE(fits(result, lamp_size));
	lamp->set_param(Light3D::PARAM_SIZE, 0.1);
	CHECK(fits(MathdotAdvisor::scan(root), lamp_size));

	ProjectSettings::get_singleton()->set_setting(method, "mobile");
	CHECK_FALSE(fits(MathdotAdvisor::scan(root), ssil));

	ProjectSettings::get_singleton()->set_setting(method, "forward_plus");
	const String area = "rendering/mathdot/correct_area_light_angles";
	CHECK_FALSE(fits(MathdotAdvisor::scan(root), area));
	root->add_child(memnew(AreaLight3D));
	CHECK(fits(MathdotAdvisor::scan(root), area));

	ProjectSettings::get_singleton()->set_setting(method, method_before);
	memdelete(root);
}

} // namespace TestMathdotAdvisor
