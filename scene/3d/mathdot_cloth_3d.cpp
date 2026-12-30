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
#include "core/object/class_db.h"
#include "core/templates/hash_map.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/spring_bone_collision_3d.h"
#include "scene/3d/spring_bone_collision_capsule_3d.h"
#include "scene/3d/spring_bone_collision_sphere_3d.h"
#include "servers/rendering/rendering_server.h"

static uint64_t _edge_key(uint32_t p_a, uint32_t p_b) {
	return p_a < p_b ? (uint64_t(p_a) << 32) | p_b : (uint64_t(p_b) << 32) | p_a;
}

static uint32_t _pack_unorm(const Vector2 &p_value) {
	return uint32_t(CLAMP(p_value.x * 65535.0f, 0.0f, 65535.0f)) | (uint32_t(CLAMP(p_value.y * 65535.0f, 0.0f, 65535.0f)) << 16);
}

void MathdotCloth3D::_make_dirty() {
	dirty = true;
}

void MathdotCloth3D::_clear() {
	MeshInstance3D *mesh_instance = ObjectDB::get_instance<MeshInstance3D>(mesh_instance_id);
	if (mesh_instance && own_mesh.is_valid() && mesh_instance->get_mesh() == own_mesh) {
		mesh_instance->set_mesh(source_mesh);
	}
	if (mesh_instance && built) {
		RS::get_singleton()->instance_set_extra_visibility_margin(mesh_instance->get_instance(), mesh_instance->get_extra_cull_margin());
	}
	mesh_instance_id = ObjectID();
	source_mesh.unref();
	own_mesh.unref();
	solver = MathdotClothSolver();
	points.clear();
	influences.clear();
	pieces.clear();
	bodies.clear();
	bind_bones.clear();
	bind_poses.clear();
	built = false;
	first_frame = true;
}

bool MathdotCloth3D::_build(MeshInstance3D *p_mesh_instance) {
	Skeleton3D *skeleton = get_skeleton();
	source_mesh = p_mesh_instance->get_mesh();
	Ref<SkinReference> skin_reference = p_mesh_instance->get_skin_reference();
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

	// A copy of the mesh for this character alone, that can be written.
	own_mesh.instantiate();
	for (int i = 0; i < source_mesh->get_blend_shape_count(); i++) {
		own_mesh->add_blend_shape(source_mesh->get_blend_shape_name(i));
	}
	Ref<ArrayMesh> source_array_mesh = source_mesh;
	if (source_array_mesh.is_valid()) {
		own_mesh->set_blend_shape_mode(source_array_mesh->get_blend_shape_mode());
	}

	HashMap<Vector3i, uint32_t> point_at;
	LocalVector<int> main_bone;
	LocalVector<float> loose;

	// All vertices take part in finding the body and the way to what holds the cloth.
	LocalVector<uint32_t> triangles;
	LocalVector<LocalVector<Vertex>> all_vertices;

	for (int s = 0; s < source_mesh->get_surface_count(); s++) {
		const Array arrays = source_mesh->surface_get_arrays(s);
		const uint64_t source_format = source_mesh->surface_get_format(s);
		uint64_t flags = Mesh::ARRAY_FLAG_USE_DYNAMIC_UPDATE | (source_format & Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS);
		for (int i = 0; i < RSE::ARRAY_CUSTOM_COUNT; i++) {
			const int shift = Mesh::ARRAY_FORMAT_CUSTOM_BASE + i * Mesh::ARRAY_FORMAT_CUSTOM_BITS;
			flags |= source_format & (uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK) << shift);
		}
		own_mesh->add_surface_from_arrays(source_mesh->surface_get_primitive_type(s), arrays, source_mesh->surface_get_blend_shape_arrays(s), source_mesh->surface_get_lods(s), flags);
		ERR_FAIL_COND_V(own_mesh->get_surface_count() != s + 1, false);
		own_mesh->surface_set_material(s, source_mesh->surface_get_material(s));
		all_vertices.push_back(LocalVector<Vertex>());

		if ((surface >= 0 && s != surface) || source_mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES) {
			continue;
		}
		const PackedVector3Array positions = arrays[Mesh::ARRAY_VERTEX];
		const PackedVector3Array normals = arrays[Mesh::ARRAY_NORMAL];
		const PackedFloat32Array tangents = arrays[Mesh::ARRAY_TANGENT];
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

			Vertex vertex;
			vertex.index = i;
			vertex.point = point;
			vertex.normal = i < normals.size() ? normals[i] : Vector3(0, 1, 0);
			if (i * 4 + 3 < tangents.size()) {
				vertex.tangent = Vector3(tangents[i * 4], tangents[i * 4 + 1], tangents[i * 4 + 2]);
				vertex.tangent_sign = tangents[i * 4 + 3];
			}
			all_vertices[s].push_back(vertex);
		}

		if (indices.is_empty()) {
			indices.resize(count);
			for (int i = 0; i < count; i++) {
				indices.write[i] = i;
			}
		}
		for (int i = 0; i + 2 < indices.size(); i += 3) {
			const uint32_t a = all_vertices[s][indices[i]].point;
			const uint32_t b = all_vertices[s][indices[i + 1]].point;
			const uint32_t c = all_vertices[s][indices[i + 2]].point;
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
	LocalVector<Point> all_points;
	SWAP(all_points, points);
	for (uint32_t i = 0; i < all_count; i++) {
		new_number[i] = UINT32_MAX;
		if (used[i]) {
			new_number[i] = points.size();
			points.push_back(all_points[i]);
			solver.reach.push_back(loose[i] * reach);
		}
	}
	if (points.is_empty()) {
		return false;
	}
	for (uint32_t t : cloth_triangles) {
		solver.triangles.push_back(new_number[t]);
	}

	// Links along the edges, and across them against folding.
	const float bend_give = stiffness >= 1.0f ? 0.0f : 1e-3f * Math::pow(10.0f, (1.0f - CLAMP(stiffness, 0.0f, 1.0f)) * 3.0f - 3.0f);
	LocalVector<LocalVector<uint32_t>> neighbors;
	neighbors.resize(points.size());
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
				neighbors[a].push_back(b);
				neighbors[b].push_back(a);
				add_link(solver.links, a, b, stretch * 1e-4f);
			}
		}
	}

	// Which points hang together.
	LocalVector<uint32_t> island;
	{
		island.resize(points.size());
		for (uint32_t &i : island) {
			i = UINT32_MAX;
		}
		LocalVector<uint32_t> open;
		for (uint32_t i = 0; i < points.size(); i++) {
			if (island[i] != UINT32_MAX) {
				continue;
			}
			island[i] = i;
			open.push_back(i);
			while (!open.is_empty()) {
				const uint32_t from = open[open.size() - 1];
				open.resize(open.size() - 1);
				for (uint32_t to : neighbors[from]) {
					if (island[to] == UINT32_MAX) {
						island[to] = i;
						open.push_back(to);
					}
				}
			}
		}
	}

	// Cloth with an outside and an inside: keep them together.
	_update_normals(LocalVector<Vector3>(), true);
	{
		const float most = 0.04f;
		HashMap<Vector3i, LocalVector<uint32_t>> cells;
		for (uint32_t i = 0; i < points.size(); i++) {
			cells[Vector3i((points[i].rest / most).floor())].push_back(i);
		}
		for (uint32_t i = 0; i < points.size(); i++) {
			if (solver.is_held(i)) {
				continue;
			}
			uint32_t best = UINT32_MAX;
			float best_distance = most;
			const Vector3i cell = Vector3i((points[i].rest / most).floor());
			for (int n = 0; n < 27; n++) {
				const LocalVector<uint32_t> *list = cells.getptr(cell + Vector3i(n % 3 - 1, (n / 3) % 3 - 1, n / 9 - 1));
				if (!list) {
					continue;
				}
				for (uint32_t other : *list) {
					const float distance = points[i].rest.distance_to(points[other].rest);
					if (other != i && island[other] == island[i] && distance < best_distance && points[i].rest_normal.dot(points[other].rest_normal) < -0.5f && !neighbors[i].has(other)) {
						best = other;
						best_distance = distance;
					}
				}
			}
			if (best != UINT32_MAX) {
				add_link(solver.links, i, best, 0.0f);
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
				const bool in_front = (points[i].rest - points[near_point.value].rest).dot(points[near_point.value].rest_normal) > 0.0f;
				Vector3i &vote = votes[(uint64_t(island[i]) << 32) | near_point.key];
				vote.x += in_front ? 1 : -1;
				vote.y++;
				vote.z += points[i].rest_normal.dot(points[near_point.value].rest_normal) > 0.0f ? 1 : -1;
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

	// The way along the cloth to the nearest held point (Dijkstra, with a simple queue).
	{
		const uint32_t count = points.size();
		solver.held_by.resize(count);
		solver.held_length.resize(count);
		LocalVector<uint32_t> queue;
		for (uint32_t i = 0; i < count; i++) {
			const bool held = solver.is_held(i);
			solver.held_by[i] = held ? i : UINT32_MAX;
			solver.held_length[i] = held ? 0.0f : 1e20f;
			if (held) {
				queue.push_back(i);
			}
		}
		for (uint32_t at = 0; at < queue.size(); at++) {
			const uint32_t from = queue[at];
			for (uint32_t to : neighbors[from]) {
				const float length = solver.held_length[from] + points[from].rest.distance_to(points[to].rest);
				if (length < solver.held_length[to] - 1e-6f) {
					solver.held_length[to] = length;
					solver.held_by[to] = solver.held_by[from];
					queue.push_back(to);
				}
			}
		}
		for (uint32_t i = 0; i < count; i++) {
			solver.held_length[i] *= 1.02f + stretch * 0.5f;
		}
	}

	// Which vertices to write.
	for (uint32_t s = 0; s < all_vertices.size(); s++) {
		Piece piece;
		piece.surface = s;
		for (Vertex vertex : all_vertices[s]) {
			if (new_number[vertex.point] != UINT32_MAX) {
				vertex.point = new_number[vertex.point];
				piece.vertices.push_back(vertex);
			}
		}
		if (piece.vertices.is_empty()) {
			continue;
		}
		const RenderingServerTypes::SurfaceData data = RS::get_singleton()->mesh_get_surface(own_mesh->get_rid(), s);
		piece.vertex_count = data.vertex_count;
		piece.has_normal = data.format & RSE::ARRAY_FORMAT_NORMAL;
		piece.has_tangent = data.format & RSE::ARRAY_FORMAT_TANGENT;
		piece.normal_stride = RS::get_singleton()->mesh_surface_get_format_normal_tangent_stride(data.format, data.vertex_count);
		piece.normal_offset = RS::get_singleton()->mesh_surface_get_format_offset(data.format, data.vertex_count, RSE::ARRAY_NORMAL);
		piece.first = piece.vertices[0].index;
		piece.last = piece.vertices[piece.vertices.size() - 1].index;
		const uint32_t count = piece.last - piece.first + 1;
		const uint32_t stride = 3 * sizeof(float);
		ERR_FAIL_COND_V(RS::get_singleton()->mesh_surface_get_format_vertex_stride(data.format, data.vertex_count) != stride, false);
		piece.positions = data.vertex_data.slice(piece.first * stride, (piece.first + count) * stride);
		if (piece.has_normal) {
			piece.normals = data.vertex_data.slice(piece.normal_offset + piece.first * piece.normal_stride, piece.normal_offset + (piece.first + count) * piece.normal_stride);
		}
		pieces.push_back(piece);
	}

	solver.position.resize(points.size());
	solver.previous.resize(points.size());
	solver.target_from.resize(points.size());
	solver.target.resize(points.size());
	_find_room();
	_find_outer_layers();

	// Other settings of the node, like its materials, stay.
	p_mesh_instance->set_mesh(own_mesh);
	RS::get_singleton()->instance_set_extra_visibility_margin(p_mesh_instance->get_instance(), p_mesh_instance->get_extra_cull_margin() + reach);
	mesh_instance_id = p_mesh_instance->get_instance_id();
	built = true;
	first_frame = true;
	return true;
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
			float &room = solver.room[i * bodies.size() + j];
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

void MathdotCloth3D::_update_poses(MeshInstance3D *p_mesh_instance) {
	Skeleton3D *skeleton = get_skeleton();
	const Transform3D to_world = p_mesh_instance->get_global_transform();
	LocalVector<Transform3D> poses;
	for (uint32_t i = 0; i < bind_bones.size(); i++) {
		poses.push_back(bind_bones[i] >= 0 ? to_world * skeleton->get_bone_global_pose(bind_bones[i]) * bind_poses[i] : Transform3D());
	}
	for (uint32_t i = 0; i < points.size(); i++) {
		Point &point = points[i];
		Transform3D blended(Basis(0, 0, 0, 0, 0, 0, 0, 0, 0), Vector3());
		for (uint32_t k = 0; k < point.bone_count; k++) {
			const Influence &influence = influences[point.bone_from + k];
			const Transform3D &pose = poses[influence.bind];
			for (int row = 0; row < 3; row++) {
				blended.basis.rows[row] += pose.basis.rows[row] * influence.weight;
			}
			blended.origin += pose.origin * influence.weight;
		}
		if (point.bone_count == 0) {
			blended = to_world;
		}
		point.pose = blended;
		solver.target[i] = blended.xform(point.rest);
	}
	for (uint32_t j = 0; j < bodies.size(); j++) {
		Vector3 ends[2];
		_get_body_ends(bodies[j], skeleton, false, ends);
		solver.capsules[j].to[0] = to_world.xform(ends[0]);
		solver.capsules[j].to[1] = to_world.xform(ends[1]);
	}
}

void MathdotCloth3D::_update_normals(const LocalVector<Vector3> &p_positions, bool p_rest) {
	for (Point &point : points) {
		(p_rest ? point.rest_normal : point.normal) = Vector3();
	}
	const bool from_rest = p_positions.is_empty();
	const LocalVector<uint32_t> &t = solver.triangles;
	for (uint32_t i = 0; i < t.size(); i += 3) {
		const Vector3 a = from_rest ? points[t[i]].rest : p_positions[t[i]];
		const Vector3 b = from_rest ? points[t[i + 1]].rest : p_positions[t[i + 1]];
		const Vector3 c = from_rest ? points[t[i + 2]].rest : p_positions[t[i + 2]];
		const Vector3 normal = (c - a).cross(b - a);
		for (int j = 0; j < 3; j++) {
			Point &point = points[t[i + j]];
			(p_rest ? point.rest_normal : point.normal) += normal;
		}
	}
	for (Point &point : points) {
		(p_rest ? point.rest_normal : point.normal).normalize();
	}
}

void MathdotCloth3D::_write(MeshInstance3D *p_mesh_instance) {
	_update_normals(solver.target, true);
	_update_normals(solver.position, false);

	// The graphics card moves the mesh with its bones. So write where a point has
	// to be before that, to end up where the cloth is.
	LocalVector<Transform3D> back;
	back.resize(points.size());
	for (uint32_t i = 0; i < points.size(); i++) {
		back[i] = Math::is_zero_approx(points[i].pose.basis.determinant()) ? Transform3D() : points[i].pose.affine_inverse();
	}

	for (Piece &piece : pieces) {
		float *positions = (float *)piece.positions.ptrw();
		uint8_t *normals = piece.has_normal ? piece.normals.ptrw() : nullptr;
		for (const Vertex &vertex : piece.vertices) {
			const Point &point = points[vertex.point];
			const uint32_t at = vertex.index - piece.first;
			const Vector3 position = solver.is_held(vertex.point) ? point.rest : back[vertex.point].xform(solver.position[vertex.point]);
			positions[at * 3] = position.x;
			positions[at * 3 + 1] = position.y;
			positions[at * 3 + 2] = position.z;
			if (!normals) {
				continue;
			}
			// Turn what was modeled as much as the cloth has turned.
			const float together = point.rest_normal.dot(point.normal);
			Vector3 normal = vertex.normal;
			Vector3 tangent = vertex.tangent;
			if (together > -0.999f && together < 0.99999f) {
				const Quaternion turn(point.rest_normal, point.normal);
				const Basis &pose = point.pose.basis;
				const Basis &pose_back = back[vertex.point].basis;
				// Normals go through the inverse transposed.
				normal = pose.xform_inv(turn.xform(pose_back.xform_inv(normal))).normalized();
				tangent = pose_back.xform(turn.xform(pose.xform(tangent))).normalized();
			}
			uint32_t packed = _pack_unorm(normal.octahedron_encode());
			memcpy(normals + at * piece.normal_stride, &packed, 4);
			if (piece.has_tangent) {
				packed = _pack_unorm(tangent.octahedron_tangent_encode(vertex.tangent_sign));
				memcpy(normals + at * piece.normal_stride + 4, &packed, 4);
			}
		}
		RS::get_singleton()->mesh_surface_update_vertex_region(own_mesh->get_rid(), piece.surface, piece.first * 3 * sizeof(float), piece.positions);
		if (normals) {
			RS::get_singleton()->mesh_surface_update_vertex_region(own_mesh->get_rid(), piece.surface, piece.normal_offset + piece.first * piece.normal_stride, piece.normals);
		}
	}

	// The skinned mesh is only made again when a bone moves.
	Ref<SkinReference> skin_reference = p_mesh_instance->get_skin_reference();
	if (skin_reference.is_valid() && bind_bones.size() > 0 && bind_bones[0] >= 0 && RS::get_singleton()->skeleton_get_bone_count(skin_reference->get_skeleton()) > 0) {
		Transform3D pose = bind_poses[0];
		const Vector3 scale = get_skeleton()->get_bone_skin_scale(bind_bones[0]);
		if (scale != Vector3(1, 1, 1)) {
			pose = pose.scaled(scale);
		}
		RS::get_singleton()->skeleton_bone_set_transform(skin_reference->get_skeleton(), 0, get_skeleton()->get_bone_global_pose(bind_bones[0]) * pose);
	}
}

void MathdotCloth3D::_process_modification(double p_delta) {
	Skeleton3D *skeleton = get_skeleton();
	if (!skeleton || Engine::get_singleton()->is_editor_hint()) {
		return;
	}
	MeshInstance3D *mesh_instance = Object::cast_to<MeshInstance3D>(get_node_or_null(mesh_instance_path));
	if (built && (!mesh_instance || mesh_instance->get_instance_id() != mesh_instance_id || mesh_instance->get_mesh() != own_mesh)) {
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

	_update_poses(mesh_instance);

	const Transform3D place = mesh_instance->get_global_transform();
	const Vector3 origin = place.origin;
	Vector3 carried;
	if (first_frame || origin.distance_to(last_place.origin) > teleport_distance || p_delta > 0.25) {
		solver.reset();
		for (MathdotClothSolver::Capsule &capsule : solver.capsules) {
			capsule.from[0] = capsule.to[0];
			capsule.from[1] = capsule.to[1];
		}
		first_frame = first_frame && p_delta <= 0.0; // It may still be put in its place before the first real frame.
	} else if (body_motion < 1.0f && place != last_place) {
		// Take the cloth along for a part of the way, and of the turn.
		const Transform3D moved = place * last_place.affine_inverse();
		const float share = 1.0f - body_motion;
		if (p_delta > 0.0) {
			carried = (origin - last_place.origin) * (share / p_delta);
		}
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
	last_place = place;

	time += p_delta;
	const float gust = 1.0f + wind_gusts * (0.5f * Math::sin(time * 1.7 + origin.x * 0.3) + 0.3f * Math::sin(time * 4.1 + origin.z * 0.7) + 0.2f * Math::sin(time * 9.3 + origin.x));
	solver.gravity = Vector3(GLOBAL_GET_CACHED(Vector3, "physics/3d/default_gravity_vector")) * (float(GLOBAL_GET_CACHED(float, "physics/3d/default_gravity")) * gravity_scale);
	solver.wind = wind * gust - carried; // The air doesn't come along.
	solver.wind_grip = wind_grip;
	solver.damping = damping;
	solver.follow = follow;
	solver.friction = friction;
	solver.substeps = substeps;
	solver.layer_distance = thickness;
	for (uint32_t j = 0; j < bodies.size(); j++) {
		solver.capsules[j].radius[0] = bodies[j].radius[0] + thickness;
		solver.capsules[j].radius[1] = bodies[j].radius[1] + thickness;
	}
	solver.step(p_delta);
	_write(mesh_instance);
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
	return points.size();
}

PackedVector3Array MathdotCloth3D::get_points() const {
	PackedVector3Array result;
	for (const Vector3 &p : solver.position) {
		result.push_back(p);
	}
	return result;
}

PackedVector3Array MathdotCloth3D::get_animated_points() const {
	PackedVector3Array result;
	for (const Vector3 &p : solver.target) {
		result.push_back(p);
	}
	return result;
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
