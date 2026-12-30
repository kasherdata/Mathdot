/**************************************************************************/
/*  mathdot_water_body_3d.cpp                                             */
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

#include "mathdot_water_body_3d.h"

#include "core/config/engine.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/os/os.h"
#include "scene/3d/light_3d.h"
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/multimesh_instance_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/window.h"
#include "servers/rendering/rendering_server.h"
#include "servers/rendering/shader_preprocessor.h"
#include "water_shaders.gen.h"

static const float FIRST_CELL = 0.25; // Meters between the points of the surface near the camera.
static const int HALF_RING = 64; // Cells from the middle of a ring to its edge. The shader uses the same number.
static const int RIVER_CELLS = 32;

// ---------------------------------------------------------------- shape

void MathdotWaterBody3D::_build_rings() {
	int rings = 9;
	if (shape == SHAPE_LAKE) {
		rings = 1;
		while (rings < 9 && FIRST_CELL * HALF_RING * (1 << (rings - 1)) < size.length()) {
			rings++;
		}
	}
	PackedVector3Array points;
	PackedVector3Array normals;
	PackedVector2Array extra;
	PackedInt32Array indices;
	const int side = HALF_RING * 2 + 1;
	for (int ring = 0; ring < rings; ring++) {
		const float cell = FIRST_CELL * (1 << ring);
		const int first_point = points.size();
		// One cell of overlap, because neighboring rings can stand one cell apart.
		const int hole = ring == 0 ? 0 : HALF_RING / 2 - 1;
		for (int y = -HALF_RING; y <= HALF_RING; y++) {
			for (int x = -HALF_RING; x <= HALF_RING; x++) {
				const bool far_value = ring == rings - 1 && shape == SHAPE_SEA && MAX(Math::abs(x), Math::abs(y)) == HALF_RING;
				points.push_back(Vector3(x * cell, 0, y * cell));
				normals.push_back(Vector3(0, 1, 0));
				extra.push_back(Vector2(cell, far_value ? 4.0 : 0.0));
			}
		}
		for (int y = -HALF_RING; y < HALF_RING; y++) {
			for (int x = -HALF_RING; x < HALF_RING; x++) {
				if (x >= -hole && x < hole && y >= -hole && y < hole) {
					continue;
				}
				const int i = first_point + (y + HALF_RING) * side + x + HALF_RING;
				for (int n : { i, i + 1, i + side, i + 1, i + side + 1, i + side }) {
					indices.push_back(n);
				}
			}
		}
	}
	Array arrays;
	arrays.resize(RSE::ARRAY_MAX);
	arrays[RSE::ARRAY_VERTEX] = points;
	arrays[RSE::ARRAY_NORMAL] = normals;
	arrays[RSE::ARRAY_TEX_UV2] = extra;
	arrays[RSE::ARRAY_INDEX] = indices;
	RS::get_singleton()->mesh_add_surface_from_arrays(mesh, RSE::PRIMITIVE_TRIANGLES, arrays);
}

void MathdotWaterBody3D::_build_river() {
	if (curve.is_null() || curve->get_point_count() < 2) {
		return;
	}
	const float length = curve->get_baked_length();
	const float cell = MAX(river_width / RIVER_CELLS, 0.05f);
	const int rows = CLAMP((int)Math::ceil(length / (cell * 1.5f)), 2, 4000);
	PackedVector3Array points;
	PackedVector3Array normals;
	PackedVector2Array extra;
	PackedInt32Array indices;
	for (int row = 0; row <= rows; row++) {
		const float at = length * row / rows;
		const Vector3 middle = curve->sample_baked(at, true);
		const Vector3 ahead = curve->sample_baked(MIN(at + 0.5f, length), true) - curve->sample_baked(MAX(at - 0.5f, 0.0f), true);
		const Vector3 across = Vector3(-ahead.z, 0, ahead.x).normalized();
		const Vector3 normal = across.cross(-ahead).normalized();
		for (int i = 0; i <= RIVER_CELLS; i++) {
			points.push_back(middle + across * river_width * (i / float(RIVER_CELLS) - 0.5f));
			normals.push_back(normal.y < 0 ? -normal : normal);
			extra.push_back(Vector2(cell, at / length));
		}
	}
	const int side = RIVER_CELLS + 1;
	for (int row = 0; row < rows; row++) {
		for (int x = 0; x < RIVER_CELLS; x++) {
			const int i = row * side + x;
			for (int n : { i, i + 1, i + side, i + 1, i + side + 1, i + side }) {
				indices.push_back(n);
			}
		}
	}
	// Triangles have to face up, whichever way the path turns.
	const Plane first(points[indices[0]], points[indices[1]], points[indices[2]]);
	if (first.normal.y < 0) {
		for (int i = 0; i < indices.size(); i += 3) {
			SWAP(indices.write[i + 1], indices.write[i + 2]);
		}
	}
	Array arrays;
	arrays.resize(RSE::ARRAY_MAX);
	arrays[RSE::ARRAY_VERTEX] = points;
	arrays[RSE::ARRAY_NORMAL] = normals;
	arrays[RSE::ARRAY_TEX_UV2] = extra;
	arrays[RSE::ARRAY_INDEX] = indices;
	RS::get_singleton()->mesh_add_surface_from_arrays(mesh, RSE::PRIMITIVE_TRIANGLES, arrays);
}

void MathdotWaterBody3D::_build_mesh() {
	mesh_dirty = false;
	RS::get_singleton()->mesh_clear(mesh);
	if (shape == SHAPE_RIVER) {
		_build_river();
	} else {
		_build_rings();
	}
	if (RS::get_singleton()->mesh_get_surface_count(mesh) > 0) {
		RS::get_singleton()->mesh_surface_set_material(mesh, 0, material);
	}
	// The rings follow the camera in the shader, so the points themselves say nothing about where the water is.
	RS::get_singleton()->instance_set_ignore_culling(get_instance(), shape == SHAPE_SEA);
	RS::get_singleton()->instance_set_custom_aabb(get_instance(), get_aabb());
	update_gizmos();
}

AABB MathdotWaterBody3D::get_aabb() const {
	const float up = 4.0;
	if (shape == SHAPE_RIVER) {
		if (curve.is_null() || curve->get_point_count() < 2) {
			return AABB();
		}
		AABB box;
		bool first = true;
		for (const Vector3 &p : curve->get_baked_points()) {
			if (first) {
				box.position = p;
				first = false;
			}
			box.expand_to(p);
		}
		return box.grow(river_width * 0.5 + 1.0);
	}
	const Vector2 s = shape == SHAPE_SEA ? ground_size : size;
	return AABB(Vector3(-s.x * 0.5, -up, -s.y * 0.5), Vector3(s.x, up * 2.0, s.y));
}

// ---------------------------------------------------------------- ground

Rect2 MathdotWaterBody3D::_get_ground_area() const {
	if (shape == SHAPE_RIVER) {
		const AABB box = get_aabb();
		return Rect2(box.position.x, box.position.z, box.size.x, box.size.z);
	}
	const Vector2 s = shape == SHAPE_SEA ? ground_size : size;
	return Rect2(-s * 0.5, s);
}

void MathdotWaterBody3D::_add_mesh(const Ref<Mesh> &p_mesh, const Transform3D &p_transform) {
	if (p_mesh.is_null()) {
		return;
	}
	const Rect2 area = _get_ground_area();
	const AABB box = p_transform.xform(p_mesh->get_aabb());
	if (!area.intersects(Rect2(box.position.x, box.position.z, box.size.x, box.size.z), true)) {
		return;
	}
	for (const Face3 &face : p_mesh->get_faces()) {
		ground.add_face(Face3(p_transform.xform(face.vertex[0]), p_transform.xform(face.vertex[1]), p_transform.xform(face.vertex[2])));
	}
}

void MathdotWaterBody3D::_collect_ground(Node *p_node, const Transform3D &p_to_local) {
	GeometryInstance3D *geometry = Object::cast_to<GeometryInstance3D>(p_node);
	if (geometry && geometry != this && geometry->is_visible_in_tree() && (geometry->get_layer_mask() & ground_mask)) {
		const Transform3D xf = p_to_local * geometry->get_global_transform();
		if (MeshInstance3D *mesh_node = Object::cast_to<MeshInstance3D>(geometry)) {
			_add_mesh(mesh_node->get_mesh(), xf);
		} else if (MultiMeshInstance3D *multi = Object::cast_to<MultiMeshInstance3D>(geometry)) {
			Ref<MultiMesh> mm = multi->get_multimesh();
			if (mm.is_valid() && mm->get_transform_format() == MultiMesh::TRANSFORM_3D) {
				const int count = mm->get_visible_instance_count() < 0 ? mm->get_instance_count() : mm->get_visible_instance_count();
				for (int i = 0; i < count; i++) {
					_add_mesh(mm->get_mesh(), xf * mm->get_instance_transform(i));
				}
			}
		}
	}
	// CSG shapes and grid maps are in other modules, but both can hand over their meshes.
	Node3D *node = Object::cast_to<Node3D>(p_node);
	if (node && node != this && node->is_visible_in_tree() && node->has_method("get_meshes")) {
		const Array meshes = node->call("get_meshes");
		for (int i = 0; i + 1 < meshes.size(); i += 2) {
			_add_mesh(meshes[i + 1], p_to_local * node->get_global_transform() * Transform3D(meshes[i]));
		}
	}
	for (int i = 0; i < p_node->get_child_count(); i++) {
		_collect_ground(p_node->get_child(i), p_to_local);
	}
}

void MathdotWaterBody3D::update_ground() {
	ground_dirty = false;
	RenderingServer *rs = RS::get_singleton();
	if (!is_inside_tree() || !ground_enabled || (shape == SHAPE_RIVER && (curve.is_null() || curve->get_point_count() < 2))) {
		ground = MathdotWaterGround();
		rs->material_set_param(material, "bed_rect", Vector4());
		return;
	}
	ground.setup(_get_ground_area(), CLAMP(ground_resolution, 32, 2048));
	if (shape == SHAPE_RIVER) {
		const Array arrays = rs->mesh_surface_get_arrays(mesh, 0);
		const PackedVector3Array points = arrays[RSE::ARRAY_VERTEX];
		const PackedVector2Array extra = arrays[RSE::ARRAY_TEX_UV2];
		const PackedInt32Array indices = arrays[RSE::ARRAY_INDEX];
		for (int i = 0; i + 2 < indices.size(); i += 3) {
			Vector3 p[3];
			float along[3];
			for (int j = 0; j < 3; j++) {
				p[j] = points[indices[i + j]];
				along[j] = extra[indices[i + j]].y;
			}
			ground.add_river_face(p, along);
		}
	}
	Node *top = this;
	while (top->get_parent() && top->get_parent() != get_tree()->get_root()) {
		top = top->get_parent();
	}
	_collect_ground(top, get_global_transform().affine_inverse());

	const Vector2 world_wind = Vector2(Math::cos(Math::deg_to_rad(wind_direction)), Math::sin(Math::deg_to_rad(wind_direction)));
	const Vector3 local_wind = get_global_basis().inverse().xform(Vector3(world_wind.x, 0, world_wind.y));
	const Vector2 wind = Vector2(local_wind.x, local_wind.z).normalized();
	ground.solve_depth(shape == SHAPE_RIVER ? 1.0f : default_depth, shape == SHAPE_RIVER);
	ground.solve_shore();
	if (shape == SHAPE_RIVER) {
		ground.solve_flow(flow_speed);
	} else {
		ground.solve_openness(wind);
		if (surf_height > 0.0f) {
			ground.solve_swell(wind, surf_period);
		}
	}
	const Ref<Image> bed = ground.get_bed_image();
	const Ref<Image> flow = ground.get_flow_image();
	RID new_bed = rs->texture_2d_create(bed);
	RID new_flow = rs->texture_2d_create(flow);
	rs->material_set_param(material, "bed_map", new_bed);
	rs->material_set_param(material, "flow_map", new_flow);
	rs->material_set_param(material, "bed_rect", ground.get_rect());
	if (bed_texture.is_valid()) {
		rs->free_rid(bed_texture);
		rs->free_rid(flow_texture);
	}
	bed_texture = new_bed;
	flow_texture = new_flow;
}

Vector3 MathdotWaterBody3D::get_flow(const Vector3 &p_position) const {
	if (ground.is_empty()) {
		return Vector3();
	}
	const Vector3 p = to_local(p_position);
	const Vector2 v = ground.get_velocity_at(Vector2(p.x, p.z));
	return get_global_basis().xform(Vector3(v.x, 0, v.y));
}

// ---------------------------------------------------------------- light and waves

DirectionalLight3D *MathdotWaterBody3D::_find_sun(Node *p_node) const {
	if (DirectionalLight3D *light = Object::cast_to<DirectionalLight3D>(p_node)) {
		if (light->is_visible_in_tree()) {
			return light;
		}
	}
	for (int i = 0; i < p_node->get_child_count(); i++) {
		if (DirectionalLight3D *light = _find_sun(p_node->get_child(i))) {
			return light;
		}
	}
	return nullptr;
}

Vector3 MathdotWaterBody3D::_get_sun_direction() {
	DirectionalLight3D *light = ObjectDB::get_instance<DirectionalLight3D>(sun_id);
	if (!light || !light->is_inside_tree()) {
		light = Object::cast_to<DirectionalLight3D>(get_node_or_null(sun));
		if (!light) {
			light = _find_sun(get_tree()->get_root());
		}
		sun_id = light ? light->get_instance_id() : ObjectID();
	}
	Vector3 direction = light ? -light->get_global_basis().get_column(2).normalized() : Vector3(-0.3, -1.0, -0.2).normalized();
	direction.y = MIN(direction.y, (real_t)-0.12);
	return direction.normalized();
}

float MathdotWaterBody3D::_get_effective_fetch() const {
	if (fetch > 0.0f) {
		return fetch;
	}
	switch (shape) {
		case SHAPE_LAKE:
			return MAX(size.x, size.y);
		case SHAPE_RIVER:
			return river_width * 8.0f;
		default:
			return 50000.0f;
	}
}

void MathdotWaterBody3D::_update_spectrum() {
	spectrum_dirty = false;
	MathdotWaveSettings settings;
	settings.wind_speed = wind_speed;
	settings.wind_angle = Math::deg_to_rad(wind_direction);
	settings.fetch = _get_effective_fetch();
	settings.depth = shape == SHAPE_RIVER ? 1.5f : MAX(default_depth, 0.5f);
	settings.swell = swell;
	settings.height_scale = wave_scale;
	settings.seed = wave_seed;
	waves->set_settings(settings);
	settled = false;
}

void MathdotWaterBody3D::_update_waves() {
	const Vector3 sun_direction = _get_sun_direction();
	MathdotWaterWaves::Step step;
	step.depth = shape == SHAPE_RIVER ? 1.5f : MAX(default_depth, 0.5f);
	step.choppiness = choppiness;
	step.foam_level = MathdotWaterWaves::get_foam_level(wind_speed, _get_effective_fetch(), whitecaps);
	step.sun = sun_direction;
	step.light_sharpness = light_sharpness;
	const double loop = MathdotWaterWaves::LOOP_TIME;
	if (!settled) {
		// Foam remembers the last seconds, so give it some to remember.
		for (int i = 16; i > 0; i--) {
			step.time = Math::fposmod(time - i * 0.2, loop);
			step.delta = 0.2;
			waves->step(step);
		}
		settled = true;
		last_time = time;
	}
	step.time = Math::fposmod(time, loop);
	step.delta = CLAMP(time - last_time, 0.0, 0.5);
	last_time = time;
	waves->step(step);

	// Snell's law for calm water.
	const Vector2 bent = Vector2(sun_direction.x, sun_direction.z) / 1.333;
	RenderingServer *rs = RS::get_singleton();
	rs->material_set_param(material, "sun_run", bent / Math::sqrt(1.0f - bent.length_squared()));
	rs->material_set_param(material, "water_time", (float)Math::fposmod(time, loop));
}

void MathdotWaterBody3D::_update_shader() {
	String code = String::utf8((const char *)water_surface_gdshader);
	String defines;
	if (shape == SHAPE_RIVER) {
		defines += "#define RIVER\n";
	}
	if (look == LOOK_PAINTED) {
		defines += "#define PAINTED\n";
	}
	ShaderPreprocessor preprocessor;
	String result;
	ERR_FAIL_COND(preprocessor.preprocess(code.replace("//DEFINES\n", defines), "", result) != OK);
	RS::get_singleton()->shader_set_code(shader, result);
}

void MathdotWaterBody3D::_update_material() {
	RenderingServer *rs = RS::get_singleton();
	rs->material_set_param(material, "tile_lengths", MathdotWaterWaves::get_tile_lengths());
	rs->material_set_param(material, "light_depths", MathdotWaterWaves::get_light_depths());
	rs->material_set_param(material, "half_size", shape == SHAPE_LAKE ? size * 0.5 : Vector2(1e9, 1e9));
	rs->material_set_param(material, "default_depth", shape == SHAPE_RIVER ? 1.0f : default_depth);
	rs->material_set_param(material, "deep_color", deep_color);
	rs->material_set_param(material, "clear_color", clear_color);
	rs->material_set_param(material, "clarity", MAX(clarity, 0.05f));
	rs->material_set_param(material, "refraction", refraction);
	rs->material_set_param(material, "reflections", reflections);
	rs->material_set_param(material, "light_pattern", light_pattern);
	rs->material_set_param(material, "foam_amount", foam_amount);
	rs->material_set_param(material, "shore_foam_depth", MAX(shore_foam, 0.001f));
	rs->material_set_param(material, "surf", Vector4(surf_height, MAX(surf_period, 0.5f), 0, 0));
}

void MathdotWaterBody3D::_notification(int p_what) {
	switch (p_what) {
		case NOTIFICATION_ENTER_TREE: {
			_update_material();
			ground_dirty = true;
			set_process_internal(true);
		} break;
		case NOTIFICATION_EXIT_TREE: {
			set_process_internal(false);
			sun_id = ObjectID();
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			time += get_process_delta_time();
			if (!is_visible_in_tree()) {
				break;
			}
			if (mesh_dirty) {
				_build_mesh();
				_update_material();
			}
			if (spectrum_dirty) {
				_update_spectrum();
			}
			if (ground_dirty) {
				_update_material();
				update_ground();
			}
			_update_waves();
		} break;
	}
}

// ---------------------------------------------------------------- properties

void MathdotWaterBody3D::set_shape(Shape p_shape) {
	shape = p_shape;
	mesh_dirty = ground_dirty = spectrum_dirty = true;
	_update_shader();
	notify_property_list_changed();
	update_configuration_warnings();
}

void MathdotWaterBody3D::set_look(Look p_look) {
	const Color deep[2] = { Color(0.03, 0.2, 0.22), Color(0.02, 0.36, 0.55) };
	const Color clear[2] = { Color(0.4, 0.74, 0.74), Color(0.42, 0.93, 0.9) };
	// Colors that nobody has touched change along with the look.
	if (deep_color.is_equal_approx(deep[look])) {
		deep_color = deep[p_look];
	}
	if (clear_color.is_equal_approx(clear[look])) {
		clear_color = clear[p_look];
	}
	look = p_look;
	_update_shader();
	_update_material();
}

void MathdotWaterBody3D::set_size(const Vector2 &p_size) {
	size = p_size.maxf(0.1);
	mesh_dirty = ground_dirty = spectrum_dirty = true;
}

void MathdotWaterBody3D::_curve_changed() {
	mesh_dirty = ground_dirty = true;
	update_gizmos();
	update_configuration_warnings();
}

void MathdotWaterBody3D::set_curve(const Ref<Curve3D> &p_curve) {
	if (curve.is_valid()) {
		curve->disconnect_changed(callable_mp(this, &MathdotWaterBody3D::_curve_changed));
	}
	curve = p_curve;
	if (curve.is_valid()) {
		curve->connect_changed(callable_mp(this, &MathdotWaterBody3D::_curve_changed));
	}
	_curve_changed();
}

void MathdotWaterBody3D::set_water_time(double p_time) {
	if (Math::abs(p_time - time) > 0.5) {
		settled = false;
	}
	time = p_time;
}

PackedStringArray MathdotWaterBody3D::get_configuration_warnings() const {
	PackedStringArray warnings = GeometryInstance3D::get_configuration_warnings();
	if (shape == SHAPE_RIVER && (curve.is_null() || curve->get_point_count() < 2)) {
		warnings.push_back(RTR("A river needs a curve with at least two points. It flows from the first point to the last."));
	}
	if (OS::get_singleton()->get_current_rendering_method() == "gl_compatibility") {
		warnings.push_back(RTR("Waves need the Forward+ or Mobile renderer. In the Compatibility renderer, the water stays flat."));
	}
	return warnings;
}

void MathdotWaterBody3D::_validate_property(PropertyInfo &p_property) const {
	const String name = p_property.name;
	const bool river = shape == SHAPE_RIVER;
	if ((name == "size" && shape != SHAPE_LAKE) || ((name == "curve" || name == "river_width" || name == "flow_speed") && !river) || ((name == "surf_height" || name == "surf_period" || name == "default_depth") && river) || (name == "ground_size" && shape != SHAPE_SEA)) {
		p_property.usage = PROPERTY_USAGE_NO_EDITOR;
	}
}

void MathdotWaterBody3D::_bind_methods() {
#define BIND_WATER(m_name)                                                                       \
	ClassDB::bind_method(D_METHOD("set_" #m_name, "value"), &MathdotWaterBody3D::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotWaterBody3D::get_##m_name);
#define ADD_WATER(m_type, m_name, m_hint, m_range)                                                       \
	BIND_WATER(m_name)                                                                                  \
	ADD_PROPERTY(PropertyInfo(Variant::m_type, #m_name, m_hint, m_range), "set_" #m_name, "get_" #m_name);

	ADD_WATER(INT, shape, PROPERTY_HINT_ENUM, "Sea,Lake,River")
	ADD_WATER(INT, look, PROPERTY_HINT_ENUM, "Realistic,Painted")
	ADD_WATER(VECTOR2, size, PROPERTY_HINT_NONE, "suffix:m")
	ADD_WATER(OBJECT, curve, PROPERTY_HINT_RESOURCE_TYPE, "Curve3D")
	ADD_WATER(FLOAT, river_width, PROPERTY_HINT_RANGE, "0.5,200,0.1,or_greater,suffix:m")
	ADD_WATER(FLOAT, flow_speed, PROPERTY_HINT_RANGE, "0,8,0.01,or_greater,suffix:m/s")
	ADD_WATER(NODE_PATH, sun, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "DirectionalLight3D")

	ADD_GROUP("Waves", "");
	ADD_WATER(FLOAT, wind_speed, PROPERTY_HINT_RANGE, "0.5,30,0.1,suffix:m/s")
	ADD_WATER(FLOAT, wind_direction, PROPERTY_HINT_RANGE, "-180,180,0.1,suffix:\u00B0")
	ADD_WATER(FLOAT, fetch, PROPERTY_HINT_RANGE, "0,500000,1,or_greater,exp,suffix:m")
	ADD_WATER(FLOAT, wave_scale, PROPERTY_HINT_RANGE, "0,3,0.01,or_greater")
	ADD_WATER(FLOAT, choppiness, PROPERTY_HINT_RANGE, "0,1.5,0.01")
	ADD_WATER(FLOAT, swell, PROPERTY_HINT_RANGE, "0,1,0.01")
	ADD_WATER(INT, wave_seed, PROPERTY_HINT_NONE, "")
	ADD_WATER(FLOAT, surf_height, PROPERTY_HINT_RANGE, "0,3,0.01,or_greater,suffix:m")
	ADD_WATER(FLOAT, surf_period, PROPERTY_HINT_RANGE, "2,16,0.1,suffix:s")

	ADD_GROUP("Color", "");
	ADD_WATER(COLOR, deep_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	ADD_WATER(COLOR, clear_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	ADD_WATER(FLOAT, clarity, PROPERTY_HINT_RANGE, "0.1,50,0.01,or_greater,exp,suffix:m")
	ADD_WATER(FLOAT, refraction, PROPERTY_HINT_RANGE, "0,2,0.01")
	ADD_WATER(FLOAT, reflections, PROPERTY_HINT_RANGE, "0,1,0.01")
	ADD_WATER(FLOAT, light_pattern, PROPERTY_HINT_RANGE, "0,2,0.01")
	ADD_WATER(FLOAT, light_sharpness, PROPERTY_HINT_RANGE, "0,4,0.01")

	ADD_GROUP("Foam", "");
	ADD_WATER(FLOAT, foam_amount, PROPERTY_HINT_RANGE, "0,2,0.01")
	ADD_WATER(FLOAT, whitecaps, PROPERTY_HINT_RANGE, "0,5,0.01,or_greater")
	ADD_WATER(FLOAT, shore_foam, PROPERTY_HINT_RANGE, "0,2,0.01,or_greater,suffix:m")

	ADD_GROUP("Ground", "");
	ADD_WATER(BOOL, ground_enabled, PROPERTY_HINT_NONE, "")
	ADD_WATER(VECTOR2, ground_size, PROPERTY_HINT_NONE, "suffix:m")
	ADD_WATER(INT, ground_resolution, PROPERTY_HINT_RANGE, "32,2048,1")
	ADD_WATER(INT, ground_mask, PROPERTY_HINT_LAYERS_3D_RENDER, "")
	ADD_WATER(FLOAT, default_depth, PROPERTY_HINT_RANGE, "0.5,200,0.1,or_greater,suffix:m")
#undef ADD_WATER
#undef BIND_WATER

	ClassDB::bind_method(D_METHOD("set_water_time", "time"), &MathdotWaterBody3D::set_water_time);
	ClassDB::bind_method(D_METHOD("get_water_time"), &MathdotWaterBody3D::get_water_time);
	ClassDB::bind_method(D_METHOD("update_ground"), &MathdotWaterBody3D::update_ground);
	ClassDB::bind_method(D_METHOD("get_flow", "position"), &MathdotWaterBody3D::get_flow);
	ClassDB::bind_method(D_METHOD("get_surface_shader"), &MathdotWaterBody3D::get_surface_shader);

	BIND_ENUM_CONSTANT(SHAPE_SEA);
	BIND_ENUM_CONSTANT(SHAPE_LAKE);
	BIND_ENUM_CONSTANT(SHAPE_RIVER);
	BIND_ENUM_CONSTANT(LOOK_REALISTIC);
	BIND_ENUM_CONSTANT(LOOK_PAINTED);
}

MathdotWaterBody3D::MathdotWaterBody3D() {
	RenderingServer *rs = RS::get_singleton();
	mesh = rs->mesh_create();
	shader = rs->shader_create();
	material = rs->material_create();
	_update_shader();
	rs->material_set_shader(material, shader);
	pattern_texture = rs->texture_2d_create(mathdot_water_make_pattern(512));
	rs->material_set_param(material, "pattern_map", pattern_texture);
	set_base(mesh);
	set_cast_shadows_setting(SHADOW_CASTING_SETTING_OFF);
	set_gi_mode(GI_MODE_DISABLED);
	waves.instantiate();
	waves->start(material);
}

MathdotWaterBody3D::~MathdotWaterBody3D() {
	waves.unref();
	RenderingServer *rs = RS::get_singleton();
	ERR_FAIL_NULL(rs);
	rs->free_rid(mesh);
	rs->free_rid(material);
	rs->free_rid(shader);
	rs->free_rid(pattern_texture);
	if (bed_texture.is_valid()) {
		rs->free_rid(bed_texture);
		rs->free_rid(flow_texture);
	}
}
