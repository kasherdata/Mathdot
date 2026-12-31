/**************************************************************************/
/*  mathdot_stained_glass.h                                               */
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

#pragma once

#include "scene/3d/node_3d.h"
#include "scene/resources/texture.h"

class DirectionalLight3D;

// Sunlight that takes on the colors of a window, or of a row of equal windows in one wall.
// One spot light far away, in the direction of the sun, projects the panes. Their picture is worked out for the angle of
// the sun, so that its colors fall where parallel rays would put them.
class MathdotStainedGlass : public Node3D {
	GDCLASS(MathdotStainedGlass, Node3D);

public:
	static constexpr real_t LIGHT_DISTANCE = 200.0;
	static constexpr real_t LIGHT_RANGE = 400.0;
	static constexpr real_t LIGHT_SHADOW_BEGIN = 150.0;
	static constexpr uint32_t PANE_LAYER = 1 << 19;

	// How the window looks from the sun.
	struct View {
		Transform3D light; // Looks along -Z.
		real_t half_size = 0.0; // Of the square that is projected, where the light reaches the floor.
		real_t floor_distance = 0.0; // From the middle of the window, along the light.
		real_t angle = 0.0; // Half the opening angle of the light, in degrees.
		real_t blur = 0.0; // Radius of the sun's soft edge on the floor.
	};

private:
	Ref<Texture2D> texture;
	Vector2 size = Vector2(1, 2);
	int columns = 1;
	real_t spacing = 2.0;
	real_t height_above_floor = 2.0;
	real_t energy = 1.0;
	real_t fog_energy = 1.0;
	int resolution = 512;
	real_t max_distance = 60.0;
	uint32_t shadow_caster_mask = 0xFFFFFFFF & ~PANE_LAYER;
	NodePath sun_path;

	RID light;
	RID light_instance;
	RID pane_mesh;
	RID pane_instance;
	RID projected; // The picture of all panes, as the light needs it.
	Ref<Image> source; // Linear colors.
	ObjectID sun_id;

	bool lit = false;
	bool placed = false;
	bool panes_dirty = true;
	bool picture_dirty = true;
	Transform3D last_glass;
	Vector3 light_sun; // The direction of the sun when the light was placed,
	Vector3 picture_sun; // and when the picture was made.
	real_t last_sun_size = -1.0;
	int pictures_made = 0;

	void _create();
	void _free_all();
	void _update_panes();
	void _update_picture(const View &p_view);
	void _read_source();
	void _set_lit(bool p_lit);
	void _update();
	void _texture_changed();
	void _shape_changed();
	DirectionalLight3D *_find_sun();

protected:
	static void _bind_methods();
	void _notification(int p_what);

public:
	static bool make_view(const Transform3D &p_glass, const Vector2 &p_size, int p_columns, real_t p_spacing, real_t p_height, const Vector3 &p_sun_direction, real_t p_sun_radius, View &r_view);
	static Ref<Image> make_picture(const Ref<Image> &p_linear, const Transform3D &p_glass, const Vector2 &p_size, int p_columns, real_t p_spacing, const View &p_view, int p_resolution);

	void set_texture(const Ref<Texture2D> &p_texture);
	Ref<Texture2D> get_texture() const { return texture; }
	void set_size(const Vector2 &p_size);
	Vector2 get_size() const { return size; }
	void set_columns(int p_columns);
	int get_columns() const { return columns; }
	void set_spacing(real_t p_spacing);
	real_t get_spacing() const { return spacing; }
	void set_height_above_floor(real_t p_height);
	real_t get_height_above_floor() const { return height_above_floor; }
	void set_energy(real_t p_energy);
	real_t get_energy() const { return energy; }
	void set_fog_energy(real_t p_energy);
	real_t get_fog_energy() const { return fog_energy; }
	void set_resolution(int p_resolution);
	int get_resolution() const { return resolution; }
	void set_max_distance(real_t p_distance);
	real_t get_max_distance() const { return max_distance; }
	void set_shadow_caster_mask(uint32_t p_mask);
	uint32_t get_shadow_caster_mask() const { return shadow_caster_mask; }
	void set_sun(const NodePath &p_sun);
	NodePath get_sun() const { return sun_path; }

	bool is_lit() const { return lit; }
	int get_pictures_made() const { return pictures_made; }

	virtual PackedStringArray get_configuration_warnings() const override;

	~MathdotStainedGlass();
};
