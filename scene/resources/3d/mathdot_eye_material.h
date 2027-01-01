/**************************************************************************/
/*  mathdot_eye_material.h                                                */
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

#include "scene/resources/material.h"

// An eye with a clear, wet lens over an iris that lies deeper. Meant for a
// sphere whose +Z axis is where the eye looks.
class MathdotEyeMaterial : public Material {
	GDCLASS(MathdotEyeMaterial, Material);

private:
	float eye_radius = 0.012f;
	Color sclera_color = Color(0.74, 0.70, 0.67);
	Ref<Texture2D> sclera_texture;
	float sclera_softness = 0.5f;
	Color iris_color = Color(0.32, 0.19, 0.09);
	Ref<Texture2D> iris_texture;
	float iris_size = 0.49f;
	float iris_depth = 0.08f;
	float pupil_size = 0.35f;
	float rim_darkness = 0.6f;
	float rim_width = 0.12f;
	float cornea_bulge = 0.65f;
	float wet_roughness = 0.05f;
	float lid_shadow = 0.0f;
	Vector2 lid_corner_left = Vector2(-0.85, 0.0);
	Vector2 lid_corner_right = Vector2(0.85, 0.0);
	float lid_upper = 0.3f;
	float lid_lower = -0.3f;
	float lid_thickness = 0.12f;
	Quaternion lid_turn;

	static Mutex shader_mutex;
	static RID shader;
	static void _update_shader();
	mutable bool shader_set = false;

protected:
	static void _bind_methods();

public:
	void set_eye_radius(float p_radius);
	float get_eye_radius() const;
	void set_sclera_color(const Color &p_color);
	Color get_sclera_color() const;
	void set_sclera_texture(const Ref<Texture2D> &p_texture);
	Ref<Texture2D> get_sclera_texture() const;
	void set_sclera_softness(float p_softness);
	float get_sclera_softness() const;
	void set_iris_color(const Color &p_color);
	Color get_iris_color() const;
	void set_iris_texture(const Ref<Texture2D> &p_texture);
	Ref<Texture2D> get_iris_texture() const;
	void set_iris_size(float p_size);
	float get_iris_size() const;
	void set_iris_depth(float p_depth);
	float get_iris_depth() const;
	void set_pupil_size(float p_size);
	float get_pupil_size() const;
	void set_rim_darkness(float p_darkness);
	float get_rim_darkness() const;
	void set_rim_width(float p_width);
	float get_rim_width() const;
	void set_cornea_bulge(float p_bulge);
	float get_cornea_bulge() const;
	void set_wet_roughness(float p_roughness);
	float get_wet_roughness() const;
	void set_lid_shadow(float p_shadow);
	float get_lid_shadow() const;
	void set_lid_corner_left(const Vector2 &p_corner_left);
	Vector2 get_lid_corner_left() const;
	void set_lid_corner_right(const Vector2 &p_corner_right);
	Vector2 get_lid_corner_right() const;
	void set_lid_upper(float p_upper);
	float get_lid_upper() const;
	void set_lid_lower(float p_lower);
	float get_lid_lower() const;
	void set_lid_thickness(float p_thickness);
	float get_lid_thickness() const;
	void set_lid_turn(const Quaternion &p_turn);
	Quaternion get_lid_turn() const;

	virtual Shader::Mode get_shader_mode() const override;
	virtual RID get_shader_rid() const override;
	virtual RID get_rid() const override;

	static void cleanup_shader();

	MathdotEyeMaterial();
};
