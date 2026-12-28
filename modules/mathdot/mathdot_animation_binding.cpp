/**************************************************************************/
/*  mathdot_animation_binding.cpp                                           */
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



#include "mathdot_animation_binding.h"

#include "core/object/class_db.h"
#include "core/os/thread.h"
#include "core/variant/array.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/node_3d.h"
#include "scene/3d/skeleton_3d.h"
#include "scene/main/node.h"
#include "scene/resources/animation.h"
#include "scene/resources/mesh.h"

namespace {

constexpr int MAX_TRACKS = 8192;
constexpr int MAX_NAMES = 32;
constexpr int MAX_SUBNAMES = 16;
constexpr int MAX_COMPONENT_LENGTH = 128;
constexpr int MAX_PATH_LENGTH = 1024;
constexpr int MAX_SHAPES = 4096;
constexpr int MAX_SHAPE_WORK = 65536;
constexpr int MAX_REPORT_BUDGET = 2 * 1024 * 1024;

Dictionary refusal(const char *p_reason) {
	Dictionary result;
	result["schema_version"] = 1;
	result["ok"] = false;
	result["reason"] = p_reason;
	return result;
}

// No script virtuals, even through get_script(): check the instance pointer
// and ClassDB metadata directly. Call only on stable, live native objects.
bool unsupported_object(const Object *p_object) {
	if (p_object->get_script_instance() != nullptr) {
		return true;
	}
	const StringName &name = p_object->get_class_name();
	if (!ClassDB::class_exists(name)) {
		return true;
	}
	const ClassDB::APIType api = ClassDB::get_api_type(name);
	return (api != ClassDB::API_CORE && api != ClassDB::API_EDITOR) || ClassDB::is_gdextension(name);
}

// Before converting a NodePath to String, limit every component and count.
bool bounded_path(const NodePath &p_path) {
	if (p_path.get_name_count() > MAX_NAMES || p_path.get_subname_count() > MAX_SUBNAMES) {
		return false;
	}
	int length = p_path.is_absolute() ? 1 : 0;
	for (int i = 0; i < p_path.get_name_count(); i++) {
		const int n = String(p_path.get_name(i)).length();
		if (n > MAX_COMPONENT_LENGTH) {
			return false;
		}
		length += n + 1;
	}
	for (int i = 0; i < p_path.get_subname_count(); i++) {
		const int n = String(p_path.get_subname(i)).length();
		if (n > MAX_COMPONENT_LENGTH) {
			return false;
		}
		length += n + 1;
	}
	return length <= MAX_PATH_LENGTH;
}

bool local_path(const NodePath &p_path) {
	if (p_path.is_empty() || p_path.is_absolute() || p_path.get_subname_count() > 1) {
		return false;
	}
	for (int i = 0; i < p_path.get_name_count(); i++) {
		const String name = p_path.get_name(i);
		if (name.is_empty() || name.find("/") >= 0 || name.find(":") >= 0 || name == ".." || name.begins_with("%") || (name == "." && p_path.get_name_count() != 1)) {
			return false;
		}
	}
	if (p_path.get_subname_count() == 1) {
		const String subname = p_path.get_subname(0);
		if (subname.is_empty() || subname.find("/") >= 0 || subname.find(":") >= 0) {
			return false;
		}
	}
	return true;
}

void set_status(Dictionary &r_record, const char *p_status, const char *p_detail) {
	r_record["status"] = p_status;
	r_record["detail"] = p_detail;
}

// For guarded relative ordinary paths only: equivalent to native node name
// resolution, but stop before crossing script-backed or extension children.
// No get_node_and_resource, which could call intermediate property getters.
const Node *resolve_local(const Node *p_root, const NodePath &p_path, bool &r_unsupported) {
	const Node *current = p_root;
	r_unsupported = false;
	for (int i = 0; i < p_path.get_name_count(); i++) {
		const StringName name = p_path.get_name(i);
		if (name == SNAME(".")) {
			continue;
		}
		// Preserve the exact component, rather than reparsing a String that
		// could contain internal path delimiters in native-constructed paths.
		Vector<StringName> segment;
		segment.push_back(name);
		current = current->get_node_or_null(NodePath(segment, false));
		if (!current) {
			return nullptr;
		}
		if (unsupported_object(current)) {
			r_unsupported = true;
			return nullptr;
		}
	}
	return current;
}

Dictionary inspect_track(const Animation *p_animation, const Node *p_root, const NodePath &p_root_motion, int p_index, const NodePath &p_path, bool p_local, const String &p_text, int &r_shape_work) {
	const Animation::TrackType kind = p_animation->track_get_type(p_index);
	Dictionary record;
	record["index"] = p_index;
	record["path"] = p_text;
	record["path_omitted"] = !p_local;
	record["type"] = int(kind);
	set_status(record, "binding_unknown", "unsupported_track_type");
	if (!p_animation->track_is_enabled(p_index)) {
		set_status(record, "skipped", "disabled");
		return record;
	}
	const bool transform = kind == Animation::TYPE_POSITION_3D || kind == Animation::TYPE_ROTATION_3D || kind == Animation::TYPE_SCALE_3D;
	if (!transform && kind != Animation::TYPE_BLEND_SHAPE) {
		return record;
	}
	if (!p_root) {
		set_status(record, "binding_unknown", "invalid_mixer_root");
		return record;
	}
	// Counting keys of a compressed track traverses its raw page packets.
	// This query is deliberately metadata-only and bounded independently of keys.
	if (p_animation->track_is_compressed(p_index)) {
		set_status(record, "binding_unknown", "compressed_track");
		return record;
	}
	if (p_animation->track_get_key_count(p_index) == 0) {
		set_status(record, "binding_unknown", "empty_track");
		return record;
	}
	if (!p_local) {
		set_status(record, "binding_unknown", "noncanonical_path");
		return record;
	}
	bool unsupported = false;
	const Node *target = resolve_local(p_root, p_path, unsupported);
	if (unsupported) {
		set_status(record, "binding_unknown", "unsupported_node_metadata");
		return record;
	}
	if (!target) {
		set_status(record, "broken", "missing_node");
		return record;
	}
	if (transform) {
		const Node3D *node3d = Object::cast_to<Node3D>(target);
		if (!node3d) {
			set_status(record, "broken", "transform_requires_node3d");
		} else if (p_path == p_root_motion) {
			set_status(record, "binding_unknown", "root_motion");
		} else if (const Skeleton3D *skeleton = Object::cast_to<Skeleton3D>(node3d); skeleton && p_path.get_subname_count() == 1) {
			const bool found = skeleton->find_bone(String(p_path.get_subname(0))) >= 0;
			set_status(record, found ? "bound" : "broken", found ? "bone" : "missing_bone");
		} else if (p_path.get_subname_count() == 0) {
			set_status(record, "bound", "node_transform");
		} else {
			set_status(record, "binding_unknown", "nonstandard_transform_subname");
		}
		return record;
	}
	if (p_path.get_subname_count() != 1) {
		set_status(record, "broken", "blend_shape_subname_required");
		return record;
	}
	const MeshInstance3D *instance = Object::cast_to<MeshInstance3D>(target);
	if (!instance) {
		set_status(record, "broken", "blend_shape_requires_mesh_instance3d");
		return record;
	}
	// The returned pointer is borrowed only during this synchronous main-thread
	// invocation. No Ref<Mesh> copies or virtual shape getters: reference count
	// changes themselves can call script / extension / binding callbacks.
	const Mesh *mesh = instance->get_mesh_ptr();
	if (!mesh) {
		set_status(record, "broken", "missing_blend_shape");
		return record;
	}
	const ArrayMesh *array_mesh = Object::cast_to<ArrayMesh>(mesh);
	if (!array_mesh || unsupported_object(mesh) || mesh->get_class_name() != SNAME("ArrayMesh")) {
		set_status(record, "binding_unknown", "unsupported_mesh_metadata");
		return record;
	}
	const int count = array_mesh->ArrayMesh::get_blend_shape_count();
	if (count > MAX_SHAPES) {
		set_status(record, "binding_unknown", "shape_inventory_limit");
		return record;
	}
	if (count > MAX_SHAPE_WORK - r_shape_work) {
		set_status(record, "binding_unknown", "shape_work_limit");
		return record;
	}
	r_shape_work += count;
	bool found = false;
	for (int i = 0; i < count; i++) {
		if (array_mesh->ArrayMesh::get_blend_shape_name(i) == p_path.get_subname(0)) {
			found = true;
			break;
		}
	}
	set_status(record, found ? "bound" : "broken", found ? "blend_shape" : "missing_blend_shape");
	return record;
}

} // namespace

void MathdotAnimationBinding::_bind_methods() {
	ClassDB::bind_static_method("MathdotAnimationBinding", D_METHOD("inspect", "animation", "mixer_root", "root_motion_track"), &MathdotAnimationBinding::inspect, DEFVAL(NodePath()));
}

Dictionary MathdotAnimationBinding::inspect(Animation *p_animation, Node *p_mixer_root, const NodePath &p_root_motion_track) {
	if (!Thread::is_main_thread()) {
		return refusal("main_thread_required");
	}
	if (!p_animation) {
		return refusal("invalid_animation");
	}
	if (unsupported_object(p_animation)) {
		return refusal("unsupported_animation_metadata");
	}
	if (p_mixer_root && unsupported_object(p_mixer_root)) {
		return refusal("unsupported_root_metadata");
	}
	if (!bounded_path(p_root_motion_track)) {
		return refusal("root_motion_path_limit");
	}
	const int count = p_animation->get_track_count();
	if (count > MAX_TRACKS) {
		return refusal("track_limit");
	}
	Array records;
	int budget = 128;
	int shape_work = 0;
	for (int i = 0; i < count; i++) {
		const NodePath path = p_animation->track_get_path(i);
		if (!bounded_path(path)) {
			return refusal("track_path_limit");
		}
		const bool local = local_path(path);
		const String text = local ? String(path) : String();
		// Conservative JSON byte count: six bytes per codepoint including
		// escapes, plus fixed-length record keys/enums/delimiters.
		budget += 384 + 6 * text.length();
		if (budget > MAX_REPORT_BUDGET) {
			return refusal("report_budget");
		}
		records.push_back(inspect_track(p_animation, p_mixer_root, p_root_motion_track, i, path, local, text, shape_work));
	}
	Dictionary result;
	result["schema_version"] = 1;
	result["ok"] = true;
	result["records"] = records;
	return result;
}
