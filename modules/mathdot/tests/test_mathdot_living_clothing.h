/**************************************************************************/
/*  test_mathdot_living_clothing.h                                        */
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

#include "../mathdot_living_clothing_3d.h"
#include "../mathdot_plant_growth.h"

#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/3d/skeleton_modifier_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"
#include "scene/resources/mesh.h"
#include "scene/resources/surface_tool.h"

#include "tests/test_macros.h"

namespace TestMathdotLivingClothing {

// A standing tube, 1 m high and 0.4 m wide, with its outside outside.
static void make_tube(MathdotGarmentSurface &r_surface) {
	const int around = 24, up = 20;
	for (int y = 0; y <= up; y++) {
		for (int x = 0; x < around; x++) {
			const float turn = float(x) / around * float(Math::TAU);
			MathdotGarmentSurface::Vertex vertex;
			vertex.rest = Vector3(Math::cos(turn) * 0.2f, float(y) / up, Math::sin(turn) * 0.2f);
			r_surface.vertices.push_back(vertex);
		}
	}
	for (int y = 0; y < up; y++) {
		for (int x = 0; x < around; x++) {
			const uint32_t a = y * around + x, b = y * around + (x + 1) % around, c = a + around, d = b + around;
			MathdotGarmentSurface::Triangle one, two;
			one.corners[0] = a;
			one.corners[1] = c;
			one.corners[2] = b;
			two.corners[0] = b;
			two.corners[1] = c;
			two.corners[2] = d;
			r_surface.triangles.push_back(one);
			r_surface.triangles.push_back(two);
		}
	}
	r_surface.finish();
}

static void run(MathdotPlantGrowth &r_plant, float p_seconds) {
	for (float t = 0.0f; t < p_seconds; t += 0.05f) {
		r_plant.advance(0.05f);
	}
}

TEST_CASE("[Mathdot][LivingClothing] Shoots cover the garment and stay on it") {
	MathdotGarmentSurface surface;
	make_tube(surface);
	CHECK(surface.triangles[0].normal.dot(surface.vertices[0].rest * Vector3(1, 0, 1)) > 0.0f);
	MathdotPlantGrowth plant;
	plant.setup(&surface, Vector3(0, 0.75, 0), 0.0235f, 6, 7);
	CHECK(plant.nodes.size() == 6);
	run(plant, 40.0f);
	CHECK(plant.get_coverage() > 0.95f);
	CHECK(plant.flowers.size() > 0);
	CHECK(plant.nodes.size() < plant.most_nodes);
	for (uint32_t i = 0; i < plant.nodes.size(); i++) {
		const MathdotPlantGrowth::Node &node = plant.nodes[i];
		CHECK(surface.get_point(node.place).distance_to(node.position) < 1e-3f);
		CHECK((node.parent == MathdotPlantGrowth::NONE || node.parent < i));
	}
}

TEST_CASE("[Mathdot][LivingClothing] A cut closes again") {
	MathdotGarmentSurface surface;
	make_tube(surface);
	MathdotPlantGrowth plant;
	plant.setup(&surface, Vector3(0, 0.75, 0), 0.0235f, 6, 7);
	run(plant, 40.0f);
	const Vector3 at = Vector3(0.2f, 0.5f, 0.0f);
	auto count = [&]() {
		int sum = 0;
		for (const MathdotPlantGrowth::Node &node : plant.nodes) {
			sum += node.position.distance_to(at) < 0.08f ? 1 : 0;
		}
		return sum;
	};
	const int before = count();
	CHECK(before > 10);
	CHECK(plant.cut(at, 0.08f) == before);
	CHECK(count() == 0);
	CHECK(plant.fallen.size() >= uint32_t(before));
	for (const MathdotPlantGrowth::Flower &flower : plant.flowers) {
		CHECK(flower.node < plant.nodes.size());
	}
	run(plant, 20.0f);
	CHECK(count() >= before);
}

TEST_CASE("[Mathdot][LivingClothing] Without sap the leaves dry and fall, and with sap they come back") {
	MathdotGarmentSurface surface;
	make_tube(surface);
	MathdotPlantGrowth plant;
	plant.setup(&surface, Vector3(0, 0.75, 0), 0.0235f, 6, 7);
	run(plant, 40.0f);
	auto leaves = [&]() {
		int sum = 0;
		for (const MathdotPlantGrowth::Node &node : plant.nodes) {
			sum += node.leaf ? 1 : 0;
		}
		return sum;
	};
	const int before = leaves();
	plant.wither_time = 4.0f;
	plant.least_leaves = 0.0f;
	plant.sap_rate = -0.3f;
	run(plant, 30.0f);
	CHECK(plant.sap == 0.0f);
	CHECK(leaves() < before / 10);
	plant.sap_rate = 0.2f;
	run(plant, 30.0f);
	CHECK(leaves() >= before);
}

TEST_CASE("[Mathdot][LivingClothing] Gloom withers slowly and unevenly, and never lays the garment bare") {
	MathdotGarmentSurface surface;
	make_tube(surface);
	MathdotPlantGrowth plant;
	plant.setup(&surface, Vector3(0, 0.75, 0), 0.0235f, 6, 7);
	run(plant, 40.0f);
	const uint32_t all = plant.nodes.size();
	auto wilted = [&]() {
		uint32_t sum = 0;
		for (const MathdotPlantGrowth::Node &node : plant.nodes) {
			sum += node.wilt > 0.5f;
		}
		return sum;
	};
	plant.gloom_goal = 1.0f;
	run(plant, 5.0f);
	CHECK(wilted() < all / 10);
	run(plant, 10.0f);
	CHECK(wilted() > all / 10);
	CHECK(wilted() < all * 9 / 10);
	run(plant, 200.0f);
	CHECK(wilted() == plant.nodes.size());
	uint32_t leaves = 0;
	for (const MathdotPlantGrowth::Node &node : plant.nodes) {
		leaves += node.leaf;
	}
	CHECK(leaves > plant.nodes.size() * 0.8f);
	CHECK(leaves < plant.nodes.size() * 0.9f);
	plant.gloom_goal = 0.0f;
	run(plant, 80.0f);
	CHECK(wilted() == 0);
}

TEST_CASE("[Mathdot][LivingClothing] Leaves turn to the sun, at any frame rate, and not into the garment") {
	const Vector3 rest = Vector3(0, 0, 1);
	const Vector3 sun = Vector3(1, 0, 1).normalized();
	Vector3 fast = rest, slow = rest, dark = rest;
	for (int i = 0; i < 240; i++) {
		MathdotPlantGrowth::turn_to_sun(fast, rest, sun, 1.0f, 1.0f, 2.0f, 1.0f / 120.0f);
		MathdotPlantGrowth::turn_to_sun(dark, rest, sun, 0.0f, 1.0f, 2.0f, 1.0f / 120.0f);
	}
	for (int i = 0; i < 40; i++) {
		MathdotPlantGrowth::turn_to_sun(slow, rest, sun, 1.0f, 1.0f, 2.0f, 1.0f / 20.0f);
	}
	CHECK(fast.dot(sun) > 0.95f);
	CHECK(fast.angle_to(slow) < 0.03f);
	CHECK(dark.is_equal_approx(rest));
	Vector3 behind = rest;
	for (int i = 0; i < 1000; i++) {
		MathdotPlantGrowth::turn_to_sun(behind, rest, Vector3(0.3f, 0, -1).normalized(), 1.0f, 1.0f, 1.0f, 0.05f);
		CHECK(behind.z >= 0.2499f);
		CHECK(behind.is_normalized());
	}
}

TEST_CASE("[Mathdot][LivingClothing] Folding spreads from a touch and opens again") {
	MathdotGarmentSurface surface;
	make_tube(surface);
	MathdotPlantGrowth plant;
	plant.setup(&surface, Vector3(0, 0.75, 0), 0.0235f, 6, 7);
	run(plant, 5.0f);
	const Vector3 at = Vector3(0.2f, 0.5f, 0.0f);
	plant.touch(at);
	run(plant, 0.3f);
	CHECK(plant.get_fold(at) > 0.9f);
	CHECK(plant.get_fold(at + Vector3(0, 0.3f, 0)) == 0.0f);
	run(plant, 6.0f);
	CHECK(plant.get_fold(at) == 0.0f);
}

TEST_CASE("[Mathdot][LivingClothing][SceneTree] Modeled leaves are found by their stalks, and the garment gets its mesh back") {
	Ref<ArrayMesh> mesh;
	mesh.instantiate();
	Ref<SurfaceTool> wall;
	wall.instantiate();
	wall->begin(Mesh::PRIMITIVE_TRIANGLES);
	wall->set_normal(Vector3(0, 0, 1));
	for (const Vector2 &corner : { Vector2(0, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1) }) {
		wall->add_vertex(Vector3(corner.x, corner.y, 0));
	}
	wall->commit(mesh);
	// Leaves wider than long, that stand off the wall. The texture tells where the stalk is.
	const Vector3 stalks[3] = { Vector3(0.2f, 0.2f, 0.002f), Vector3(0.5f, 0.7f, 0.002f), Vector3(0.8f, 0.4f, 0.002f) };
	Ref<SurfaceTool> leaves;
	leaves.instantiate();
	leaves->begin(Mesh::PRIMITIVE_TRIANGLES);
	for (const Vector3 &stalk : stalks) {
		for (const Vector2 &corner : { Vector2(0, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1) }) {
			leaves->set_normal(Vector3(0, 0, 1));
			leaves->set_uv(corner);
			leaves->add_vertex(stalk + Vector3((corner.x - 0.5f) * 0.06f, corner.y * -0.04f, corner.y * 0.02f));
		}
	}
	leaves->index();
	leaves->commit(mesh);

	MeshInstance3D *garment = memnew(MeshInstance3D);
	garment->set_mesh(mesh);
	MathdotLivingClothing3D *living = memnew(MathdotLivingClothing3D);
	living->set_plants(false);
	living->set_leaf_surfaces({ 1 });
	living->set_vine_surfaces({ 0 });
	garment->add_child(living);
	SceneTree::get_singleton()->get_root()->add_child(garment);
	living->restart(); // Bare from the start.
	living->advance(0.02f);
	CHECK(living->cut(stalks[1], 0.05f) == 0);
	living->grow(30.0f);
	REQUIRE(living->get_piece_count() == 3);
	const PackedVector3Array found = living->get_piece_stalks();
	for (const Vector3 &stalk : stalks) {
		float nearest = 1.0f;
		for (const Vector3 &one : found) {
			nearest = MIN(nearest, one.distance_to(stalk));
		}
		CHECK(nearest < 0.0001f);
	}
	CHECK(garment->get_mesh() != mesh);
	CHECK(garment->get_surface_override_material(0).is_valid());
	CHECK(living->cut(stalks[1], 0.05f) == 1);
	garment->remove_child(living);
	CHECK(garment->get_mesh() == mesh);
	CHECK(garment->get_surface_override_material(0).is_null());
	memdelete(living);
	memdelete(garment);
}

// Like a cloth, it puts its own copy of the mesh in the garment while it is active. Its copy is marked by where it is.
class _TestLivingClothingCloth : public SkeletonModifier3D {
	GDCLASS(_TestLivingClothingCloth, SkeletonModifier3D);

	Ref<Mesh> before;
	Ref<ArrayMesh> own;

protected:
	static void _bind_methods() {}

	virtual void _set_active(bool p_active) override {
		if (p_active) {
			take();
		} else if (garment->get_mesh() == own) {
			garment->set_mesh(before);
		}
	}

public:
	MeshInstance3D *garment = nullptr;

	void take() {
		before = garment->get_mesh();
		Array arrays = before->surface_get_arrays(0);
		PackedVector3Array points = arrays[Mesh::ARRAY_VERTEX];
		for (Vector3 &point : points) {
			point.x += 10.0f;
		}
		arrays[Mesh::ARRAY_VERTEX] = points;
		own.instantiate();
		const uint64_t customs = uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT | uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT;
		own->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), before->surface_get_format(0) & customs);
		garment->set_mesh(own);
	}
};

TEST_CASE("[Mathdot][LivingClothing][SceneTree] Vines are made from the garment and not from what a cloth has made of it") {
	GDREGISTER_CLASS(_TestLivingClothingCloth);
	Ref<ArrayMesh> mesh;
	mesh.instantiate();
	Ref<SurfaceTool> wall;
	wall.instantiate();
	wall->begin(Mesh::PRIMITIVE_TRIANGLES);
	wall->set_normal(Vector3(0, 0, 1));
	for (const Vector2 &corner : { Vector2(0, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1) }) {
		wall->add_vertex(Vector3(corner.x, corner.y, 0));
	}
	wall->commit(mesh);

	Skeleton3D *skeleton = memnew(Skeleton3D);
	MeshInstance3D *garment = memnew(MeshInstance3D);
	garment->set_mesh(mesh);
	skeleton->add_child(garment);
	_TestLivingClothingCloth *cloth = memnew(_TestLivingClothingCloth);
	cloth->garment = garment;
	skeleton->add_child(cloth);
	SceneTree::get_singleton()->get_root()->add_child(skeleton);
	cloth->take();

	MathdotLivingClothing3D *living = memnew(MathdotLivingClothing3D);
	living->set_plants(false);
	living->set_vine_surfaces({ 0 });
	living->set_cloth(NodePath("../../" + String(cloth->get_name())));
	garment->add_child(living);
	living->advance(0.02f);
	CHECK(garment->get_surface_override_material(0).is_valid());
	CHECK(cloth->is_active());
	CHECK(garment->get_mesh()->get_aabb().position.x == doctest::Approx(10.0f)); // And not 20.

	garment->remove_child(living);
	CHECK(cloth->is_active());
	CHECK(garment->get_mesh()->get_aabb().position.x == doctest::Approx(10.0f));
	CHECK(garment->get_surface_override_material(0).is_null());
	cloth->set_active(false);
	CHECK(garment->get_mesh() == mesh);
	memdelete(living);
	memdelete(skeleton);
}

} // namespace TestMathdotLivingClothing
