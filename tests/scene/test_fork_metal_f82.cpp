/**************************************************************************/
/*  test_fork_metal_f82.cpp                                               */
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

#include "tests/test_macros.h"

TEST_FORCE_LINK(test_fork_metal_f82)

#ifndef _3D_DISABLED

#include "core/io/resource_loader.h"
#include "core/io/resource_saver.h"
#include "scene/resources/material.h"
#include "servers/rendering/rendering_server.h"
#include "servers/rendering/shader_compiler.h"
#include "tests/test_utils.h"

namespace TestMetalF82 {

static bool has_edge_parameter(const Ref<BaseMaterial3D> &p_material) {
	List<PropertyInfo> parameters;
	RenderingServer::get_singleton()->get_shader_parameter_list(p_material->get_shader_rid(), &parameters);
	for (const PropertyInfo &property : parameters) {
		if (property.name == "metallic_f82_color") {
			return true;
		}
	}
	return false;
}

TEST_CASE("[SceneTree][Fork][MetalF82] Default-off shader key and opt-in uniform are distinct") {
	Ref<StandardMaterial3D> legacy;
	legacy.instantiate();
	Ref<StandardMaterial3D> candidate;
	candidate.instantiate();
	CHECK_FALSE(candidate->get_flag(BaseMaterial3D::FLAG_METAL_F82));
	REQUIRE(legacy->get_shader_rid().is_valid());
	CHECK(legacy->get_shader_rid() == candidate->get_shader_rid());
	CHECK_FALSE(has_edge_parameter(legacy));
	candidate->set_metallic_f82_color(Color(0.1, 0.3, 0.5, 0.2));
	CHECK(candidate->get_metallic_f82_color().is_equal_approx(Color(0.1, 0.3, 0.5, 1.0)));
	CHECK(candidate->get_shader_rid() == legacy->get_shader_rid());
	candidate->set_flag(BaseMaterial3D::FLAG_METAL_F82, true);
	CHECK(candidate->get_shader_rid() != legacy->get_shader_rid());
	CHECK(has_edge_parameter(candidate));
	const RID enabled = candidate->get_shader_rid();
	candidate->set_metallic_f82_color(Color(0.2, 0.4, 0.6, 1.0));
	CHECK(candidate->get_shader_rid() == enabled);
	candidate->set_flag(BaseMaterial3D::FLAG_METAL_F82, false);
	CHECK(candidate->get_shader_rid() == legacy->get_shader_rid());
	CHECK_FALSE(has_edge_parameter(candidate));
	// Existing unsupported material modes should not emit the new builtin.
	candidate->set_flag(BaseMaterial3D::FLAG_METAL_F82, true);
	candidate->set_feature(BaseMaterial3D::FEATURE_CLEARCOAT, true);
	CHECK_FALSE(has_edge_parameter(candidate));
	candidate->set_feature(BaseMaterial3D::FEATURE_CLEARCOAT, false);
	candidate->set_specular_mode(BaseMaterial3D::SPECULAR_TOON);
	CHECK_FALSE(has_edge_parameter(candidate));
	candidate->set_specular_mode(BaseMaterial3D::SPECULAR_SCHLICK_GGX);
	candidate->set_shading_mode(BaseMaterial3D::SHADING_MODE_PER_VERTEX);
	CHECK_FALSE(has_edge_parameter(candidate));
}

TEST_CASE("[SceneTree][Fork][MetalF82] Standard and ORM material settings survive resource round trip") {
	for (bool is_orm : { false, true }) {
		CAPTURE(is_orm);
		Ref<BaseMaterial3D> material;
		if (is_orm) {
			Ref<ORMMaterial3D> orm;
			orm.instantiate();
			material = orm;
		} else {
			Ref<StandardMaterial3D> standard;
			standard.instantiate();
			material = standard;
		}
		CHECK_FALSE(material->get_flag(BaseMaterial3D::FLAG_METAL_F82));
		material->set("metallic_f82_enabled", true);
		material->set("metallic_f82_color", Color(-0.2, 0.4, 1.5, 0.0));
		CHECK(material->get_metallic_f82_color().is_equal_approx(Color(0.0, 0.4, 1.0, 1.0)));
		const String path = TestUtils::get_temp_path(is_orm ? "f82_orm.tres" : "f82_standard.tres");
		REQUIRE(ResourceSaver::save(material, path) == OK);
		Ref<BaseMaterial3D> loaded = ResourceLoader::load(path, "", ResourceFormatLoader::CACHE_MODE_IGNORE);
		REQUIRE(loaded.is_valid());
		CHECK(loaded->get_flag(BaseMaterial3D::FLAG_METAL_F82));
		CHECK(loaded->get_metallic_f82_color().is_equal_approx(material->get_metallic_f82_color()));
		CHECK(has_edge_parameter(loaded));
	}
}

TEST_CASE("[SceneTree][Fork][MetalF82] Spatial fragment output is optional in the shader compiler") {
	ShaderCompiler compiler;
	ShaderCompiler::DefaultIdentifierActions defaults;
	defaults.renames["METAL_F82"] = "metal_f82_highp";
	defaults.usage_defines["METAL_F82"] = "#define METAL_F82_USED\n";
	compiler.initialize(defaults);
	for (bool enabled : { false, true }) {
		CAPTURE(enabled);
		ShaderCompiler::IdentifierActions actions;
		HashMap<StringName, ShaderLanguage::ShaderNode::Uniform> uniforms;
		actions.uniforms = &uniforms;
		actions.entry_point_stages["fragment"] = ShaderCompiler::STAGE_FRAGMENT;
		ShaderCompiler::GeneratedCode code;
		String src = enabled ? "shader_type spatial; void fragment() { METAL_F82 = vec3(0.5); }" : "shader_type spatial; void fragment() { ALBEDO = vec3(0.5); }";
		REQUIRE(compiler.compile(RSE::SHADER_SPATIAL, src, &actions, "metal_f82_test", code) == OK);
		bool found = false;
		for (const String &define : code.defines) {
			found = found || define.contains("METAL_F82_USED");
		}
		CHECK(found == enabled);
		CHECK(code.code.has("fragment"));
		if (code.code.has("fragment")) {
			CHECK(code.code["fragment"].contains("metal_f82_highp") == enabled);
		}
	}
}

} // namespace TestMetalF82

#endif // _3D_DISABLED
