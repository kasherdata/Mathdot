// SPDX-License-Identifier: MIT
#include "mathdot_rope.h"

#include "core/config/engine.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "scene/main/scene_tree.h"
#include "scene/resources/3d/box_shape_3d.h"
#include "scene/resources/3d/capsule_shape_3d.h"
#include "scene/resources/3d/cylinder_shape_3d.h"
#include "scene/resources/3d/sphere_shape_3d.h"
#include "scene/resources/mesh.h"
#include "servers/rendering/rendering_server.h"

using mathdot_ropes::Obstacle;
using mathdot_ropes::Rope;
using mathdot_ropes::V;

static V rv(const Vector3 &p_v) {
	return { p_v.x, p_v.y, p_v.z };
}
static Vector3 gv(const V &p_v) {
	return Vector3(p_v.x, p_v.y, p_v.z);
}

// Setup.

Node3D *MathdotRope3D::_node(const NodePath &p_path, ObjectID &r_id, const char *p_what) {
	r_id = ObjectID();
	if (p_path.is_empty()) {
		return nullptr;
	}
	Node3D *node = Object::cast_to<Node3D>(get_node_or_null(p_path));
	if (!node) {
		WARN_PRINT(vformat("%s: no Node3D at %s for the rope's %s.", String(get_path()), String(p_path), p_what));
		return nullptr;
	}
	r_id = node->get_instance_id();
	return node;
}

void MathdotRope3D::_watch(Node3D *p_node) {
	MathdotRopeWatcher *watcher = memnew(MathdotRopeWatcher);
	watcher->moved = callable_mp(this, &MathdotRope3D::_queue_anchors);
	watcher->set_notify_transform(true);
	watchers.push_back(watcher->get_instance_id());
	// The anchor may be busy entering the tree itself.
	callable_mp((Node *)p_node, &Node::add_child).call_deferred(watcher, false, INTERNAL_MODE_BACK);
}

void MathdotRope3D::_forget() {
	for (const ObjectID &id : watchers) {
		Node *watcher = Object::cast_to<Node>(ObjectDB::get_instance(id));
		if (watcher) {
			watcher->queue_free();
		}
	}
	watchers.clear();
	touching.clear();
	if (sensor) {
		sensor->queue_free();
		sensor = nullptr;
		sensor_shape = nullptr;
		sensor_box = nullptr;
	}
}

void MathdotRope3D::_queue_restart() {
	if (is_inside_tree() && automatic && !restart_queued) {
		restart_queued = true;
		callable_mp(this, &MathdotRope3D::_restart).call_deferred();
	}
}

bool MathdotRope3D::_anchor_places(Vector3 &r_start, Vector3 &r_end) const {
	const Node3D *start = start_id.is_valid() ? Object::cast_to<Node3D>(ObjectDB::get_instance(start_id)) : this;
	const Node3D *end = end_id.is_valid() ? Object::cast_to<Node3D>(ObjectDB::get_instance(end_id)) : this;
	if (!start || !end || !start->is_inside_tree() || !end->is_inside_tree()) {
		return false; // An anchor was freed: the rope stays where it is.
	}
	r_start = start->get_global_position();
	r_end = end_id.is_valid() ? end->get_global_position() : get_global_transform().xform(end_offset);
	return true;
}

void MathdotRope3D::_restart() {
	restart_queued = false;
	if (!is_inside_tree()) {
		return;
	}
	_forget();
	Node3D *start = _node(start_node, start_id, "start");
	Node3D *end = _node(end_node, end_id, "end");
	Node3D *hanging = _node(hanging_node, hanging_id, "hanging node");
	if (hanging && (hanging == start || hanging == end || hanging == this || hanging->is_ancestor_of(this) || (start && hanging->is_ancestor_of(start)) || (end && hanging->is_ancestor_of(end)))) {
		WARN_PRINT(vformat("%s: what hangs on the rope can't also hold it.", String(get_path())));
		hanging = nullptr;
		hanging_id = ObjectID();
	}
	if (hanging) {
		// Upright as it was authored, whatever the rope did before.
		hanging_basis = hanging->get_global_basis();
	}
	Vector3 a, b;
	if (!_anchor_places(a, b)) {
		return;
	}
	if (!configure(a, b, fixed_end, rope_length, segments)) {
		WARN_PRINT(vformat("%s: the rope needs a length of 0.05 to 100 m.", String(get_path())));
		return;
	}
	if (start) {
		_watch(start);
	}
	if (end) {
		_watch(end);
	}
	if (collision_mask && !Engine::get_singleton()->is_editor_hint()) {
		_make_sensor();
	}
}

bool MathdotRope3D::configure(const Vector3 &p_start, const Vector3 &p_end, bool p_both, double p_length, int p_segments) {
	solver.damping = damping;
	solver.thickness = radius;
	solver.gust = gusts;
	solver.wind = rv(wind);
	solver.tip_weight = hanging_id.is_valid() && !p_both ? hanging_weight : 0;
	solver.tip_radius = hanging_id.is_valid() && !p_both ? hanging_radius : 0;
	solver.obstacle_count = 0;
	if (!solver.reset(rv(p_start), rv(p_end), p_both, p_length, p_segments)) {
		return false;
	}
	previous = solver.x;
	_make_mesh();
	_draw(1);
	_update_processing();
	return true;
}

// Motion.

void MathdotRope3D::_queue_anchors() {
	if (!anchors_queued && is_inside_tree()) {
		anchors_queued = true;
		callable_mp(this, &MathdotRope3D::_update_anchors).call_deferred();
	}
}

void MathdotRope3D::_update_anchors() {
	anchors_queued = false;
	Vector3 a, b;
	if (!is_inside_tree() || !automatic || !solver.configured || !_anchor_places(a, b)) {
		return;
	}
	if (Engine::get_singleton()->is_editor_hint()) {
		configure(a, b, fixed_end, rope_length, segments);
		return;
	}
	set_anchor_positions(a, b);
}

bool MathdotRope3D::set_anchor_positions(const Vector3 &p_start, const Vector3 &p_end) {
	const V old_a = solver.target_a;
	if (!solver.anchors(rv(p_start), rv(p_end))) {
		return false;
	}
	if ((solver.a - old_a).norm() > 1e-8) {
		previous = solver.x; // Teleported: nothing to blend from.
	}
	_update_processing();
	return true;
}

bool MathdotRope3D::apply_impulse(const Vector3 &p_point, const Vector3 &p_velocity) {
	if (!solver.impulse(rv(p_point), rv(p_velocity))) {
		return false;
	}
	_update_processing();
	return true;
}

int MathdotRope3D::advance(double p_seconds) {
	previous = solver.x;
	const int steps = solver.advance(p_seconds);
	if (steps && !automatic) {
		_draw(1);
	}
	return steps;
}

void MathdotRope3D::_tick(double p_delta) {
	if (!touching.is_empty()) {
		_update_obstacles();
		if (solver.asleep && solver.touched()) {
			solver.wake();
		}
	}
	advance(p_delta);
	if (solver.asleep) {
		previous = solver.x;
		_draw(1);
		_fit_sensor();
	}
	_update_processing();
}

void MathdotRope3D::_update_processing() {
	const bool runs = automatic && is_inside_tree() && solver.configured && !Engine::get_singleton()->is_editor_hint();
	set_physics_process_internal(runs && (!solver.asleep || !touching.is_empty()));
	set_process_internal(runs && !solver.asleep);
}

void MathdotRope3D::_notification(int p_what) {
	switch (p_what) {
		case NOTIFICATION_ENTER_TREE: {
			set_notify_transform(true);
		} break;
		case NOTIFICATION_READY: {
			_queue_restart();
		} break;
		case NOTIFICATION_EXIT_TREE: {
			_forget();
			request_ready();
		} break;
		case NOTIFICATION_TRANSFORM_CHANGED: {
			if (start_node.is_empty() || (fixed_end && end_node.is_empty())) {
				_queue_anchors();
			}
		} break;
		case NOTIFICATION_INTERNAL_PHYSICS_PROCESS: {
			_tick(get_physics_process_delta_time());
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			_draw(Engine::get_singleton()->get_physics_interpolation_fraction());
		} break;
	}
}

// People who walk into it.

void MathdotRope3D::_make_sensor() {
	sensor = memnew(Area3D);
	sensor->set_collision_layer(0);
	sensor->set_collision_mask(collision_mask);
	sensor->set_monitorable(false);
	sensor_shape = memnew(CollisionShape3D);
	Ref<BoxShape3D> box;
	box.instantiate();
	sensor_box = box.ptr();
	sensor_shape->set_shape(box);
	sensor->add_child(sensor_shape);
	sensor->set_as_top_level(true);
	add_child(sensor, false, INTERNAL_MODE_BACK);
	sensor->set_global_transform(Transform3D());
	sensor->connect(SNAME("body_entered"), callable_mp(this, &MathdotRope3D::_body_entered));
	sensor->connect(SNAME("body_exited"), callable_mp(this, &MathdotRope3D::_body_exited));
	_fit_sensor();
}

void MathdotRope3D::_fit_sensor() {
	if (!sensor || !solver.configured) {
		return;
	}
	// Room for swinging, so that the box needn't follow every frame.
	AABB box(gv(solver.x[0]), Vector3());
	for (int i = 1; i <= solver.n; i++) {
		box.expand_to(gv(solver.x[i]));
	}
	box.expand_to(gv(solver.tip_center()));
	box = box.grow(MAX(radius, solver.tip_radius) + 0.3);
	sensor_box->set_size(box.size);
	sensor_shape->set_position(box.get_center());
}

void MathdotRope3D::_body_entered(Node3D *p_body) {
	if (touching.size() < MAX_TOUCHING) {
		Touching t;
		t.id = p_body->get_instance_id();
		touching.push_back(t);
		_update_processing();
	}
}

void MathdotRope3D::_body_exited(Node3D *p_body) {
	for (uint32_t i = 0; i < touching.size(); i++) {
		if (touching[i].id == p_body->get_instance_id()) {
			touching.remove_at(i);
			break;
		}
	}
	solver.obstacle_count = 0;
	_update_processing();
}

// Every body counts as one upright capsule, its real one if it has one.
static bool capsule_of(const Node3D *p_body, Vector3 &r_a, Vector3 &r_b, double &r_radius) {
	for (int i = 0; i < p_body->get_child_count(); i++) {
		const CollisionShape3D *child = Object::cast_to<CollisionShape3D>(p_body->get_child(i));
		if (!child || child->is_disabled() || child->get_shape().is_null()) {
			continue;
		}
		const Ref<Shape3D> shape = child->get_shape();
		double height = 0;
		if (const CapsuleShape3D *capsule = Object::cast_to<CapsuleShape3D>(shape.ptr())) {
			r_radius = capsule->get_radius();
			height = capsule->get_height();
		} else if (const CylinderShape3D *cylinder = Object::cast_to<CylinderShape3D>(shape.ptr())) {
			r_radius = cylinder->get_radius();
			height = cylinder->get_height();
		} else if (const SphereShape3D *sphere = Object::cast_to<SphereShape3D>(shape.ptr())) {
			r_radius = sphere->get_radius();
		} else if (const BoxShape3D *box = Object::cast_to<BoxShape3D>(shape.ptr())) {
			r_radius = MIN(box->get_size().x, box->get_size().z) * 0.5;
			height = box->get_size().y;
		} else {
			continue;
		}
		const Transform3D xform = child->get_global_transform();
		const Vector3 axis = xform.basis.get_column(1) * MAX(height * 0.5 - r_radius, 0.0);
		r_radius *= xform.basis.get_column(0).length();
		r_a = xform.origin - axis;
		r_b = xform.origin + axis;
		return true;
	}
	return false;
}

void MathdotRope3D::_update_obstacles() {
	int count = 0;
	for (Touching &t : touching) {
		const Node3D *body = Object::cast_to<Node3D>(ObjectDB::get_instance(t.id));
		Obstacle o;
		Vector3 a, b;
		if (!body || !body->is_inside_tree() || !capsule_of(body, a, b, o.radius)) {
			continue;
		}
		if (!t.known || t.from_a.distance_squared_to(a) > 1) {
			t.from_a = a;
			t.from_b = b;
			t.known = true;
		}
		o.from_a = rv(t.from_a);
		o.from_b = rv(t.from_b);
		o.to_a = rv(a);
		o.to_b = rv(b);
		t.from_a = a;
		t.from_b = b;
		solver.obstacles[count++] = o;
	}
	solver.obstacle_count = count;
}

// Drawing.

void MathdotRope3D::_make_mesh() {
	RenderingServer *rs = RenderingServer::get_singleton();
	set_base(RID());
	if (multimesh.is_valid()) {
		rs->free_rid(multimesh);
		multimesh = RID();
	}
	if (mesh.is_valid()) {
		rs->free_rid(mesh);
	}
	mesh = rs->mesh_create();
	Array arrays;
	arrays.resize(Mesh::ARRAY_MAX);
	PackedVector3Array vertices, normals;
	PackedFloat32Array tangents;
	PackedVector2Array uvs;
	auto grid = [](int p_rings, int p_sides, int p_ring_step, int p_side_step) {
		PackedInt32Array indices;
		const int stride = p_sides + 1;
		for (int i = 0; i < p_rings; i += p_ring_step) {
			for (int j = 0; j < p_sides; j += p_side_step) {
				const int a = i * stride + j, b = a + p_side_step, c = a + p_ring_step * stride, d = c + p_side_step;
				indices.append_array({ a, c, b, b, c, d });
			}
		}
		return indices;
	};
	if (look == LOOK_ROPE) {
		rings = solver.n * RINGS;
		const int count = (rings + 1) * (SIDES + 1);
		vertices.resize(count);
		normals.resize(count);
		tangents.resize(count * 4);
		tangents.fill(0);
		for (int i = 0; i <= rings; i++) {
			for (int j = 0; j <= SIDES; j++) {
				const int k = i * (SIDES + 1) + j;
				normals.write[k] = Vector3(0, 1, 0);
				tangents.write[k * 4] = 1;
				tangents.write[k * 4 + 3] = 1;
				// Square on the surface: one unit is once around the rope.
				uvs.push_back(Vector2(float(j) / SIDES, solver.length * i / rings / (Math::TAU * radius)));
			}
		}
		arrays[Mesh::ARRAY_VERTEX] = vertices;
		arrays[Mesh::ARRAY_NORMAL] = normals;
		arrays[Mesh::ARRAY_TANGENT] = tangents;
		arrays[Mesh::ARRAY_TEX_UV] = uvs;
		arrays[Mesh::ARRAY_INDEX] = grid(rings, SIDES, 1, 1);
		Dictionary lods;
		lods[float(radius * 0.14)] = grid(rings, SIDES, 2, 2);
		lods[float(radius * 0.5)] = grid(rings, SIDES, 4, 4);
		rs->mesh_add_surface_from_arrays(mesh, RSE::PRIMITIVE_TRIANGLES, arrays, Array(), lods, RSE::ARRAY_FLAG_USE_DYNAMIC_UPDATE);
		set_base(mesh);
		return;
	}
	// One link: two half circles and two straight sides, as wide as the wire needs.
	const int around = 20, sides = 8;
	const double pitch = MAX(solver.length / MAX(1.0, Math::round(solver.length / (radius * 6))), 1e-4);
	links = CLAMP(int(Math::round(solver.length / pitch)), 1, 4096);
	const double half = pitch * 0.5 + radius, wide = radius * 2.2, straight = MAX(half - wide, 0.0);
	for (int i = 0; i <= around; i++) {
		const double angle = Math::TAU * (i - 0.5) / around;
		const Vector3 out(Math::cos(angle), Math::sin(angle), 0);
		const Vector3 center = out * wide + Vector3(0, out.y > 0 ? straight : -straight, 0);
		const Vector3 along(-out.y, out.x, 0);
		for (int j = 0; j <= sides; j++) {
			const double turn = -Math::TAU * j / sides;
			const Vector3 normal = out * Math::cos(turn) + Vector3(0, 0, 1) * Math::sin(turn);
			vertices.push_back(center + normal * radius);
			normals.push_back(normal);
			tangents.append_array({ float(along.x), float(along.y), 0, 1 });
			uvs.push_back(Vector2(float(i) / around * 4, float(j) / sides));
		}
	}
	arrays[Mesh::ARRAY_VERTEX] = vertices;
	arrays[Mesh::ARRAY_NORMAL] = normals;
	arrays[Mesh::ARRAY_TANGENT] = tangents;
	arrays[Mesh::ARRAY_TEX_UV] = uvs;
	arrays[Mesh::ARRAY_INDEX] = grid(around, sides, 1, 1);
	Dictionary lods;
	lods[float(radius * 0.3)] = grid(around, sides, 2, 2);
	lods[float(radius * 0.8)] = grid(around, sides, 5, 2);
	rs->mesh_add_surface_from_arrays(mesh, RSE::PRIMITIVE_TRIANGLES, arrays, Array(), lods);
	multimesh = rs->multimesh_create();
	rs->multimesh_set_mesh(multimesh, mesh);
	rs->multimesh_allocate_data(multimesh, links, RSE::MULTIMESH_TRANSFORM_3D);
	set_base(multimesh);
}

// A frame that follows the curve without turning around it.
static void carry_frame(const Vector3 &p_from, const Vector3 &p_to, Vector3 &r_side) {
	const Vector3 axis = p_from.cross(p_to);
	const double l = axis.length();
	if (l > 1e-6) {
		r_side = r_side.rotated(axis / l, Math::atan2(l, double(p_from.dot(p_to))));
	}
	r_side = (r_side - p_to * r_side.dot(p_to)).normalized();
	if (r_side.length_squared() < 0.5) {
		r_side = p_to.cross(Math::abs(p_to.x) < 0.9 ? Vector3(1, 0, 0) : Vector3(0, 1, 0)).normalized();
	}
}

static Vector3 first_side(const Vector3 &p_way) {
	// The same side whether the rope hangs or spans, so that nothing jumps.
	const Vector3 flat = Vector3(0, 0, 1);
	const Vector3 side = Math::abs(p_way.dot(flat)) < 0.95 ? flat : Vector3(1, 0, 0);
	return (side - p_way * side.dot(p_way)).normalized();
}

void MathdotRope3D::_draw_tube(const Rope &p_rope) {
	const int stride = SIDES + 1, count = (rings + 1) * stride;
	Vector<uint8_t> places, frames;
	places.resize(count * 12);
	frames.resize(count * 8);
	float *place = (float *)places.ptrw();
	uint16_t *frame = (uint16_t *)frames.ptrw();
	float cosine[SIDES + 1], sine[SIDES + 1];
	for (int j = 0; j <= SIDES; j++) {
		cosine[j] = Math::cos(Math::TAU * j / SIDES);
		sine[j] = Math::sin(Math::TAU * j / SIDES);
	}
	const bool loose = !p_rope.both && hanging_id.is_null();
	Vector3 side, before;
	AABB box;
	for (int i = 0; i <= rings; i++) {
		const double s = double(i) / RINGS;
		const Vector3 center = gv(p_rope.curve(s));
		const Vector3 way = gv((p_rope.curve(MIN(s + 0.1, p_rope.n)) - p_rope.curve(MAX(s - 0.1, 0.0))).unit());
		if (i == 0) {
			side = first_side(way);
			box.position = center;
		} else {
			carry_frame(before, way, side);
			box.expand_to(center);
		}
		before = way;
		const Vector3 other = way.cross(side);
		const double r = loose && i == rings ? radius * 0.2 : radius;
		for (int j = 0; j <= SIDES; j++) {
			const Vector3 normal = side * cosine[j] + other * sine[j];
			const Vector3 tangent = other * cosine[j] - side * sine[j];
			const Vector3 p = center + normal * r;
			*place++ = p.x;
			*place++ = p.y;
			*place++ = p.z;
			const Vector2 n = normal.octahedron_encode();
			const Vector2 t = tangent.octahedron_tangent_encode(1.0);
			*frame++ = uint16_t(CLAMP(n.x * 65535, 0, 65535));
			*frame++ = uint16_t(CLAMP(n.y * 65535, 0, 65535));
			const uint16_t tx = uint16_t(CLAMP(t.x * 65535, 0, 65535)), ty = uint16_t(CLAMP(t.y * 65535, 0, 65535));
			*frame++ = tx == 0 && ty == 65535 ? 65535 : tx;
			*frame++ = ty;
		}
	}
	RenderingServer *rs = RenderingServer::get_singleton();
	rs->mesh_surface_update_vertex_region(mesh, 0, 0, places);
	rs->mesh_surface_update_vertex_region(mesh, 0, places.size(), frames);
	rs->mesh_set_custom_aabb(mesh, box.grow(radius * 2));
}

void MathdotRope3D::_draw_links(const Rope &p_rope) {
	Vector<float> buffer;
	buffer.resize(links * 12);
	float *out = buffer.ptrw();
	Vector3 side, before;
	AABB box;
	const double spacing = double(p_rope.n) / links;
	for (int i = 0; i < links; i++) {
		const double s = (i + 0.5) * spacing;
		// A link is straight: it spans the curve between its two neighbors.
		const Vector3 from = gv(p_rope.curve(s - spacing * 0.5)), to = gv(p_rope.curve(s + spacing * 0.5));
		const Vector3 center = (from + to) * 0.5;
		const Vector3 way = (to - from).normalized();
		if (i == 0) {
			side = first_side(way);
			box.position = center;
		} else {
			carry_frame(before, way, side);
			box.expand_to(center);
		}
		before = way;
		const Vector3 x = i % 2 ? way.cross(side) : side;
		const Vector3 z = x.cross(way);
		const float row[12] = { float(x.x), float(way.x), float(z.x), float(center.x), float(x.y), float(way.y), float(z.y), float(center.y), float(x.z), float(way.z), float(z.z), float(center.z) };
		memcpy(out + i * 12, row, sizeof(row));
	}
	RenderingServer *rs = RenderingServer::get_singleton();
	rs->multimesh_set_buffer(multimesh, buffer);
	rs->multimesh_set_custom_aabb(multimesh, box.grow(radius * 8));
}

void MathdotRope3D::_hang(const Rope &p_rope) {
	Node3D *node = hanging_id.is_valid() ? Object::cast_to<Node3D>(ObjectDB::get_instance(hanging_id)) : nullptr;
	if (!node || !node->is_inside_tree()) {
		return;
	}
	const V at = p_rope.x[p_rope.n];
	Basis turn;
	if (!p_rope.both) {
		turn = Basis(Quaternion(Vector3(0, 1, 0), gv((p_rope.x[p_rope.n - 1] - at).unit({ 0, 1, 0 }))));
		node->set_global_transform(Transform3D(turn * hanging_basis, gv(at)));
	} else {
		// On a rope that is held at both ends it hangs in the middle.
		node->set_global_transform(Transform3D(hanging_basis, gv(p_rope.curve(p_rope.n * 0.5))));
	}
}

void MathdotRope3D::_draw(double p_fraction) {
	if (!solver.configured || mesh.is_null()) {
		return;
	}
	// Between two physics ticks, so that it also moves evenly at 144 pictures.
	Rope between = solver;
	if (p_fraction < 1) {
		for (int i = 0; i <= solver.n; i++) {
			between.x[i] = mathdot_ropes::mix(previous[i], solver.x[i], p_fraction);
		}
	}
	_hang(between);
	if (!is_inside_tree() || !is_visible_in_tree()) {
		return;
	}
	if (look == LOOK_ROPE) {
		_draw_tube(between);
	} else {
		_draw_links(between);
	}
	emit_signal(SNAME("points_changed"));
}

// Settings.

#define ROPE_SETTING(m_name, m_type, m_member, m_value) \
	void MathdotRope3D::m_name(m_type p_value) { \
		m_member = m_value; \
		_queue_restart(); \
	}
ROPE_SETTING(set_start_node, const NodePath &, start_node, p_value)
ROPE_SETTING(set_end_node, const NodePath &, end_node, p_value)
ROPE_SETTING(set_hanging_node, const NodePath &, hanging_node, p_value)
ROPE_SETTING(set_fixed_end, bool, fixed_end, p_value)
ROPE_SETTING(set_end_offset, const Vector3 &, end_offset, p_value)
ROPE_SETTING(set_rope_length, double, rope_length, CLAMP(p_value, 0.05, 100.0))
ROPE_SETTING(set_segments, int, segments, CLAMP(p_value, 4, int(Rope::MAX_SEG)))
ROPE_SETTING(set_radius, double, radius, CLAMP(p_value, 0.001, 1.0))
ROPE_SETTING(set_look, Look, look, p_value)
ROPE_SETTING(set_hanging_weight, double, hanging_weight, CLAMP(p_value, 0.0, 50.0))
ROPE_SETTING(set_hanging_radius, double, hanging_radius, CLAMP(p_value, 0.0, 5.0))
ROPE_SETTING(set_collision_mask, uint32_t, collision_mask, p_value)
#undef ROPE_SETTING

void MathdotRope3D::set_automatic(bool p_value) {
	automatic = p_value;
	_update_processing();
}
void MathdotRope3D::set_damping(double p_value) {
	damping = CLAMP(p_value, 0.0, 20.0);
	solver.damping = damping;
}
bool MathdotRope3D::set_wind(const Vector3 &p_value) {
	if (!p_value.is_finite() || p_value.length() > 100) {
		return false;
	}
	wind = p_value;
	solver.set_wind(rv(p_value));
	_update_processing();
	return true;
}
void MathdotRope3D::set_gusts(double p_value) {
	gusts = CLAMP(p_value, 0.0, 2.0);
	solver.gust = gusts;
	solver.wake();
	_update_processing();
}

PackedVector3Array MathdotRope3D::get_points() const {
	PackedVector3Array points;
	if (solver.configured) {
		for (int i = 0; i <= solver.n; i++) {
			points.push_back(gv(solver.x[i]));
		}
	}
	return points;
}

AABB MathdotRope3D::get_aabb() const {
	AABB box;
	if (solver.configured && is_inside_tree()) {
		const Transform3D inverse = get_global_transform().affine_inverse();
		box.position = inverse.xform(gv(solver.x[0]));
		for (int i = 1; i <= solver.n; i++) {
			box.expand_to(inverse.xform(gv(solver.x[i])));
		}
	}
	return box;
}

PackedStringArray MathdotRope3D::get_configuration_warnings() const {
	PackedStringArray warnings = GeometryInstance3D::get_configuration_warnings();
	if (solver.overstretched) {
		warnings.push_back("The ends are farther apart than the rope is long. It is drawn stretched.");
	}
	return warnings;
}

void MathdotRope3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("configure", "start", "end", "both", "length", "segments"), &MathdotRope3D::configure, DEFVAL(16));
	ClassDB::bind_method(D_METHOD("restart"), &MathdotRope3D::restart);
	ClassDB::bind_method(D_METHOD("set_anchor_positions", "start", "end"), &MathdotRope3D::set_anchor_positions);
	ClassDB::bind_method(D_METHOD("apply_impulse", "point", "velocity"), &MathdotRope3D::apply_impulse);
	ClassDB::bind_method(D_METHOD("advance", "seconds"), &MathdotRope3D::advance);
	ClassDB::bind_method(D_METHOD("is_sleeping"), &MathdotRope3D::is_sleeping);
	ClassDB::bind_method(D_METHOD("is_overstretched"), &MathdotRope3D::is_overstretched);
	ClassDB::bind_method(D_METHOD("get_ticks"), &MathdotRope3D::get_ticks);
	ClassDB::bind_method(D_METHOD("get_current_length"), &MathdotRope3D::get_current_length);
	ClassDB::bind_method(D_METHOD("get_points"), &MathdotRope3D::get_points);
	ClassDB::bind_method(D_METHOD("get_link_count"), &MathdotRope3D::get_link_count);
	ClassDB::bind_method(D_METHOD("set_automatic", "value"), &MathdotRope3D::set_automatic);
	ClassDB::bind_method(D_METHOD("is_automatic"), &MathdotRope3D::is_automatic);
	ClassDB::bind_method(D_METHOD("set_start_node", "path"), &MathdotRope3D::set_start_node);
	ClassDB::bind_method(D_METHOD("get_start_node"), &MathdotRope3D::get_start_node);
	ClassDB::bind_method(D_METHOD("set_end_node", "path"), &MathdotRope3D::set_end_node);
	ClassDB::bind_method(D_METHOD("get_end_node"), &MathdotRope3D::get_end_node);
	ClassDB::bind_method(D_METHOD("set_hanging_node", "path"), &MathdotRope3D::set_hanging_node);
	ClassDB::bind_method(D_METHOD("get_hanging_node"), &MathdotRope3D::get_hanging_node);
	ClassDB::bind_method(D_METHOD("set_fixed_end", "value"), &MathdotRope3D::set_fixed_end);
	ClassDB::bind_method(D_METHOD("is_fixed_end"), &MathdotRope3D::is_fixed_end);
	ClassDB::bind_method(D_METHOD("set_end_offset", "offset"), &MathdotRope3D::set_end_offset);
	ClassDB::bind_method(D_METHOD("get_end_offset"), &MathdotRope3D::get_end_offset);
	ClassDB::bind_method(D_METHOD("set_rope_length", "metres"), &MathdotRope3D::set_rope_length);
	ClassDB::bind_method(D_METHOD("get_rope_length"), &MathdotRope3D::get_rope_length);
	ClassDB::bind_method(D_METHOD("set_segments", "count"), &MathdotRope3D::set_segments);
	ClassDB::bind_method(D_METHOD("get_segments"), &MathdotRope3D::get_segments);
	ClassDB::bind_method(D_METHOD("set_radius", "metres"), &MathdotRope3D::set_radius);
	ClassDB::bind_method(D_METHOD("get_radius"), &MathdotRope3D::get_radius);
	ClassDB::bind_method(D_METHOD("set_look", "look"), &MathdotRope3D::set_look);
	ClassDB::bind_method(D_METHOD("get_look"), &MathdotRope3D::get_look);
	ClassDB::bind_method(D_METHOD("set_hanging_weight", "weight"), &MathdotRope3D::set_hanging_weight);
	ClassDB::bind_method(D_METHOD("get_hanging_weight"), &MathdotRope3D::get_hanging_weight);
	ClassDB::bind_method(D_METHOD("set_hanging_radius", "metres"), &MathdotRope3D::set_hanging_radius);
	ClassDB::bind_method(D_METHOD("get_hanging_radius"), &MathdotRope3D::get_hanging_radius);
	ClassDB::bind_method(D_METHOD("set_damping", "damping"), &MathdotRope3D::set_damping);
	ClassDB::bind_method(D_METHOD("get_damping"), &MathdotRope3D::get_damping);
	ClassDB::bind_method(D_METHOD("set_wind", "acceleration"), &MathdotRope3D::set_wind);
	ClassDB::bind_method(D_METHOD("_set_wind", "acceleration"), &MathdotRope3D::_set_wind);
	ClassDB::bind_method(D_METHOD("get_wind"), &MathdotRope3D::get_wind);
	ClassDB::bind_method(D_METHOD("set_gusts", "strength"), &MathdotRope3D::set_gusts);
	ClassDB::bind_method(D_METHOD("get_gusts"), &MathdotRope3D::get_gusts);
	ClassDB::bind_method(D_METHOD("set_collision_mask", "mask"), &MathdotRope3D::set_collision_mask);
	ClassDB::bind_method(D_METHOD("get_collision_mask"), &MathdotRope3D::get_collision_mask);

	ADD_PROPERTY(PropertyInfo(Variant::INT, "look", PROPERTY_HINT_ENUM, "Rope,Chain"), "set_look", "get_look");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "rope_length", PROPERTY_HINT_RANGE, "0.05,100,0.01,suffix:m"), "set_rope_length", "get_rope_length");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "radius", PROPERTY_HINT_RANGE, "0.001,1,0.001,suffix:m"), "set_radius", "get_radius");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "segments", PROPERTY_HINT_RANGE, "4,32,2"), "set_segments", "get_segments");
	ADD_GROUP("Ends", "");
	ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, "start_node", PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D"), "set_start_node", "get_start_node");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "fixed_end"), "set_fixed_end", "is_fixed_end");
	ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, "end_node", PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D"), "set_end_node", "get_end_node");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "end_offset", PROPERTY_HINT_NONE, "suffix:m"), "set_end_offset", "get_end_offset");
	ADD_GROUP("Hanging", "hanging_");
	ADD_PROPERTY(PropertyInfo(Variant::NODE_PATH, "hanging_node", PROPERTY_HINT_NODE_PATH_VALID_TYPES, "Node3D"), "set_hanging_node", "get_hanging_node");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "hanging_weight", PROPERTY_HINT_RANGE, "0,50,0.1"), "set_hanging_weight", "get_hanging_weight");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "hanging_radius", PROPERTY_HINT_RANGE, "0,5,0.01,suffix:m"), "set_hanging_radius", "get_hanging_radius");
	ADD_GROUP("Motion", "");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "automatic"), "set_automatic", "is_automatic");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "damping", PROPERTY_HINT_RANGE, "0,20,0.01"), "set_damping", "get_damping");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3, "wind"), "_set_wind", "get_wind");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "gusts", PROPERTY_HINT_RANGE, "0,2,0.01"), "set_gusts", "get_gusts");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "collision_mask", PROPERTY_HINT_LAYERS_3D_PHYSICS), "set_collision_mask", "get_collision_mask");
	ADD_SIGNAL(MethodInfo("points_changed"));
	BIND_ENUM_CONSTANT(LOOK_ROPE);
	BIND_ENUM_CONSTANT(LOOK_CHAIN);
}

MathdotRope3D::MathdotRope3D() {
	set_instance_use_identity_transform(true);
}

MathdotRope3D::~MathdotRope3D() {
	set_base(RID());
	RenderingServer *rs = RenderingServer::get_singleton();
	if (multimesh.is_valid()) {
		rs->free_rid(multimesh);
	}
	if (mesh.is_valid()) {
		rs->free_rid(mesh);
	}
}
