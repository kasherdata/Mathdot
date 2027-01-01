#include "mathdot_owned_scene.h"

#ifdef TOOLS_ENABLED

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "core/crypto/crypto.h"
#include "core/io/file_access.h"
#include "core/io/resource_loader.h"
#include "core/io/resource_saver.h"
#include "core/object/class_db.h"
#include "core/object/callable_mp.h"
#include "core/os/thread.h"
#include "editor/editor_interface.h"
#include "editor/editor_node.h"
#include "editor/editor_undo_redo_manager.h"
#include "editor/file_system/editor_file_system.h"
#include "scene/2d/node_2d.h"
#include "scene/2d/polygon_2d.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/node_3d.h"
#include "scene/3d/physics/area_3d.h"
#include "scene/3d/physics/character_body_3d.h"
#include "scene/3d/physics/collision_shape_3d.h"
#include "scene/3d/physics/static_body_3d.h"
#include "scene/gui/button.h"
#include "scene/gui/color_rect.h"
#include "scene/gui/control.h"
#include "scene/gui/label.h"
#include "scene/main/node.h"
#include "scene/resources/3d/box_shape_3d.h"
#include "scene/resources/3d/capsule_shape_3d.h"
#include "scene/resources/3d/cylinder_shape_3d.h"
#include "scene/resources/3d/primitive_meshes.h"
#include "scene/resources/3d/sphere_shape_3d.h"
#include "scene/resources/material.h"
#include "scene/resources/packed_scene.h"

#include <limits>

namespace {

constexpr const char *SCENE_PATH = "res://mathdot_owned_scene.tscn";
constexpr const char *ROOT_NAME = "MathdotOwnedScene";
constexpr int MAX_ENTRIES = 64;
constexpr double MAX_TURN = 6.2832; // One turn, rounded up so that a 32-bit TAU still fits.

bool hex_string(const String &s, int length) {
	if (s.length() != length) {
		return false;
	}
	for (int i = 0; i < length; i++) {
		const char32_t c = s[i];
		if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) {
			return false;
		}
	}
	return true;
}

bool valid_name(const String &s) {
	if (s.is_empty() || s.length() > 32 || !((s[0] >= 'a' && s[0] <= 'z') || (s[0] >= 'A' && s[0] <= 'Z'))) {
		return false;
	}
	for (int i = 1; i < s.length(); i++) {
		const char32_t c = s[i];
		if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_')) {
			return false;
		}
	}
	return true;
}

bool printable_text(const String &s) {
	if (s.length() > 48) {
		return false;
	}
	for (int i = 0; i < s.length(); i++) {
		if (s[i] < 32 || s[i] > 126) {
			return false;
		}
	}
	return true;
}

bool finite_v2(const Variant &v, bool size = false) {
	if (v.get_type() != Variant::VECTOR2) {
		return false;
	}
	const Vector2 p = v;
	return p.is_finite() && (size ? p.x >= 1 && p.y >= 1 && p.x <= 1024 && p.y <= 1024 : Math::abs(p.x) <= 4096 && Math::abs(p.y) <= 4096);
}
bool finite_v3(const Variant &v) {
	if (v.get_type() != Variant::VECTOR3) {
		return false;
	}
	const Vector3 p = v;
	return p.is_finite() && Math::abs(p.x) <= 100 && Math::abs(p.y) <= 100 && Math::abs(p.z) <= 100;
}
// Euler angles in radians, at most one turn each way.
bool finite_rotation(const Variant &v) {
	if (v.get_type() != Variant::VECTOR3) {
		return false;
	}
	const Vector3 r = v;
	return r.is_finite() && Math::abs(r.x) <= MAX_TURN && Math::abs(r.y) <= MAX_TURN && Math::abs(r.z) <= MAX_TURN;
}
// Every shape is described by the size of its bounding box, so a mesh and a
// collision shape with the same descriptor cover the same space.
bool valid_shape(const Variant &p_shape, const Variant &p_size, bool collision) {
	if (p_shape.get_type() != Variant::STRING || p_size.get_type() != Variant::VECTOR3) {
		return false;
	}
	const String shape = p_shape;
	const Vector3 s = p_size;
	const auto side = [](real_t v) { return v >= real_t(0.01) && v <= 100; };
	if (!s.is_finite() || !side(s.x) || !side(s.z)) {
		return false;
	}
	if (shape == "plane") {
		return !collision && s.y == 0;
	}
	if (!side(s.y)) {
		return false;
	}
	if (shape == "box") {
		return true;
	}
	if (s.x != s.z) {
		return false;
	}
	return shape == "cylinder" || (shape == "sphere" && s.y == s.x) || (shape == "capsule" && s.y >= s.x);
}
bool finite_color(const Variant &v) {
	if (v.get_type() != Variant::COLOR) {
		return false;
	}
	const Color c = v;
	return Math::is_finite(c.r) && Math::is_finite(c.g) && Math::is_finite(c.b) && Math::is_finite(c.a) &&
			c.r >= 0 && c.r <= 1 && c.g >= 0 && c.g <= 1 && c.b >= 0 && c.b <= 1 && c.a >= 0 && c.a <= 1;
}

String native_kind(const String &kind) {
	if (kind == "group") return "Node";
	if (kind == "node2d") return "Node2D";
	if (kind == "node3d") return "Node3D";
	if (kind == "rect2d") return "Polygon2D";
	if (kind == "control") return "Control";
	if (kind == "label") return "Label";
	if (kind == "button") return "Button";
	if (kind == "color_rect") return "ColorRect";
	if (kind == "mesh3d") return "MeshInstance3D";
	if (kind == "collision3d") return "CollisionShape3D";
	if (kind == "static_body3d") return "StaticBody3D";
	if (kind == "character_body3d") return "CharacterBody3D";
	if (kind == "area3d") return "Area3D";
	if (kind == "camera3d") return "Camera3D";
	if (kind == "light3d") return "DirectionalLight3D";
	return String();
}

bool body_kind(const String &kind) {
	return kind == "static_body3d" || kind == "character_body3d" || kind == "area3d";
}
// Kinds with a rotation as well as a position.
bool placed_kind(const String &kind) {
	return body_kind(kind) || kind == "mesh3d" || kind == "collision3d" || kind == "camera3d" || kind == "light3d";
}

bool allowed_parent(const String &child, const String &parent) {
	if (parent == "group") return child != "group" && child != "collision3d";
	if (parent == "node2d") return child == "node2d" || child == "rect2d";
	if (parent == "node3d") return child == "node3d" || (placed_kind(child) && child != "collision3d");
	if (body_kind(parent)) return child == "node3d" || child == "mesh3d" || child == "collision3d" || child == "camera3d";
	if (parent == "control") return child == "control" || child == "label" || child == "button" || child == "color_rect";
	return false;
}

bool valid_entries(const Array &entries) {
	if (entries.is_empty() || entries.size() > MAX_ENTRIES) return false;
	int depth[MAX_ENTRIES] = {};
	for (int i = 0; i < entries.size(); i++) {
		if (entries[i].get_type() != Variant::DICTIONARY) return false;
		const Dictionary d = entries[i];
		if (d.get("kind", Variant()).get_type() != Variant::STRING || d.get("name", Variant()).get_type() != Variant::STRING || d.get("parent", Variant()).get_type() != Variant::INT) return false;
		const String kind = d["kind"], name = d["name"];
		const int64_t p = d["parent"];
		if (native_kind(kind).is_empty() || !valid_name(name)) return false;
		if (i == 0) {
			// A shape without its body would never collide.
			if (p != -1 || kind == "collision3d") return false;
		} else {
			if (p < 0 || p >= i || !allowed_parent(kind, String(Dictionary(entries[p])["kind"]))) return false;
			depth[i] = depth[p] + 1;
			if (depth[i] > 4) return false;
		}
		for (int j = 0; j < i; j++) {
			const Dictionary previous = entries[j];
			if (int64_t(previous["parent"]) == p && String(previous["name"]) == name) return false;
		}
		if (kind == "group") {
			if (i != 0 || d.size() != 3) return false;
		} else if (kind == "node2d") {
			if (d.size() != 4 || !finite_v2(d.get("position", Variant()))) return false;
		} else if (kind == "node3d") {
			if (d.size() != 4 || !finite_v3(d.get("position", Variant()))) return false;
		} else if (placed_kind(kind)) {
			const bool mesh = kind == "mesh3d", solid = mesh || kind == "collision3d", color = mesh || kind == "light3d";
			if (d.size() != 5 + (solid ? 2 : 0) + (color ? 1 : 0) || !finite_v3(d.get("position", Variant())) || !finite_rotation(d.get("rotation", Variant()))) return false;
			if (solid && !valid_shape(d.get("shape", Variant()), d.get("size", Variant()), !mesh)) return false;
			if (color && (!finite_color(d.get("color", Variant())) || Color(d["color"]).a != 1)) return false;
		} else {
			const bool color = kind == "rect2d" || kind == "color_rect";
			const bool text = kind == "label" || kind == "button";
			if (d.size() != (color || text ? 6 : 5) || !finite_v2(d.get("position", Variant())) || !finite_v2(d.get("size", Variant()), true)) return false;
			if (color && !finite_color(d.get("color", Variant()))) return false;
			if (text && (d.get("text", Variant()).get_type() != Variant::STRING || !printable_text(String(d["text"])))) return false;
		}
	}
	return true;
}

Vector<Vector2> rectangle(const Vector2 &size) {
	const Vector2 h = size * 0.5;
	Vector<Vector2> result;
	result.push_back(Vector2(-h.x, -h.y));
	result.push_back(Vector2(h.x, -h.y));
	result.push_back(Vector2(h.x, h.y));
	result.push_back(Vector2(-h.x, h.y));
	return result;
}

Ref<Mesh> build_mesh(const String &shape, const Vector3 &size, const Color &color) {
	Ref<PrimitiveMesh> result;
	if (shape == "box") {
		Ref<BoxMesh> m;
		m.instantiate();
		m->set_size(size);
		result = m;
	} else if (shape == "sphere") {
		Ref<SphereMesh> m;
		m.instantiate();
		m->set_radius(size.x * 0.5f);
		m->set_height(size.y);
		result = m;
	} else if (shape == "capsule") {
		Ref<CapsuleMesh> m;
		m.instantiate();
		m->set_radius(size.x * 0.5f);
		m->set_height(size.y);
		result = m;
	} else if (shape == "cylinder") {
		Ref<CylinderMesh> m;
		m.instantiate();
		m->set_top_radius(size.x * 0.5f);
		m->set_bottom_radius(size.x * 0.5f);
		m->set_height(size.y);
		result = m;
	} else {
		Ref<PlaneMesh> m;
		m.instantiate();
		m->set_size(Size2(size.x, size.z));
		result = m;
	}
	Ref<StandardMaterial3D> material;
	material.instantiate();
	material->set_albedo(color);
	result->set_material(material);
	return result;
}

Ref<Shape3D> build_shape(const String &shape, const Vector3 &size) {
	if (shape == "box") {
		Ref<BoxShape3D> s;
		s.instantiate();
		s->set_size(size);
		return s;
	}
	if (shape == "sphere") {
		Ref<SphereShape3D> s;
		s.instantiate();
		s->set_radius(size.x * 0.5f);
		return s;
	}
	if (shape == "capsule") {
		Ref<CapsuleShape3D> s;
		s.instantiate();
		s->set_radius(size.x * 0.5f);
		s->set_height(size.y);
		return s;
	}
	Ref<CylinderShape3D> s;
	s.instantiate();
	s->set_radius(size.x * 0.5f);
	s->set_height(size.y);
	return s;
}

bool mesh_matches(const Mesh *mesh, const String &shape, const Vector3 &size, const Color &color) {
	const PrimitiveMesh *primitive = Object::cast_to<PrimitiveMesh>(mesh);
	if (!primitive) return false;
	const Ref<Material> material = primitive->get_material();
	const StandardMaterial3D *standard = Object::cast_to<StandardMaterial3D>(material.ptr());
	if (!standard || standard->get_albedo() != color) return false;
	if (shape == "box") {
		const BoxMesh *m = Object::cast_to<BoxMesh>(mesh);
		return m && m->get_size() == size;
	}
	if (shape == "sphere") {
		const SphereMesh *m = Object::cast_to<SphereMesh>(mesh);
		return m && m->get_radius() == size.x * 0.5f && m->get_height() == size.y;
	}
	if (shape == "capsule") {
		const CapsuleMesh *m = Object::cast_to<CapsuleMesh>(mesh);
		return m && m->get_radius() == size.x * 0.5f && m->get_height() == size.y;
	}
	if (shape == "cylinder") {
		const CylinderMesh *m = Object::cast_to<CylinderMesh>(mesh);
		return m && m->get_top_radius() == size.x * 0.5f && m->get_bottom_radius() == size.x * 0.5f && m->get_height() == size.y;
	}
	const PlaneMesh *m = Object::cast_to<PlaneMesh>(mesh);
	return m && m->get_size() == Size2(size.x, size.z);
}

bool shape_matches(const Ref<Shape3D> &collision, const String &shape, const Vector3 &size) {
	if (shape == "box") {
		const BoxShape3D *s = Object::cast_to<BoxShape3D>(collision.ptr());
		return s && s->get_size() == size;
	}
	if (shape == "sphere") {
		const SphereShape3D *s = Object::cast_to<SphereShape3D>(collision.ptr());
		return s && s->get_radius() == size.x * 0.5f;
	}
	if (shape == "capsule") {
		const CapsuleShape3D *s = Object::cast_to<CapsuleShape3D>(collision.ptr());
		return s && s->get_radius() == size.x * 0.5f && s->get_height() == size.y;
	}
	const CylinderShape3D *s = Object::cast_to<CylinderShape3D>(collision.ptr());
	return s && s->get_radius() == size.x * 0.5f && s->get_height() == size.y;
}

Node3D *build_placed(const Dictionary &d) {
	const String kind = d["kind"];
	Node3D *node = nullptr;
	if (kind == "mesh3d") {
		MeshInstance3D *n = memnew(MeshInstance3D);
		n->set_mesh(build_mesh(String(d["shape"]), Vector3(d["size"]), Color(d["color"])));
		node = n;
	} else if (kind == "collision3d") {
		CollisionShape3D *n = memnew(CollisionShape3D);
		n->set_shape(build_shape(String(d["shape"]), Vector3(d["size"])));
		node = n;
	} else if (kind == "static_body3d") node = memnew(StaticBody3D);
	else if (kind == "character_body3d") node = memnew(CharacterBody3D);
	else if (kind == "area3d") node = memnew(Area3D);
	else if (kind == "camera3d") node = memnew(Camera3D);
	else {
		DirectionalLight3D *n = memnew(DirectionalLight3D);
		n->set_color(Color(d["color"]));
		node = n;
	}
	node->set_position(Vector3(d["position"]));
	node->set_rotation(Vector3(d["rotation"]));
	return node;
}

// Only validated native types; no ClassDB.instantiate or user-selected types.
Node *build_tree(const Array &entries, Vector<Node *> &nodes) {
	for (int i = 0; i < entries.size(); i++) {
		const Dictionary d = entries[i];
		const String kind = d["kind"];
		Node *node = nullptr;
		if (kind == "group") node = memnew(Node);
		else if (kind == "node2d") {
			Node2D *n = memnew(Node2D);
			n->set_position(Vector2(d["position"]));
			node = n;
		} else if (kind == "node3d") {
			Node3D *n = memnew(Node3D);
			n->set_position(Vector3(d["position"]));
			node = n;
		} else if (placed_kind(kind)) {
			node = build_placed(d);
		} else if (kind == "rect2d") {
			Polygon2D *n = memnew(Polygon2D);
			n->set_position(Vector2(d["position"]));
			n->set_polygon(rectangle(Vector2(d["size"])));
			n->set_color(Color(d["color"]));
			node = n;
		} else {
			Control *n = nullptr;
			if (kind == "label") {
				Label *label = memnew(Label);
				label->set_text(String(d["text"]));
				n = label;
			} else if (kind == "button") {
				Button *button = memnew(Button);
				button->set_text(String(d["text"]));
				n = button;
			} else if (kind == "color_rect") {
				ColorRect *rect = memnew(ColorRect);
				rect->set_color(Color(d["color"]));
				n = rect;
			} else n = memnew(Control);
			n->set_size(Vector2(d["size"]));
			n->set_position(Vector2(d["position"]));
			node = n;
		}
		node->set_name(String(d["name"]));
		nodes.push_back(node);
		const int p = int(d["parent"]);
		if (p >= 0) nodes[p]->add_child(node);
	}
	return nodes[0];
}

bool clean_node(Node *node, bool is_root = false) {
	if (!node || node->is_queued_for_deletion() || node->is_internal() || node->get_script_instance() || node->is_unique_name_in_owner() || ClassDB::is_gdextension(node->get_class_name()) || (!is_root && node->get_scene_instance_state().is_valid()) || node->get_scene_inherited_state().is_valid()) return false;
	List<StringName> metadata;
	node->get_meta_list(&metadata);
	if (!metadata.is_empty()) return false;
	List<Node::GroupInfo> groups;
	node->get_groups(&groups);
	for (const Node::GroupInfo &g : groups) if (g.persistent) return false;
	List<Object::Connection> connections;
	node->get_all_signal_connections(&connections);
	for (const Object::Connection &c : connections) if (c.flags & Object::CONNECT_PERSIST) return false;
	return node->get_child_count(true) == node->get_child_count(false);
}

bool typed_equal(Node *node, const Dictionary &d) {
	const String kind = d["kind"];
	if (!clean_node(node) || String(node->get_class_name()) != native_kind(kind) || String(node->get_name()) != String(d["name"])) return false;
	if (kind == "group") return true;
	if (kind == "node2d") return Object::cast_to<Node2D>(node)->get_position() == Vector2(d["position"]);
	if (kind == "node3d") return Object::cast_to<Node3D>(node)->get_position() == Vector3(d["position"]);
	if (placed_kind(kind)) {
		const Node3D *n = Object::cast_to<Node3D>(node);
		if (n->get_position() != Vector3(d["position"]) || n->get_rotation() != Vector3(d["rotation"])) return false;
		if (kind == "mesh3d") return mesh_matches(Object::cast_to<MeshInstance3D>(node)->get_mesh_ptr(), String(d["shape"]), Vector3(d["size"]), Color(d["color"]));
		if (kind == "collision3d") return shape_matches(Object::cast_to<CollisionShape3D>(node)->get_shape(), String(d["shape"]), Vector3(d["size"]));
		if (kind == "light3d") return Object::cast_to<DirectionalLight3D>(node)->get_color() == Color(d["color"]);
		return true;
	}
	if (kind == "rect2d") {
		Polygon2D *n = Object::cast_to<Polygon2D>(node);
		return n->get_position() == Vector2(d["position"]) && n->get_polygon() == rectangle(Vector2(d["size"])) && n->get_color() == Color(d["color"]);
	}
	Control *n = Object::cast_to<Control>(node);
	if (n->get_position() != Vector2(d["position"]) || n->get_size() != Vector2(d["size"])) return false;
	if (kind == "label") return Object::cast_to<Label>(node)->get_text() == String(d["text"]);
	if (kind == "button") return Object::cast_to<Button>(node)->get_text() == String(d["text"]);
	if (kind == "color_rect") return Object::cast_to<ColorRect>(node)->get_color() == Color(d["color"]);
	return true;
}

bool match_tree(Node *root, const Array &entries, const Vector<ObjectID> &ids) {
	if (entries.is_empty()) return root->get_child_count(true) == 0;
	if (root->get_child_count(true) != 1 || ids.size() != entries.size()) return false;
	Vector<Node *> actual;
	int child_counts[MAX_ENTRIES] = {};
	for (int i = 0; i < entries.size(); i++) {
		const Dictionary d = entries[i];
		const int p = int(d["parent"]);
		Node *parent = p < 0 ? root : actual[p];
		const int order = p < 0 ? 0 : child_counts[p]++;
		if (parent->get_child_count(false) <= order) return false;
		Node *node = parent->get_child(order, false);
		if (!node || node->get_instance_id() != ids[i] || node->get_owner() != root || !node->get_scene_file_path().is_empty() || !typed_equal(node, d)) return false;
		actual.push_back(node);
	}
	for (int i = 0; i < actual.size(); i++) if (actual[i]->get_child_count(true) != child_counts[i]) return false;
	return true;
}

bool safe_storage(const Variant &v) {
	switch (v.get_type()) {
		case Variant::NIL:
		case Variant::BOOL:
		case Variant::INT: return true;
		case Variant::FLOAT: return Math::is_finite(double(v));
		case Variant::STRING: return String(v).length() <= 128;
		case Variant::STRING_NAME: { const StringName name = v; return String(name).length() <= 128; }
		case Variant::VECTOR2: return Vector2(v).is_finite();
		case Variant::VECTOR3: return Vector3(v).is_finite();
		case Variant::TRANSFORM2D: { const Transform2D t = v; return t.is_finite(); }
		case Variant::TRANSFORM3D: { const Transform3D t = v; return t.is_finite(); }
		case Variant::NODE_PATH: { const NodePath path = v; return path.is_empty(); }
		case Variant::COLOR: return finite_color(v);
		case Variant::RECT2: {
			const Rect2 r = v;
			return r.position.is_finite() && r.size.is_finite();
		}
		case Variant::PACKED_VECTOR2_ARRAY: {
			const PackedVector2Array a = v;
			if (a.size() > 32) return false;
			for (int i = 0; i < a.size(); i++) if (!a[i].is_finite()) return false;
			return true;
		}
		case Variant::AABB: { const AABB b = v; return b.is_finite(); }
		case Variant::ARRAY: return Array(v).is_empty();
		case Variant::OBJECT: return v.get_validated_object() == nullptr;
		default: return false;
	}
}


// The property list is native and internally selected, not caller-supplied.
// Ref-bearing known properties are checked using unbound pointer/bool accessors
// before any property-list/getter enumeration. No getters copy unknown Refs.
bool resource_free(Node *node) {
	if (const CanvasItem *item = Object::cast_to<CanvasItem>(node); item && item->has_material_for_owned_authoring()) return false;
	if (const Control *control = Object::cast_to<Control>(node); control && (control->has_local_theme_for_owned_authoring() || control->get_shortcut_context())) return false;
	if (const Label *label = Object::cast_to<Label>(node); label && label->has_label_settings_for_owned_authoring()) return false;
	if (const BaseButton *button = Object::cast_to<BaseButton>(node); button && button->has_button_resources_for_owned_authoring()) return false;
	if (const Button *button = Object::cast_to<Button>(node); button && button->has_icon_for_owned_authoring()) return false;
	if (const Polygon2D *poly = Object::cast_to<Polygon2D>(node); poly && poly->has_texture_for_owned_authoring()) return false;
	return true;
}

bool guarded_object_property(const Node *node, const StringName &name) {
	if (name == SNAME("script")) return node->get_script_instance() == nullptr;
	if (name == SNAME("material")) return Object::cast_to<CanvasItem>(node) != nullptr;
	if (name == SNAME("theme") || name == SNAME("shortcut_context")) return Object::cast_to<Control>(node) != nullptr;
	if (name == SNAME("label_settings")) return Object::cast_to<Label>(node) != nullptr;
	if (name == SNAME("button_group") || name == SNAME("shortcut")) return Object::cast_to<BaseButton>(node) != nullptr;
	if (name == SNAME("icon")) return Object::cast_to<Button>(node) != nullptr;
	if (name == SNAME("texture")) return Object::cast_to<Polygon2D>(node) != nullptr;
	return false;
}

bool snapshot_value(const Variant &v) {
	switch (v.get_type()) {
		case Variant::OBJECT:
		case Variant::CALLABLE:
		case Variant::SIGNAL:
		case Variant::RID: return false;
		case Variant::DICTIONARY: return Dictionary(v).is_empty();
		case Variant::VECTOR2I:
		case Variant::VECTOR3I:
		case Variant::RECT2I: return true;
		case Variant::QUATERNION: {
			const Quaternion q = v;
			return Math::is_finite(q.x) && Math::is_finite(q.y) && Math::is_finite(q.z) && Math::is_finite(q.w);
		}
		case Variant::BASIS: {
			const Basis b = v;
			return b.is_finite();
		}
		case Variant::NODE_PATH: {
			const NodePath path = v;
			if (path.get_name_count() > 32 || path.get_subname_count() > 16) return false;
			for (int i = 0; i < path.get_name_count(); i++) if (String(path.get_name(i)).length() > 128) return false;
			for (int i = 0; i < path.get_subname_count(); i++) if (String(path.get_subname(i)).length() > 128) return false;
			return true; // compared, never traversed
		}
		case Variant::PACKED_BYTE_ARRAY: return PackedByteArray(v).is_empty();
		case Variant::PACKED_INT32_ARRAY: return PackedInt32Array(v).is_empty();
		case Variant::PACKED_INT64_ARRAY: return PackedInt64Array(v).is_empty();
		case Variant::PACKED_FLOAT32_ARRAY: return PackedFloat32Array(v).is_empty();
		case Variant::PACKED_FLOAT64_ARRAY: return PackedFloat64Array(v).is_empty();
		case Variant::PACKED_STRING_ARRAY: return PackedStringArray(v).is_empty();
		case Variant::PACKED_VECTOR3_ARRAY: return PackedVector3Array(v).is_empty();
		case Variant::PACKED_COLOR_ARRAY: return PackedColorArray(v).is_empty();
		default: return safe_storage(v);
	}
}

// The one resource a mesh or collision node owns, or a mesh's own material.
// These are made in build_mesh() and build_shape(), never named by a caller.
bool owned_resource_class(const StringName &holder, const StringName &property, const Resource *res) {
	const String type = res->get_class_name();
	if (property == SNAME("mesh")) return holder == SNAME("MeshInstance3D") && (type == "BoxMesh" || type == "SphereMesh" || type == "CapsuleMesh" || type == "CylinderMesh" || type == "PlaneMesh");
	if (property == SNAME("shape")) return holder == SNAME("CollisionShape3D") && (type == "BoxShape3D" || type == "SphereShape3D" || type == "CapsuleShape3D" || type == "CylinderShape3D");
	if (property == SNAME("material")) return String(holder).ends_with("Mesh") && type == "StandardMaterial3D";
	return false;
}

// Stored state of an owned resource. The instance is part of the live
// snapshot, so an equal copy or a resource shared with another node is seen
// as a change. Files have no instances, so saving compares without it.
bool resource_row(const StringName &holder, const StringName &property, const Variant &value, bool live, Dictionary &out, String *issue = nullptr) {
	Resource *res = Object::cast_to<Resource>(value.get_validated_object());
	List<StringName> metadata;
	if (res) res->get_meta_list(&metadata);
	if (!res || !owned_resource_class(holder, property, res) || res->get_script_instance() || !metadata.is_empty() || !(res->get_path().is_empty() || res->get_path().begins_with(String(SCENE_PATH) + "::"))) {
		if (issue) *issue = String(property) + ":resource";
		return false;
	}
	out["class"] = res->get_class_name();
	if (live) out["instance"] = uint64_t(res->get_instance_id());
	Dictionary fields;
	List<PropertyInfo> props;
	res->get_property_list(&props);
	if (props.size() > 512) { if (issue) *issue = "resource_property_count"; return false; }
	for (const PropertyInfo &p : props) {
		if (!(p.usage & PROPERTY_USAGE_STORAGE) || p.name == SNAME("script")) continue;
		bool valid = false;
		const Variant v = res->get(p.name, &valid);
		if (valid && p.type == Variant::OBJECT) {
			Dictionary nested;
			if (v.get_validated_object() && !resource_row(res->get_class_name(), p.name, v, live, nested, issue)) return false;
			fields[p.name] = nested;
		} else if (valid && snapshot_value(v)) {
			fields[p.name] = v;
		} else {
			if (issue) *issue = String(property) + "/" + String(p.name) + ":type_" + itos(int(v.get_type()));
			return false;
		}
	}
	out["fields"] = fields;
	return true;
}

bool storage_fields(Node *node, Dictionary &out, String *issue = nullptr) {
	List<PropertyInfo> props;
	node->get_property_list(&props);
	if (props.size() > 512) { if (issue) *issue = "property_count"; return false; }
	for (const PropertyInfo &p : props) {
		if (!(p.usage & PROPERTY_USAGE_STORAGE)) continue;
		if (out.size() >= 192 || out.has(p.name) || String(p.name).length() > 128) { if (issue) *issue = "property_bound_or_duplicate"; return false; }
		Dictionary item;
		item["declared"] = int(p.type);
		// Known null object fields were checked without Ref creation above.
		// Unknown OBJECT or dynamic Variant fields fail closed, not inspected.
		if (p.type == Variant::OBJECT && Object::cast_to<Node3D>(node) && p.name != SNAME("script")) {
			// 3D nodes have no unbound accessors, so this briefly holds a
			// reference. Everything but an owned mesh or shape must be empty.
			bool valid = false;
			const Variant value = node->get(p.name, &valid);
			Dictionary row;
			if (!valid || (value.get_validated_object() && !resource_row(node->get_class_name(), p.name, value, true, row, issue))) return false;
			item["type"] = int(Variant::OBJECT);
			item["value"] = row;
		} else if (p.type == Variant::OBJECT) {
			if (!guarded_object_property(node, p.name)) { if (issue) *issue = String(p.name) + ":object"; return false; }
			item["type"] = int(Variant::NIL);
			item["value"] = Variant();
		} else {
			if (p.type == Variant::NIL) { if (issue) *issue = String(p.name) + ":dynamic"; return false; }
			bool valid = false;
			const Variant value = node->get(p.name, &valid);
			if (!valid || !snapshot_value(value)) { if (issue) *issue = String(p.name) + ":type_" + itos(int(value.get_type())); return false; }
			item["type"] = int(value.get_type());
			item["value"] = value;
		}
		out[p.name] = item;
	}
	return true;
}

bool snapshot_nodes(const Vector<Node *> &nodes, Array &out, String *issue = nullptr) {
	// Guard every parent/theme before Control's native property-list validation.
	for (Node *n : nodes) if (!n || !resource_free(n)) { if (issue) *issue = "resource_guard"; return false; }
	for (Node *n : nodes) {
		Dictionary row;
		if (!storage_fields(n, row, issue)) return false;
		out.push_back(row);
	}
	return true;
}

bool storage_rows(Node *root, const Vector<ObjectID> &ids, Array &out, String *issue = nullptr) {
	Vector<Node *> nodes;
	nodes.push_back(root);
	for (ObjectID id : ids) {
		Node *node = Object::cast_to<Node>(ObjectDB::get_instance(id));
		if (!node) return false;
		nodes.push_back(node);
	}
	return snapshot_nodes(nodes, out, issue);
}

// Save-only canonical projection. Pack can assign unique scene IDs, so it is
// never called during capture or a refused/stale apply.
bool packed_rows(const Ref<PackedScene> &packed, Array &out) {
	if (packed.is_null()) return false;
	const Ref<SceneState> s = packed->get_state();
	if (s.is_null() || s->get_node_count() < 1 || s->get_node_count() > MAX_ENTRIES + 1 || s->get_connection_count() != 0) return false;
	for (int i = 0; i < s->get_node_count(); i++) {
		if (s->get_node_instance(i).is_valid() || s->is_node_instance_placeholder(i) || !s->get_node_groups(i).is_empty() || s->get_node_property_count(i) > 64) return false;
		Dictionary row, properties;
		row["type"] = s->get_node_type(i);
		row["path"] = s->get_node_path(i);
		row["owner"] = s->get_node_owner_path(i);
		for (int j = 0; j < s->get_node_property_count(i); j++) {
			const Variant v = s->get_node_property_value(i, j);
			if (v.get_validated_object()) {
				Dictionary resource;
				const StringName type = s->get_node_type(i), property = s->get_node_property_name(i, j);
				if (!resource_row(type, property, v, false, resource)) return false;
				properties[property] = resource;
				continue;
			}
			if (!safe_storage(v)) return false;
			properties[s->get_node_property_name(i, j)] = v;
		}
		row["properties"] = properties;
		out.push_back(row);
	}
	return true;
}

String bounded_file_sha(const char *path) {
	Ref<FileAccess> f = FileAccess::open(path, FileAccess::READ);
	if (f.is_null() || f->get_length() == 0 || f->get_length() > 1024 * 1024) return String();
	f.unref();
	return FileAccess::get_sha256(path);
}
String owned_disk_sha() { return bounded_file_sha(SCENE_PATH); }
String owned_project_sha() { return bounded_file_sha("res://project.godot"); }
bool project_matches(const String &id) {
	const ProjectSettings *ps = ProjectSettings::get_singleton();
	const Variant enabled = ps->get_setting("mathdot/owned_authoring/enabled", false);
	const Variant configured = ps->get_setting("mathdot/owned_authoring/project_id", "");
	return enabled.get_type() == Variant::BOOL && bool(enabled) && configured.get_type() == Variant::STRING && String(configured) == id;
}

bool editor_ready(Node *&root, int &history) {
	if (!Engine::get_singleton()->is_editor_hint()) return false;
	EditorInterface *iface = EditorInterface::get_singleton();
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	EditorFileSystem *fs = EditorFileSystem::get_singleton();
	if (!iface || !mgr || !fs || iface->is_playing_scene() || fs->is_scanning() || fs->is_importing() || mgr->has_pending_action_for_external_edit()) return false;
	root = iface->get_edited_scene_root();
	if (!root || String(root->get_class_name()) != "Node" || root->get_name() != StringName(ROOT_NAME) || root->get_scene_file_path() != SCENE_PATH || !clean_node(root, true)) return false;
	history = mgr->get_history_id_for_object(root);
	return history > 0;
}

} // namespace

ObjectID MathdotOwnedScene::claim;

void MathdotOwnedScene::_bind_methods() {
	ClassDB::bind_method(D_METHOD("begin", "project_id"), &MathdotOwnedScene::begin);
	ClassDB::bind_method(D_METHOD("capture"), &MathdotOwnedScene::capture);
	ClassDB::bind_method(D_METHOD("apply", "token", "entries"), &MathdotOwnedScene::apply);
	ClassDB::bind_method(D_METHOD("undo", "token"), &MathdotOwnedScene::undo);
	ClassDB::bind_method(D_METHOD("save", "token"), &MathdotOwnedScene::save);
	ClassDB::bind_method(D_METHOD("discard", "token"), &MathdotOwnedScene::discard);
}

Dictionary MathdotOwnedScene::fail(const char *reason) const {
	Dictionary r;
	r["ok"] = false;
	r["reason"] = reason;
	r["sealed"] = phase == SEALED || phase == SAVED;
	return r;
}

Dictionary MathdotOwnedScene::result() const {
	Dictionary r;
	r["ok"] = true;
	r["project_id"] = project_id;
	r["token"] = token;
	r["revision"] = revision;
	r["phase"] = phase == EMPTY ? "blank" : phase == APPLIED ? "applied" : phase == UNDONE ? "undone" : phase == SAVED ? "saved" : "sealed";
	r["entries"] = phase == APPLIED || phase == SAVED ? descriptors.duplicate(true) : Array();
	r["committed"] = phase == APPLIED || phase == SAVED;
	r["saved"] = phase == SAVED;
	r["disk_sha256"] = disk_sha;
	return r;
}

bool MathdotOwnedScene::new_token() {
	Ref<Crypto> rng(Crypto::create());
	if (rng.is_null()) return false;
	const PackedByteArray bytes = rng->generate_random_bytes(16);
	if (bytes.size() != 16) return false;
	token = String::hex_encode_buffer(bytes.ptr(), bytes.size());
	return true;
}
void MathdotOwnedScene::external_change() {
	if (!busy && phase != UNOPENED && phase != SAVED && phase != SEALED) seal();
}
Dictionary MathdotOwnedScene::verification_failed(const char *reason) {
	if (String(reason) != "editor_busy_or_ineligible" && String(reason) != "not_active") seal();
	return fail(reason);
}
void MathdotOwnedScene::seal() {
	token = String();
	phase = SEALED;
	busy = false;
}
MathdotOwnedScene::~MathdotOwnedScene() {
	if (claim == get_instance_id()) claim = ObjectID();
}

bool MathdotOwnedScene::context_matches(Node *&root, const String &expected_disk) const {
	int h = 0;
	return editor_ready(root, h) && project_matches(project_id) &&
			ProjectSettings::get_singleton()->get_resource_path() == project_root_path &&
			root->get_instance_id() == root_id && h == history &&
			owned_disk_sha() == expected_disk && owned_project_sha() == project_file_sha;
}

bool MathdotOwnedScene::verify(Node *&root, const char *&reason) const {
	int current_history = 0;
	if (busy || phase == SEALED || phase == SAVED || phase == UNOPENED || claim != get_instance_id()) { reason = "not_active"; return false; }
	if (!editor_ready(root, current_history)) { reason = "editor_busy_or_ineligible"; return false; }
	if (!project_matches(project_id) || ProjectSettings::get_singleton()->get_resource_path() != project_root_path || root->get_instance_id() != root_id || current_history != history || owned_disk_sha() != disk_sha || owned_project_sha() != project_file_sha) { reason = "project_root_or_disk_changed"; return false; }
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	UndoRedo *ur = mgr->has_history(history) ? mgr->get_history_undo_redo(history) : nullptr;
	if (!ur || ur->get_action_level() != 0 || ur->get_version() != history_version) { reason = "history_changed"; return false; }
	const Vector<ObjectID> ids = phase == APPLIED ? node_ids : Vector<ObjectID>();
	if (!match_tree(root, phase == APPLIED ? descriptors : Array(), ids)) { reason = "typed_scene_changed"; return false; }
	Array actual;
	if (!storage_rows(root, ids, actual) || actual != (phase == APPLIED ? applied_storage : blank_storage)) { reason = "storage_changed_or_unsupported"; return false; }
	return true;
}

Dictionary MathdotOwnedScene::begin(const String &id) {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	if (phase != UNOPENED || claim.is_valid()) return fail("session_claimed");
	ProjectSettings *ps = ProjectSettings::get_singleton();
	const Variant enabled = ps->get_setting("mathdot/owned_authoring/enabled", false);
	const Variant configured = ps->get_setting("mathdot/owned_authoring/project_id", "");
	const Variant sha = ps->get_setting("mathdot/owned_authoring/initial_scene_sha256", "");
	if (enabled.get_type() != Variant::BOOL || !bool(enabled) || configured.get_type() != Variant::STRING || sha.get_type() != Variant::STRING || !hex_string(id, 32) || String(configured) != id || !hex_string(String(sha), 64)) return fail("project_not_opted_in");
	Node *root = nullptr;
	int h = 0;
	if (!editor_ready(root, h)) return fail("editor_busy_or_ineligible");
	if (root->get_child_count(true) != 0 || owned_disk_sha() != String(sha)) return fail("not_original_blank");
	if (!String(ps->get_setting("gui/theme/custom", "")).is_empty() || !String(ps->get_setting("gui/theme/custom_font", "")).is_empty()) return fail("custom_project_theme");
	Array baseline;
	const String project_sha = owned_project_sha();
	String issue;
	if (project_sha.is_empty() || !storage_rows(root, Vector<ObjectID>(), baseline, &issue)) { Dictionary r = fail("blank_storage_unsupported"); r["storage_issue"] = issue; return r; }
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	UndoRedo *ur = mgr->get_or_create_history(h).undo_redo;
	if (!ur || ur->get_action_level() != 0 || ur->get_version() == std::numeric_limits<uint64_t>::max()) return fail("history_unavailable");
	const Callable changed = callable_mp(this, &MathdotOwnedScene::external_change);
	EditorNode *editor = EditorNode::get_singleton();
	if (!editor ||
			(!editor->is_connected(SNAME("scene_changed"), changed) && editor->connect(SNAME("scene_changed"), changed) != OK) ||
			(!mgr->is_connected(SNAME("history_changed"), changed) && mgr->connect(SNAME("history_changed"), changed) != OK) ||
			(!mgr->is_connected(SNAME("version_changed"), changed) && mgr->connect(SNAME("version_changed"), changed) != OK)) return fail("history_observer_unavailable");
	if (!new_token()) return fail("entropy_unavailable");
	claim = get_instance_id();
	root_id = root->get_instance_id();
	project_id = id;
	project_root_path = ps->get_resource_path();
	project_file_sha = project_sha;
	blank_storage = baseline;
	disk_sha = String(sha);
	history = h;
	history_version = ur->get_version();
	initial_history_version = history_version;
	phase = EMPTY;
	revision = 1;
	return result();
}

Dictionary MathdotOwnedScene::capture() {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	Node *root = nullptr;
	const char *reason = nullptr;
	if (!verify(root, reason)) return verification_failed(reason);
	return result();
}

Dictionary MathdotOwnedScene::apply(const String &supplied, const Array &entries) {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	if (phase != EMPTY || token.is_empty() || supplied != token) return fail("stale_or_wrong_phase");
	Node *root = nullptr;
	const char *reason = nullptr;
	if (!verify(root, reason)) return verification_failed(reason);
	if (!valid_entries(entries)) return fail("entry_schema");
	Vector<Node *> nodes;
	Node *compound = build_tree(entries, nodes);
	for (int i = 0; i < nodes.size(); i++) {
		if (!typed_equal(nodes[i], Dictionary(entries[i]))) {
			memdelete(compound);
			return fail("detached_validation");
		}
	}
	// Compare generated primitive storage before and after the native transaction.
	Array detached_storage;
	String issue;
	if (!snapshot_nodes(nodes, detached_storage, &issue)) {
		memdelete(compound);
		Dictionary r = fail("detached_storage_unsupported");
		r["storage_issue"] = issue;
		return r;
	}
	descriptors = entries.duplicate(true);
	for (Node *node : nodes) node_ids.push_back(node->get_instance_id());
	const String before_token = token;
	action_name = "Mathdot Owned Scene " + before_token;
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	busy = true;
	mgr->create_action_for_history(action_name, history, UndoRedo::MERGE_DISABLE, false, true);
	mgr->force_fixed_history();
	// Fixed native method names only on validated script-free owned built-ins.
	mgr->add_do_method(root, SNAME("add_child"), compound, true);
	for (Node *node : nodes) mgr->add_do_method(node, SNAME("set_owner"), root);
	mgr->add_do_reference(compound);
	mgr->add_undo_method(root, SNAME("remove_child"), compound);
	mgr->commit_action();
	UndoRedo *ur = mgr->has_history(history) ? mgr->get_history_undo_redo(history) : nullptr;
	Node *now = nullptr;
	const bool context_ok = context_matches(now, disk_sha);
	const bool own_top = ur && ur->get_action_level() == 0 && ur->get_version() == history_version + 1 && ur->get_current_action_name() == action_name && !mgr->get_or_create_history(history).undo_stack.is_empty() && mgr->get_or_create_history(history).undo_stack.back()->get().action_name == action_name;
	Array after_storage;
	String storage_issue;
	int mismatch_entry = -1;
	const bool typed_ok = context_ok && own_top && match_tree(now, descriptors, node_ids);
	bool matches = typed_ok && storage_rows(now, node_ids, after_storage, &storage_issue) && after_storage.size() == detached_storage.size() + 1 && after_storage[0] == blank_storage[0];
	if (matches) {
		for (int i = 0; i < detached_storage.size(); i++) {
			if (after_storage[i + 1] != detached_storage[i]) {
				matches = false;
				mismatch_entry = i;
				const Dictionary before = detached_storage[i], after = after_storage[i + 1];
				const Array keys = before.keys();
				for (int k = 0; k < keys.size(); k++) if (!after.has(keys[k]) || after[keys[k]] != before[keys[k]]) { storage_issue = String(keys[k]); break; }
				if (storage_issue.is_empty()) storage_issue = "stored_property_set";
				break;
			}
		}
	}
	if (!matches) {
		bool rolled_back = false;
		if (context_ok && own_top) {
			const bool undone = mgr->undo_history(history);
			Array restored;
			UndoRedo *after_undo = mgr->has_history(history) ? mgr->get_history_undo_redo(history) : nullptr;
			rolled_back = undone && context_matches(now, disk_sha) && after_undo && after_undo->get_version() == initial_history_version &&
					!mgr->get_or_create_history(history).redo_stack.is_empty() && mgr->get_or_create_history(history).redo_stack.back()->get().action_name == action_name &&
					now->get_child_count(true) == 0 && storage_rows(now, Vector<ObjectID>(), restored) && restored == blank_storage;
		}
		seal();
		Dictionary r = fail("postcondition_failed");
		r["commit_attempted"] = true;
		r["rolled_back"] = rolled_back;
		r["postcondition_stage"] = !context_ok ? "context" : !own_top ? "history" : !typed_ok ? "typed" : "storage";
		r["storage_issue"] = storage_issue;
		r["mismatch_entry"] = mismatch_entry;
		return r;
	}
	applied_storage = after_storage;
	history_version = ur->get_version();
	busy = false;
	phase = APPLIED;
	revision++;
	if (!new_token()) { seal(); Dictionary r = fail("entropy_after_commit"); r["commit_attempted"] = true; return r; }
	return result();
}

Dictionary MathdotOwnedScene::undo(const String &supplied) {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	if (phase != APPLIED || token.is_empty() || supplied != token) return fail("stale_or_wrong_phase");
	Node *root = nullptr;
	const char *reason = nullptr;
	if (!verify(root, reason)) return verification_failed(reason);
	EditorUndoRedoManager *mgr = EditorUndoRedoManager::get_singleton();
	UndoRedo *ur = mgr->get_history_undo_redo(history);
	if (!ur || ur->get_current_action_name() != action_name || mgr->get_or_create_history(history).undo_stack.is_empty() || mgr->get_or_create_history(history).undo_stack.back()->get().action_name != action_name) return fail("not_own_top_action");
	busy = true;
	const bool undone = mgr->undo_history(history);
	Node *now = nullptr;
	ur = mgr->has_history(history) ? mgr->get_history_undo_redo(history) : nullptr;
	Array restored;
	if (!undone || !context_matches(now, disk_sha) || !ur || ur->get_version() != initial_history_version ||
			mgr->get_or_create_history(history).redo_stack.is_empty() || mgr->get_or_create_history(history).redo_stack.back()->get().action_name != action_name ||
			now->get_child_count(true) != 0 || !storage_rows(now, Vector<ObjectID>(), restored) || restored != blank_storage) { seal(); return fail("undo_failed"); }
	history_version = ur->get_version();
	busy = false;
	phase = UNDONE;
	revision++;
	if (!new_token()) { seal(); return fail("entropy_after_undo"); }
	return result();
}

Dictionary MathdotOwnedScene::save(const String &supplied) {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	if (phase != APPLIED || token.is_empty() || supplied != token) return fail("stale_or_wrong_phase");
	Node *root = nullptr;
	const char *reason = nullptr;
	if (!verify(root, reason)) return verification_failed(reason);
	busy = true;
	// Whole stored-property comparison against independently generated shadow.
	// Packing can assign scene UID values; explicit save only, never capture.
	Node *shadow = memnew(Node);
	shadow->set_name(ROOT_NAME);
	Vector<Node *> shadow_nodes;
	Node *compound = build_tree(descriptors, shadow_nodes);
	shadow->add_child(compound);
	for (Node *node : shadow_nodes) node->set_owner(shadow);
	Ref<PackedScene> expected;
	expected.instantiate();
	const Error shadow_error = expected->pack(shadow);
	memdelete(shadow);
	Ref<PackedScene> actual;
	actual.instantiate();
	Array expected_rows, actual_rows;
	if (shadow_error != OK || !packed_rows(expected, expected_rows) || actual->pack(root) != OK || !packed_rows(actual, actual_rows) || expected_rows != actual_rows) {
		seal();
		return fail("save_projection_refused");
	}
	Node *now = nullptr;
	Array before_write;
	UndoRedo *save_history = EditorUndoRedoManager::get_singleton()->get_history_undo_redo(history);
	if (!context_matches(now, disk_sha) || !save_history || save_history->get_version() != history_version || !match_tree(now, descriptors, node_ids) || !storage_rows(now, node_ids, before_write) || before_write != applied_storage) {
		seal();
		return fail("save_context_changed");
	}
	// Terminal owned synthetic scene save: actual error code; no save-all,
	// no arbitrary filename, no thumbnail or editor plugin save callbacks.
	const Error err = ResourceSaver::save(actual, SCENE_PATH);
	if (err != OK) { seal(); Dictionary r = fail("save_error"); r["disk_write_attempted"] = true; return r; }
	const String written = owned_disk_sha();
	Error load_error = OK;
	Ref<PackedScene> readback = ResourceLoader::load(SCENE_PATH, "PackedScene", ResourceLoader::CACHE_MODE_IGNORE_DEEP, &load_error);
	Array rows;
	Array after_write;
	if (load_error != OK || written.is_empty() || !packed_rows(readback, rows) || rows != expected_rows || !context_matches(now, written) || !match_tree(now, descriptors, node_ids) || !storage_rows(now, node_ids, after_write) || after_write != applied_storage) {
		seal();
		Dictionary r = fail("disk_readback_failed");
		r["disk_write_attempted"] = true;
		return r;
	}
	disk_sha = written;
	revision++;
	phase = SAVED;
	token = String();
	busy = false;
	Dictionary r = result();
	r["readback_nodes"] = rows.size();
	r["editor_history_marked_saved"] = false;
	r["terminal"] = true;
	return r;
}

Dictionary MathdotOwnedScene::discard(const String &supplied) {
	if (!Thread::is_main_thread()) return fail("main_thread_required");
	if (token.is_empty() || supplied != token) return fail("stale_or_wrong_phase");
	if (phase == APPLIED) {
		const Dictionary undone = undo(supplied);
		if (!bool(undone.get("ok", false))) return undone;
	} else {
		Node *root = nullptr;
		const char *reason = nullptr;
		if (!verify(root, reason)) return verification_failed(reason);
	}
	seal();
	Dictionary r = result();
	r["discarded"] = true;
	return r;
}

#endif // TOOLS_ENABLED
