/**************************************************************************/
/*  mathdot_stained_glass.cpp                                             */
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

#include "mathdot_stained_glass.h"

#include "core/config/project_settings.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/object/worker_thread_pool.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/viewport.h"
#include "scene/main/window.h"
#include "scene/resources/3d/world_3d.h"
#include "servers/rendering/rendering_server.h"

bool MathdotStainedGlass::make_view(const Transform3D &p_glass, const Vector2 &p_size, int p_columns, real_t p_spacing, real_t p_height, const Vector3 &p_sun_direction, real_t p_sun_radius, View &r_view) {
	const Vector3 along = p_sun_direction.normalized();
	const Vector3 inward = p_glass.basis.get_column(2).normalized();
	// The sun has to shine into the room, and not just graze the glass.
	if (along.dot(inward) < 0.03) {
		return false;
	}

	Vector3 up = p_glass.basis.get_column(1).normalized();
	if (Math::abs(up.dot(along)) > 0.99) {
		up = p_glass.basis.get_column(0).normalized();
	}
	r_view.light.basis = Basis::looking_at(along, up);
	r_view.light.origin = p_glass.origin - along * LIGHT_DISTANCE;
	r_view.floor_distance = MIN(p_height / MAX(-along.y, (real_t)0.1), (real_t)50.0);
	r_view.blur = r_view.floor_distance * Math::tan(p_sun_radius);

	const Vector2 half((p_size.x + p_spacing * (p_columns - 1)) * 0.5, p_size.y * 0.5);
	real_t reach = 0.0;
	for (int i = 0; i < 4; i++) {
		const Vector3 corner = p_glass.basis.xform(Vector3(i & 1 ? half.x : -half.x, i & 2 ? half.y : -half.y, 0.0));
		reach = MAX(reach, (corner - along * corner.dot(along)).length());
	}
	// A little room for the soft edge, and for the rim of the light.
	r_view.half_size = (reach + r_view.blur) * 1.04;
	r_view.angle = Math::rad_to_deg(Math::atan(r_view.half_size / (LIGHT_DISTANCE + r_view.floor_distance)));
	return true;
}

Ref<Image> MathdotStainedGlass::make_picture(const Ref<Image> &p_linear, const Transform3D &p_glass, const Vector2 &p_size, int p_columns, real_t p_spacing, const View &p_view, int p_resolution) {
	const int n = p_resolution;
	const auto for_each_line = [n](const auto &p_work) {
		struct Task {
			static void run(void *p_function, uint32_t p_line) {
				(*static_cast<decltype(&p_work)>(p_function))(p_line);
			}
		};
		WorkerThreadPool *pool = WorkerThreadPool::get_singleton();
		const WorkerThreadPool::GroupID group = pool->add_native_group_task(&Task::run, const_cast<void *>(static_cast<const void *>(&p_work)), n, -1, true, "MathdotStainedGlass");
		pool->wait_for_group_task_completion(group);
	};
	LocalVector<Vector3> colors;
	colors.resize(n * n);

	// Where a ray crosses the glass changes evenly from texel to texel.
	const Transform3D to_glass = p_glass.affine_inverse();
	const Vector3 along = to_glass.basis.xform(-p_view.light.basis.get_column(2));
	const auto on_glass = [&](const Vector3 &p_vector) {
		const Vector3 local = to_glass.basis.xform(p_vector);
		return Vector2(local.x - along.x * local.z / along.z, local.y - along.y * local.z / along.z);
	};
	const real_t texel = 2.0 * p_view.half_size / n;
	const Vector2 step_x = on_glass(p_view.light.basis.get_column(0)) * texel;
	const Vector2 step_y = on_glass(p_view.light.basis.get_column(1)) * -texel;
	const real_t first = -(p_columns - 1) * 0.5 * p_spacing;

	const bool plain = p_linear.is_null() || p_linear->is_empty();
	const int width = plain ? 1 : p_linear->get_width();
	const int height = plain ? 1 : p_linear->get_height();
	const Vector<uint8_t> bytes = plain ? Vector<uint8_t>() : p_linear->get_data();
	const float *pixels = reinterpret_cast<const float *>(bytes.ptr());

	constexpr int SAMPLES = 2;
	Vector3 *all = colors.ptr();
	for_each_line([&](int y) {
		for (int x = 0; x < n; x++) {
			Vector3 sum;
			for (int s = 0; s < SAMPLES * SAMPLES; s++) {
				const real_t u = x - n * 0.5 + (s % SAMPLES + 0.5) / SAMPLES;
				const real_t v = y - n * 0.5 + (s / SAMPLES + 0.5) / SAMPLES;
				Vector2 at = step_x * u + step_y * v;
				if (p_columns > 1) {
					const int column = CLAMP((int)Math::round((at.x - first) / p_spacing), 0, p_columns - 1);
					at.x -= first + column * p_spacing;
				}
				const real_t tx = at.x / p_size.x + 0.5;
				const real_t ty = 0.5 - at.y / p_size.y;
				if (tx < 0.0 || ty < 0.0 || tx >= 1.0 || ty >= 1.0) {
					continue;
				}
				if (plain) {
					sum += Vector3(1, 1, 1);
				} else {
					const float *c = pixels + 3 * (MIN((int)(ty * height), height - 1) * width + MIN((int)(tx * width), width - 1));
					sum += Vector3(c[0], c[1], c[2]);
				}
			}
			all[y * n + x] = sum / (SAMPLES * SAMPLES);
		}
	});

	// The sun is a disk, so edges get softer on their way to the floor. Three boxes in each direction come close to it.
	// A box has whole texels in the middle and a part of one at each end, so that it spreads exactly as far as it should.
	const real_t spread = Math::pow(p_view.blur / texel, (real_t)2.0) / 12.0;
	const int whole = MIN((int)((Math::sqrt(12.0 * spread + 1.0) - 1.0) * 0.5), n - 2);
	const real_t rest = (spread * (2 * whole + 1) - whole * (whole + 1) * (2 * whole + 1) / 3.0) / (2.0 * ((whole + 1) * (whole + 1) - spread));
	if (whole > 0 || rest > 0.01) {
		const real_t scale = 1.0 / (2 * whole + 1 + 2.0 * rest);
		for (int pass = 0; pass < 6; pass++) {
			const int next = pass & 1 ? n : 1;
			const int other = pass & 1 ? 1 : n;
			for_each_line([&](int j) {
				thread_local LocalVector<Vector3> line;
				line.resize(n);
				Vector3 *start = all + j * other;
				Vector3 sum;
				for (int i = 0; i < whole; i++) {
					sum += start[i * next];
				}
				for (int i = 0; i < n; i++) {
					Vector3 ends;
					if (i + whole < n) {
						sum += start[(i + whole) * next];
					}
					if (i - whole - 1 >= 0) {
						ends = start[(i - whole - 1) * next];
						sum -= ends;
					}
					if (i + whole + 1 < n) {
						ends += start[(i + whole + 1) * next];
					}
					line[i] = (sum + ends * rest) * scale;
				}
				for (int i = 0; i < n; i++) {
					start[i * next] = line[i];
				}
			});
		}
	}

	Vector<uint8_t> result;
	result.resize(n * n * 4);
	uint8_t *w = result.ptrw();
	for_each_line([&](int y) {
		for (int i = y * n; i < (y + 1) * n; i++) {
			const Color c = Color(MAX(colors[i].x, (real_t)0.0), MAX(colors[i].y, (real_t)0.0), MAX(colors[i].z, (real_t)0.0)).linear_to_srgb();
			for (int k = 0; k < 3; k++) {
				w[i * 4 + k] = (uint8_t)CLAMP(Math::round(c[k] * 255.0f), 0.0f, 255.0f);
			}
			w[i * 4 + 3] = 255;
		}
	});
	return Image::create_from_data(n, n, false, Image::FORMAT_RGBA8, result);
}

void MathdotStainedGlass::_read_source() {
	Ref<Image> image = texture->get_image();
	if (image.is_null() || image->is_empty()) {
		return;
	}
	image = image->duplicate();
	if (image->is_compressed() && image->decompress() != OK) {
		ERR_FAIL_MSG("Can't read the texture of a MathdotStainedGlass.");
	}
	image->clear_mipmaps();
	const bool linear = image->get_format() >= Image::FORMAT_RF && image->get_format() <= Image::FORMAT_RGBE9995;
	const int largest = MAX(image->get_width(), image->get_height());
	if (largest > 1024) {
		image->resize(MAX(1, image->get_width() * 1024 / largest), MAX(1, image->get_height() * 1024 / largest), Image::INTERPOLATE_TRILINEAR);
	}
	image->convert(Image::FORMAT_RGBF);
	if (!linear) {
		Vector<uint8_t> bytes = image->get_data();
		float *pixels = reinterpret_cast<float *>(bytes.ptrw());
		for (int64_t i = 0; i < bytes.size() / (int64_t)sizeof(float); i++) {
			const float c = pixels[i];
			pixels[i] = c < 0.04045f ? c / 12.92f : Math::pow((c + 0.055f) / 1.055f, 2.4f);
		}
		image = Image::create_from_data(image->get_width(), image->get_height(), false, Image::FORMAT_RGBF, bytes);
	}
	source = image;
}

void MathdotStainedGlass::_create() {
	RenderingServer *rs = RS::get_singleton();
	const RID scenario = get_world_3d()->get_scenario();

	light = rs->spot_light_create();
	rs->light_set_shadow(light, true); // Projectors need it.
	rs->light_set_param(light, RSE::LIGHT_PARAM_RANGE, LIGHT_RANGE);
	rs->light_set_param(light, RSE::LIGHT_PARAM_ATTENUATION, 0.0);
	rs->light_set_param(light, RSE::LIGHT_PARAM_SPOT_ATTENUATION, 1.0 / 400.0); // No falloff before the rim.
	rs->light_set_param(light, RSE::LIGHT_PARAM_SIZE, 0.0);
	rs->light_set_param(light, RSE::LIGHT_PARAM_SHADOW_BIAS, 3.0); // Godot divides it by the distance: about 2 cm.
	rs->light_set_param(light, RSE::LIGHT_PARAM_SHADOW_BLUR, 2.0); // The sun's edges are never quite sharp.
	rs->light_set_param(light, RSE::LIGHT_PARAM_SHADOW_PANCAKE_SIZE, -LIGHT_SHADOW_BEGIN);
	// Bounced light doesn't know projectors, and gets the sun through the opening already.
	rs->light_set_bake_mode(light, RSE::LIGHT_BAKE_DISABLED);
	rs->light_set_shadow_caster_mask(light, shadow_caster_mask);
	light_instance = rs->instance_create2(light, scenario);
	rs->instance_set_visible(light_instance, false);

	pane_mesh = rs->mesh_create();
	pane_instance = rs->instance_create2(pane_mesh, scenario);
	rs->instance_geometry_set_cast_shadows_setting(pane_instance, RSE::SHADOW_CASTING_SETTING_SHADOWS_ONLY);
	rs->instance_set_layer_mask(pane_instance, PANE_LAYER);
	lit = false;
	placed = false;
	panes_dirty = true;
	picture_dirty = true;
}

void MathdotStainedGlass::_free_all() {
	for (RID *rid : { &light_instance, &pane_instance, &light, &pane_mesh, &projected }) {
		if (rid->is_valid()) {
			RS::get_singleton()->free_rid(*rid);
			*rid = RID();
		}
	}
	lit = false;
}

// The panes themselves keep the white light of the sun out.
void MathdotStainedGlass::_update_panes() {
	PackedVector3Array points;
	PackedInt32Array indices;
	for (int i = 0; i < columns; i++) {
		const real_t middle = (i - (columns - 1) * 0.5) * spacing;
		const int at = points.size();
		for (int k = 0; k < 4; k++) {
			points.push_back(Vector3(middle + (k & 1 ? 0.5 : -0.5) * size.x, (k & 2 ? 0.5 : -0.5) * size.y, 0.0));
		}
		for (const int k : { 0, 2, 1, 1, 2, 3, 0, 1, 2, 1, 3, 2 }) { // Both sides.
			indices.push_back(at + k);
		}
	}
	Array arrays;
	arrays.resize(RSE::ARRAY_MAX);
	arrays[RSE::ARRAY_VERTEX] = points;
	arrays[RSE::ARRAY_INDEX] = indices;
	RS::get_singleton()->mesh_clear(pane_mesh);
	RS::get_singleton()->mesh_add_surface_from_arrays(pane_mesh, RSE::PRIMITIVE_TRIANGLES, arrays);
	panes_dirty = false;
}

void MathdotStainedGlass::_update_picture(const View &p_view) {
	if (source.is_null() && texture.is_valid()) {
		_read_source();
	}
	const Ref<Image> picture = make_picture(source, last_glass, size, columns, spacing, p_view, resolution);
	const RID made = RS::get_singleton()->texture_2d_create(picture);
	RS::get_singleton()->light_set_projector(light, made);
	if (projected.is_valid()) {
		RS::get_singleton()->free_rid(projected);
	}
	projected = made;
	pictures_made++;
	picture_dirty = false;
}

DirectionalLight3D *MathdotStainedGlass::_find_sun() {
	if (!sun_path.is_empty()) {
		return Object::cast_to<DirectionalLight3D>(get_node_or_null(sun_path));
	}
	DirectionalLight3D *sun = ObjectDB::get_instance<DirectionalLight3D>(sun_id);
	if (sun && sun->is_inside_tree()) {
		return sun;
	}
	sun_id = ObjectID();
	const TypedArray<Node> suns = get_tree()->get_root()->find_children("*", "DirectionalLight3D", true, false);
	for (int i = 0; i < suns.size(); i++) {
		sun = Object::cast_to<DirectionalLight3D>(suns[i]);
		if (sun && sun->is_visible_in_tree() && sun->get_world_3d() == get_world_3d()) {
			sun_id = sun->get_instance_id();
			return sun;
		}
	}
	return nullptr;
}

void MathdotStainedGlass::_set_lit(bool p_lit) {
	if (lit != p_lit) {
		lit = p_lit;
		RS::get_singleton()->instance_set_visible(light_instance, lit);
	}
}

void MathdotStainedGlass::_update() {
	RenderingServer *rs = RS::get_singleton();
	const Transform3D glass = get_global_transform();
	if (panes_dirty) {
		_update_panes();
	}
	if (!placed || glass != last_glass) {
		rs->instance_set_transform(pane_instance, glass);
		last_glass = glass;
		placed = true;
		picture_dirty = true;
	}

	if (!is_visible_in_tree() || energy <= 0.0) {
		_set_lit(false);
		return;
	}
	if (max_distance > 0.0) {
		const Camera3D *camera = get_viewport()->get_camera_3d();
		const real_t half_row = (size.x + spacing * (columns - 1)) * 0.5 * glass.basis.get_column(0).length();
		if (camera && camera->get_global_position().distance_to(glass.origin) > max_distance + half_row) {
			_set_lit(false);
			return;
		}
	}
	const DirectionalLight3D *sun = _find_sun();
	if (!sun || !sun->is_visible_in_tree() || sun->get_param(Light3D::PARAM_ENERGY) <= 0.0) {
		_set_lit(false);
		return;
	}

	const real_t sun_size = sun->get_param(Light3D::PARAM_SIZE);
	const Vector3 direction = -sun->get_global_transform().basis.get_column(2).normalized();
	View view;
	if (!make_view(glass, size, columns, spacing, height_above_floor, direction, Math::deg_to_rad(sun_size), view)) {
		_set_lit(false);
		return;
	}

	// While the sun moves, the light follows in small steps, because each one draws its shadow map again. The shape of the
	// picture changes far more slowly.
	const bool new_picture = picture_dirty || sun_size != last_sun_size || picture_sun.angle_to(direction) > Math::deg_to_rad(0.5);
	if (new_picture) {
		_update_picture(view);
		picture_sun = direction;
		last_sun_size = sun_size;
		rs->light_set_param(light, RSE::LIGHT_PARAM_SPOT_ANGLE, view.angle);
		// Godot measures this for lights that open by 45 degrees to each side.
		rs->light_set_param(light, RSE::LIGHT_PARAM_SHADOW_NORMAL_BIAS, 0.2 * Math::tan(Math::deg_to_rad(view.angle)));
	}
	if (new_picture || light_sun.angle_to(direction) > Math::deg_to_rad(0.03)) {
		rs->instance_set_transform(light_instance, view.light);
		light_sun = direction;
	}

	Color color = sun->get_color();
	real_t strength = energy * sun->get_param(Light3D::PARAM_ENERGY);
	if (GLOBAL_GET_CACHED(bool, "rendering/lights_and_shadows/use_physical_light_units")) {
		color *= sun->get_correlated_color();
		strength *= Math::PI; // Spot lights divide by it, suns don't.
		rs->light_set_param(light, RSE::LIGHT_PARAM_INTENSITY, sun->get_param(Light3D::PARAM_INTENSITY));
	}
	// Every light gets weaker toward its range. Make up for it where the light reaches the floor.
	const real_t share = Math::pow((LIGHT_DISTANCE + view.floor_distance) / LIGHT_RANGE, (real_t)4.0);
	strength /= (1.0 - share) * (1.0 - share);
	rs->light_set_color(light, color);
	rs->light_set_param(light, RSE::LIGHT_PARAM_ENERGY, strength);
	rs->light_set_param(light, RSE::LIGHT_PARAM_SPECULAR, sun->get_param(Light3D::PARAM_SPECULAR));
	rs->light_set_param(light, RSE::LIGHT_PARAM_VOLUMETRIC_FOG_ENERGY, fog_energy * sun->get_param(Light3D::PARAM_VOLUMETRIC_FOG_ENERGY));
	_set_lit(true);
}

void MathdotStainedGlass::_notification(int p_what) {
	switch (p_what) {
		case NOTIFICATION_ENTER_WORLD: {
			_create();
			set_process_internal(true);
		} break;
		case NOTIFICATION_EXIT_WORLD: {
			set_process_internal(false);
			_free_all();
		} break;
		case NOTIFICATION_VISIBILITY_CHANGED: {
			if (pane_instance.is_valid()) {
				RS::get_singleton()->instance_set_visible(pane_instance, is_visible_in_tree());
			}
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			if (light.is_valid()) {
				_update();
			}
		} break;
	}
}

void MathdotStainedGlass::_texture_changed() {
	source.unref();
	picture_dirty = true;
}

void MathdotStainedGlass::_shape_changed() {
	panes_dirty = true;
	picture_dirty = true;
}

void MathdotStainedGlass::set_texture(const Ref<Texture2D> &p_texture) {
	if (texture == p_texture) {
		return;
	}
	const Callable changed = callable_mp(this, &MathdotStainedGlass::_texture_changed);
	if (texture.is_valid()) {
		texture->disconnect_changed(changed);
	}
	texture = p_texture;
	if (texture.is_valid()) {
		texture->connect_changed(changed);
	}
	_texture_changed();
	update_configuration_warnings();
}

void MathdotStainedGlass::set_size(const Vector2 &p_size) {
	size = p_size.maxf(0.01);
	_shape_changed();
}

void MathdotStainedGlass::set_columns(int p_columns) {
	columns = CLAMP(p_columns, 1, 64);
	_shape_changed();
}

void MathdotStainedGlass::set_spacing(real_t p_spacing) {
	spacing = MAX(p_spacing, (real_t)0.01);
	_shape_changed();
}

void MathdotStainedGlass::set_height_above_floor(real_t p_height) {
	height_above_floor = MAX(p_height, (real_t)0.0);
	picture_dirty = true;
}

void MathdotStainedGlass::set_energy(real_t p_energy) {
	energy = MAX(p_energy, (real_t)0.0);
}

void MathdotStainedGlass::set_fog_energy(real_t p_energy) {
	fog_energy = MAX(p_energy, (real_t)0.0);
}

void MathdotStainedGlass::set_resolution(int p_resolution) {
	resolution = CLAMP(p_resolution, 32, 2048);
	picture_dirty = true;
}

void MathdotStainedGlass::set_max_distance(real_t p_distance) {
	max_distance = MAX(p_distance, (real_t)0.0);
}

void MathdotStainedGlass::set_shadow_caster_mask(uint32_t p_mask) {
	shadow_caster_mask = p_mask & ~PANE_LAYER;
	if (light.is_valid()) {
		RS::get_singleton()->light_set_shadow_caster_mask(light, shadow_caster_mask);
	}
}

void MathdotStainedGlass::set_sun(const NodePath &p_sun) {
	sun_path = p_sun;
	sun_id = ObjectID();
}

PackedStringArray MathdotStainedGlass::get_configuration_warnings() const {
	PackedStringArray warnings = Node3D::get_configuration_warnings();
	if (texture.is_null()) {
		warnings.push_back(RTR("Without a texture, the light keeps the color of the sun."));
	}
	return warnings;
}

void MathdotStainedGlass::_bind_methods() {
#define BIND_GLASS_PROPERTY(m_type, m_name, m_hint, m_text) \
	ClassDB::bind_method(D_METHOD("set_" #m_name, #m_name), &MathdotStainedGlass::set_##m_name); \
	ClassDB::bind_method(D_METHOD("get_" #m_name), &MathdotStainedGlass::get_##m_name); \
	ADD_PROPERTY(PropertyInfo(m_type, #m_name, m_hint, m_text), "set_" #m_name, "get_" #m_name);

	BIND_GLASS_PROPERTY(Variant::OBJECT, texture, PROPERTY_HINT_RESOURCE_TYPE, Texture2D::get_class_static())
	BIND_GLASS_PROPERTY(Variant::VECTOR2, size, PROPERTY_HINT_NONE, "suffix:m")
	BIND_GLASS_PROPERTY(Variant::INT, columns, PROPERTY_HINT_RANGE, "1,64,1")
	BIND_GLASS_PROPERTY(Variant::FLOAT, spacing, PROPERTY_HINT_RANGE, "0.01,20,0.01,or_greater,suffix:m")
	BIND_GLASS_PROPERTY(Variant::FLOAT, height_above_floor, PROPERTY_HINT_RANGE, "0,20,0.01,or_greater,suffix:m")
	BIND_GLASS_PROPERTY(Variant::FLOAT, energy, PROPERTY_HINT_RANGE, "0,4,0.01,or_greater")
	BIND_GLASS_PROPERTY(Variant::FLOAT, fog_energy, PROPERTY_HINT_RANGE, "0,4,0.01,or_greater")
	BIND_GLASS_PROPERTY(Variant::INT, resolution, PROPERTY_HINT_RANGE, "32,2048,1")
	BIND_GLASS_PROPERTY(Variant::FLOAT, max_distance, PROPERTY_HINT_RANGE, "0,200,0.1,or_greater,suffix:m")
	BIND_GLASS_PROPERTY(Variant::INT, shadow_caster_mask, PROPERTY_HINT_LAYERS_3D_RENDER, "")
	BIND_GLASS_PROPERTY(Variant::NODE_PATH, sun, PROPERTY_HINT_NODE_PATH_VALID_TYPES, "DirectionalLight3D")
#undef BIND_GLASS_PROPERTY

	ClassDB::bind_method(D_METHOD("is_lit"), &MathdotStainedGlass::is_lit);
}

MathdotStainedGlass::~MathdotStainedGlass() {
	if (RS::get_singleton()) {
		_free_all();
	}
}
