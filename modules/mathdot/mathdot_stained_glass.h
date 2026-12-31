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
#include "scene/resources/material.h"
#include "scene/resources/texture.h"

class DirectionalLight3D;
class Environment;

// Sunlight that takes on the colors of a window, or of a row of equal windows in one wall.
// One spot light far away, in the direction of the sun, projects the panes. Their picture is worked out for the angle of
// the sun, so that its colors fall where parallel rays would put them.
// With follow_daylight, the glass also passes on the light of the sky, which has no picture: each pane becomes an area
// light as bright as the sky that it sees, plus the share of the sun that the glass scatters.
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
	bool follow_daylight = false;
	real_t sky_energy = 1.0;
	bool measure_sky = true;
	Color sky_color = Color(0.6, 0.7, 0.85);
	real_t scattering = 0.25;
	real_t wall_depth = 0.0;
	real_t daylight_range = 20.0;
	int daylight_columns = 0; // Windows that share an area light. 0 is all of them.
	bool daylight_shadow = false;
	uint32_t outside_mask = 0;
	Ref<Material> glass_material;

	LocalVector<RID> sky_lights;
	LocalVector<RID> sky_light_instances;
	RID sky_picture;
	Vector3 sky_picture_gain = Vector3(1, 1, 1); // Takes back what 8 bits and Godot's mipmaps lose.
	Ref<Image> sky_seen_in;
	Vector3 sky_seen_from;
	Vector3 sky_seen;
	real_t sky_seen_scattering = -1.0;
	bool sky_dirty = true;
	bool sky_lit = false;
	Vector3 glass_light; // Linear, before the color of the glass.
	Vector3 told_material = Vector3(-1, -1, -1);
	real_t sun_open = 1.0; // How much of the sun and the sky nothing outside covers.
	real_t sky_open = 1.0;
	Vector3 checked_sun;
	Transform3D checked_glass;
	bool outside_dirty = true;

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
	bool _is_clear() const { return follow_daylight && texture.is_null(); }
	void _set_sky_lit(bool p_lit);
	void _free_sky_lights();
	void _create_sky_lights();
	void _place_sky_lights();
	void _update_sky_picture();
	void _update_daylight(const Vector3 &p_sun_direction, const Vector3 &p_sun_light);
	void _tell_material();
	void _check_outside();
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

	// The share of light that a sheet of glass lets through at this angle, compared with light that hits it straight.
	static real_t glass_transmission(real_t p_cosine);
	// The brightness of an evenly lit pane that sends as much light into the room as the sky does. The picture of the sky is
	// laid out as Godot bakes it, and light within a few degrees of the sun is left out, because the sun has its own light.
	// What goes straight through the glass counts from above the horizon only: it falls on what stands below the window.
	static Vector3 sky_through_glass(const Ref<Image> &p_panorama, const Vector3 &p_outward, const Vector3 &p_to_sun, real_t p_scattering);
	static real_t wall_transmission(const Vector2 &p_size, real_t p_depth);
	// The brightness of a pane that scatters sunlight. A white wall in full sun has p_sun_light.
	static Vector3 sun_in_glass(const Vector3 &p_sun_light, real_t p_cosine, real_t p_scattering);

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

#define GLASS_PROPERTY(m_type, m_name) \
	void set_##m_name(m_type p_value); \
	m_type get_##m_name() const { return m_name; }
	GLASS_PROPERTY(real_t, sky_energy)
	GLASS_PROPERTY(Color, sky_color)
	GLASS_PROPERTY(real_t, scattering)
	GLASS_PROPERTY(real_t, wall_depth)
	GLASS_PROPERTY(real_t, daylight_range)
	GLASS_PROPERTY(int, daylight_columns)
	GLASS_PROPERTY(uint32_t, outside_mask)
#undef GLASS_PROPERTY
	void set_follow_daylight(bool p_enabled);
	bool is_following_daylight() const { return follow_daylight; }
	void set_measure_sky(bool p_enabled);
	bool is_measuring_sky() const { return measure_sky; }
	void set_daylight_shadow(bool p_enabled);
	bool has_daylight_shadow() const { return daylight_shadow; }
	void set_glass_material(const Ref<Material> &p_material);
	Ref<Material> get_glass_material() const { return glass_material; }

	void update_daylight();
	Color get_glass_light() const { return Color(glass_light.x, glass_light.y, glass_light.z); }
	bool is_lit() const { return lit; }
	int get_pictures_made() const { return pictures_made; }

	virtual PackedStringArray get_configuration_warnings() const override;

	~MathdotStainedGlass();
};
