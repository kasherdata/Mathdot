/**************************************************************************/
/*  test_mathdot_fixes.h                                                  */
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

#include "../mathdot_shaders.h"

#include "core/config/project_settings.h"
#include "core/io/image.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/curve.h"
#include "scene/resources/mesh.h"
#include "tests/test_macros.h"

namespace TestMathdotFixes {

// Switches a project setting for one test.
struct Switch {
	String name;
	Variant before;
	Switch(const String &p_name, bool p_on) :
			name(p_name), before(ProjectSettings::get_singleton()->get_setting(p_name, false)) {
		ProjectSettings::get_singleton()->set_setting(p_name, p_on);
	}
	~Switch() {
		ProjectSettings::get_singleton()->set_setting(name, before);
	}
};

// Which part of the picture is opaque, between its texel centers.
static float opaque_part(const Ref<Image> &p_image) {
	const int steps = 8;
	int opaque = 0;
	for (int y = 0; y < (p_image->get_height() - 1) * steps; y++) {
		for (int x = 0; x < (p_image->get_width() - 1) * steps; x++) {
			const float fx = (x % steps + 0.5f) / steps;
			const float fy = (y % steps + 0.5f) / steps;
			const int ix = x / steps;
			const int iy = y / steps;
			const float top = Math::lerp(p_image->get_pixel(ix, iy).a, p_image->get_pixel(ix + 1, iy).a, fx);
			const float bottom = Math::lerp(p_image->get_pixel(ix, iy + 1).a, p_image->get_pixel(ix + 1, iy + 1).a, fx);
			opaque += Math::lerp(top, bottom, fy) > 0.5f;
		}
	}
	return float(opaque) / ((p_image->get_height() - 1) * (p_image->get_width() - 1) * steps * steps);
}

TEST_CASE("[Mathdot][Fixes] Cutout coverage stays the same in small mipmaps") {
	float error[2] = {};
	for (const bool on : { false, true }) {
		Switch setting("rendering/mathdot/correct_cutout_coverage", on);
		// Blades of grass that stand on the lower edge and get thinner upwards.
		Ref<Image> image = Image::create_empty(64, 64, false, Image::FORMAT_RGBA8);
		for (int y = 0; y < 64; y++) {
			for (int x = 0; x < 64; x++) {
				image->set_pixel(x, y, Color(1, 1, 1, CLAMP(y / 10.0f - Math::abs(x % 16 - 7.5f) + 0.5f, 0.0f, 1.0f)));
			}
		}
		const float wanted = opaque_part(image);
		CHECK(image->generate_mipmaps(false, true, 0.5) == OK);
		for (int i = 1; i <= 4; i++) {
			error[on] = MAX(error[on], Math::abs(opaque_part(image->get_image_from_mipmap(i)) - wanted));
		}
	}
	INFO("Largest error without and with the correction: ", error[0], ", ", error[1]);
	CHECK(error[1] < error[0]);
	CHECK(error[1] < 0.05f);
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Hemisphere has a sharp and closed edge") {
	for (const int rings : { 1, 2, 7, 8, 32 }) {
		Switch setting("rendering/mathdot/correct_primitive_normals", true);
		Ref<SphereMesh> dome;
		dome.instantiate();
		dome->set_is_hemisphere(true);
		dome->set_height(0.5);
		dome->set_radial_segments(16);
		dome->set_rings(rings);
		const Array arrays = dome->get_mesh_arrays();
		const PackedVector3Array vertices = arrays[Mesh::ARRAY_VERTEX];
		const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
		const PackedInt32Array indices = arrays[Mesh::ARRAY_INDEX];
		CHECK(vertices.size() == normals.size());
		CHECK(vertices.size() == (rings + 3) * 17);
		for (int i = 0; i < indices.size(); i += 3) {
			const Vector3 a = vertices[indices[i]];
			const Vector3 b = vertices[indices[i + 1]];
			const Vector3 c = vertices[indices[i + 2]];
			const Vector3 face = (c - a).cross(b - a);
			if (face.length() < 1e-6) {
				continue;
			}
			for (int j = 0; j < 3; j++) {
				const Vector3 normal = normals[indices[i + j]];
				if (Math::abs(a.y) < 1e-5 && Math::abs(b.y) < 1e-5 && Math::abs(c.y) < 1e-5) {
					CHECK(normal.distance_to(Vector3(0, -1, 0)) < 0.001); // Stored in 32 bits.
				} else {
					CHECK(normal.y > -0.001);
					CHECK(normal.dot(face) > 0.0);
				}
			}
		}
	}
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Tapered tube has the normals of a cone") {
	Switch setting("rendering/mathdot/correct_primitive_normals", true);
	Ref<Curve> curve;
	curve.instantiate();
	curve->add_point(Vector2(0, 0.2), 0, 0.8, Curve::TANGENT_FREE, Curve::TANGENT_FREE);
	curve->add_point(Vector2(1, 1.0), 0.8, 0, Curve::TANGENT_FREE, Curve::TANGENT_FREE);
	Ref<TubeTrailMesh> tube;
	tube.instantiate();
	tube->set_radius(1.0);
	tube->set_sections(2);
	tube->set_section_length(0.5);
	tube->set_curve(curve);
	tube->set_cap_top(false);
	tube->set_cap_bottom(false);
	const PackedVector3Array vertices = tube->get_mesh_arrays()[Mesh::ARRAY_VERTEX];
	const PackedVector3Array normals = tube->get_mesh_arrays()[Mesh::ARRAY_NORMAL];
	const float slope = 0.8; // The radius grows by 0.8 over a length of 1.
	for (int i = 0; i < vertices.size(); i++) {
		const Vector3 out = Vector3(vertices[i].x, 0, vertices[i].z).normalized();
		CHECK(normals[i].distance_to((out + Vector3(0, slope, 0)).normalized()) < 0.001);
	}
}

static Array triangle(float p_x, bool p_indexed) {
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	arrays[Mesh::ARRAY_VERTEX] = PackedVector3Array{ Vector3(p_x, 0, 0), Vector3(p_x, 1, 0), Vector3(p_x + 1, 0, 0) };
	if (p_indexed) {
		arrays[Mesh::ARRAY_INDEX] = PackedInt32Array{ 0, 1, 2 };
	}
	return arrays;
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Outline keeps the triangles of mixed surfaces") {
	for (int order = 0; order < 2; order++) {
		Ref<ArrayMesh> mesh;
		mesh.instantiate();
		// A line first, which has no outline, and then triangles with and without indices.
		Array line;
		line.resize(Mesh::ARRAY_MAX);
		line[Mesh::ARRAY_VERTEX] = PackedVector3Array{ Vector3(), Vector3(5, 0, 0) };
		mesh->add_surface_from_arrays(Mesh::PRIMITIVE_LINES, line);
		mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, triangle(0, order == 0));
		mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, triangle(3, order == 1));
		const Ref<Mesh> outline = mesh->create_outline(0.0);
		REQUIRE(outline.is_valid());
		const Array arrays = outline->surface_get_arrays(0);
		const PackedInt32Array expected = { 0, 2, 1, 3, 5, 4 };
		CHECK(PackedInt32Array(arrays[Mesh::ARRAY_INDEX]) == expected);
		CHECK(PackedVector3Array(arrays[Mesh::ARRAY_VERTEX]).size() == 6);
	}
}

TEST_CASE("[SceneTree][Mathdot][Shaders] Every piece has code and a description") {
	const TypedArray<Dictionary> pieces = MathdotShaders::get_pieces();
	CHECK(pieces.size() >= 5);
	for (int i = 0; i < pieces.size(); i++) {
		const Dictionary piece = pieces[i];
		CHECK_FALSE(String(piece["fits_when"]).is_empty());
		const Ref<ShaderInclude> include = MathdotShaders::get_include(piece["name"]);
		REQUIRE(include.is_valid());
		CHECK(include->get_code().contains("mathdot_"));
	}
	ERR_PRINT_OFF;
	CHECK(MathdotShaders::get_include("nothing").is_null());
	ERR_PRINT_ON;
}

} // namespace TestMathdotFixes
