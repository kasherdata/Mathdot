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

// Test-only access: the conforming slab builder, recipe and Q1 path are not
// available through ClassDB or the ordinary mesh/cage build.
struct MathdotFleshConformingSlabTest {
	using Fixture = MathdotFleshBody::ConformingSlabFixture;
	using Support = MathdotFleshBody::ConformingSlabSupport;
	static String build(MathdotFleshBody &p_body, const Fixture &p_fixture, const LocalVector<MathdotFleshBody::Skin> &p_skin, const LocalVector<uint32_t> &p_triangles, float p_firm, Support &r_support) {
		return p_body._build_conforming_slab(p_fixture, p_skin, p_triangles, p_firm, r_support);
	}
	static bool follow(const MathdotFleshBody &p_body, const Support &p_support, const Vector3 &p_at, LocalVector<MathdotFleshBody::Follow> &r_follow) {
		return p_body._follow_conforming_slab(p_support, p_at, r_follow);
	}
};

namespace TestMathdotFleshConformingSlab {
using Access = MathdotFleshConformingSlabTest;
static Access::Fixture fixture(int p_n) {
	Access::Fixture f;
	f.divisions = Vector3i(p_n, p_n, p_n);
	f.h = 0.03125f;
	f.mount_stiffness_per_area = 35000;
	f.soft_owner = 100;
	f.holder_owner = 200;
	for (uint64_t &owner : f.vertex_owner) {
		owner = f.soft_owner;
	}
	f.holder_min = Vector3(-0.125f, -0.125f, -0.125f);
	f.holder_max = Vector3(0.125f, 0.125f, 0);
	f.bone = 0;
	return f;
}
static void geometry(const Access::Fixture &p_fixture, LocalVector<MathdotFleshBody::Skin> &r_skin, LocalVector<uint32_t> &r_triangles) {
	const Vector3 e = Vector3(p_fixture.divisions) * p_fixture.h;
	for (int i = 0; i < 8; i++) {
		MathdotFleshBody::Skin v;
		v.at = Vector3(i & 4 ? e.x : 0, i & 2 ? e.y : 0, i & 1 ? e.z : 0);
		v.bones[0] = p_fixture.bone;
		v.weights[0] = 1;
		r_skin.push_back(v);
	}
	const auto triangle = [&](int p_a, int p_b, int p_c, int p_axis, int p_side) {
		const Vector3 normal = (r_skin[p_b].at - r_skin[p_a].at).cross(r_skin[p_c].at - r_skin[p_a].at);
		if (normal[p_axis] * (p_side ? 1.0f : -1.0f) > 0.0f) {
			SWAP(p_b, p_c);
		}
		r_triangles.push_back(p_a);
		r_triangles.push_back(p_b);
		r_triangles.push_back(p_c);
	};
	for (int j = 0; j < 3; j++) {
		for (int side = 0; side < 2; side++) {
			int v[4] = {};
			int count = 0;
			for (int k = 0; k < 8; k++) {
				if (((k & (4 >> j)) != 0) == (side != 0)) {
					v[count++] = k;
				}
			}
			triangle(v[0], v[1], v[3], j, side);
			triangle(v[0], v[3], v[2], j, side);
		}
	}
}
static MathdotFleshBody new_body() {
	MathdotFleshBody b;
	MathdotFleshBody::Bone bone;
	bone.name = "NeutralSoft";
	bone.part = MathdotFleshBody::PART_BELLY;
	b.bones.push_back(bone);
	return b;
}

TEST_CASE("[MathdotFlesh] Internal conforming slab preserves exact mass, owner and incidence through native sort") {
	for (int n : { 1, 2 }) {
		const Access::Fixture f = fixture(n);
		LocalVector<MathdotFleshBody::Skin> skin;
		LocalVector<uint32_t> triangles;
		geometry(f, skin, triangles);
		MathdotFleshBody body = new_body();
		Access::Support support;
		REQUIRE(Access::build(body, f, skin, triangles, 400000.0f, support).is_empty());
		REQUIRE(body.points.size() == uint32_t((n + 1) * (n + 1) * (n + 1)));
		REQUIRE(body.cells.size() == uint32_t(n * n * n));
		CHECK(body.moving_points == body.points.size());
		CHECK(body.moving_cells == body.cells.size());
		REQUIRE(support.nodes.size() == body.points.size());
		CHECK(support.soft_owner == f.soft_owner);
		CHECK(support.holder_owner == f.holder_owner);
		double mass = 0, area = 0, hold = 0;
		double mass_x = 0, mass_y = 0, mass_z = 0, area_x = 0, area_y = 0;
		uint32_t mounted_nodes = 0;
		LocalVector<uint32_t> octants;
		octants.resize_initialized(body.points.size());
		for (const MathdotFleshBody::Cell &cell : body.cells) {
			CHECK(cell.full == 1.0f);
			CHECK(cell.loose);
			const Vector3 corner = body.points[cell.points[0]].at;
			for (int k = 0; k < 8; k++) {
				const uint32_t i = cell.points[k];
				REQUIRE(i < body.points.size());
				CHECK(body.points[i].at == corner + Vector3(k >> 2 & 1, k >> 1 & 1, k & 1) * f.h);
				CHECK((octants[i] & (1u << (7 - k))) == 0);
				octants[i] |= 1u << (7 - k);
			}
		}
		for (uint32_t i = 0; i < body.points.size(); i++) {
			const MathdotFleshBody::Point &v = body.points[i];
			const Access::Support::Node &node = support.nodes[i];
			CHECK(node.owner == f.soft_owner);
			uint32_t degree = 0;
			for (int k = 0; k < 8; k++) {
				degree += (octants[i] >> k) & 1u;
			}
			CHECK(node.adjacent_cells == degree);
			CHECK(v.mass == degree * (1000.0f * f.h * f.h * f.h / 8.0f));
			CHECK(node.area == (v.at.z == 0.0f ? degree * f.h * f.h / 4.0f : 0.0f));
			CHECK(v.hold == node.area * f.mount_stiffness_per_area);
			CHECK(v.weights.strongest() == f.bone);
			mounted_nodes += node.area > 0;
			mass += v.mass;
			area += node.area;
			hold += v.hold;
			mass_x += v.mass * v.at.x;
			mass_y += v.mass * v.at.y;
			mass_z += v.mass * v.at.z;
			area_x += node.area * v.at.x;
			area_y += node.area * v.at.y;
		}
		const double extent = n * f.h;
		CHECK(mounted_nodes == uint32_t((n + 1) * (n + 1)));
		CHECK(mass == 1000 * extent * extent * extent);
		CHECK(area == extent * extent);
		CHECK(hold == area * f.mount_stiffness_per_area);
		CHECK(mass_x == mass * extent / 2);
		CHECK(mass_y == mass * extent / 2);
		CHECK(mass_z == mass * extent / 2);
		CHECK(area_x == area * extent / 2);
		CHECK(area_y == area * extent / 2);
	}
}

TEST_CASE("[MathdotFlesh] Internal Q1 slab attachment has affine reproduction and no mounted base normal leak") {
	for (int n : { 1, 2 }) {
		const Access::Fixture f = fixture(n);
		LocalVector<MathdotFleshBody::Skin> skin;
		LocalVector<uint32_t> triangles;
		geometry(f, skin, triangles);
		MathdotFleshBody body = new_body();
		Access::Support support;
		REQUIRE(Access::build(body, f, skin, triangles, 400000.0f, support).is_empty());
		for (int x = 0; x <= n * 4; x++) {
			for (int y = 0; y <= n * 4; y++) {
				for (int z = 0; z <= n * 4; z++) {
					const Vector3 at = Vector3(x, y, z) * (f.h * 0.25f);
					LocalVector<MathdotFleshBody::Follow> follow;
					REQUIRE(Access::follow(body, support, at, follow));
					REQUIRE(follow.size() == 8);
					Vector3 position, slope;
					float sum = 0, leaked = 0;
					float jac[3][3] = {};
					for (const MathdotFleshBody::Follow &one : follow) {
						CHECK(one.share >= 0.0f);
						const Vector3 q = body.points[one.point].at;
						sum += one.share;
						position += q * one.share;
						slope += one.slope;
						for (int a = 0; a < 3; a++) {
							for (int b = 0; b < 3; b++) {
								jac[a][b] += q[a] * one.slope[b];
							}
						}
						if (q.z > 0) {
							leaked += one.share * 0.007f;
						}
					}
					CHECK(sum == 1.0f);
					CHECK(position == at);
					CHECK(slope == Vector3());
					for (int a = 0; a < 3; a++) {
						for (int b = 0; b < 3; b++) {
							CHECK(jac[a][b] == (a == b ? 1.0f : 0.0f));
						}
					}
					if (z == 0) {
						CHECK(leaked == 0.0f);
					}
				}
			}
		}
		LocalVector<MathdotFleshBody::Follow> refused;
		CHECK_FALSE(Access::follow(body, support, Vector3(0, 0, -f.h), refused));
		CHECK(refused.is_empty());
		const Access::Support previous = support;
		REQUIRE(Access::build(body, f, skin, triangles, 400000.0f, support).is_empty());
		CHECK_FALSE(Access::follow(body, previous, Vector3(), refused));
		CHECK(Access::follow(body, support, Vector3(), refused));
		body.sort(400000.0f);
		CHECK_FALSE(Access::follow(body, support, Vector3(), refused));
		REQUIRE(Access::build(body, f, skin, triangles, 400000.0f, support).is_empty());
		CHECK(Access::follow(body, support, Vector3(), refused));
		// An ordinary build, even one that refuses its empty input, invalidates the private fixture certificate.
		LocalVector<MathdotFleshBody::Skin> empty_skin;
		LocalVector<uint32_t> empty_triangles;
		CHECK_FALSE(body.build(empty_skin, empty_triangles, f.h).is_empty());
		CHECK_FALSE(Access::follow(body, support, Vector3(), refused));
	}
}

TEST_CASE("[MathdotFlesh] Internal slab invalid owner, holder and geometry fails before replacing the old cage") {
	const Access::Fixture f = fixture(1);
	LocalVector<MathdotFleshBody::Skin> skin;
	LocalVector<uint32_t> triangles;
	geometry(f, skin, triangles);
	MathdotFleshBody body = new_body();
	Access::Support support;
	REQUIRE(Access::build(body, f, skin, triangles, 400000.0f, support).is_empty());
	const auto refused = [&](const Access::Fixture &p_bad, const LocalVector<MathdotFleshBody::Skin> &p_skin, const LocalVector<uint32_t> &p_triangles) {
		CHECK_FALSE(Access::build(body, p_bad, p_skin, p_triangles, 400000.0f, support).is_empty());
		CHECK(body.points.size() == 8);
		CHECK(body.cells.size() == 1);
		CHECK(support.nodes.size() == 8);
		CHECK(support.soft_owner == f.soft_owner);
		CHECK(support.holder_owner == f.holder_owner);
	};
	Access::Fixture bad = f;
	bad.vertex_owner[0] = f.holder_owner;
	refused(bad, skin, triangles);
	bad = f;
	bad.holder_owner = f.soft_owner;
	refused(bad, skin, triangles);
	bad = f;
	bad.holder_max.z = 0.001f;
	refused(bad, skin, triangles);
	bad = f;
	bad.holder_max.x = f.h * 0.5f;
	refused(bad, skin, triangles);
	bad = f;
	bad.mount_stiffness_per_area = 1e12f;
	refused(bad, skin, triangles); // no promotion through the firm threshold
	LocalVector<MathdotFleshBody::Skin> broken;
	broken = skin;
	broken[1].at.z = 0;
	refused(f, broken, triangles);
	broken = skin;
	broken[0].weights[1] = 0.25f;
	refused(f, broken, triangles);
	LocalVector<uint32_t> bad_triangles;
	bad_triangles = triangles;
	SWAP(bad_triangles[0], bad_triangles[1]);
	refused(f, skin, bad_triangles);
	bad_triangles = triangles;
	bad_triangles[3] = bad_triangles[0];
	bad_triangles[4] = bad_triangles[1];
	bad_triangles[5] = bad_triangles[2];
	refused(f, skin, bad_triangles);
	bad_triangles = triangles;
	bad_triangles.resize(33);
	refused(f, skin, bad_triangles);
	bad = f;
	bad.h = 0.0000001f;
	broken.clear();
	bad_triangles.clear();
	geometry(bad, broken, bad_triangles);
	refused(bad, broken, bad_triangles);
}
} // namespace TestMathdotFleshConformingSlab
