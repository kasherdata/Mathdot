/**************************************************************************/
/*  fire_walls.cpp                                                        */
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

#include "fire_walls.h"

#include "core/math/convex_hull.h"
#include "core/math/face3.h"
#include "core/object/object.h"
#include "scene/main/node.h"
#include "servers/physics_3d/direct_states/physics_direct_space_state_3d.h"
#include "servers/physics_3d/physics_server_3d.h"

void MathdotFireWalls::_read(const RID &p_shape, Shape &r_shape) {
	PhysicsServer3D *ps = PhysicsServer3D::get_singleton();
	const Variant data = ps->shape_get_data(p_shape);
	r_shape.usable = true;
	switch (ps->shape_get_type(p_shape)) {
		case PS3DE::SHAPE_SPHERE: {
			r_shape.kind = KIND_BALL;
			r_shape.size = Vector3((float)data, 0, 0);
		} break;
		case PS3DE::SHAPE_BOX: {
			r_shape.kind = KIND_BOX;
			r_shape.size = data;
		} break;
		case PS3DE::SHAPE_CAPSULE:
		case PS3DE::SHAPE_CYLINDER: {
			const Dictionary numbers = data;
			const float radius = numbers["radius"];
			const float height = numbers["height"];
			const bool round = ps->shape_get_type(p_shape) == PS3DE::SHAPE_CAPSULE;
			r_shape.kind = round ? KIND_CAPSULE : KIND_CYLINDER;
			r_shape.size = Vector3(radius, MAX(0.0f, height * 0.5f - (round ? radius : 0.0f)), 0);
		} break;
		case PS3DE::SHAPE_WORLD_BOUNDARY: {
			r_shape.kind = KIND_PLANES;
			r_shape.planes.push_back(data);
			r_shape.narrowest = 1e6;
		} break;
		case PS3DE::SHAPE_CONVEX_POLYGON: {
			r_shape.kind = KIND_PLANES;
			const PackedVector3Array corners = data;
			Geometry3D::MeshData hull;
			if (corners.size() < 4 || ConvexHullComputer::convex_hull(corners, hull) != OK) {
				r_shape.usable = false;
				return;
			}
			r_shape.narrowest = 1e6;
			for (const Geometry3D::MeshData::Face &face : hull.faces) {
				bool have = false;
				for (const Plane &plane : r_shape.planes) {
					have = have || (plane.normal.dot(face.plane.normal) > 0.9999 && Math::abs(plane.d - face.plane.d) < 1e-3);
				}
				if (have) {
					continue;
				}
				r_shape.planes.push_back(face.plane);
				float deepest = 0.0;
				for (const Vector3 &corner : corners) {
					deepest = MAX(deepest, (float)-face.plane.distance_to(corner));
				}
				r_shape.narrowest = MIN(r_shape.narrowest, deepest);
			}
		} break;
		case PS3DE::SHAPE_CONCAVE_POLYGON: {
			r_shape.kind = KIND_TRIANGLES;
			r_shape.is_mesh = true;
			const Dictionary mesh = data;
			r_shape.faces = mesh["faces"];
		} break;
		case PS3DE::SHAPE_HEIGHTMAP: {
			r_shape.kind = KIND_TRIANGLES;
			r_shape.is_mesh = true;
			const Dictionary map = data;
			const int width = map["width"];
			const int depth = map["depth"];
#ifdef REAL_T_IS_DOUBLE
			const PackedFloat64Array heights = map["heights"];
#else
			const PackedFloat32Array heights = map["heights"];
#endif
			if (width < 2 || depth < 2 || heights.size() < width * depth) {
				r_shape.usable = false;
				return;
			}
			r_shape.faces.resize((width - 1) * (depth - 1) * 6);
			Vector3 *w = r_shape.faces.ptrw();
			auto at = [&](int x, int z) {
				return Vector3(x - (width - 1) * 0.5, heights[x + z * width], z - (depth - 1) * 0.5);
			};
			for (int z = 0; z < depth - 1; z++) {
				for (int x = 0; x < width - 1; x++) {
					for (const Vector3 &corner : { at(x, z), at(x + 1, z), at(x, z + 1), at(x + 1, z), at(x + 1, z + 1), at(x, z + 1) }) {
						*w++ = corner;
					}
				}
			}
		} break;
		default: {
			r_shape.usable = false;
		} break;
	}
}

void MathdotFireWalls::find(const RID &p_space, const Transform3D &p_box, const Vector3 &p_half, uint32_t p_mask, const Node *p_self, double p_delta) {
	PhysicsServer3D *ps = PhysicsServer3D::get_singleton();
	PhysicsDirectSpaceState3D *space = ps->space_get_direct_state(p_space);
	if (!space) {
		return;
	}
	if (query.is_null()) {
		query = ps->box_shape_create();
	}
	if (query_half != p_half) {
		query_half = p_half;
		ps->shape_set_data(query, p_half);
	}
	round++;
	walls.clear();
	cut = false;

	PS3DT::ShapeParameters what;
	what.shape_rid = query;
	what.transform = p_box;
	what.collision_mask = p_mask;
	PS3DT::ShapeResult found[MAX_WALLS * 2];
	const int count = space->intersect_shape(what, found, MAX_WALLS * 2);
	HashSet<Pair<RID, int>> had;
	for (int i = 0; i < count; i++) {
		const Pair<RID, int> which(found[i].rid, found[i].shape);
		if (had.has(which)) {
			continue;
		}
		had.insert(which);
		// The thing that carries the fire doesn't stop it.
		const Node *owner = Object::cast_to<Node>(found[i].get_collider());
		if (owner && (owner->is_ancestor_of(p_self) || p_self->is_ancestor_of(owner))) {
			continue;
		}
		if (walls.size() == MAX_WALLS) {
			cut = true;
			break;
		}
		Wall wall;
		wall.shape = ps->body_get_shape(which.first, which.second);
		Shape *shape = shapes.getptr(wall.shape);
		if (!shape) {
			shape = &shapes.insert(wall.shape, Shape())->value;
			_read(wall.shape, *shape);
		}
		shape->used = round;
		if (!shape->usable) {
			continue;
		}
		const Transform3D body = ps->body_get_state(which.first, PS3DE::BODY_STATE_TRANSFORM);
		wall.place = body * ps->body_get_shape_transform(which.first, which.second);

		Body *before = bodies.getptr(which.first);
		if (!before) {
			before = &bodies.insert(which.first, Body())->value;
			before->origin = body.origin;
		} else if (before->used != round) {
			wall.speed = (body.origin - before->origin) / MAX(p_delta, 0.001);
		}
		walls.push_back(wall);
	}
	// All shapes of one body moved alike, so their places are only written down at the end.
	for (const Pair<RID, int> &which : had) {
		if (Body *body = bodies.getptr(which.first)) {
			body->origin = Transform3D(ps->body_get_state(which.first, PS3DE::BODY_STATE_TRANSFORM)).origin;
			body->used = round;
		}
	}
	LocalVector<RID> gone;
	for (const KeyValue<RID, Shape> &item : shapes) {
		if (item.value.used != round) {
			gone.push_back(item.key);
		}
	}
	for (const RID &rid : gone) {
		shapes.erase(rid);
	}
	gone.clear();
	for (const KeyValue<RID, Body> &item : bodies) {
		if (item.value.used != round) {
			gone.push_back(item.key);
		}
	}
	for (const RID &rid : gone) {
		bodies.erase(rid);
	}

	// A level can be one big mesh. Only the triangles near the box count.
	for (const Wall &wall : walls) {
		Shape &shape = shapes[wall.shape];
		if (!shape.is_mesh) {
			continue;
		}
		const AABB nearby = (wall.place.affine_inverse() * p_box).xform(AABB(-p_half, p_half * 2.0));
		if (shape.near_for.has_volume() && shape.near_for.is_equal_approx(nearby)) {
			continue;
		}
		shape.near_for = nearby;
		shape.near_faces.clear();
		const Vector3 *f = shape.faces.ptr();
		const Vector3 low = nearby.position;
		const Vector3 high = nearby.get_end();
		for (int i = 0; i + 2 < shape.faces.size(); i += 3) {
			const Vector3 &a = f[i];
			const Vector3 &b = f[i + 1];
			const Vector3 &c = f[i + 2];
			if (MIN(a.x, MIN(b.x, c.x)) > high.x || MAX(a.x, MAX(b.x, c.x)) < low.x || MIN(a.z, MIN(b.z, c.z)) > high.z || MAX(a.z, MAX(b.z, c.z)) < low.z || MIN(a.y, MIN(b.y, c.y)) > high.y || MAX(a.y, MAX(b.y, c.y)) < low.y) {
				continue;
			}
			if (Face3(a, b, c).intersects_aabb(nearby)) {
				shape.near_faces.push_back(a);
				shape.near_faces.push_back(b);
				shape.near_faces.push_back(c);
			}
		}
	}
	known = true;
}

PackedByteArray MathdotFireWalls::pack(const Transform3D &p_world_to_box, float p_cell) {
	struct Packed {
		float rows[3][4];
		float size[4];
		float speed[4];
		int32_t kind[4];
	};
	static_assert(sizeof(Packed) == 96);

	LocalVector<Packed> out;
	LocalVector<float> points;
	for (const Wall &wall : walls) {
		const Shape &shape = shapes[wall.shape];
		const Transform3D to_box = p_world_to_box * wall.place;
		const Transform3D from_box = to_box.affine_inverse();
		const float unit = MAX(Math::pow((float)Math::abs(to_box.basis.determinant()), 1.0f / 3.0f), 1e-4f);
		Packed w;
		for (int row = 0; row < 3; row++) {
			w.rows[row][0] = from_box.basis[row][0];
			w.rows[row][1] = from_box.basis[row][1];
			w.rows[row][2] = from_box.basis[row][2];
			w.rows[row][3] = from_box.origin[row];
		}
		// Whatever is thinner than a cell would fall between the cells.
		const float least = p_cell * 0.52f / unit;
		Vector3 size = shape.size;
		if (shape.kind == KIND_BOX) {
			size = size.maxf(least);
		} else if (shape.kind == KIND_CYLINDER) {
			size = Vector3(MAX(size.x, least), MAX(size.y, least), 0);
		} else if (shape.kind == KIND_BALL || shape.kind == KIND_CAPSULE) {
			size.x = MAX(size.x, least);
		}
		w.size[0] = size.x;
		w.size[1] = size.y;
		w.size[2] = size.z;
		w.size[3] = MAX(0.0f, least - shape.narrowest * 0.5f);
		const Vector3 speed = p_world_to_box.basis.xform(wall.speed).limit_length(15.0);
		w.speed[0] = speed.x;
		w.speed[1] = speed.y;
		w.speed[2] = speed.z;
		w.speed[3] = unit;
		w.kind[0] = shape.kind;
		w.kind[1] = points.size() / 4;
		w.kind[2] = 0;
		w.kind[3] = 0;
		if (shape.kind == KIND_PLANES) {
			const int room = MAX_POINTS - points.size() / 4;
			if ((int)shape.planes.size() > room) {
				cut = true;
				continue;
			}
			for (const Plane &plane : shape.planes) {
				for (float number : { (float)plane.normal.x, (float)plane.normal.y, (float)plane.normal.z, (float)plane.d }) {
					points.push_back(number);
				}
			}
			w.kind[2] = shape.planes.size();
		} else if (shape.kind == KIND_TRIANGLES) {
			const int room = (MAX_POINTS - points.size() / 4) / 3 * 3;
			const int all = shape.near_faces.size();
			cut = cut || all > room;
			for (int i = 0; i < MIN(all, room); i++) {
				const Vector3 &v = shape.near_faces[i];
				for (float number : { (float)v.x, (float)v.y, (float)v.z, 0.0f }) {
					points.push_back(number);
				}
			}
			w.kind[2] = MIN(all, room);
		}
		out.push_back(w);
	}
	PackedByteArray bytes;
	const int head = 16 + MAX_WALLS * sizeof(Packed);
	bytes.resize_initialized(head + points.size() * sizeof(float));
	uint8_t *to = bytes.ptrw();
	const int32_t count[4] = { (int32_t)out.size(), 0, 0, 0 };
	memcpy(to, count, 16);
	if (!out.is_empty()) {
		memcpy(to + 16, out.ptr(), out.size() * sizeof(Packed));
	}
	if (!points.is_empty()) {
		memcpy(to + head, points.ptr(), points.size() * sizeof(float));
	}
	if (bytes == last) {
		return PackedByteArray();
	}
	last = bytes;
	return bytes;
}

void MathdotFireWalls::clear() {
	walls.clear();
	shapes.clear();
	bodies.clear();
	last.clear();
	known = false;
	cut = false;
}

MathdotFireWalls::~MathdotFireWalls() {
	if (query.is_valid() && PhysicsServer3D::get_singleton()) {
		PhysicsServer3D::get_singleton()->free_rid(query);
	}
}
