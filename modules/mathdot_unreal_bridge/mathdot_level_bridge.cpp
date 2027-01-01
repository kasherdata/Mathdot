#include "mathdot_level_bridge.h"
#include "core/io/json.h"
#include "core/math/math_funcs.h"
#include "core/object/class_db.h"
#include "modules/gltf/gltf_document.h"
#include "modules/gltf/gltf_state.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/node_3d.h"

namespace {
Dictionary fail(const String &p_reason) {
	Dictionary d;
	d["ok"] = false;
	d["reason"] = p_reason;
	return d;
}
bool read_numbers(const Variant &p_value, int p_count, double *r_out) {
	if (p_value.get_type() != Variant::ARRAY) {
		return false;
	}
	Array values = p_value;
	if (values.size() != p_count) {
		return false;
	}
	for (int i = 0; i < p_count; i++) {
		const Variant &v = values[i];
		if (v.get_type() != Variant::FLOAT && v.get_type() != Variant::INT) {
			return false;
		}
		r_out[i] = double(v);
		if (!Math::is_finite(r_out[i])) {
			return false;
		}
	}
	return true;
}
uint32_t le32(const PackedByteArray &p_bytes, int p_offset) {
	return uint32_t(p_bytes[p_offset]) | (uint32_t(p_bytes[p_offset + 1]) << 8) |
			(uint32_t(p_bytes[p_offset + 2]) << 16) | (uint32_t(p_bytes[p_offset + 3]) << 24);
}
void collect_mesh(Node *p_node, const Transform3D &p_parent, int &r_count, Ref<Mesh> &r_mesh, Transform3D &r_tr, bool &r_unsupported) {
	Transform3D tr = p_parent;
	Node3D *n3d = Object::cast_to<Node3D>(p_node);
	if (n3d) {
		tr = p_parent * n3d->get_transform();
	}
	MeshInstance3D *mi = Object::cast_to<MeshInstance3D>(p_node);
	if (mi) {
		r_count++;
		r_mesh = mi->get_mesh();
		r_tr = tr;
		// MeshInstance-level material overrides or skin require a richer scene path.
		if (mi->get_skin().is_valid() || mi->get_material_override().is_valid()) {
			r_unsupported = true;
		}
		if (r_mesh.is_valid()) {
			for (int i = 0; i < r_mesh->get_surface_count(); i++) {
				if (mi->get_surface_override_material(i).is_valid()) {
					r_unsupported = true;
				}
			}
		}
	}
	for (int i = 0; i < p_node->get_child_count(); i++) {
		collect_mesh(p_node->get_child(i), tr, r_count, r_mesh, r_tr, r_unsupported);
	}
}
}

void MathdotLevelBridge::_bind_methods() {
	ClassDB::bind_method(D_METHOD("convert_world", "trs", "origin_cm"), &MathdotLevelBridge::convert_world, DEFVAL(Array()));
	ClassDB::bind_method(D_METHOD("load_static_glb", "bytes"), &MathdotLevelBridge::load_static_glb);
}

Dictionary MathdotLevelBridge::convert_world(const Dictionary &p_trs, const Array &p_origin_cm) const {
	double t[3], q[4], s[3], o[3] = { 0, 0, 0 };
	if (!read_numbers(p_trs.get("translation_cm", Variant()), 3, t) ||
			!read_numbers(p_trs.get("quaternion_xyzw", Variant()), 4, q) ||
			!read_numbers(p_trs.get("scale", Variant()), 3, s) ||
			(!p_origin_cm.is_empty() && !read_numbers(p_origin_cm, 3, o))) {
		return fail("malformed or nonfinite source TRS");
	}
	double norm = q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3];
	if (!Math::is_finite(norm) || Math::abs(norm - 1.0) > 0.0002) {
		return fail("source rotation is not unit");
	}
	for (int i = 0; i < 3; i++) {
		// Refuse collapsed axes and out-of-range transforms. Center before real_t cast.
		if (Math::abs(s[i]) < 1e-8 || Math::abs(s[i]) > 10000.0 ||
				!Math::is_finite(t[i] - o[i]) || Math::abs(t[i] - o[i]) > 1e9) {
			return fail("collapsed axis or translation/scale outside bounded import range");
		}
		t[i] = (t[i] - o[i]) * 0.01;
	}
	double inv = 1.0 / Math::sqrt(norm);
	Quaternion rotation(real_t(q[0] * inv), real_t(q[1] * inv), real_t(q[2] * inv), real_t(q[3] * inv));
	// Basis columns map +X forward, +Y right, +Z up to Godot -Z,+X,+Y.
	const Basis p(Vector3(0, 0, -1), Vector3(1, 0, 0), Vector3(0, 1, 0));
	Basis b = p * Basis(rotation).scaled_local(Vector3(s[0], s[1], s[2])) * p.transposed();
	Dictionary d;
	d["ok"] = true;
	d["transform"] = Transform3D(b, Vector3(t[1], t[2], -t[0]));
	d["mirrored"] = (s[0] * s[1] * s[2]) < 0;
	d["group_safe_scale"] = s[0] > 0 && s[1] > 0 && s[2] > 0;
	return d;
}

Dictionary MathdotLevelBridge::load_static_glb(const PackedByteArray &p_bytes) const {
	const int length = p_bytes.size();
	if (length < 20 || length > 96 * 1024 * 1024 || le32(p_bytes, 0) != 0x46546c67 ||
			le32(p_bytes, 4) != 2 || le32(p_bytes, 8) != uint32_t(length)) {
		return fail("invalid/bounded GLB header");
	}
	const uint32_t jlength = le32(p_bytes, 12);
	if (jlength > 16u * 1024u * 1024u || jlength % 4 || jlength > uint32_t(length - 20) ||
			le32(p_bytes, 16) != 0x4e4f534a) {
		return fail("invalid GLB JSON chunk");
	}
	Ref<JSON> json;
	json.instantiate();
	if (json->parse(String::utf8(reinterpret_cast<const char *>(p_bytes.ptr() + 20), jlength)) != OK ||
			json->get_data().get_type() != Variant::DICTIONARY) {
		return fail("invalid GLB JSON");
	}
	Dictionary doc = json->get_data();
	for (const char *field : { "buffers", "images" }) {
		Variant value = doc.get(field, Array());
		if (value.get_type() != Variant::ARRAY) {
			return fail("malformed GLB resource table");
		}
		Array a = value;
		if (a.size() > 4096) {
			return fail("resource count limit");
		}
		for (int i = 0; i < a.size(); i++) {
			if (a[i].get_type() != Variant::DICTIONARY || Dictionary(a[i]).has("uri")) {
				return fail("URI payload refused; embedded-only GLB required");
			}
		}
	}
	for (const char *field : { "skins", "animations", "cameras" }) {
		Variant value = doc.get(field, Array());
		if (value.get_type() != Variant::ARRAY || !Array(value).is_empty()) {
			return fail("nonstatic or unsupported GLB scene");
		}
	}
	Array mesh_table = doc.get("meshes", Array());
	Array nodes = doc.get("nodes", Array());
	Array accessors = doc.get("accessors", Array());
	if (mesh_table.size() != 1 || nodes.size() > 128 || accessors.size() > 4096) {
		return fail("single static mesh and bounded node/accessor table required");
	}
	for (int i = 0; i < accessors.size(); i++) {
		if (accessors[i].get_type() != Variant::DICTIONARY) {
			return fail("malformed accessor");
		}
		double count = Dictionary(accessors[i]).get("count", -1);
		if (!Math::is_finite(count) || count < 0 || count > 4000000) {
			return fail("accessor count outside import bound");
		}
	}
	Ref<GLTFDocument> loader;
	Ref<GLTFState> state;
	loader.instantiate();
	state.instantiate();
	// No filesystem path supplied; the exact caller-verified bytes are decoded.
	if (loader->append_from_buffer(p_bytes, String(), state) != OK) {
		return fail("GLTFDocument refused payload");
	}
	Node *scene = loader->generate_scene(state);
	if (!scene) {
		return fail("GLTFDocument produced no scene");
	}
	int count = 0;
	Ref<Mesh> mesh;
	Transform3D tr;
	bool unsupported = false;
	collect_mesh(scene, Transform3D(), count, mesh, tr, unsupported);
	memdelete(scene);
	if (count != 1 || mesh.is_null() || unsupported) {
		return fail("GLB must resolve to one static leaf without material overrides");
	}
	Dictionary d;
	d["ok"] = true;
	d["mesh"] = mesh;
	d["local_transform"] = tr;
	return d;
}
