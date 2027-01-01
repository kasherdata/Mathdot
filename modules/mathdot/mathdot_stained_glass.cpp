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

#include "core/config/engine.h"
#include "core/config/project_settings.h"
#include "core/object/callable_mp.h"
#include "core/object/class_db.h"
#include "core/object/worker_thread_pool.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/main/scene_tree.h"
#include "scene/main/viewport.h"
#include "scene/main/window.h"
#include "scene/resources/environment.h"
#include "scene/resources/sky.h"
#include "scene/resources/3d/world_3d.h"
#include "servers/rendering/rendering_server.h"
#ifndef PHYSICS_3D_DISABLED
#include "servers/physics_3d/physics_server_3d.h"
#endif

// The last measured skies. Nodes in the same scene share them, because reading one back from the graphics card is slow.
struct MeasuredSky {
	RID sky;
	Vector3 to_sun;
	Ref<Image> panorama;
	uint64_t frame = 0;
};
static MeasuredSky measured_sky;
static constexpr int PANORAMA_WIDTH = 64;
static constexpr uint64_t SKY_WAIT = 12; // Frames until a changed sky has been drawn.

static Vector3 to_vector(const Color &p_color) {
	return Vector3(p_color.r, p_color.g, p_color.b);
}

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

// Both faces of the sheet reflect, and light goes back and forth between them. The rays don't interfere, because window
// glass is far thicker than a wavelength, so the sum over all passes is (1 - R) / (1 + R) for each polarization.
real_t MathdotStainedGlass::glass_transmission(real_t p_cosine) {
	constexpr real_t INDEX = 1.52;
	const real_t c = CLAMP(p_cosine, (real_t)0.0, (real_t)1.0);
	const real_t inside = Math::sqrt(1.0 - (1.0 - c * c) / (INDEX * INDEX));
	const real_t s = Math::pow((c - INDEX * inside) / (c + INDEX * inside), (real_t)2.0);
	const real_t p = Math::pow((INDEX * c - inside) / (INDEX * c + inside), (real_t)2.0);
	constexpr real_t STRAIGHT = 2.0 * INDEX / (INDEX * INDEX + 1.0);
	return 0.5 * ((1.0 - s) / (1.0 + s) + (1.0 - p) / (1.0 + p)) / STRAIGHT;
}

Vector3 MathdotStainedGlass::sky_through_glass(const Ref<Image> &p_panorama, const Vector3 &p_outward, const Vector3 &p_to_sun, real_t p_scattering) {
	const int w = p_panorama->get_width();
	const int h = p_panorama->get_height();
	Vector3 sums[2]; // Everything outside, and only what is above the horizon.
	real_t weights[2] = {};
	real_t full = 0.0;
	for (int y = 0; y < h; y++) {
		const real_t theta = y * Math::PI / h;
		// The ring around this line of the picture. The first line is the point straight above.
		const real_t ring = (Math::cos(MAX(theta - 0.5 * Math::PI / h, 0.0)) - Math::cos(theta + 0.5 * Math::PI / h)) * Math::TAU / w;
		for (int x = 0; x < w; x++) {
			const real_t phi = x * Math::TAU / w;
			const Vector3 direction(-Math::sin(phi) * Math::sin(theta), Math::cos(theta), -Math::cos(phi) * Math::sin(theta));
			const real_t cosine = direction.dot(p_outward);
			if (cosine <= 0.0) {
				continue;
			}
			const real_t weight = cosine * ring;
			full += weight;
			if (direction.dot(p_to_sun) > 0.996) { // 5 degrees.
				continue;
			}
			const Vector3 color = to_vector(p_panorama->get_pixel(x, y)) * glass_transmission(cosine);
			for (int k = 0; k < (y * 2 < h ? 2 : 1); k++) {
				sums[k] += color * weight;
				weights[k] += weight;
			}
		}
	}
	if (weights[0] <= 0.0) {
		return Vector3();
	}
	// A picture of so few pixels doesn't quite add up to pi.
	const Vector3 all = sums[0] / weights[0] * (full / Math::PI);
	const Vector3 above = weights[1] > 0.05 ? sums[1] / weights[1] * (full / Math::PI) : all;
	return above.lerp(all, p_scattering);
}

Vector3 MathdotStainedGlass::sun_in_glass(const Vector3 &p_sun_light, real_t p_cosine, real_t p_scattering) {
	return p_cosine > 0.0 ? p_sun_light * (p_scattering * p_cosine * glass_transmission(p_cosine)) : Vector3();
}

// The opening in the wall is a short tunnel. This is the share of evenly spread light from one of its ends that leaves
// through the other: the form factor of two equal rectangles that face each other.
real_t MathdotStainedGlass::wall_transmission(const Vector2 &p_size, real_t p_depth) {
	if (p_depth < 1e-3 * MIN(p_size.x, p_size.y)) {
		return 1.0;
	}
	const double x = p_size.x / p_depth, y = p_size.y / p_depth;
	const double a = Math::sqrt(1.0 + x * x), b = Math::sqrt(1.0 + y * y);
	const double sum = 0.5 * Math::log(a * a * b * b / (a * a + y * y)) + x * b * Math::atan(x / b) + y * a * Math::atan(y / a) - x * Math::atan(x) - y * Math::atan(y);
	return CLAMP(sum * 2.0 / (Math::PI * x * y), 0.0, 1.0);
}

void MathdotStainedGlass::_free_sky_lights() {
	for (LocalVector<RID> *all : { &sky_light_instances, &sky_lights }) {
		for (const RID &rid : *all) {
			RS::get_singleton()->free_rid(rid);
		}
		all->clear();
	}
	if (sky_picture.is_valid()) {
		RS::get_singleton()->free_rid(sky_picture);
		sky_picture = RID();
	}
	sky_dirty = true;
	sky_lit = false;
}

// Area lights are as good for skylight as Godot has: exact for an evenly bright rectangle, and with a picture that gets
// softer with distance, as the angle under which the window is seen shrinks.
void MathdotStainedGlass::_create_sky_lights() {
	RenderingServer *rs = RS::get_singleton();
	_free_sky_lights();
	const int share = daylight_columns > 0 ? MIN(daylight_columns, columns) : columns;
	const int count = (columns + share - 1) / share;
	_update_sky_picture();
	for (int i = 0; i < count; i++) {
		const int panes = MIN(share, columns - i * share);
		const RID sky_light = rs->area_light_create();
		const Vector3 scale = last_glass.basis.get_scale().abs();
		rs->light_area_set_size(sky_light, Vector2((size.x + spacing * (panes - 1)) * scale.x, size.y * scale.y));
		rs->light_area_set_normalize_energy(sky_light, false);
		rs->light_set_param(sky_light, RSE::LIGHT_PARAM_ATTENUATION, 2.0); // Light over distance as in nature.
		rs->light_set_param(sky_light, RSE::LIGHT_PARAM_RANGE, daylight_range);
		rs->light_set_shadow(sky_light, daylight_shadow);
		rs->light_set_shadow_caster_mask(sky_light, shadow_caster_mask);
		rs->light_set_bake_mode(sky_light, RSE::LIGHT_BAKE_DISABLED);
		if (sky_picture.is_valid()) {
			rs->light_area_set_texture(sky_light, sky_picture);
		}
		sky_lights.push_back(sky_light);
		const RID instance = rs->instance_create2(sky_light, get_world_3d()->get_scenario());
		rs->instance_set_visible(instance, false);
		sky_light_instances.push_back(instance);
	}
	sky_dirty = false;
	_place_sky_lights();
}

void MathdotStainedGlass::_place_sky_lights() {
	const int share = daylight_columns > 0 ? MIN(daylight_columns, columns) : columns;
	Basis basis = last_glass.basis.orthonormalized();
	const Vector3 inward = basis.get_column(2);
	basis = Basis(-basis.get_column(0), basis.get_column(1), -inward); // Area lights shine along -Z.
	for (uint32_t i = 0; i < sky_light_instances.size(); i++) {
		const int panes = MIN(share, columns - (int)i * share);
		const real_t middle = (i * share + (panes - 1) * 0.5 - (columns - 1) * 0.5) * spacing;
		RS::get_singleton()->instance_set_transform(sky_light_instances[i], Transform3D(basis, last_glass.xform(Vector3(middle, 0, 0)) + inward * (wall_depth + 0.01)));
	}
}

// The light of the sky never shows a sharp picture, so the panes are averaged in linear light to a few fields first. Godot
// averages the pictures of area lights in sRGB, which makes glass between dark gaps too dark. Unless the project corrects
// that, the light gets stronger to make up for it, which is right from about two meters on.
void MathdotStainedGlass::_update_sky_picture() {
	if (source.is_null() && texture.is_valid()) {
		_read_source();
	}
	sky_picture_gain = Vector3(1, 1, 1);
	const int share = daylight_columns > 0 ? MIN(daylight_columns, columns) : columns;
	if (source.is_null() && share == 1) {
		return;
	}
	constexpr int ACROSS = 6; // Fields in one window.
	constexpr int DOWN = 12;
	constexpr int TEXELS = 128;
	Vector3 fields[DOWN][ACROSS];
	for (int y = 0; y < DOWN; y++) {
		for (int x = 0; x < ACROSS; x++) {
			if (source.is_null()) {
				fields[y][x] = Vector3(1, 1, 1);
				continue;
			}
			const int x0 = x * source->get_width() / ACROSS, x1 = MAX(x0 + 1, (x + 1) * source->get_width() / ACROSS);
			const int y0 = y * source->get_height() / DOWN, y1 = MAX(y0 + 1, (y + 1) * source->get_height() / DOWN);
			for (int j = y0; j < y1; j++) {
				for (int i = x0; i < x1; i++) {
					fields[y][x] += to_vector(source->get_pixel(i, j));
				}
			}
			fields[y][x] /= (x1 - x0) * (y1 - y0);
		}
	}
	const real_t row = size.x + spacing * (share - 1);
	Vector<uint8_t> bytes;
	bytes.resize(TEXELS * TEXELS * 4);
	uint8_t *w = bytes.ptrw();
	Vector3 linear;
	Vector3 encoded;
	for (int y = 0; y < TEXELS; y++) {
		for (int x = 0; x < TEXELS; x++) {
			const real_t along = (x + 0.5) / TEXELS * row;
			const int column = MIN((int)(along / spacing), share - 1);
			const real_t u = (along - column * spacing) / size.x;
			Vector3 color;
			if (u < 1.0) {
				const real_t fx = CLAMP(u * ACROSS - 0.5, (real_t)0.0, (real_t)(ACROSS - 1));
				const real_t fy = CLAMP((y + 0.5) / TEXELS * DOWN - 0.5, (real_t)0.0, (real_t)(DOWN - 1));
				const int ix = MIN((int)fx, ACROSS - 2), iy = MIN((int)fy, DOWN - 2);
				color = fields[iy][ix].lerp(fields[iy][ix + 1], fx - ix).lerp(fields[iy + 1][ix].lerp(fields[iy + 1][ix + 1], fx - ix), fy - iy);
			}
			linear += color;
			const Color c = Color(color.x, color.y, color.z).linear_to_srgb();
			encoded += to_vector(c);
			for (int k = 0; k < 3; k++) {
				w[(y * TEXELS + x) * 4 + k] = (uint8_t)CLAMP(Math::round(c[k] * 255.0f), 0.0f, 255.0f);
			}
			w[(y * TEXELS + x) * 4 + 3] = 255;
		}
	}
	if (GLOBAL_GET_CACHED(bool, "rendering/mathdot/correct_area_light_pictures")) {
		encoded = Vector3();
	}
	const Color mean = Color(encoded.x, encoded.y, encoded.z) / (float)(TEXELS * TEXELS);
	const Vector3 godot_mean = to_vector(mean.srgb_to_linear());
	for (int k = 0; k < 3; k++) {
		sky_picture_gain[k] = godot_mean[k] > 1e-5 ? linear[k] / (TEXELS * TEXELS) / godot_mean[k] : 1.0;
	}
	sky_picture = RS::get_singleton()->texture_2d_create(Image::create_from_data(TEXELS, TEXELS, false, Image::FORMAT_RGBA8, bytes));
}

void MathdotStainedGlass::_set_sky_lit(bool p_lit) {
	if (sky_lit != p_lit) {
		sky_lit = p_lit;
		for (const RID &instance : sky_light_instances) {
			RS::get_singleton()->instance_set_visible(instance, sky_lit);
		}
	}
}

// p_sun_light is what a white wall in full sun would show, and nothing without a sun.
void MathdotStainedGlass::_update_daylight(const Vector3 &p_sun_direction, const Vector3 &p_sun_light) {
	RenderingServer *rs = RS::get_singleton();
	if (sky_dirty) {
		_create_sky_lights();
	}
	const Vector3 outward = -last_glass.basis.get_column(2).normalized();

	Vector3 sky;
	bool measured = false;
	const Ref<Environment> environment = get_world_3d()->get_environment().is_valid() ? get_world_3d()->get_environment() : get_world_3d()->get_fallback_environment();
	if (measure_sky && environment.is_valid()) {
		switch (environment->get_background()) {
			case Environment::BG_SKY: {
				if (environment->get_sky().is_null()) {
					break;
				}
				const RID rid = environment->get_sky()->get_rid();
				const uint64_t frame = Engine::get_singleton()->get_frames_drawn();
				MeasuredSky &shared = measured_sky;
				if (shared.sky != rid || shared.to_sun.angle_to(-p_sun_direction) > Math::deg_to_rad(2.0)) {
					if (shared.sky != rid) {
						shared.panorama.unref();
					}
					shared.sky = rid;
					shared.to_sun = -p_sun_direction;
					shared.frame = frame + SKY_WAIT;
				}
				if (shared.frame > 0 && frame >= shared.frame) {
					// The sky's own brightness is in the picture already.
					const Ref<Image> panorama = rs->sky_bake_panorama(rid, 1.0, false, Size2i(PANORAMA_WIDTH, PANORAMA_WIDTH / 2));
					if (panorama.is_valid()) {
						shared.panorama = panorama;
						shared.frame = 0;
					} else {
						shared.frame = frame + SKY_WAIT; // Not drawn yet.
					}
				}
				if (shared.panorama.is_valid()) {
					const Basis turned = Basis::from_euler(environment->get_sky_rotation());
					if (sky_seen_in != shared.panorama || sky_seen_scattering != scattering || !sky_seen_from.is_equal_approx(turned.xform_inv(outward))) {
						sky_seen_in = shared.panorama;
						sky_seen_scattering = scattering;
						sky_seen_from = turned.xform_inv(outward);
						sky_seen = sky_through_glass(shared.panorama, sky_seen_from, turned.xform_inv(shared.to_sun), scattering);
					}
					sky = sky_seen;
					measured = true;
				}
			} break;
			case Environment::BG_COLOR:
			case Environment::BG_CLEAR_COLOR: {
				const Color color = environment->get_background() == Environment::BG_COLOR ? environment->get_bg_color() : rs->get_default_clear_color();
				sky = to_vector(color.srgb_to_linear()) * (environment->get_bg_energy_multiplier() * 0.92); // What glass lets through of light from everywhere.
				measured = true;
			} break;
			default:
				break;
		}
	}
	if (!measured) {
		sky = to_vector(sky_color.srgb_to_linear());
	}

	// What covers the sky outside sends some light too.
	Vector3 wanted = sky * (sky_energy * (0.3 + 0.7 * sky_open));
	if (!_is_clear()) {
		wanted += sun_in_glass(p_sun_light, p_sun_direction.dot(-outward), scattering) * (energy * sun_open);
	}
	// A cloud, or a sky that was measured again, doesn't make the room jump.
	const real_t change = 1.0 - Math::exp(-get_process_delta_time() * 4.0);
	glass_light = sky_lit ? glass_light.lerp(wanted, change) : wanted;
	if ((glass_light - wanted).abs()[(glass_light - wanted).abs().max_axis_index()] < 1e-3 * wanted[wanted.max_axis_index()]) {
		glass_light = wanted;
	}
	_tell_material();

	const Vector3 light_color = glass_light * sky_picture_gain * wall_transmission(size, wall_depth);
	const real_t brightest = light_color[light_color.max_axis_index()];
	if (brightest <= 0.0) {
		_set_sky_lit(false);
		return;
	}
	const Color color = Color(light_color.x / brightest, light_color.y / brightest, light_color.z / brightest).linear_to_srgb();
	for (const RID &sky_light : sky_lights) {
		rs->light_set_color(sky_light, color);
		// The renderer multiplies by pi, or divides by two pi with physical units.
		if (GLOBAL_GET_CACHED(bool, "rendering/lights_and_shadows/use_physical_light_units")) {
			rs->light_set_param(sky_light, RSE::LIGHT_PARAM_INTENSITY, 1.0);
			rs->light_set_param(sky_light, RSE::LIGHT_PARAM_ENERGY, brightest * Math::TAU);
		} else {
			rs->light_set_param(sky_light, RSE::LIGHT_PARAM_ENERGY, brightest / Math::PI);
		}
		rs->light_set_param(sky_light, RSE::LIGHT_PARAM_VOLUMETRIC_FOG_ENERGY, fog_energy);
	}
	_set_sky_lit(true);
}

// The visible glass is as bright as the light it sends into the room.
void MathdotStainedGlass::_tell_material() {
	if (glass_material.is_null() || (glass_light - told_material).length() <= 1e-3 * told_material.length()) {
		return;
	}
	told_material = glass_light;
	// Straight to the renderer, so that the editor doesn't save it with the scene.
	const RID rid = glass_material->get_rid();
	if (Object::cast_to<BaseMaterial3D>(*glass_material)) {
		const real_t brightest = MAX(glass_light[glass_light.max_axis_index()], (real_t)1e-6);
		RS::get_singleton()->material_set_param(rid, SNAME("emission"), Color(glass_light.x / brightest, glass_light.y / brightest, glass_light.z / brightest).linear_to_srgb());
		RS::get_singleton()->material_set_param(rid, SNAME("emission_energy"), brightest);
	} else {
		RS::get_singleton()->material_set_param(rid, SNAME("glass_light"), glass_light);
	}
}

// Rays to the sun and the sky, for whatever stands outside. The shadow map knows it too, but not up to the sun, and not
// for the light that the glass scatters.
void MathdotStainedGlass::_check_outside() {
#ifndef PHYSICS_3D_DISABLED
	const DirectionalLight3D *sun = _find_sun();
	const Vector3 to_sun = sun ? sun->get_global_transform().basis.get_column(2).normalized() : Vector3(0, 1, 0);
	const Transform3D glass = get_global_transform();
	if (!outside_dirty && checked_glass == glass && checked_sun.angle_to(to_sun) < Math::deg_to_rad(0.5)) {
		return;
	}
	PhysicsDirectSpaceState3D *space = get_world_3d()->get_direct_space_state();
	if (!space) {
		return;
	}
	outside_dirty = false;
	checked_glass = glass;
	checked_sun = to_sun;
	const Vector3 outward = -glass.basis.get_column(2).normalized();
	const auto is_open = [&](const Vector3 &p_from, const Vector3 &p_direction) {
		PS3DT::RayParameters ray;
		ray.from = p_from + outward * 0.05;
		ray.to = ray.from + p_direction * 500.0;
		ray.collision_mask = outside_mask;
		PS3DT::RayResult result;
		return !space->intersect_ray(ray, result);
	};
	const auto on_glass = [&](int p_index) {
		const int column = p_index % columns;
		const real_t u = Math::fposmod(0.5 + p_index * 0.7548776662, 1.0);
		const real_t v = Math::fposmod(0.5 + p_index * 0.5698402910, 1.0);
		return glass.xform(Vector3((column - (columns - 1) * 0.5) * spacing + (u - 0.5) * size.x, (v - 0.5) * size.y, 0.0));
	};
	int open = 0;
	const int sun_rays = to_sun.dot(outward) > 0.0 ? MAX(16, columns * 4) : 0;
	for (int i = 0; i < sun_rays; i++) {
		open += is_open(on_glass(i), to_sun);
	}
	sun_open = sun_rays ? open / (real_t)sun_rays : 1.0;

	Vector3 side = Math::abs(outward.y) < 0.9 ? Vector3(0, 1, 0).cross(outward).normalized() : Vector3(1, 0, 0);
	const Vector3 above = outward.cross(side).normalized();
	side = above.cross(outward);
	constexpr int SKY_RAYS = 48;
	int seen = 0;
	int total = 0;
	for (int i = 0; i < SKY_RAYS; i++) { // As many in each direction as the sky counts there.
		const real_t radius = Math::sqrt((i + 0.5) / SKY_RAYS);
		const real_t turn = i * 2.39996323;
		const Vector3 direction = side * (radius * Math::cos(turn)) + above * (radius * Math::sin(turn)) + outward * Math::sqrt(1.0 - radius * radius);
		if (direction.y > 0.02) {
			total++;
			seen += is_open(on_glass(i), direction);
		}
	}
	sky_open = total ? seen / (real_t)total : 1.0;
#endif
}

void MathdotStainedGlass::update_daylight() {
	outside_dirty = true;
	measured_sky.frame = Engine::get_singleton()->get_frames_drawn() + SKY_WAIT;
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
	rs->instance_set_visible(pane_instance, is_visible_in_tree() && !_is_clear());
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
	_free_sky_lights();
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
		sky_dirty = sky_dirty || !last_glass.basis.get_scale().is_equal_approx(glass.basis.get_scale());
		last_glass = glass;
		_place_sky_lights();
		placed = true;
		picture_dirty = true;
	}

	if (!is_visible_in_tree() || (energy <= 0.0 && !follow_daylight)) {
		_set_lit(false);
		_set_sky_lit(false);
		return;
	}
	if (max_distance > 0.0) {
		const Camera3D *camera = get_viewport()->get_camera_3d();
		const real_t half_row = (size.x + spacing * (columns - 1)) * 0.5 * glass.basis.get_column(0).length();
		if (camera && camera->get_global_position().distance_to(glass.origin) > max_distance + half_row) {
			_set_lit(false);
			_set_sky_lit(false);
			return;
		}
	}
	const DirectionalLight3D *sun = _find_sun();
	if (follow_daylight) {
		Vector3 sun_direction(0, -1, 0);
		Vector3 sun_light;
		if (sun) {
			sun_direction = -sun->get_global_transform().basis.get_column(2).normalized();
			if (sun->is_visible_in_tree() && sun_direction.y < 0.0) { // Above the horizon.
				sun_light = to_vector(sun->get_color().srgb_to_linear()) * (sun->get_param(Light3D::PARAM_ENERGY) * Math::smoothstep((real_t)0.0, (real_t)0.03, -sun_direction.y));
			}
		}
		_update_daylight(sun_direction, sun_light);
		if (_is_clear() || energy <= 0.0 || sun_open <= 0.0 || sun_direction.y >= 0.0) {
			_set_lit(false); // The sun itself shines through clear glass.
			return;
		}
	}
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
	if (follow_daylight) {
		// Glass reflects more of a slanting sun, and the scattered part is not in the picture. Nothing jumps when the sun
		// passes the plane of the window.
		const real_t cosine = direction.dot(glass.basis.get_column(2).normalized());
		strength *= (1.0 - scattering) * glass_transmission(cosine) * Math::smoothstep((real_t)0.03, (real_t)0.08, cosine) * Math::smoothstep((real_t)0.0, (real_t)0.03, -direction.y);
	}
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
			set_physics_process_internal(follow_daylight && outside_mask != 0);
		} break;
		case NOTIFICATION_EXIT_WORLD: {
			set_process_internal(false);
			set_physics_process_internal(false);
			_free_all();
		} break;
		case NOTIFICATION_VISIBILITY_CHANGED: {
			if (pane_instance.is_valid()) {
				RS::get_singleton()->instance_set_visible(pane_instance, is_visible_in_tree() && !_is_clear());
			}
		} break;
		case NOTIFICATION_INTERNAL_PROCESS: {
			if (light.is_valid()) {
				_update();
			}
		} break;
		case NOTIFICATION_INTERNAL_PHYSICS_PROCESS: {
			_check_outside();
		} break;
	}
}

void MathdotStainedGlass::_texture_changed() {
	source.unref();
	picture_dirty = true;
	sky_dirty = true;
	notification(NOTIFICATION_VISIBILITY_CHANGED);
}

void MathdotStainedGlass::_shape_changed() {
	panes_dirty = true;
	picture_dirty = true;
	sky_dirty = true;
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

void MathdotStainedGlass::set_follow_daylight(bool p_enabled) {
	if (follow_daylight == p_enabled) {
		return;
	}
	follow_daylight = p_enabled;
	if (light.is_valid()) {
		if (!follow_daylight) {
			_free_sky_lights();
		}
		notification(NOTIFICATION_VISIBILITY_CHANGED);
		set_physics_process_internal(follow_daylight && outside_mask != 0);
	}
}

void MathdotStainedGlass::set_sky_energy(real_t p_value) {
	sky_energy = MAX(p_value, (real_t)0.0);
}

void MathdotStainedGlass::set_measure_sky(bool p_enabled) {
	measure_sky = p_enabled;
}

void MathdotStainedGlass::set_sky_color(Color p_value) {
	sky_color = p_value;
}

void MathdotStainedGlass::set_scattering(real_t p_value) {
	scattering = CLAMP(p_value, (real_t)0.0, (real_t)1.0);
}

void MathdotStainedGlass::set_daylight_range(real_t p_value) {
	daylight_range = MAX(p_value, (real_t)0.1);
	sky_dirty = true;
}

void MathdotStainedGlass::set_wall_depth(real_t p_value) {
	wall_depth = MAX(p_value, (real_t)0.0);
	sky_dirty = true;
}

void MathdotStainedGlass::set_daylight_columns(int p_value) {
	daylight_columns = CLAMP(p_value, 0, 64);
	sky_dirty = true;
}

void MathdotStainedGlass::set_daylight_shadow(bool p_enabled) {
	daylight_shadow = p_enabled;
	sky_dirty = true;
}

void MathdotStainedGlass::set_outside_mask(uint32_t p_value) {
	outside_mask = p_value;
	outside_dirty = true;
	if (outside_mask == 0) {
		sun_open = 1.0;
		sky_open = 1.0;
	}
	if (light.is_valid()) {
		set_physics_process_internal(follow_daylight && outside_mask != 0);
	}
}

void MathdotStainedGlass::set_glass_material(const Ref<Material> &p_material) {
	glass_material = p_material;
	told_material = Vector3(-1, -1, -1);
	update_configuration_warnings();
}

PackedStringArray MathdotStainedGlass::get_configuration_warnings() const {
	PackedStringArray warnings = Node3D::get_configuration_warnings();
	const BaseMaterial3D *base = Object::cast_to<BaseMaterial3D>(*glass_material);
	if (base && (!base->get_feature(BaseMaterial3D::FEATURE_EMISSION) || base->get_emission_operator() != BaseMaterial3D::EMISSION_OP_MULTIPLY)) {
		warnings.push_back(RTR("The glass material needs emission, with the texture of the glass and the operator Multiply."));
	}
	if (texture.is_null() && !follow_daylight) {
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

	ADD_GROUP("Daylight", "");
	ClassDB::bind_method(D_METHOD("set_follow_daylight", "enabled"), &MathdotStainedGlass::set_follow_daylight);
	ClassDB::bind_method(D_METHOD("is_following_daylight"), &MathdotStainedGlass::is_following_daylight);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "follow_daylight"), "set_follow_daylight", "is_following_daylight");
	BIND_GLASS_PROPERTY(Variant::FLOAT, sky_energy, PROPERTY_HINT_RANGE, "0,4,0.01,or_greater")
	ClassDB::bind_method(D_METHOD("set_measure_sky", "enabled"), &MathdotStainedGlass::set_measure_sky);
	ClassDB::bind_method(D_METHOD("is_measuring_sky"), &MathdotStainedGlass::is_measuring_sky);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "measure_sky"), "set_measure_sky", "is_measuring_sky");
	BIND_GLASS_PROPERTY(Variant::COLOR, sky_color, PROPERTY_HINT_COLOR_NO_ALPHA, "")
	BIND_GLASS_PROPERTY(Variant::FLOAT, scattering, PROPERTY_HINT_RANGE, "0,1,0.01")
	BIND_GLASS_PROPERTY(Variant::FLOAT, wall_depth, PROPERTY_HINT_RANGE, "0,2,0.01,or_greater,suffix:m")
	BIND_GLASS_PROPERTY(Variant::OBJECT, glass_material, PROPERTY_HINT_RESOURCE_TYPE, "BaseMaterial3D,ShaderMaterial")
	BIND_GLASS_PROPERTY(Variant::FLOAT, daylight_range, PROPERTY_HINT_RANGE, "0.1,50,0.1,or_greater,suffix:m")
	BIND_GLASS_PROPERTY(Variant::INT, daylight_columns, PROPERTY_HINT_RANGE, "0,64,1")
	ClassDB::bind_method(D_METHOD("set_daylight_shadow", "enabled"), &MathdotStainedGlass::set_daylight_shadow);
	ClassDB::bind_method(D_METHOD("has_daylight_shadow"), &MathdotStainedGlass::has_daylight_shadow);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "daylight_shadow"), "set_daylight_shadow", "has_daylight_shadow");
	BIND_GLASS_PROPERTY(Variant::INT, outside_mask, PROPERTY_HINT_LAYERS_3D_PHYSICS, "")
#undef BIND_GLASS_PROPERTY

	ClassDB::bind_method(D_METHOD("update_daylight"), &MathdotStainedGlass::update_daylight);
	ClassDB::bind_method(D_METHOD("get_glass_light"), &MathdotStainedGlass::get_glass_light);
	ClassDB::bind_method(D_METHOD("is_lit"), &MathdotStainedGlass::is_lit);
}

MathdotStainedGlass::~MathdotStainedGlass() {
	if (RS::get_singleton()) {
		_free_all();
	}
}
