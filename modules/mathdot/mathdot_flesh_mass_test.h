#pragma once

#include "mathdot_flesh_body.h"

#include "tests/test_macros.h"

#include <limits>
#include <cstring>

namespace TestMathdotFleshMass {

// Deterministic container-level control. The production accumulation uses the
// same resize_initialized + += sequence. The full builder is tested below.
TEST_CASE("[MathdotFlesh] Soft mass accumulation initializes each new point and keeps previous contributions") {
	LocalVector<float> soft_mass;
	soft_mass.resize_initialized(8);
	for (uint32_t i = 0; i < soft_mass.size(); i++) {
		soft_mass[i] = i % 2 == 0 ? 42.0f : std::numeric_limits<float>::quiet_NaN();
	}
	const uint32_t capacity = soft_mass.get_capacity();
	uint8_t known_bytes[8 * sizeof(float)];
	std::memcpy(known_bytes, soft_mass.ptr(), sizeof(known_bytes));
	soft_mass.resize(0); // Shrink without freeing deliberately poisoned backing storage.
	REQUIRE(soft_mass.get_capacity() == capacity);
	soft_mass.resize(8); // Old float resize does not initialize the known backing bytes.
	CHECK(std::memcmp(known_bytes, soft_mass.ptr(), sizeof(known_bytes)) == 0);
	soft_mass.resize(0);
	soft_mass.resize_initialized(1);
	soft_mass[0] += 0.125f;
	CHECK(soft_mass[0] == 0.125f);
	soft_mass.resize_initialized(2);
	soft_mass[1] += 0.25f;
	CHECK(soft_mass[0] == 0.125f);
	CHECK(soft_mass[1] == 0.25f);
	soft_mass.resize_initialized(2);
	soft_mass[0] += 0.25f;
	CHECK(soft_mass[0] == 0.375f);
	soft_mass.resize_initialized(4);
	soft_mass[3] += 0.5f;
	CHECK(soft_mass[0] == 0.375f);
	CHECK(soft_mass[1] == 0.25f);
	CHECK(soft_mass[2] == 0.0f);
	CHECK(soft_mass[3] == 0.5f);
}

TEST_CASE("[MathdotFlesh] Repeated native coarse and fine cages have finite mass fractions") {
	// A closed neutral box entirely weighted to one non-chest bone: no cell
	// contributes softened mass, so every muscle fraction must be exactly 1.
	LocalVector<MathdotFleshBody::Skin> skin;
	for (int i = 0; i < 8; i++) {
		MathdotFleshBody::Skin one;
		one.at = Vector3((i & 1) ? 0.07f : -0.07f, (i & 2) ? 0.6f : 0.0f, (i & 4) ? 0.07f : -0.07f);
		one.weights[0] = 1.0f;
		skin.push_back(one);
	}
	const LocalVector<uint32_t> triangles = {
		0, 2, 3, 0, 3, 1,
		4, 5, 7, 4, 7, 6,
		0, 4, 6, 0, 6, 2,
		1, 3, 7, 1, 7, 5,
		0, 1, 5, 0, 5, 4,
		2, 6, 7, 2, 7, 3,
	};
	MathdotFleshBody body;
	MathdotFleshBody::Bone bone;
	bone.name = "Neutral";
	bone.part = MathdotFleshBody::PART_FIRM;
	body.bones.push_back(bone);
	for (const float cell_size : { 0.0252f, 0.0084f, 0.0252f, 0.0084f }) {
		REQUIRE(body.build(skin, triangles, cell_size).is_empty());
		REQUIRE(!body.points.is_empty());
		for (const MathdotFleshBody::Point &point : body.points) {
			CHECK(Math::is_finite(point.mass));
			CHECK(Math::is_finite(point.hold));
			CHECK(point.muscle == 1.0f);
		}
	}
}

} // namespace TestMathdotFleshMass
