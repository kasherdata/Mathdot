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
#include "scene/3d/occluder_instance_3d.h"
#include "scene/animation/animation_player.h"
#include "scene/main/window.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/curve.h"
#include "scene/resources/immediate_mesh.h"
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

// Which part of a tiling picture lets the bilinear filter pass a cutoff, with many more samples than the engine's own way.
static float visible_part(const Ref<Image> &p_image, float p_cutoff) {
	const int steps = 32;
	const int w = p_image->get_width();
	const int h = p_image->get_height();
	int64_t visible = 0;
	for (int y = 0; y < h; y++) {
		for (int x = 0; x < w; x++) {
			const float a = p_image->get_pixel(x, y).a;
			const float b = p_image->get_pixel((x + 1) % w, y).a;
			const float c = p_image->get_pixel(x, (y + 1) % h).a;
			const float d = p_image->get_pixel((x + 1) % w, (y + 1) % h).a;
			for (int i = 0; i < steps * steps; i++) {
				const float fx = (i % steps + 0.5f) / steps;
				const float fy = (i / steps + 0.5f) / steps;
				visible += Math::lerp(Math::lerp(a, b, fx), Math::lerp(c, d, fx), fy) >= p_cutoff;
			}
		}
	}
	return float(visible) / (float(w) * h * steps * steps);
}

TEST_CASE("[Mathdot][Fixes] Matched cutouts keep their visible area in small mipmaps") {
	struct Case {
		int width;
		int height;
		Image::Format format;
		float cutoff;
		int levels;
		float allowed;
	};
	const Case cases[] = {
		{ 128, 128, Image::FORMAT_RGBA8, 0.5f, 3, 0.012f },
		{ 128, 64, Image::FORMAT_LA8, 0.3f, 2, 0.012f },
		{ 100, 75, Image::FORMAT_RGBA8, 0.7f, 2, 0.02f },
		{ 128, 128, Image::FORMAT_RGBAF, 0.5f, 3, 0.012f },
	};
	float largest[2] = {};
	for (const bool on : { false, true }) {
		Switch setting("rendering/mathdot/match_filtered_cutout_area", on);
		for (const Case &c : cases) {
			for (const bool linear_light : { false, true }) {
				// Thin bars of a fence, each a little different, so that small mipmaps aren't one even color.
				Ref<Image> image = Image::create_empty(c.width, c.height, false, c.format);
				for (int y = 0; y < c.height; y++) {
					for (int x = 0; x < c.width; x++) {
						const float bar = 1.6f + 0.6f * Math::sin(x * 0.11f + y * 0.05f) - Math::abs(Math::fposmod(x + 0.4f * y, 25.0f) - 12.0f);
						image->set_pixel(x, y, Color(1, 1, 1, CLAMP(bar, 0.0f, 1.0f)));
					}
				}
				const Ref<Image> before = image->duplicate();
				const float wanted = visible_part(image, c.cutoff);
				CHECK(image->generate_mipmaps(false, true, c.cutoff, linear_light) == OK);
				CHECK(image->get_image_from_mipmap(0)->get_data() == before->get_data());
				for (int i = 1; i <= c.levels; i++) {
					const float part = visible_part(image->get_image_from_mipmap(i), c.cutoff);
					largest[on] = MAX(largest[on], Math::abs(part - wanted));
					if (on) {
						CHECK_MESSAGE(Math::abs(part - wanted) < c.allowed, vformat("%d by %d, mipmap %d: %f instead of %f", c.width, c.height, i, part, wanted));
					}
				}
			}
		}
	}
	INFO("Largest error without and with the setting: ", largest[0], ", ", largest[1]);
	CHECK(largest[1] < largest[0] * 0.4f);

	// Nothing to match: pictures that are fully opaque or fully see-through stay as they are.
	Switch setting("rendering/mathdot/match_filtered_cutout_area", true);
	for (const float alpha : { 0.0f, 1.0f }) {
		Ref<Image> image = Image::create_empty(16, 16, false, Image::FORMAT_RGBA8);
		image->fill(Color(1, 1, 1, alpha));
		CHECK(image->generate_mipmaps(false, true, 0.5) == OK);
		CHECK(image->get_image_from_mipmap(4)->get_pixel(0, 0).a == alpha);
	}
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

// Plays a looping walk that also turns, and adds up the root motion of `p_steps` steps.
static Transform3D walk(double p_time, int p_steps, double p_speed, double p_begin, bool p_turn, bool p_local) {
	Ref<Animation> walk;
	walk.instantiate();
	walk->set_length(1.0);
	walk->set_loop_mode(Animation::LOOP_LINEAR);
	const int position = walk->add_track(Animation::TYPE_POSITION_3D);
	walk->track_set_path(position, NodePath("Body"));
	walk->track_set_interpolation_loop_wrap(position, false);
	walk->position_track_insert_key(position, 0.0, Vector3());
	walk->position_track_insert_key(position, 1.0, Vector3(0.4, 0, 0.2));
	const int rotation = walk->add_track(Animation::TYPE_ROTATION_3D);
	walk->track_set_path(rotation, NodePath("Body"));
	walk->track_set_interpolation_loop_wrap(rotation, false);
	walk->rotation_track_insert_key(rotation, 0.0, Quaternion());
	walk->rotation_track_insert_key(rotation, 1.0, p_turn ? Quaternion(Vector3(0, 1, 0), 0.8) : Quaternion());
	Ref<AnimationLibrary> library;
	library.instantiate();
	library->add_animation("walk", walk);

	Node3D *root = memnew(Node3D);
	Node3D *body = memnew(Node3D);
	body->set_name("Body");
	AnimationPlayer *player = memnew(AnimationPlayer);
	root->add_child(body);
	root->add_child(player);
	SceneTree::get_singleton()->get_root()->add_child(root);
	player->add_animation_library("", library);
	player->set_callback_mode_process(AnimationMixer::ANIMATION_CALLBACK_MODE_PROCESS_MANUAL);
	player->set_root_motion_track(NodePath("Body"));
	player->set_root_motion_local(p_local);
	player->play("walk", 0.0, p_speed);
	player->seek(p_begin, true);
	player->advance(0.0);

	Vector3 moved;
	Quaternion turned;
	for (int i = 0; i < p_steps; i++) {
		player->advance(p_time / p_steps);
		moved += player->get_root_motion_position();
		turned = turned * player->get_root_motion_rotation();
	}
	memdelete(root);
	return Transform3D(Basis(turned), moved);
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Root motion keeps every loop of a long step") {
	for (const double speed : { 1.0, -1.0 }) {
		for (const double begin : { 0.125, 0.75 }) {
			for (const double time : { 0.25, 1.0, 2.0, 5.5 }) {
				const Transform3D once = walk(time, 1, speed, begin, true, false);
				const Transform3D often = walk(time, int(time * 8.0), speed, begin, true, false);
				CHECK(once.is_equal_approx(often));
				CHECK(once.origin.x == doctest::Approx(0.4 * time * speed).epsilon(0.001));
				const Transform3D local = walk(time, 1, speed, begin, false, true);
				CHECK(local.origin.x == doctest::Approx(0.4 * time * speed).epsilon(0.001));
			}
		}
	}
	// A step from the start of a loop to its end has no loop to add.
	CHECK(walk(1.0, 1, 1.0, 0.0, false, false).origin.x == doctest::Approx(0.4).epsilon(0.001));
	CHECK(walk(3.0, 1, 1.0, 0.0, false, false).origin.x == doctest::Approx(1.2).epsilon(0.001));
}

static void draw_triangle(const Ref<ImmediateMesh> &p_mesh, float p_x) {
	p_mesh->surface_begin(Mesh::PRIMITIVE_TRIANGLES);
	p_mesh->surface_add_vertex(Vector3(p_x, 0, 0));
	p_mesh->surface_add_vertex(Vector3(p_x + 1, 0, 0));
	p_mesh->surface_add_vertex(Vector3(p_x, 0, 1));
	p_mesh->surface_end();
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Changed meshes give their current triangles") {
	Ref<ImmediateMesh> mesh;
	mesh.instantiate();
	draw_triangle(mesh, 0);
	CHECK(mesh->get_faces().size() == 1);
	draw_triangle(mesh, 10);
	CHECK(mesh->get_faces().size() == 2);
	mesh->clear_surfaces();
	CHECK(mesh->get_faces().is_empty());
	draw_triangle(mesh, 20);
	REQUIRE(mesh->get_faces().size() == 1);
	CHECK(mesh->get_faces()[0].vertex[0].x >= 20);

	Ref<ArrayMesh> array_mesh;
	array_mesh.instantiate();
	array_mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, mesh->surface_get_arrays(0));
	CHECK(array_mesh->get_faces().size() == 1);
	array_mesh->clear_surfaces();
	CHECK(array_mesh->get_faces().is_empty());
}

TEST_CASE("[SceneTree][Mathdot][Fixes] Lines and points hide nothing") {
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	arrays[Mesh::ARRAY_VERTEX] = PackedVector3Array({ Vector3(-1, -1, 0), Vector3(1, -1, 0), Vector3(1, 1, 0), Vector3(-1, -1, 0), Vector3(1, 1, 0), Vector3(-1, 1, 0) });
	arrays[Mesh::ARRAY_INDEX] = PackedInt32Array({ 0, 1, 2, 3, 4, 5 });
	for (const Mesh::PrimitiveType type : { Mesh::PRIMITIVE_POINTS, Mesh::PRIMITIVE_LINES, Mesh::PRIMITIVE_LINE_STRIP, Mesh::PRIMITIVE_TRIANGLES }) {
		Ref<ArrayMesh> mesh;
		mesh.instantiate();
		mesh->add_surface_from_arrays(type, arrays);
		MeshInstance3D *instance = memnew(MeshInstance3D);
		instance->set_mesh(mesh);
		PackedVector3Array vertices;
		PackedInt32Array indices;
		OccluderInstance3D::bake_single_node(instance, 0.0, vertices, indices);
		CHECK(indices.size() == (type == Mesh::PRIMITIVE_TRIANGLES ? 6 : 0));
		memdelete(instance);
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
