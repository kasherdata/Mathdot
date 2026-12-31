/**************************************************************************/
/*  mathdot_cloth_3d.cpp                                                  */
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

#include "mathdot_cloth_3d.h"

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "core/io/image.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/os/os.h"
#include "core/templates/hash_map.h"
#include "core/templates/sort_array.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/spring_bone_collision_3d.h"
#include "scene/3d/spring_bone_collision_capsule_3d.h"
#include "scene/3d/spring_bone_collision_sphere_3d.h"
#include "scene/main/viewport.h"
#include "servers/rendering/rendering_server.h"

static uint64_t _edge_key(uint32_t p_a, uint32_t p_b) {
	return p_a < p_b ? (uint64_t(p_a) << 32) | p_b : (uint64_t(p_b) << 32) | p_a;
}

// Which places of a mesh are next to each other, and how far apart.
struct MathdotClothNet {
	struct Edge {
		uint32_t to = 0;
		float length = 0.0f;
	};
	struct Open {
		float distance = 0.0f;
		uint32_t at = 0;
		_FORCE_INLINE_ bool operator<(const Open &p_other) const { return distance > p_other.distance; } // The nearest on top.
	};
	LocalVector<LocalVector<Edge>> edges;
	LocalVector<Open> open;

	// Walks out from a place along the cloth, as far as p_reach, and tells each place on the way that is
	// nearer than r_distance says so far.
	template <typename F>
	void walk(uint32_t p_from, float p_reach, LocalVector<float> &r_distance, F p_tell) {
		SortArray<Open> sorter;
		open.clear();
		r_distance[p_from] = 0.0f;
		open.push_back({ 0.0f, p_from });
		while (!open.is_empty()) {
			sorter.pop_heap(0, open.size(), open.ptr());
			const Open now = open[open.size() - 1];
			open.resize(open.size() - 1);
			if (now.distance > r_distance[now.at]) {
				continue;
			}
			p_tell(now.at);
			for (const Edge &edge : edges[now.at]) {
				const float distance = now.distance + edge.length;
				if (distance < p_reach && distance < r_distance[edge.to]) {
					r_distance[edge.to] = distance;
					open.push_back({ distance, edge.to });
					sorter.push_heap(0, open.size() - 1, 0, open[open.size() - 1], open.ptr());
				}
			}
		}
	}

	void find_islands(LocalVector<uint32_t> &r_island) const {
		r_island.resize(edges.size());
		for (uint32_t &i : r_island) {
			i = UINT32_MAX;
		}
		LocalVector<uint32_t> next;
		for (uint32_t i = 0; i < edges.size(); i++) {
			if (r_island[i] != UINT32_MAX) {
				continue;
			}
			r_island[i] = i;
			next.push_back(i);
			while (!next.is_empty()) {
				const uint32_t from = next[next.size() - 1];
				next.resize(next.size() - 1);
				for (const Edge &edge : edges[from]) {
					if (r_island[edge.to] == UINT32_MAX) {
						r_island[edge.to] = i;
						next.push_back(edge.to);
					}
				}
			}
		}
	}

	bool has(uint32_t p_from, uint32_t p_to) const {
		for (const Edge &edge : edges[p_from]) {
			if (edge.to == p_to) {
				return true;
			}
		}
		return false;
	}
};

static void _find_normals(const LocalVector<Vector3> &p_positions, const LocalVector<uint32_t> &p_triangles, LocalVector<Vector3> &r_normals) {
	r_normals.resize(p_positions.size());
	for (Vector3 &normal : r_normals) {
		normal = Vector3();
	}
	for (uint32_t i = 0; i + 2 < p_triangles.size(); i += 3) {
		const uint32_t a = p_triangles[i], b = p_triangles[i + 1], c = p_triangles[i + 2];
		const Vector3 normal = (p_positions[c] - p_positions[a]).cross(p_positions[b] - p_positions[a]);
		r_normals[a] += normal;
		r_normals[b] += normal;
		r_normals[c] += normal;
	}
	for (Vector3 &normal : r_normals) {
		normal.normalize();
	}
}

// For cloth with an outside and an inside: the nearest place on the other side, or UINT32_MAX.
static void _find_other_sides(const LocalVector<Vector3> &p_positions, const LocalVector<Vector3> &p_normals, const MathdotClothNet &p_net, const LocalVector<uint32_t> &p_island, LocalVector<uint32_t> &r_other) {
	const float most = 0.04f;
	HashMap<Vector3i, LocalVector<uint32_t>> cells;
	for (uint32_t i = 0; i < p_positions.size(); i++) {
		cells[Vector3i((p_positions[i] / most).floor())].push_back(i);
	}
	r_other.resize(p_positions.size());
	for (uint32_t i = 0; i < p_positions.size(); i++) {
		r_other[i] = UINT32_MAX;
		float best_distance = most;
		const Vector3i cell = Vector3i((p_positions[i] / most).floor());
		for (int n = 0; n < 27; n++) {
			const LocalVector<uint32_t> *list = cells.getptr(cell + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
			if (!list) {
				continue;
			}
			for (uint32_t other : *list) {
				const float distance = p_positions[i].distance_to(p_positions[other]);
				if (other != i && p_island[other] == p_island[i] && distance < best_distance && p_normals[i].dot(p_normals[other]) < -0.5f && !p_net.has(i, other)) {
					r_other[i] = other;
					best_distance = distance;
				}
			}
		}
	}
}

void MathdotCloth3D::_make_dirty() {
	dirty = true;
}

void MathdotCloth3D::_clear() {
	_finish_simulation();
	Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	if (skeleton && skeleton->is_connected(SceneStringName(skeleton_updated), callable_mp(this, &MathdotCloth3D::_write_poses))) {
		skeleton->disconnect(SceneStringName(skeleton_updated), callable_mp(this, &MathdotCloth3D::_write_poses));
	}
	skeleton_id = ObjectID();
	if (RS::get_singleton() && RS::get_singleton()->is_connected("frame_pre_draw", callable_mp(this, &MathdotCloth3D::_before_draw))) {
		RS::get_singleton()->disconnect("frame_pre_draw", callable_mp(this, &MathdotCloth3D::_before_draw));
	}
	MeshInstance3D *mesh_instance = ObjectDB::get_instance<MeshInstance3D>(mesh_instance_id);
	if (mesh_instance && own_mesh.is_valid() && mesh_instance->get_mesh() == own_mesh) {
		mesh_instance->set_mesh(source_mesh);
	}
	if (own_skeleton.is_valid()) {
		if (mesh_instance) {
			const Ref<SkinReference> now = mesh_instance->get_skin_reference();
			RS::get_singleton()->instance_set_extra_visibility_margin(mesh_instance->get_instance(), mesh_instance->get_extra_cull_margin());
			RS::get_singleton()->instance_attach_skeleton(mesh_instance->get_instance(), now.is_valid() ? now->get_skeleton() : RID());
		}
		RS::get_singleton()->free_rid(own_skeleton);
		own_skeleton = RID();
	}
	skin_reference.unref();
	mesh_instance_id = ObjectID();
	source_mesh.unref();
	own_mesh.unref();
	solver = MathdotClothSolver();
	points.clear();
	influences.clear();
	places.clear();
	follows.clear();
	offsets.clear();
	offsets_drawn.clear();
	now = Frame();
	frame = Frame();
	spacing = 0.0f;
	still_frames = 0;
	bodies.clear();
	bind_bones.clear();
	bind_poses.clear();
	built = false;
	first_frame = true;
}

bool MathdotCloth3D::_build(MeshInstance3D *p_mesh_instance) {
	Skeleton3D *skeleton = get_skeleton();
	source_mesh = p_mesh_instance->get_mesh();
	skin_reference = p_mesh_instance->get_skin_reference();
	if (source_mesh.is_null() || skin_reference.is_null() || skin_reference->get_skin().is_null()) {
		return false;
	}

	Ref<Skin> skin = skin_reference->get_skin();
	for (int i = 0; i < skin->get_bind_count(); i++) {
		const StringName name = skin->get_bind_name(i);
		bind_bones.push_back(name != StringName() ? skeleton->find_bone(name) : skin->get_bind_bone(i));
		bind_poses.push_back(skin->get_bind_pose(i));
	}

	Ref<Image> image;
	if (loose_from == LOOSE_FROM_TEXTURE && loose_texture.is_valid()) {
		image = loose_texture->get_image();
		if (image.is_valid() && image->is_compressed()) {
			image = image->duplicate();
			image->decompress();
		}
	}
	HashSet<int> loose_bone_set;
	if (loose_from == LOOSE_FROM_BONES) {
		for (const String &name : loose_bones) {
			loose_bone_set.insert(skeleton->find_bone(name));
		}
	}

	HashMap<Vector3i, uint32_t> point_at;
	LocalVector<int> main_bone;
	LocalVector<float> loose;

	// All vertices take part in finding the body and the way to what holds the cloth.
	LocalVector<uint32_t> triangles;
	LocalVector<LocalVector<uint32_t>> all_vertices; // The place of each vertex.
	LocalVector<Array> all_arrays;

	for (int s = 0; s < source_mesh->get_surface_count(); s++) {
		const Array arrays = source_mesh->surface_get_arrays(s);
		all_arrays.push_back(arrays);
		all_vertices.push_back(LocalVector<uint32_t>());

		if ((surface >= 0 && s != surface) || source_mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) {
			continue;
		}
		const PackedVector3Array positions = arrays[Mesh::ARRAY_VERTEX];
		const PackedColorArray colors = arrays[Mesh::ARRAY_COLOR];
		const PackedVector2Array uvs = arrays[Mesh::ARRAY_TEX_UV];
		const PackedInt32Array bones = arrays[Mesh::ARRAY_BONES];
		const PackedFloat32Array weights = arrays[Mesh::ARRAY_WEIGHTS];
		PackedInt32Array indices = arrays[Mesh::ARRAY_INDEX];
		const int count = positions.size();
		if (count == 0 || bones.size() != weights.size() || bones.size() < count * 4) {
			continue;
		}
		const int bones_per_vertex = bones.size() / count;

		for (int i = 0; i < count; i++) {
			const Vector3 at = positions[i];
			const Vector3i key = Vector3i((at * 20000.0f).round());
			uint32_t point;
			HashMap<Vector3i, uint32_t>::Iterator found = point_at.find(key);
			if (found) {
				point = found->value;
			} else {
				point = points.size();
				point_at.insert(key, point);
				Point p;
				p.rest = at;
				p.bone_from = influences.size();
				float best = 0.0f;
				int best_bone = -1;
				float bone_loose = 0.0f;
				for (int j = 0; j < bones_per_vertex; j++) {
					const float weight = weights[i * bones_per_vertex + j];
					const int bind = bones[i * bones_per_vertex + j];
					if (weight <= 0.0f || bind < 0 || bind >= (int)bind_bones.size() || bind_bones[bind] < 0) {
						continue;
					}
					Influence influence;
					influence.bind = bind;
					influence.weight = weight;
					influences.push_back(influence);
					p.bone_count++;
					if (weight > best) {
						best = weight;
						best_bone = bind_bones[bind];
					}
					if (loose_bone_set.has(bind_bones[bind])) {
						bone_loose += weight;
					}
				}
				points.push_back(p);
				main_bone.push_back(best_bone);

				float amount = 0.0f;
				switch (loose_from) {
					case LOOSE_FROM_VERTEX_COLOR: {
						amount = i < colors.size() ? colors[i].r : 0.0f;
					} break;
					case LOOSE_FROM_TEXTURE: {
						if (image.is_valid() && i < uvs.size()) {
							const Vector2 uv = uvs[i] - uvs[i].floor();
							amount = image->get_pixel(MIN(int(uv.x * image->get_width()), image->get_width() - 1), MIN(int(uv.y * image->get_height()), image->get_height() - 1)).r;
						}
					} break;
					case LOOSE_FROM_BONES: {
						amount = bone_loose;
					} break;
					case LOOSE_FROM_HEIGHT: {
						amount = (loose_height - at.y) / MAX(loose_fade, 0.001f);
					} break;
				}
				loose.push_back(p.bone_count == 0 || amount < 0.01f ? 0.0f : MIN(amount, 1.0f));
			}

			all_vertices[s].push_back(point);
		}

		if (indices.is_empty()) {
			indices.resize(count);
			for (int i = 0; i < count; i++) {
				indices.write[i] = i;
			}
		}
		for (int i = 0; i + 2 < indices.size(); i += 3) {
			const uint32_t a = all_vertices[s][indices[i]];
			const uint32_t b = all_vertices[s][indices[i + 1]];
			const uint32_t c = all_vertices[s][indices[i + 2]];
			if (a != b && b != c && c != a) {
				triangles.push_back(a);
				triangles.push_back(b);
				triangles.push_back(c);
			}
		}
	}

	_find_bodies(main_bone, loose);

	// Keep the loose points, and the held ones around them.
	const uint32_t all_count = points.size();
	LocalVector<bool> used;
	used.resize(all_count);
	for (bool &u : used) {
		u = false;
	}
	LocalVector<uint32_t> cloth_triangles;
	for (uint32_t i = 0; i < triangles.size(); i += 3) {
		const uint32_t *t = &triangles[i];
		if (loose[t[0]] > 0.0f || loose[t[1]] > 0.0f || loose[t[2]] > 0.0f) {
			for (int j = 0; j < 3; j++) {
				used[t[j]] = true;
				cloth_triangles.push_back(t[j]);
			}
		}
	}
	LocalVector<uint32_t> new_number;
	new_number.resize(all_count);
	LocalVector<Point> kept;
	LocalVector<float> kept_loose;
	for (uint32_t i = 0; i < all_count; i++) {
		new_number[i] = UINT32_MAX;
		if (used[i]) {
			new_number[i] = kept.size();
			kept.push_back(points[i]);
			kept_loose.push_back(loose[i]);
			Place place;
			place.rest = points[i].rest;
			place.bone_from = points[i].bone_from;
			place.bone_count = points[i].bone_count;
			places.push_back(place);
		}
	}
	if (kept.is_empty()) {
		return false;
	}
	for (uint32_t &t : cloth_triangles) {
		t = new_number[t];
	}
	_choose_points(kept, kept_loose, cloth_triangles);

	// Links along the edges, and across them against folding.
	const float bend_give = stiffness >= 1.0f ? 0.0f : 1e-3f * Math::pow(10.0f, (1.0f - CLAMP(stiffness, 0.0f, 1.0f)) * 3.0f - 3.0f);
	MathdotClothNet net;
	net.edges.resize(points.size());
	HashMap<uint64_t, uint32_t> across;
	const LocalVector<uint32_t> &st = solver.triangles;
	auto add_link = [&](LocalVector<MathdotClothSolver::Link> &r_links, uint32_t p_a, uint32_t p_b, float p_give) {
		if (solver.is_held(p_a) && solver.is_held(p_b)) {
			return;
		}
		MathdotClothSolver::Link link;
		link.a = p_a;
		link.b = p_b;
		link.length = points[p_a].rest.distance_to(points[p_b].rest);
		link.give = p_give;
		r_links.push_back(link);
	};
	for (uint32_t i = 0; i < st.size(); i += 3) {
		for (int j = 0; j < 3; j++) {
			const uint32_t a = st[i + j], b = st[i + (j + 1) % 3], c = st[i + (j + 2) % 3];
			const uint64_t key = _edge_key(a, b);
			HashMap<uint64_t, uint32_t>::Iterator found = across.find(key);
			if (found) {
				if (found->value != UINT32_MAX && found->value != c) {
					add_link(solver.bends, found->value, c, bend_give);
					found->value = UINT32_MAX;
				}
			} else {
				across.insert(key, c);
				const float length = points[a].rest.distance_to(points[b].rest);
				net.edges[a].push_back({ b, length });
				net.edges[b].push_back({ a, length });
				add_link(solver.links, a, b, stretch * 1e-4f);
			}
		}
	}

	// Which points hang together.
	LocalVector<uint32_t> island;
	net.find_islands(island);

	LocalVector<Vector3> rest;
	for (const Point &point : points) {
		rest.push_back(point.rest);
	}
	LocalVector<Vector3> rest_normals;
	_find_normals(rest, solver.triangles, rest_normals);

	// Cloth with an outside and an inside: keep them together. Fewer points already stand for both.
	if (spacing <= 0.0f) {
		LocalVector<uint32_t> other_side;
		_find_other_sides(rest, rest_normals, net, island, other_side);
		for (uint32_t i = 0; i < points.size(); i++) {
			if (other_side[i] != UINT32_MAX) {
				add_link(solver.links, i, other_side[i], 0.0f);
			}
		}
	}

	// Which piece of cloth is over which.
	{
		LocalVector<uint32_t> roots;
		for (uint32_t i = 0; i < points.size(); i++) {
			if (island[i] == i) {
				roots.push_back(i);
			}
		}
		solver.island = island;
		const float close = 0.25f;
		HashMap<Vector3i, LocalVector<uint32_t>> cells;
		for (uint32_t i = 0; i < points.size() && roots.size() > 1; i++) {
			cells[Vector3i((points[i].rest / close).floor())].push_back(i);
		}
		// For each two pieces, how many points of the first are on the front of the second, less those
		// behind it, how many there are, and how many face the same way, less the others.
		HashMap<uint64_t, Vector3i> votes;
		for (uint32_t i = 0; i < points.size() && roots.size() > 1; i++) {
			HashMap<uint32_t, uint32_t> nearest;
			const Vector3i cell = Vector3i((points[i].rest / close).floor());
			for (int n = 0; n < 27; n++) {
				const LocalVector<uint32_t> *list = cells.getptr(cell + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
				if (!list) {
					continue;
				}
				for (uint32_t other : *list) {
					if (island[other] == island[i]) {
						continue;
					}
					uint32_t &best = nearest.insert(island[other], other, false)->value;
					if (points[i].rest.distance_squared_to(points[other].rest) < points[i].rest.distance_squared_to(points[best].rest)) {
						best = other;
					}
				}
			}
			for (const KeyValue<uint32_t, uint32_t> &near_point : nearest) {
				const bool in_front = (points[i].rest - points[near_point.value].rest).dot(rest_normals[near_point.value]) > 0.0f;
				Vector3i &vote = votes[(uint64_t(island[i]) << 32) | near_point.key];
				vote.x += in_front ? 1 : -1;
				vote.y++;
				vote.z += rest_normals[i].dot(rest_normals[near_point.value]) > 0.0f ? 1 : -1;
			}
		}
		for (const KeyValue<uint64_t, Vector3i> &vote : votes) {
			const uint32_t other = vote.key >> 32, base = vote.key & 0xffffffff;
			const HashMap<uint64_t, Vector3i>::ConstIterator back = votes.find((uint64_t(base) << 32) | other);
			// Take the one of the two that tells the side more clearly.
			if (vote.value.y < 8 || Math::abs(vote.value.x) * 2 < vote.value.y) {
				continue;
			}
			if (back && (Math::abs(back->value.x) * vote.value.y > Math::abs(vote.value.x) * back->value.y || (Math::abs(back->value.x) * vote.value.y == Math::abs(vote.value.x) * back->value.y && base < other))) {
				continue;
			}
			MathdotClothSolver::Layer layer;
			layer.base = base;
			layer.other = other;
			layer.side = vote.value.x > 0 ? 1.0f : -1.0f;
			layer.facing = vote.value.z > 0 ? 1.0f : -1.0f;
			solver.layers.push_back(layer);
		}
	}

	// The way along the cloth to the nearest held point.
	{
		solver.held_by.resize(points.size());
		solver.held_length.resize(points.size());
		for (uint32_t i = 0; i < points.size(); i++) {
			solver.held_by[i] = UINT32_MAX;
			solver.held_length[i] = 1e20f;
		}
		for (uint32_t i = 0; i < points.size(); i++) {
			if (solver.is_held(i)) {
				net.walk(i, 1e20f, solver.held_length, [&](uint32_t p_at) { solver.held_by[p_at] = i; });
			}
		}
		for (float &length : solver.held_length) {
			length *= 1.02f + stretch * 0.5f;
		}
	}
	solver.layer_edge = MAX(0.05f, spacing * 0.75f);
	solver.layer_search = MAX(0.12f, spacing * 2.0f);

	_make_mesh(all_arrays, all_vertices, new_number);
	if (own_mesh->get_surface_count() != source_mesh->get_surface_count()) {
		return false;
	}

	solver.position.resize(points.size());
	solver.previous.resize(points.size());
	solver.target_from.resize(points.size());
	solver.target.resize(points.size());
	_find_room();
	_find_outer_layers();

	_find_sides();
	offsets.resize_initialized(points.size() * 12);
	offsets_drawn = offsets;
	poses.resize(points.size());
	ends.resize(bodies.size() * 2);

	own_skeleton = RS::get_singleton()->skeleton_create();
	RS::get_singleton()->skeleton_allocate_data(own_skeleton, bind_bones.size() + points.size());
	_write_offsets();

	// Other settings of the node, like its materials, stay.
	p_mesh_instance->set_mesh(own_mesh);
	RS::get_singleton()->instance_attach_skeleton(p_mesh_instance->get_instance(), own_skeleton);
	RS::get_singleton()->instance_set_extra_visibility_margin(p_mesh_instance->get_instance(), p_mesh_instance->get_extra_cull_margin() + reach);
	skeleton_id = skeleton->get_instance_id();
	skeleton->connect(SceneStringName(skeleton_updated), callable_mp(this, &MathdotCloth3D::_write_poses));
	RS::get_singleton()->connect("frame_pre_draw", callable_mp(this, &MathdotCloth3D::_before_draw));
	mesh_instance_id = p_mesh_instance->get_instance_id();
	built = true;
	first_frame = true;
	_write_poses();
	return true;
}

// The mesh can have many more vertices than the cloth needs to move well. This spreads fewer points evenly
// over it, and lets each vertex follow those around it.
void MathdotCloth3D::_choose_points(const LocalVector<Point> &p_places, const LocalVector<float> &p_loose, const LocalVector<uint32_t> &p_triangles) {
	const uint32_t count = p_places.size();
	points.clear();
	follows.clear();
	if ((int)count <= most_points) {
		points = p_places;
		solver.triangles = p_triangles;
		for (uint32_t i = 0; i < count; i++) {
			solver.reach.push_back(p_loose[i] * reach);
			places[i].follow_from = follows.size();
			if (p_loose[i] > 0.0f) {
				follows.push_back({ i, 1.0f });
			}
			places[i].follow_count = follows.size() - places[i].follow_from;
		}
		return;
	}

	MathdotClothNet net;
	net.edges.resize(count);
	LocalVector<Vector3> rest;
	for (const Point &place : p_places) {
		rest.push_back(place.rest);
	}
	HashMap<uint64_t, uint32_t> uses;
	float area = 0.0f;
	for (uint32_t i = 0; i < p_triangles.size(); i += 3) {
		for (int j = 0; j < 3; j++) {
			const uint32_t a = p_triangles[i + j], b = p_triangles[i + (j + 1) % 3];
			uint32_t &use = uses.insert(_edge_key(a, b), 0, false)->value;
			if (use++ == 0) {
				const float length = rest[a].distance_to(rest[b]);
				net.edges[a].push_back({ b, length });
				net.edges[b].push_back({ a, length });
			}
		}
	}
	// An outside and an inside are one cloth.
	{
		LocalVector<Vector3> rest_normals;
		_find_normals(rest, p_triangles, rest_normals);
		LocalVector<uint32_t> island;
		net.find_islands(island);
		LocalVector<uint32_t> other_side;
		_find_other_sides(rest, rest_normals, net, island, other_side);
		for (uint32_t i = 0; i < p_triangles.size(); i += 3) {
			const Vector3 &a = rest[p_triangles[i]];
			const float all = (rest[p_triangles[i + 1]] - a).cross(rest[p_triangles[i + 2]] - a).length() * 0.5f;
			area += other_side[p_triangles[i]] == UINT32_MAX ? all : all * 0.5f;
		}
		for (uint32_t i = 0; i < count; i++) {
			if (other_side[i] != UINT32_MAX && !net.has(i, other_side[i])) {
				const float length = rest[i].distance_to(rest[other_side[i]]) * 0.1f;
				net.edges[i].push_back({ other_side[i], length });
				net.edges[other_side[i]].push_back({ i, length });
			}
		}
	}

	// First the corners, then the open edges, then where it is held, and the rest last.
	LocalVector<uint32_t> order;
	{
		LocalVector<Vector3> along; // The sum of the ways to its neighbors on the open edge.
		LocalVector<int> kind;
		along.resize(count);
		kind.resize(count);
		for (uint32_t i = 0; i < count; i++) {
			along[i] = Vector3();
			kind[i] = p_loose[i] > 0.0f ? 3 : 4;
			for (const MathdotClothNet::Edge &edge : net.edges[i]) {
				if (p_loose[i] <= 0.0f && p_loose[edge.to] > 0.0f) {
					kind[i] = 2;
				}
			}
		}
		for (const KeyValue<uint64_t, uint32_t> &use : uses) {
			if (use.value == 1) {
				const uint32_t a = use.key >> 32, b = use.key & 0xffffffff;
				const Vector3 way = (rest[b] - rest[a]).normalized();
				along[a] += way;
				along[b] -= way;
				kind[a] = 1;
				kind[b] = 1;
			}
		}
		for (uint32_t i = 0; i < count; i++) {
			if (kind[i] == 1 && along[i].length_squared() > 0.5f * 0.5f) {
				kind[i] = 0;
			}
		}
		for (int k = 0; k < 5; k++) {
			for (uint32_t i = 0; i < count; i++) {
				if (kind[i] == k) {
					order.push_back(i);
				}
			}
		}
	}

	// Each place belongs to the nearest point.
	LocalVector<uint32_t> chosen;
	LocalVector<uint32_t> owner;
	LocalVector<float> distance;
	owner.resize(count);
	distance.resize(count);
	spacing = Math::sqrt(area / (most_points * 1.4f));
	for (int attempt = 0; attempt < 40; attempt++) {
		chosen.clear();
		for (float &d : distance) {
			d = 1e20f;
		}
		for (uint32_t i : order) {
			if (distance[i] >= spacing) {
				const uint32_t point = chosen.size();
				chosen.push_back(i);
				net.walk(i, spacing, distance, [&](uint32_t p_at) { owner[p_at] = point; });
			}
		}
		if ((int)chosen.size() <= most_points) {
			break;
		}
		spacing *= 1.05f;
	}
	for (uint32_t i : chosen) {
		points.push_back(p_places[i]);
		solver.reach.push_back(p_loose[i] * reach);
	}

	// Where three of them meet is a triangle.
	HashSet<Vector3i> known;
	for (uint32_t i = 0; i < p_triangles.size(); i += 3) {
		const uint32_t a = owner[p_triangles[i]], b = owner[p_triangles[i + 1]], c = owner[p_triangles[i + 2]];
		if (a == b || b == c || c == a) {
			continue;
		}
		const uint32_t low = MIN(a, MIN(b, c)), high = MAX(a, MAX(b, c));
		const Vector3i key(low, a + b + c - low - high, high);
		if (!known.has(key)) {
			known.insert(key);
			solver.triangles.push_back(a);
			solver.triangles.push_back(b);
			solver.triangles.push_back(c);
		}
	}

	// Which points each place follows. Those nearer count more, and their weight ends smoothly.
	LocalVector<LocalVector<Influence>> around;
	around.resize(count);
	for (float &d : distance) {
		d = 1e20f;
	}
	const float farthest = spacing * 1.9f;
	LocalVector<uint32_t> seen;
	for (uint32_t k = 0; k < chosen.size(); k++) {
		seen.clear();
		net.walk(chosen[k], farthest, distance, [&](uint32_t p_at) { seen.push_back(p_at); });
		for (uint32_t i : seen) {
			const float t = 1.0f - (distance[i] / farthest) * (distance[i] / farthest);
			around[i].push_back({ k, t * t });
			distance[i] = 1e20f;
		}
	}
	const uint32_t most_follows = 4;
	auto shorten = [&](LocalVector<Influence> &r_list) {
		r_list.sort_custom<Heavier>();
		// One that is dropped takes its weight off the others, so that none comes or goes at once.
		const float dropped = r_list.size() > most_follows ? r_list[most_follows].weight : 0.0f;
		r_list.resize(MIN(r_list.size(), most_follows));
		float sum = 0.0f;
		for (Influence &influence : r_list) {
			influence.weight = MAX(influence.weight - dropped, 1e-5f);
			sum += influence.weight;
		}
		for (Influence &influence : r_list) {
			influence.weight /= sum;
		}
	};
	for (uint32_t i = 0; i < count; i++) {
		LocalVector<Influence> &list = around[i];
		places[i].follow_from = follows.size();
		if (p_loose[i] <= 0.0f) {
			continue;
		}
		shorten(list);
		// Next to where the cloth is held, not more than it is loose there.
		float loose = 0.0f;
		for (const Influence &influence : list) {
			loose += p_loose[chosen[influence.bind]] * influence.weight;
		}
		const float share = loose > p_loose[i] ? p_loose[i] / loose : 1.0f;
		for (Influence &influence : list) {
			influence.weight *= share;
			follows.push_back(influence);
		}
		places[i].follow_count = list.size();
	}
}

// A copy of the mesh for this character. The graphics card moves it with its bones as always, and each point
// is one bone more, that holds only what the cloth adds. So nothing of the mesh is sent to it again.
void MathdotCloth3D::_make_mesh(const LocalVector<Array> &p_arrays, const LocalVector<LocalVector<uint32_t>> &p_vertices, const LocalVector<uint32_t> &p_place) {
	own_mesh.instantiate();
	for (int i = 0; i < source_mesh->get_blend_shape_count(); i++) {
		own_mesh->add_blend_shape(source_mesh->get_blend_shape_name(i));
	}
	Ref<ArrayMesh> source_array_mesh = source_mesh;
	if (source_array_mesh.is_valid()) {
		own_mesh->set_blend_shape_mode(source_array_mesh->get_blend_shape_mode());
	}
	const int wide = 8;
	for (int s = 0; s < source_mesh->get_surface_count(); s++) {
		const uint64_t source_format = source_mesh->surface_get_format(s);
		uint64_t flags = source_format & Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS;
		for (int i = 0; i < RSE::ARRAY_CUSTOM_COUNT; i++) {
			const int shift = Mesh::ARRAY_FORMAT_CUSTOM_BASE + i * Mesh::ARRAY_FORMAT_CUSTOM_BITS;
			flags |= source_format & (uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << shift);
		}
		Array arrays = p_arrays[s];
		bool is_cloth = false;
		for (uint32_t point : p_vertices[s]) {
			is_cloth = is_cloth || p_place[point] != UINT32_MAX;
		}
		if (is_cloth) {
			arrays = arrays.duplicate();
			const PackedInt32Array bones = arrays[Mesh::ARRAY_BONES];
			const PackedFloat32Array weights = arrays[Mesh::ARRAY_WEIGHTS];
			const int count = p_vertices[s].size();
			const int narrow = bones.size() / count;
			PackedInt32Array new_bones;
			PackedFloat32Array new_weights;
			new_bones.resize_initialized(count * wide);
			new_weights.resize_initialized(count * wide);
			int *bone = new_bones.ptrw();
			float *weight = new_weights.ptrw();
			for (int i = 0; i < count; i++) {
				const uint32_t place = p_place[p_vertices[s][i]];
				const int added = place == UINT32_MAX ? 0 : MIN((int)places[place].follow_count, wide / 2);
				// Vertices with many bones may have to do without the least of them.
				LocalVector<Influence> old;
				float all = 0.0f;
				for (int k = 0; k < narrow; k++) {
					if (weights[i * narrow + k] > 0.0f) {
						old.push_back({ uint32_t(bones[i * narrow + k]), weights[i * narrow + k] });
						all += weights[i * narrow + k];
					}
				}
				float kept = all;
				if ((int)old.size() > wide - added) {
					old.sort_custom<Heavier>();
					old.resize(wide - added);
					kept = 0.0f;
					for (const Influence &influence : old) {
						kept += influence.weight;
					}
				}
				for (uint32_t k = 0; k < old.size(); k++) {
					bone[i * wide + k] = old[k].bind;
					weight[i * wide + k] = old[k].weight * (all / kept);
				}
				for (int k = 0; k < added; k++) {
					const Influence &influence = follows[places[place].follow_from + k];
					bone[i * wide + old.size() + k] = bind_bones.size() + influence.bind;
					weight[i * wide + old.size() + k] = influence.weight;
				}
			}
			arrays[Mesh::ARRAY_BONES] = new_bones;
			arrays[Mesh::ARRAY_WEIGHTS] = new_weights;
			flags |= Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS;
		}
		own_mesh->add_surface_from_arrays(source_mesh->surface_get_primitive_type(s), arrays, source_mesh->surface_get_blend_shape_arrays(s), source_mesh->surface_get_lods(s), flags);
		ERR_FAIL_COND(own_mesh->get_surface_count() != s + 1);
		own_mesh->surface_set_material(s, source_mesh->surface_get_material(s));
	}
}

// One capsule for each larger bone, as wide as the body around it.
void MathdotCloth3D::_find_bodies(const LocalVector<int> &p_main_bone, const LocalVector<float> &p_loose) {
	Skeleton3D *skeleton = get_skeleton();

	if (collide_with_body) {
		LocalVector<LocalVector<uint32_t>> around;
		around.resize(skeleton->get_bone_count());
		LocalVector<bool> under_cloth;
		under_cloth.resize(skeleton->get_bone_count());
		for (bool &u : under_cloth) {
			u = false;
		}
		LocalVector<Transform3D> to_bone;
		to_bone.resize(skeleton->get_bone_count());
		for (uint32_t i = 0; i < bind_bones.size(); i++) {
			if (bind_bones[i] >= 0) {
				to_bone[bind_bones[i]] = bind_poses[i];
			}
		}
		for (uint32_t i = 0; i < points.size(); i++) {
			if (p_main_bone[i] < 0) {
				continue;
			}
			if (p_loose[i] <= 0.0f) {
				around[p_main_bone[i]].push_back(i);
			} else {
				under_cloth[p_main_bone[i]] = true;
			}
		}
		for (int bone = 0; bone < skeleton->get_bone_count(); bone++) {
			if (loose_from == LOOSE_FROM_BONES && loose_bones.has(skeleton->get_bone_name(bone))) {
				continue;
			}
			// Toward the farthest child.
			Vector3 along;
			for (int child : skeleton->get_bone_children(bone)) {
				const Vector3 to = skeleton->get_bone_rest(child).origin;
				if (to.length_squared() > along.length_squared()) {
					along = to;
				}
			}
			const LocalVector<uint32_t> &list = around[bone];
			Body body;
			body.bone = bone;
			if (list.size() >= 12) {
				LocalVector<Vector3> local;
				AABB box(to_bone[bone].xform(points[list[0]].rest), Vector3());
				for (uint32_t i : list) {
					local.push_back(to_bone[bone].xform(points[i].rest));
					box.expand_to(local[local.size() - 1]);
				}
				if (along.length_squared() < 1e-6f) {
					along = Vector3();
					along[box.get_longest_axis_index()] = 1.0f;
				}
				const Vector3 axis = along.normalized();
				const Vector3 middle = box.get_center();
				const Vector3 center = middle - axis * axis.dot(middle);
				LocalVector<float> heights;
				for (const Vector3 &p : local) {
					heights.push_back(axis.dot(p));
				}
				heights.sort();
				// It may be wider at one end, like a thigh.
				LocalVector<float> widths[2];
				for (const Vector3 &p : local) {
					const float height = axis.dot(p);
					widths[height > heights[heights.size() / 2] ? 1 : 0].push_back((p - center - axis * height).length());
				}
				for (int j = 0; j < 2; j++) {
					if (widths[j].is_empty()) {
						SWAP(widths[0], widths[1]);
					}
					widths[j].sort();
					body.radius[j] = widths[j][widths[j].size() * 3 / 4];
				}
				const float low = heights[heights.size() / 20], high = heights[heights.size() - 1 - heights.size() / 20];
				const float half = (high - low) * 0.5f;
				// Round at its free ends. At a joint it goes on into the next bone.
				body.ends[0] = center + axis * (low + (skeleton->get_bone_parent(bone) >= 0 ? 0.0f : MIN(body.radius[0], half)));
				body.ends[1] = center + axis * (high - (!skeleton->get_bone_children(bone).is_empty() ? 0.0f : MIN(body.radius[1], half)));
			} else if (under_cloth[bone] && along.length() > 0.1f) {
				// Nothing but cloth around it, for example a leg in a long robe that was modeled without legs.
				body.ends[1] = along;
				body.radius[0] = along.length() * 0.17f;
				body.radius[1] = along.length() * 0.13f;
			} else {
				continue;
			}
			if (MAX(body.radius[0], body.radius[1]) > 0.02f) {
				bodies.push_back(body);
			}
		}
	}

	for (int i = 0; i < get_child_count(); i++) {
		SpringBoneCollision3D *collision = Object::cast_to<SpringBoneCollision3D>(get_child(i));
		SpringBoneCollisionSphere3D *sphere = Object::cast_to<SpringBoneCollisionSphere3D>(collision);
		SpringBoneCollisionCapsule3D *capsule = Object::cast_to<SpringBoneCollisionCapsule3D>(collision);
		if ((sphere && !sphere->is_inside()) || (capsule && !capsule->is_inside())) {
			Body body;
			body.node = collision->get_instance_id();
			body.radius[0] = sphere ? sphere->get_radius() : capsule->get_radius();
			body.radius[1] = body.radius[0];
			bodies.push_back(body);
		}
	}
}

// The ends of the capsule in the space of the skeleton.
bool MathdotCloth3D::_get_body_ends(const Body &p_body, Skeleton3D *p_skeleton, bool p_rest, Vector3 *r_ends) const {
	if (p_body.bone >= 0) {
		const Transform3D pose = p_rest ? p_skeleton->get_bone_global_rest(p_body.bone) : p_skeleton->get_bone_global_pose(p_body.bone);
		r_ends[0] = pose.xform(p_body.ends[0]);
		r_ends[1] = pose.xform(p_body.ends[1]);
		return true;
	}
	SpringBoneCollision3D *collision = ObjectDB::get_instance<SpringBoneCollision3D>(p_body.node);
	if (!collision) {
		return false;
	}
	Transform3D pose;
	if (collision->get_bone() >= 0) {
		pose = p_rest ? p_skeleton->get_bone_global_rest(collision->get_bone()) : p_skeleton->get_bone_global_pose(collision->get_bone());
		pose = pose * Transform3D(Basis(collision->get_rotation_offset()), collision->get_position_offset());
	} else {
		pose = p_skeleton->get_global_transform().affine_inverse() * collision->get_global_transform();
	}
	r_ends[0] = pose.origin;
	r_ends[1] = pose.origin;
	if (SpringBoneCollisionCapsule3D *capsule = Object::cast_to<SpringBoneCollisionCapsule3D>(collision)) {
		const Vector3 half = pose.basis.get_column(1) * MAX(capsule->get_height() * 0.5f - capsule->get_radius(), 0.0f);
		r_ends[0] -= half;
		r_ends[1] += half;
	}
	return true;
}

// Cloth is never pushed farther out than where it was modeled.
void MathdotCloth3D::_find_room() {
	Skeleton3D *skeleton = get_skeleton();
	solver.capsules.resize(bodies.size());
	solver.room.resize(points.size() * bodies.size());
	rest_distance.resize(points.size() * bodies.size());
	LocalVector<Transform3D> rest_poses;
	for (uint32_t i = 0; i < bind_bones.size(); i++) {
		rest_poses.push_back(bind_bones[i] >= 0 ? skeleton->get_bone_global_rest(bind_bones[i]) * bind_poses[i] : Transform3D());
	}
	for (uint32_t j = 0; j < bodies.size(); j++) {
		Vector3 ends[2];
		const bool found = _get_body_ends(bodies[j], skeleton, true, ends);
		const Vector3 axis = ends[1] - ends[0];
		for (uint32_t i = 0; i < points.size(); i++) {
			float &room = solver.room[j * points.size() + i];
			room = 0.0f;
			rest_distance[i * bodies.size() + j] = 1e20f;
			if (!found) {
				continue;
			}
			Vector3 at;
			for (uint32_t k = 0; k < points[i].bone_count; k++) {
				const Influence &influence = influences[points[i].bone_from + k];
				at += rest_poses[influence.bind].xform(points[i].rest) * influence.weight;
			}
			const float along = CLAMP((at - ends[0]).dot(axis) / MAX(axis.length_squared(), 1e-9f), 0.0f, 1.0f);
			const float distance = at.distance_to(ends[0] + axis * along);
			rest_distance[i * bodies.size() + j] = distance;
			// Deep inside: it wasn't modeled to go around this.
			room = distance < Math::lerp(bodies[j].radius[0], bodies[j].radius[1], along) * 0.5f ? 0.0f : distance;
		}
	}
}

// A cape gives way more than the robe under it, which has the body behind it.
void MathdotCloth3D::_find_outer_layers() {
	HashMap<uint32_t, Vector2> away; // For each piece, the sum of its distances to the body, and its points.
	for (uint32_t i = 0; i < points.size() && bodies.size() > 0 && solver.layers.size() > 0; i++) {
		float nearest = 1e20f;
		for (uint32_t j = 0; j < bodies.size(); j++) {
			nearest = MIN(nearest, rest_distance[i * bodies.size() + j]);
		}
		away[solver.island[i]] += Vector2(nearest, 1.0f);
	}
	for (MathdotClothSolver::Layer &layer : solver.layers) {
		const Vector2 *base = away.getptr(layer.base);
		const Vector2 *other = away.getptr(layer.other);
		if (base && other) {
			layer.base_moves = base->x * other->y < other->x * base->y ? 0.15f : 0.85f;
		}
	}
}

// For each point, the two of its neighbors that are farthest apart.
void MathdotCloth3D::_find_sides() {
	LocalVector<LocalVector<uint32_t>> around;
	around.resize(points.size());
	for (uint32_t i = 0; i < points.size(); i++) {
		around[i].push_back(i);
	}
	for (const MathdotClothSolver::Link &link : solver.links) {
		around[link.a].push_back(link.b);
		around[link.b].push_back(link.a);
	}
	for (uint32_t i = 0; i < points.size(); i++) {
		float most = -1.0f;
		for (uint32_t a : around[i]) {
			for (uint32_t b : around[i]) {
				const float distance = points[a].rest.distance_squared_to(points[b].rest);
				if (a < b && distance > most) {
					most = distance;
					points[i].side[0] = a;
					points[i].side[1] = b;
				}
			}
		}
	}
}

// Takes what is needed from the scene. Returns if anything moved since the last time.
bool MathdotCloth3D::_read_poses() {
	Skeleton3D *skeleton = get_skeleton();
	bool moved = now.place != now.last_place;
	now.bind_poses.resize(bind_bones.size());
	for (uint32_t i = 0; i < bind_bones.size(); i++) {
		const Transform3D pose = bind_bones[i] >= 0 ? skeleton->get_bone_global_pose(bind_bones[i]) * bind_poses[i] : Transform3D();
		moved = moved || pose != now.bind_poses[i];
		now.bind_poses[i] = pose;
	}
	ends_before = ends;
	for (uint32_t j = 0; j < bodies.size(); j++) {
		_get_body_ends(bodies[j], skeleton, false, &ends[j * 2]);
		moved = moved || ends[j * 2] != ends_before[j * 2] || ends[j * 2 + 1] != ends_before[j * 2 + 1];
	}
	return moved;
}

// The bones of the skin as the skeleton leaves them, after all that changes it.
void MathdotCloth3D::_write_poses() {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	Skeleton3D *skeleton = ObjectDB::get_instance<Skeleton3D>(skeleton_id);
	if (!built || !skeleton) {
		return;
	}
	for (uint32_t i = 0; i < bind_bones.size(); i++) {
		Transform3D pose;
		if (bind_bones[i] >= 0 && bind_bones[i] < skeleton->get_bone_count()) {
			pose = bind_poses[i];
			const Vector3 scale = skeleton->get_bone_skin_scale(bind_bones[i]);
			if (scale != Vector3(1, 1, 1)) {
				pose = pose.scaled(scale);
			}
			pose = skeleton->get_bone_global_pose(bind_bones[i]) * pose;
		}
		RS::get_singleton()->skeleton_bone_set_transform(own_skeleton, i, pose);
	}
	frame_usec += OS::get_singleton()->get_ticks_usec() - start;
}

// Whether the camera could see it now or very soon.
bool MathdotCloth3D::_is_in_sight(const Transform3D &p_place) const {
	const Camera3D *camera = is_inside_tree() ? get_viewport()->get_camera_3d() : nullptr;
	if (!camera) {
		return true;
	}
	const AABB box = p_place.xform(own_mesh->get_aabb());
	const float radius = box.size.length() * 0.5f + reach + 1.0f;
	for (const Plane &plane : camera->get_frustum()) {
		if (plane.distance_to(box.get_center()) > radius) {
			return false;
		}
	}
	return true;
}

_FORCE_INLINE_ Transform3D MathdotCloth3D::_blend(const Point &p_point, const LocalVector<Transform3D> &p_poses) const {
	if (p_point.bone_count == 0) {
		return Transform3D();
	}
	Transform3D blended(Basis(0, 0, 0, 0, 0, 0, 0, 0, 0), Vector3());
	for (uint32_t k = 0; k < p_point.bone_count; k++) {
		const Influence &influence = influences[p_point.bone_from + k];
		const Transform3D &pose = p_poses[influence.bind];
		for (int row = 0; row < 3; row++) {
			blended.basis.rows[row] += pose.basis.rows[row] * influence.weight;
		}
		blended.origin += pose.origin * influence.weight;
	}
	return blended;
}

// Runs on a thread of its own, and touches nothing but the solver, the offsets and the frame.
void MathdotCloth3D::_simulate(void *p_userdata) {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	if (frame.guessed) {
		// The last step was made for where the body was likely to be. Now it is known where it is. Without
		// this, each wrong guess would shake the cloth.
		for (uint32_t i = 0; i < points.size(); i++) {
			const Vector3 at = frame.last_place.xform(_blend(points[i], known_poses).xform(points[i].rest));
			const Vector3 shift = at - solver.target_from[i];
			solver.position[i] += shift;
			solver.previous[i] += shift;
			solver.target_from[i] = at;
		}
	}
	for (uint32_t i = 0; i < points.size(); i++) {
		poses[i] = frame.place * _blend(points[i], frame.bind_poses);
		solver.target[i] = poses[i].xform(points[i].rest);
	}

	const bool free = !frame.restart && frame.seen;
	if (frame.restart) {
		solver.reset();
		for (MathdotClothSolver::Capsule &capsule : solver.capsules) {
			capsule.from[0] = capsule.to[0];
			capsule.from[1] = capsule.to[1];
		}
	} else if (!frame.seen) {
		solver.go_along(frame.delta);
	} else {
		if (frame.carried > 0.0f && frame.place != frame.last_place) {
			// Take the cloth along for a part of the way, and of the turn.
			const Transform3D moved = frame.place * frame.last_place.affine_inverse();
			const float share = frame.carried;
			for (uint32_t i = 0; i < points.size(); i++) {
				solver.position[i] = solver.position[i].lerp(moved.xform(solver.position[i]), share);
				solver.previous[i] = solver.previous[i].lerp(moved.xform(solver.previous[i]), share);
				solver.target_from[i] = solver.target_from[i].lerp(moved.xform(solver.target_from[i]), share);
			}
			for (MathdotClothSolver::Capsule &capsule : solver.capsules) {
				for (Vector3 &end : capsule.from) {
					end = end.lerp(moved.xform(end), share);
				}
			}
		}
		solver.step(frame.delta);
	}

	// Each point carries the mesh around it, moved and turned as the cloth has at that point.
	if (free) {
		_find_normals(solver.target, solver.triangles, target_normals);
		_find_normals(solver.position, solver.triangles, normals);
	}
	const Basis back = frame.place.basis.inverse();
	float *rows = offsets.ptrw();
	for (uint32_t i = 0; i < points.size(); i++) {
		if (!free || solver.is_held(i)) {
			for (int k = 0; k < 12; k++) {
				rows[i * 12 + k] = 0.0f;
			}
			continue;
		}
		const Point &point = points[i];
		Basis turned = poses[i].basis;
		const Vector3 &n0 = target_normals[i];
		const Vector3 &n1 = normals[i];
		const Vector3 a0 = n0.cross(solver.target[point.side[1]] - solver.target[point.side[0]]);
		const Vector3 a1 = n1.cross(solver.position[point.side[1]] - solver.position[point.side[0]]);
		const float length0 = a0.length(), length1 = a1.length();
		if (length0 > 1e-6f && length1 > 1e-6f) {
			const Vector3 u0 = a0 / length0, u1 = a1 / length1;
			const Vector3 v0 = u0.cross(n0), v1 = u1.cross(n1);
			Basis turn;
			for (int row = 0; row < 3; row++) {
				turn.rows[row] = n0 * n1[row] + u0 * u1[row] + v0 * v1[row];
			}
			turned = turn * turned;
		}
		const Vector3 origin = solver.position[i] - turned.xform(point.rest);
		const Basis added = back * (turned - poses[i].basis);
		const Vector3 moved = back.xform(origin - poses[i].origin);
		for (int row = 0; row < 3; row++) {
			rows[i * 12 + row * 4] = added.rows[row].x;
			rows[i * 12 + row * 4 + 1] = added.rows[row].y;
			rows[i * 12 + row * 4 + 2] = added.rows[row].z;
			rows[i * 12 + row * 4 + 3] = moved[row];
		}
	}
	fastest = solver.get_fastest();
	simulation_usec = OS::get_singleton()->get_ticks_usec() - start;
}

void MathdotCloth3D::_finish_simulation() {
	if (simulating != WorkerThreadPool::INVALID_TASK_ID) {
		WorkerThreadPool::get_singleton()->wait_for_task_completion(simulating);
		simulating = WorkerThreadPool::INVALID_TASK_ID;
	}
}

void MathdotCloth3D::_write_offsets() {
	SWAP(offsets, offsets_drawn);
	RS::get_singleton()->skeleton_bones_set_transforms(own_skeleton, bind_bones.size(), offsets_drawn);
}

// Only here for a simulation that isn't for the next frame but for this one.
void MathdotCloth3D::_before_draw() {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	if (draw_waits) {
		draw_waits = false;
		_finish_simulation();
		_write_offsets();
	}
	last_frame_usec = frame_usec + OS::get_singleton()->get_ticks_usec() - start;
	frame_usec = 0;
}

void MathdotCloth3D::_process_modification(double p_delta) {
	const uint64_t start = OS::get_singleton()->get_ticks_usec();
	_start_frame(p_delta);
	frame_usec += OS::get_singleton()->get_ticks_usec() - start;
}

void MathdotCloth3D::_start_frame(double p_delta) {
	_finish_simulation();
	Skeleton3D *skeleton = get_skeleton();
	if (!skeleton || Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	MeshInstance3D *mesh_instance = Object::cast_to<MeshInstance3D>(get_node_or_null(mesh_instance_path));
	if (built && (!mesh_instance || mesh_instance->get_instance_id() != mesh_instance_id || mesh_instance->get_mesh() != own_mesh || mesh_instance->get_skin_reference() != skin_reference)) {
		dirty = true; // Something else was put in its place.
	}
	if (dirty) {
		_clear();
		dirty = false;
		if (mesh_instance && !_build(mesh_instance)) {
			_clear();
		}
	}
	if (!built) {
		return;
	}

	if (!mesh_instance->is_visible_in_tree()) {
		first_frame = true;
		return;
	}
	if (p_delta <= 0.0 && !first_frame) {
		return; // The pose was changed a second time in this frame. The cloth keeps its distance to it.
	}

	now.last_place = now.place;
	now.place = mesh_instance->get_global_transform();
	now.delta = p_delta;
	poses_before = now.bind_poses;
	const bool moved = _read_poses();
	const Vector3 origin = now.place.origin;
	const bool restart = first_frame || origin.distance_to(now.last_place.origin) > teleport_distance || p_delta > 0.25;
	if (restart) {
		first_frame = first_frame && p_delta <= 0.0; // It may still be put in its place before the first real frame.
	}

	// Cloth that hangs still, on something that stands still, needs nothing.
	still_frames = moved || restart || wind != Vector3() || fastest > 2e-5f ? 0 : still_frames + 1;
	if (still_frames > 10) {
		return;
	}

	const bool do_ahead = ahead && !restart && p_delta > 0.0;
	if (do_ahead) {
		// What was worked out while the last frame was drawn.
		_write_offsets();
	}

	// The step to do now. If it is for the next frame, everything most likely goes on as it did.
	frame.last_place = restart || do_ahead ? now.place : now.last_place;
	frame.guessed = do_ahead;
	frame.place = now.place;
	frame.bind_poses = now.bind_poses;
	if (do_ahead) {
		known_poses = now.bind_poses;
		for (uint32_t i = 0; i < frame.bind_poses.size(); i++) {
			Transform3D &pose = frame.bind_poses[i];
			pose.basis += now.bind_poses[i].basis - poses_before[i].basis;
			pose.origin += now.bind_poses[i].origin - poses_before[i].origin;
		}
		frame.place = now.place * now.last_place.affine_inverse() * now.place;
	}
	frame.delta = p_delta;
	frame.carried = 1.0f - body_motion;
	frame.restart = restart;
	frame.seen = !rest_out_of_sight || _is_in_sight(now.place);
	for (uint32_t j = 0; j < bodies.size(); j++) {
		for (int k = 0; k < 2; k++) {
			const Vector3 &end_now = ends[j * 2 + k];
			const Vector3 end = do_ahead ? end_now + (end_now - ends_before[j * 2 + k]) : end_now;
			solver.capsules[j].to[k] = frame.place.xform(end);
			if (do_ahead) {
				solver.capsules[j].from[k] = now.place.xform(end_now);
			}
			// Between two points the cloth is straight, and a little nearer to a round body than they are.
			solver.capsules[j].radius[k] = bodies[j].radius[k] + thickness + spacing * spacing / (8.0f * MAX(bodies[j].radius[k], 0.03f));
		}
	}

	time += p_delta;
	const float gust = 1.0f + wind_gusts * (0.5f * Math::sin(time * 1.7 + origin.x * 0.3) + 0.3f * Math::sin(time * 4.1 + origin.z * 0.7) + 0.2f * Math::sin(time * 9.3 + origin.x));
	solver.gravity = Vector3(GLOBAL_GET_CACHED(Vector3, "physics/3d/default_gravity_vector")) * (float(GLOBAL_GET_CACHED(float, "physics/3d/default_gravity")) * gravity_scale);
	solver.wind = wind * gust;
	if (!restart && p_delta > 0.0) {
		solver.wind -= (frame.place.origin - frame.last_place.origin) * ((1.0f - body_motion) / p_delta); // The air doesn't come along.
	}
	solver.wind_grip = wind_grip;
	solver.damping = damping;
	solver.follow = follow;
	solver.friction = friction;
	solver.substeps = substeps;
	solver.layer_distance = thickness;

	simulating = WorkerThreadPool::get_singleton()->add_template_task(this, &MathdotCloth3D::_simulate, (void *)nullptr, true, SNAME("MathdotCloth3D"));
	draw_waits = !do_ahead;
}

void MathdotCloth3D::_set_active(bool p_active) {
	if (!p_active) {
		_clear();
	}
	dirty = true;
}

void MathdotCloth3D::_skeleton_changed(Skeleton3D *p_old, Skeleton3D *p_new) {
	_clear();
	dirty = true;
}

void MathdotCloth3D::_notification(int p_what) {
	switch (p_what) {
		case NOTIFICATION_EXIT_TREE:
		case NOTIFICATION_PREDELETE: {
			_clear();
			dirty = true;
		} break;
		case NOTIFICATION_CHILD_ORDER_CHANGED: {
			dirty = true;
		} break;
	}
}

void MathdotCloth3D::reset() {
	first_frame = true;
}

int MathdotCloth3D::get_point_count() const {
	return places.size();
}

int MathdotCloth3D::get_simulated_point_count() const {
	return points.size();
}

float MathdotCloth3D::get_simulation_time() const {
	const_cast<MathdotCloth3D *>(this)->_finish_simulation();
	return simulation_usec * 0.001f;
}

float MathdotCloth3D::get_frame_time() const {
	return last_frame_usec * 0.001f;
}

PackedVector3Array MathdotCloth3D::_get_places(bool p_animated) const {
	PackedVector3Array result;
	if (!built) {
		return result;
	}
	const_cast<MathdotCloth3D *>(this)->_finish_simulation();
	for (const Place &place : places) {
		Vector3 at;
		for (uint32_t k = 0; k < place.bone_count; k++) {
			const Influence &influence = influences[place.bone_from + k];
			at += now.bind_poses[influence.bind].xform(place.rest) * influence.weight;
		}
		for (uint32_t k = 0; k < (p_animated ? 0 : place.follow_count); k++) {
			const Influence &influence = follows[place.follow_from + k];
			const float *rows = offsets_drawn.ptr() + influence.bind * 12;
			for (int row = 0; row < 3; row++) {
				at[row] += (rows[row * 4] * place.rest.x + rows[row * 4 + 1] * place.rest.y + rows[row * 4 + 2] * place.rest.z + rows[row * 4 + 3]) * influence.weight;
			}
		}
		result.push_back(now.place.xform(at));
	}
	return result;
}

PackedVector3Array MathdotCloth3D::get_points() const {
	return _get_places(false);
}

PackedVector3Array MathdotCloth3D::get_animated_points() const {
	return _get_places(true);
}

PackedStringArray MathdotCloth3D::get_configuration_warnings() const {
	PackedStringArray warnings = SkeletonModifier3D::get_configuration_warnings();
	if (!Object::cast_to<MeshInstance3D>(get_node_or_null(mesh_instance_path))) {
		warnings.push_back(RTR("Choose the MeshInstance3D that has the cloth on it, in \"Mesh Instance\"."));
	}
	return warnings;
}

void MathdotCloth3D::_validate_property(PropertyInfo &p_property) const {
	if ((p_property.name == "loose_texture" && loose_from != LOOSE_FROM_TEXTURE) ||
			(p_property.name == "loose_bones" && loose_from != LOOSE_FROM_BONES) ||
			((p_property.name == "loose_height" || p_property.name == "loose_fade") && loose_from != LOOSE_FROM_HEIGHT)) {
		p_property.usage = PROPERTY_USAGE_NO_EDITOR;
	}
}

void MathdotCloth3D::set_mesh_instance(const NodePath &p_path) {
	mesh_instance_path = p_path;
	_make_dirty();
	update_configuration_warnings();
}

NodePath MathdotCloth3D::get_mesh_instance() const {
	return mesh_instance_path;
}

void MathdotCloth3D::set_surface(int p_surface) {
	surface = p_surface;
	_make_dirty();
}

int MathdotCloth3D::get_surface() const {
	return surface;
}

void MathdotCloth3D::set_loose_from(LooseFrom p_from) {
	loose_from = p_from;
	_make_dirty();
	notify_property_list_changed();
}

MathdotCloth3D::LooseFrom MathdotCloth3D::get_loose_from() const {
	return loose_from;
}

void MathdotCloth3D::set_loose_texture(const Ref<Texture2D> &p_texture) {
	loose_texture = p_texture;
	_make_dirty();
}

Ref<Texture2D> MathdotCloth3D::get_loose_texture() const {
	return loose_texture;
}

void MathdotCloth3D::set_loose_bones(const PackedStringArray &p_bones) {
	loose_bones = p_bones;
	_make_dirty();
}

PackedStringArray MathdotCloth3D::get_loose_bones() const {
	return loose_bones;
}

void MathdotCloth3D::set_loose_height(float p_height) {
	loose_height = p_height;
	_make_dirty();
}

float MathdotCloth3D::get_loose_height() const {
	return loose_height;
}

void MathdotCloth3D::set_loose_fade(float p_fade) {
	loose_fade = p_fade;
	_make_dirty();
}

float MathdotCloth3D::get_loose_fade() const {
	return loose_fade;
}

void MathdotCloth3D::set_reach(float p_reach) {
	reach = p_reach;
	_make_dirty();
}

float MathdotCloth3D::get_reach() const {
	return reach;
}

void MathdotCloth3D::set_follow(float p_follow) {
	follow = p_follow;
}

float MathdotCloth3D::get_follow() const {
	return follow;
}

void MathdotCloth3D::set_stiffness(float p_stiffness) {
	stiffness = p_stiffness;
	_make_dirty();
}

float MathdotCloth3D::get_stiffness() const {
	return stiffness;
}

void MathdotCloth3D::set_stretch(float p_stretch) {
	stretch = p_stretch;
	_make_dirty();
}

float MathdotCloth3D::get_stretch() const {
	return stretch;
}

void MathdotCloth3D::set_damping(float p_damping) {
	damping = p_damping;
}

float MathdotCloth3D::get_damping() const {
	return damping;
}

void MathdotCloth3D::set_gravity_scale(float p_scale) {
	gravity_scale = p_scale;
}

float MathdotCloth3D::get_gravity_scale() const {
	return gravity_scale;
}

void MathdotCloth3D::set_body_motion(float p_motion) {
	body_motion = p_motion;
}

float MathdotCloth3D::get_body_motion() const {
	return body_motion;
}

void MathdotCloth3D::set_substeps(int p_substeps) {
	substeps = CLAMP(p_substeps, 1, 64);
}

int MathdotCloth3D::get_substeps() const {
	return substeps;
}

void MathdotCloth3D::set_most_points(int p_points) {
	most_points = MAX(p_points, 8);
	_make_dirty();
}

int MathdotCloth3D::get_most_points() const {
	return most_points;
}

void MathdotCloth3D::set_simulate_ahead(bool p_enable) {
	ahead = p_enable;
}

bool MathdotCloth3D::is_simulating_ahead() const {
	return ahead;
}

void MathdotCloth3D::set_rest_out_of_sight(bool p_enable) {
	rest_out_of_sight = p_enable;
}

bool MathdotCloth3D::is_resting_out_of_sight() const {
	return rest_out_of_sight;
}

void MathdotCloth3D::set_teleport_distance(float p_distance) {
	teleport_distance = p_distance;
}

float MathdotCloth3D::get_teleport_distance() const {
	return teleport_distance;
}

void MathdotCloth3D::set_wind(const Vector3 &p_wind) {
	wind = p_wind;
}

Vector3 MathdotCloth3D::get_wind() const {
	return wind;
}

void MathdotCloth3D::set_wind_gusts(float p_gusts) {
	wind_gusts = p_gusts;
}

float MathdotCloth3D::get_wind_gusts() const {
	return wind_gusts;
}

void MathdotCloth3D::set_wind_grip(float p_grip) {
	wind_grip = p_grip;
}

float MathdotCloth3D::get_wind_grip() const {
	return wind_grip;
}

void MathdotCloth3D::set_collide_with_body(bool p_enable) {
	collide_with_body = p_enable;
	_make_dirty();
}

bool MathdotCloth3D::is_colliding_with_body() const {
	return collide_with_body;
}

void MathdotCloth3D::set_thickness(float p_thickness) {
	thickness = p_thickness;
	_make_dirty();
}

float MathdotCloth3D::get_thickness() const {
	return thickness;
}

void MathdotCloth3D::set_friction(float p_friction) {
	friction = p_friction;
}

float MathdotCloth3D::get_friction() const {
	return friction;
}

void MathdotCloth3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_mesh_instance", "path"), &MathdotCloth3D::set_mesh_instance);
	ClassDB::bind_method(D_METHOD("get_mesh_instance"), &MathdotCloth3D::get_mesh_instance);
	ClassDB::bind_method(D_METHOD("set_surface", "surface"), &MathdotCloth3D::set_surface);
	ClassDB::bind_method(D_METHOD("get_surface"), &MathdotCloth3D::get_surface);
	ClassDB::bind_method(D_METHOD("set_loose_from", "from"), &MathdotCloth3D::set_loose_from);
	ClassDB::bind_method(D_METHOD("get_loose_from"), &MathdotCloth3D::get_loose_from);
	ClassDB::bind_method(D_METHOD("set_loose_texture", "texture"), &MathdotCloth3D::set_loose_texture);
	ClassDB::bind_method(D_METHOD("get_loose_texture"), &MathdotCloth3D::get_loose_texture);
	ClassDB::bind_method(D_METHOD("set_loose_bones", "bones"), &MathdotCloth3D::set_loose_bones);
	ClassDB::bind_method(D_METHOD("get_loose_bones"), &MathdotCloth3D::get_loose_bones);
	ClassDB::bind_method(D_METHOD("set_loose_height", "height"), &MathdotCloth3D::set_loose_height);
	ClassDB::bind_method(D_METHOD("get_loose_height"), &MathdotCloth3D::get_loose_height);
	ClassDB::bind_method(D_METHOD("set_loose_fade", "fade"), &MathdotCloth3D::set_loose_fade);
	ClassDB::bind_method(D_METHOD("get_loose_fade"), &MathdotCloth3D::get_loose_fade);
	ClassDB::bind_method(D_METHOD("set_reach", "reach"), &MathdotCloth3D::set_reach);
	ClassDB::bind_method(D_METHOD("get_reach"), &MathdotCloth3D::get_reach);
	ClassDB::bind_method(D_METHOD("set_follow", "follow"), &MathdotCloth3D::set_follow);
	ClassDB::bind_method(D_METHOD("get_follow"), &MathdotCloth3D::get_follow);
	ClassDB::bind_method(D_METHOD("set_stiffness", "stiffness"), &MathdotCloth3D::set_stiffness);
	ClassDB::bind_method(D_METHOD("get_stiffness"), &MathdotCloth3D::get_stiffness);
	ClassDB::bind_method(D_METHOD("set_stretch", "stretch"), &MathdotCloth3D::set_stretch);
	ClassDB::bind_method(D_METHOD("get_stretch"), &MathdotCloth3D::get_stretch);
	ClassDB::bind_method(D_METHOD("set_damping", "damping"), &MathdotCloth3D::set_damping);
	ClassDB::bind_method(D_METHOD("get_damping"), &MathdotCloth3D::get_damping);
	ClassDB::bind_method(D_METHOD("set_gravity_scale", "scale"), &MathdotCloth3D::set_gravity_scale);
	ClassDB::bind_method(D_METHOD("get_gravity_scale"), &MathdotCloth3D::get_gravity_scale);
	ClassDB::bind_method(D_METHOD("set_body_motion", "motion"), &MathdotCloth3D::set_body_motion);
	ClassDB::bind_method(D_METHOD("get_body_motion"), &MathdotCloth3D::get_body_motion);
	ClassDB::bind_method(D_METHOD("set_substeps", "substeps"), &MathdotCloth3D::set_substeps);
	ClassDB::bind_method(D_METHOD("get_substeps"), &MathdotCloth3D::get_substeps);
	ClassDB::bind_method(D_METHOD("set_most_points", "points"), &MathdotCloth3D::set_most_points);
	ClassDB::bind_method(D_METHOD("get_most_points"), &MathdotCloth3D::get_most_points);
	ClassDB::bind_method(D_METHOD("set_simulate_ahead", "enable"), &MathdotCloth3D::set_simulate_ahead);
	ClassDB::bind_method(D_METHOD("is_simulating_ahead"), &MathdotCloth3D::is_simulating_ahead);
	ClassDB::bind_method(D_METHOD("set_rest_out_of_sight", "enable"), &MathdotCloth3D::set_rest_out_of_sight);
	ClassDB::bind_method(D_METHOD("is_resting_out_of_sight"), &MathdotCloth3D::is_resting_out_of_sight);
	ClassDB::bind_method(D_METHOD("set_teleport_distance", "distance"), &MathdotCloth3D::set_teleport_distance);
	ClassDB::bind_method(D_METHOD("get_teleport_distance"), &MathdotCloth3D::get_teleport_distance);
	ClassDB::bind_method(D_METHOD("set_wind", "wind"), &MathdotCloth3D::set_wind);
	ClassDB::bind_method(D_METHOD("get_wind"), &MathdotCloth3D::get_wind);
	ClassDB::bind_method(D_METHOD("set_wind_gusts", "gusts"), &MathdotCloth3D::set_wind_gusts);
	ClassDB::bind_method(D_METHOD("get_wind_gusts"), &MathdotCloth3D::get_wind_gusts);
	ClassDB::bind_method(D_METHOD("set_wind_grip", "grip"), &MathdotCloth3D::set_wind_grip);
	ClassDB::bind_method(D_METHOD("get_wind_grip"), &MathdotCloth3D::get_wind_grip);
	ClassDB::bind_method(D_METHOD("set_collide_with_body", "enable"), &MathdotCloth3D::set_collide_with_body);
	ClassDB::bind_method(D_METHOD("is_colliding_with_body"), &MathdotCloth3D::is_colliding_with_body);
	ClassDB::bind_method(D_METHOD("set_thickness", "thickness"), &MathdotCloth3D::set_thickness);
	ClassDB::bind_method(D_METHOD("get_thickness"), &MathdotCloth3D::get_thickness);
	ClassDB::bind_method(D_METHOD("set_friction", "friction"), &MathdotCloth3D::set_friction);
	ClassDB::bind_method(D_METHOD("get_friction"), &MathdotCloth3D::get_friction);
	ClassDB::bind_method(D_METHOD("reset"), &MathdotCloth3D::reset);
	ClassDB::bind_method(D_METHOD("get_point_count"), &MathdotCloth3D::get_point_count);
	ClassDB::bind_method(D_METHOD("get_simulated_point_count"), &MathdotCloth3D::get_simulated_point_count);
	ClassDB::bind_method(D_METHOD("get_simulation_time"), &MathdotCloth3D::get_simulation_time);
	ClassDB::bind_method(D_METHOD("get_frame_time"), &MathdotCloth3D::get_frame_time);
	ClassDB::bind_method(D_METHOD("get_points"), &MathdotCloth3D::get_points);
	ClassDB::bind_method(D_METHOD("get_animated_points"), &MathdotCloth3D::get_animated_points);

	ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, "mesh_instance", PROPERTY_HINT_NODE_PATH_VALID_TYPES, "MeshInstance3D"), "set_mesh_instance", "get_mesh_instance");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "surface", PROPERTY_HINT_RANGE, "-1,64,1"), "set_surface", "get_surface");

	ADD_GROUP("Loose Parts", "");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "loose_from", PROPERTY_HINT_ENUM, "Vertex Color,Texture,Bones,Height"), "set_loose_from", "get_loose_from");
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "loose_texture", PROPERTY_HINT_RESOURCE_TYPE, "Texture2D"), "set_loose_texture", "get_loose_texture");
	ADD_PROPERTY(PropertyInfo(Variant::PACKED_STRING_ARRAY, "loose_bones"), "set_loose_bones", "get_loose_bones");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "loose_height", PROPERTY_HINT_RANGE, "-10,10,0.01,or_less,or_greater,suffix:m"), "set_loose_height", "get_loose_height");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "loose_fade", PROPERTY_HINT_RANGE, "0,2,0.01,or_greater,suffix:m"), "set_loose_fade", "get_loose_fade");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "reach", PROPERTY_HINT_RANGE, "0,3,0.01,or_greater,suffix:m"), "set_reach", "get_reach");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "follow", PROPERTY_HINT_RANGE, "0,200,0.1,or_greater"), "set_follow", "get_follow");

	ADD_GROUP("Cloth", "");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "stiffness", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_stiffness", "get_stiffness");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "stretch", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_stretch", "get_stretch");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "damping", PROPERTY_HINT_RANGE, "0,10,0.01,or_greater"), "set_damping", "get_damping");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "gravity_scale", PROPERTY_HINT_RANGE, "-2,4,0.01,or_less,or_greater"), "set_gravity_scale", "get_gravity_scale");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "body_motion", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_body_motion", "get_body_motion");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "substeps", PROPERTY_HINT_RANGE, "1,32,1,or_greater"), "set_substeps", "get_substeps");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "teleport_distance", PROPERTY_HINT_RANGE, "0,10,0.01,or_greater,suffix:m"), "set_teleport_distance", "get_teleport_distance");

	ADD_GROUP("Cost", "");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "most_points", PROPERTY_HINT_RANGE, "50,20000,1,or_greater"), "set_most_points", "get_most_points");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "simulate_ahead"), "set_simulate_ahead", "is_simulating_ahead");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "rest_out_of_sight"), "set_rest_out_of_sight", "is_resting_out_of_sight");

	ADD_GROUP("Wind", "");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "wind", PROPERTY_HINT_NONE, "suffix:m/s"), "set_wind", "get_wind");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "wind_gusts", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_wind_gusts", "get_wind_gusts");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "wind_grip", PROPERTY_HINT_RANGE, "0,20,0.01,or_greater"), "set_wind_grip", "get_wind_grip");

	ADD_GROUP("Collision", "");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "collide_with_body"), "set_collide_with_body", "is_colliding_with_body");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "thickness", PROPERTY_HINT_RANGE, "0,0.2,0.001,or_greater,suffix:m"), "set_thickness", "get_thickness");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "friction", PROPERTY_HINT_RANGE, "0,1,0.01"), "set_friction", "get_friction");

	BIND_ENUM_CONSTANT(LOOSE_FROM_VERTEX_COLOR);
	BIND_ENUM_CONSTANT(LOOSE_FROM_TEXTURE);
	BIND_ENUM_CONSTANT(LOOSE_FROM_BONES);
	BIND_ENUM_CONSTANT(LOOSE_FROM_HEIGHT);
}
