/**************************************************************************/
/*  fire_gas.cpp                                                          */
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

#include "fire_gas.h"

#include "core/math/random_pcg.h"
#include "core/object/callable_mp.h"
#include "fire_shaders.gen.h"
#include "fire_walls.h"
#include "servers/rendering/rendering_server.h"

Vector4 MathdotFireGas::get_flames() const {
	MutexLock lock(answer->mutex);
	return answer->flames;
}

bool MathdotFireGas::has_flames() const {
	MutexLock lock(answer->mutex);
	return answer->measured;
}

void MathdotFireAnswer::take(const PackedByteArray &p_data, const Ref<RefCounted> &p_answer) {
	MathdotFireAnswer *own = static_cast<MathdotFireAnswer *>(p_answer.ptr());
	own->waiting = false;
	if (p_data.size() < 16) {
		return;
	}
	const float *f = (const float *)p_data.ptr();
	MutexLock lock(own->mutex);
	own->flames = Vector4(f[0], f[1], f[2], f[3]);
	own->measured = true;
}

MathdotFireGas::MathdotFireGas() {
	answer.instantiate();
}

#ifdef RD_ENABLED

MathdotFireGas::Pipelines *MathdotFireGas::shared = nullptr;

// Smooth noise that repeats and that neither piles up nor thins out anywhere:
// the curl of three plain noises (Bridson, Hourihan, Nordenstam 2007).
PackedByteArray MathdotFireGas::_make_noise() {
	const int size = NOISE_SIZE;
	const int knots = 4; // The noise has this many bumps along each side.
	RandomPCG random(20261230);
	LocalVector<Vector3> lattice;
	lattice.resize(knots * knots * knots);
	for (Vector3 &v : lattice) {
		v = Vector3(random.randf() * 2.0 - 1.0, random.randf() * 2.0 - 1.0, random.randf() * 2.0 - 1.0);
	}
	LocalVector<Vector3> potential;
	potential.resize(size * size * size);
	auto knot = [&](int x, int y, int z) {
		return lattice[Math::posmod(x, knots) + knots * (Math::posmod(y, knots) + knots * Math::posmod(z, knots))];
	};
	for (int z = 0; z < size; z++) {
		for (int y = 0; y < size; y++) {
			for (int x = 0; x < size; x++) {
				const Vector3 at = Vector3(x, y, z) * (float(knots) / size);
				const Vector3i base = Vector3i(at.floor());
				// Cubic B-splines, so that the slopes are smooth too.
				float weights[3][4];
				for (int axis = 0; axis < 3; axis++) {
					const float f = at[axis] - base[axis];
					weights[axis][0] = (1 - f) * (1 - f) * (1 - f) / 6.0f;
					weights[axis][1] = (3 * f * f * f - 6 * f * f + 4) / 6.0f;
					weights[axis][2] = (-3 * f * f * f + 3 * f * f + 3 * f + 1) / 6.0f;
					weights[axis][3] = f * f * f / 6.0f;
				}
				Vector3 sum;
				for (int k = 0; k < 4; k++) {
					for (int j = 0; j < 4; j++) {
						for (int i = 0; i < 4; i++) {
							sum += knot(base.x + i - 1, base.y + j - 1, base.z + k - 1) * (weights[0][i] * weights[1][j] * weights[2][k]);
						}
					}
				}
				potential[x + size * (y + size * z)] = sum;
			}
		}
	}
	auto pot = [&](int x, int y, int z) {
		return potential[Math::posmod(x, size) + size * (Math::posmod(y, size) + size * Math::posmod(z, size))];
	};
	LocalVector<Vector3> result;
	result.resize(size * size * size);
	double squares = 0.0;
	for (int z = 0; z < size; z++) {
		for (int y = 0; y < size; y++) {
			for (int x = 0; x < size; x++) {
				const Vector3 dx = pot(x + 1, y, z) - pot(x - 1, y, z);
				const Vector3 dy = pot(x, y + 1, z) - pot(x, y - 1, z);
				const Vector3 dz = pot(x, y, z + 1) - pot(x, y, z - 1);
				const Vector3 c(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x);
				result[x + size * (y + size * z)] = c;
				squares += c.length_squared();
			}
		}
	}
	const float scale = 1.0 / Math::sqrt(squares / (size * size * size));
	PackedByteArray bytes;
	bytes.resize(size * size * size * 8);
	uint16_t *w = (uint16_t *)bytes.ptrw();
	for (const Vector3 &v : result) {
		*w++ = Math::make_half_float(v.x * scale);
		*w++ = Math::make_half_float(v.y * scale);
		*w++ = Math::make_half_float(v.z * scale);
		*w++ = 0;
	}
	return bytes;
}

bool MathdotFireGas::_asks_for_walls(int p_pass) {
	return p_pass == PASS_MOVE || p_pass == PASS_SPREAD || p_pass == PASS_PRESSURE || p_pass == PASS_SETTLE || p_pass == PASS_CARRY_A || p_pass == PASS_CARRY_B || p_pass == PASS_SPARKS || p_pass == PASS_AIR;
}

bool MathdotFireGas::_start_shared() {
	if (shared) {
		return shared->ok;
	}
	RenderingDevice *rd = RenderingDevice::get_singleton();
	shared = memnew(Pipelines);
	const unsigned char *sources[PASS_MAX] = { fire_solid_glsl, fire_curl_glsl, fire_move_glsl, fire_spread_glsl, fire_pressure_glsl, fire_settle_glsl, fire_carry_a_glsl, fire_carry_b_glsl, fire_light_glsl, fire_measure_glsl, fire_total_glsl, fire_sparks_glsl, fire_air_glsl };
	const char *names[PASS_MAX] = { "solid", "curl", "move", "spread", "pressure", "settle", "carry_a", "carry_b", "light", "measure", "total", "sparks", "air" };
	const String common = String::utf8((const char *)fire_common_glsl);
	const String walls_part = String::utf8((const char *)fire_walls_part_glsl);
	for (int i = 0; i < PASS_MAX; i++) {
		RD::ShaderStageSPIRVData stage;
		stage.shader_stage = RD::SHADER_STAGE_COMPUTE;
		String error;
		stage.spirv = rd->shader_compile_spirv_from_source(RD::SHADER_STAGE_COMPUTE, common + (_asks_for_walls(i) ? walls_part : String()) + String::utf8((const char *)sources[i]), RD::SHADER_LANGUAGE_GLSL, &error);
		ERR_FAIL_COND_V_MSG(stage.spirv.is_empty(), false, vformat("Fire shader %s didn't compile: %s", names[i], error));
		Vector<RD::ShaderStageSPIRVData> stages;
		stages.push_back(stage);
		shared->shaders[i] = rd->shader_create_from_spirv(stages, String("MathdotFire:") + names[i]);
		ERR_FAIL_COND_V(shared->shaders[i].is_null(), false);
		shared->pipelines[i] = rd->compute_pipeline_create(shared->shaders[i]);
	}

	RD::SamplerState ss;
	ss.min_filter = RD::SAMPLER_FILTER_LINEAR;
	ss.mag_filter = RD::SAMPLER_FILTER_LINEAR;
	ss.repeat_u = ss.repeat_v = ss.repeat_w = RD::SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE;
	shared->clamp_sampler = rd->sampler_create(ss);
	// Outside the box there is nothing.
	ss.repeat_u = ss.repeat_v = ss.repeat_w = RD::SAMPLER_REPEAT_MODE_CLAMP_TO_BORDER;
	ss.border_color = RD::SAMPLER_BORDER_COLOR_FLOAT_TRANSPARENT_BLACK;
	shared->border_sampler = rd->sampler_create(ss);
	ss.repeat_u = ss.repeat_v = ss.repeat_w = RD::SAMPLER_REPEAT_MODE_REPEAT;
	shared->repeat_sampler = rd->sampler_create(ss);

	RD::TextureFormat tf;
	tf.format = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
	tf.width = tf.height = tf.depth = NOISE_SIZE;
	tf.texture_type = RD::TEXTURE_TYPE_3D;
	tf.usage_bits = RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_CAN_UPDATE_BIT;
	Vector<Vector<uint8_t>> data;
	data.push_back(_make_noise());
	shared->noise = rd->texture_create(tf, RD::TextureView(), data);
	shared->server_noise = RenderingServer::get_singleton()->texture_rd_create(shared->noise);
	shared->ok = true;
	return true;
}

RID MathdotFireGas::_make_texture(int p_format, const Vector3i &p_size) {
	RenderingDevice *rd = RenderingDevice::get_singleton();
	RD::TextureFormat tf;
	tf.format = RD::DataFormat(p_format);
	tf.width = p_size.x;
	tf.height = p_size.y;
	tf.depth = p_size.z;
	tf.texture_type = p_size.z > 0 ? RD::TEXTURE_TYPE_3D : RD::TEXTURE_TYPE_2D;
	tf.depth = MAX(p_size.z, 1);
	tf.usage_bits = RD::TEXTURE_USAGE_STORAGE_BIT | RD::TEXTURE_USAGE_SAMPLING_BIT | RD::TEXTURE_USAGE_CAN_COPY_TO_BIT | RD::TEXTURE_USAGE_CAN_COPY_FROM_BIT;
	RID texture = rd->texture_create(tf, RD::TextureView());
	ERR_FAIL_COND_V(texture.is_null(), RID());
	rd->texture_clear(texture, Color(0, 0, 0, 0), 0, 1, 0, 1);
	return texture;
}

void MathdotFireGas::_start(const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air) {
	RenderingDevice *rd = RenderingDevice::get_singleton();
	if (rd == nullptr || !_start_shared()) {
		return;
	}
	shared->users++;
	counted = true;
	spark_count = p_sparks;

	Vector<uint8_t> empty;
	empty.resize_initialized(sizeof(MathdotGasParams));
	params = rd->uniform_buffer_create(sizeof(MathdotGasParams), empty);
	const Vector3i groups = (p_grid + Vector3i(7, 7, 7)) / 8;
	empty.clear();
	empty.resize_initialized(16 * (1 + groups.x * groups.y * groups.z));
	sums = rd->storage_buffer_create(empty.size(), empty);

	const int wide = RD::DATA_FORMAT_R16G16B16A16_SFLOAT;
	const int narrow = RD::DATA_FORMAT_R16_SFLOAT;
	for (int i = 0; i < 2; i++) {
		speed[i] = _make_texture(wide, p_grid);
		gas[i] = _make_texture(wide, p_grid);
		pressure[i] = _make_texture(narrow, p_grid);
	}
	once = _make_texture(wide, p_grid);
	curl = _make_texture(wide, p_grid);
	spread = _make_texture(narrow, p_grid);
	const Vector3i half = (p_grid + Vector3i(1, 1, 1)) / 2;
	plus = _make_texture(wide, half);
	minus = _make_texture(wide, half);
	sparks = _make_texture(RD::DATA_FORMAT_R32G32B32A32_SFLOAT, Vector3i(MAX(p_sparks, 1), 2, 0));

	// Without walls this map is never read, but the steps still want one.
	solid = _make_texture(wide, p_walls ? p_grid : Vector3i(1, 1, 1));
	if (p_walls) {
		walls = rd->storage_buffer_create(MathdotFireWalls::BYTES);
	}
	if (p_air) {
		air[0] = _make_texture(narrow, half);
		air[1] = _make_texture(narrow, half);
	}

	enum Look {
		EDGE,
		BORDER,
		REPEAT,
		IMAGE,
		BUFFER,
	};
	auto make_set = [&](int p_pass, const Vector<Pair<Look, RID>> &p_things) {
		Vector<RD::Uniform> u;
		u.push_back(RD::Uniform(RD::UNIFORM_TYPE_UNIFORM_BUFFER, 0, params));
		int binding = 1;
		for (const Pair<Look, RID> &thing : p_things) {
			switch (thing.first) {
				case EDGE:
					u.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, binding, Vector<RID>({ shared->clamp_sampler, thing.second })));
					break;
				case BORDER:
					u.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, binding, Vector<RID>({ shared->border_sampler, thing.second })));
					break;
				case REPEAT:
					u.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, binding, Vector<RID>({ shared->repeat_sampler, thing.second })));
					break;
				case IMAGE:
					u.push_back(RD::Uniform(RD::UNIFORM_TYPE_IMAGE, binding, thing.second));
					break;
				case BUFFER:
					u.push_back(RD::Uniform(RD::UNIFORM_TYPE_STORAGE_BUFFER, binding, thing.second));
					break;
			}
			binding++;
		}
		if (_asks_for_walls(p_pass)) {
			u.push_back(RD::Uniform(RD::UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, 8, Vector<RID>({ shared->clamp_sampler, solid })));
		}
		return rd->uniform_set_create(u, shared->shaders[p_pass], 0);
	};
	// One step goes: speed 0 -> 1 -> 0, gas 1 (seen) -> 0 (copy) -> once -> 1.
	sets[PASS_CURL] = make_set(PASS_CURL, { { EDGE, speed[0] }, { IMAGE, curl } });
	sets[PASS_MOVE] = make_set(PASS_MOVE, { { EDGE, speed[0] }, { BORDER, gas[0] }, { EDGE, curl }, { REPEAT, shared->noise }, { IMAGE, speed[1] } });
	sets[PASS_SPREAD] = make_set(PASS_SPREAD, { { EDGE, speed[1] }, { BORDER, gas[0] }, { IMAGE, spread } });
	sets[PASS_PRESSURE] = make_set(PASS_PRESSURE, { { EDGE, spread }, { EDGE, pressure[0] }, { IMAGE, pressure[1] } });
	pressure_back = make_set(PASS_PRESSURE, { { EDGE, spread }, { EDGE, pressure[1] }, { IMAGE, pressure[0] } });
	sets[PASS_SETTLE] = make_set(PASS_SETTLE, { { EDGE, speed[1] }, { EDGE, pressure[0] }, { IMAGE, speed[0] } });
	sets[PASS_CARRY_A] = make_set(PASS_CARRY_A, { { EDGE, speed[0] }, { BORDER, gas[0] }, { IMAGE, once } });
	sets[PASS_CARRY_B] = make_set(PASS_CARRY_B, { { EDGE, speed[0] }, { BORDER, gas[0] }, { BORDER, once }, { IMAGE, gas[1] } });
	sets[PASS_LIGHT] = make_set(PASS_LIGHT, { { BORDER, gas[1] }, { IMAGE, plus }, { IMAGE, minus } });
	sets[PASS_MEASURE] = make_set(PASS_MEASURE, { { BORDER, gas[1] }, { BUFFER, sums } });
	sets[PASS_TOTAL] = make_set(PASS_TOTAL, { { BUFFER, sums } });
	sets[PASS_SPARKS] = make_set(PASS_SPARKS, { { EDGE, speed[0] }, { IMAGE, sparks } });
	if (p_walls) {
		sets[PASS_SOLID] = make_set(PASS_SOLID, { { BUFFER, walls }, { IMAGE, solid } });
	}
	if (p_air) {
		sets[PASS_AIR] = make_set(PASS_AIR, { { EDGE, speed[0] }, { BORDER, gas[1] }, { BORDER, air[0] }, { IMAGE, air[1] } });
	}

	RenderingServer *rs = RenderingServer::get_singleton();
	server_gas = rs->texture_rd_create(gas[1]);
	server_speed = rs->texture_rd_create(speed[0]);
	server_plus = rs->texture_rd_create(plus);
	server_minus = rs->texture_rd_create(minus);
	server_sparks = rs->texture_rd_create(sparks);
	if (p_air) {
		server_air = rs->texture_rd_create(air[1]);
	}
	ready = true;
}

void MathdotFireGas::_attach(const TypedArray<RID> &p_materials) {
	if (!ready) {
		return;
	}
	RenderingServer *rs = RenderingServer::get_singleton();
	for (int i = 0; i < p_materials.size(); i++) {
		const RID material = p_materials[i];
		rs->material_set_param(material, "gas_map", server_gas);
		rs->material_set_param(material, "speed_map", server_speed);
		rs->material_set_param(material, "plus_map", server_plus);
		rs->material_set_param(material, "minus_map", server_minus);
		rs->material_set_param(material, "spark_map", server_sparks);
		if (server_air.is_valid()) {
			rs->material_set_param(material, "air_map", server_air);
		}
		rs->material_set_param(material, "detail_noise", shared->server_noise);
	}
}

void MathdotFireGas::_step(const PackedByteArray &p_params, int p_pressure_rounds, const PackedByteArray &p_walls) {
	if (!ready) {
		return;
	}
	RenderingDevice *rd = RenderingDevice::get_singleton();
	const MathdotGasParams *numbers = (const MathdotGasParams *)p_params.ptr();
	const Vector3i size(numbers->grid[0], numbers->grid[1], numbers->grid[2]);
	const Vector3i groups = (size + Vector3i(3, 3, 3)) / 4;
	rd->draw_command_begin_label("Mathdot fire");
	rd->buffer_update(params, 0, p_params.size(), p_params.ptr());
	rd->texture_copy(gas[1], gas[0], Vector3(), Vector3(), Vector3(size), 0, 0, 0, 0);

	// Images change from written to read between the passes, so each gets its own list.
	auto run = [&](int p_pass, RID p_set, const Vector3i &p_groups) {
		RD::ComputeListID list = rd->compute_list_begin();
		rd->compute_list_bind_compute_pipeline(list, shared->pipelines[p_pass]);
		rd->compute_list_bind_uniform_set(list, p_set, 0);
		rd->compute_list_dispatch(list, p_groups.x, p_groups.y, p_groups.z);
		rd->compute_list_end();
	};
	if (walls.is_valid() && !p_walls.is_empty()) {
		rd->buffer_update(walls, 0, p_walls.size(), p_walls.ptr());
		run(PASS_SOLID, sets[PASS_SOLID], groups);
	}
	run(PASS_CURL, sets[PASS_CURL], groups);
	run(PASS_MOVE, sets[PASS_MOVE], groups);
	run(PASS_SPREAD, sets[PASS_SPREAD], groups);
	for (int i = 0; i < p_pressure_rounds; i++) {
		run(PASS_PRESSURE, sets[PASS_PRESSURE], groups);
		run(PASS_PRESSURE, pressure_back, groups);
	}
	run(PASS_SETTLE, sets[PASS_SETTLE], groups);
	run(PASS_CARRY_A, sets[PASS_CARRY_A], groups);
	run(PASS_CARRY_B, sets[PASS_CARRY_B], groups);
	const Vector3i half = (size + Vector3i(1, 1, 1)) / 2;
	run(PASS_LIGHT, sets[PASS_LIGHT], (half + Vector3i(3, 3, 3)) / 4);
	run(PASS_MEASURE, sets[PASS_MEASURE], (size + Vector3i(7, 7, 7)) / 8);
	run(PASS_TOTAL, sets[PASS_TOTAL], Vector3i(1, 1, 1));
	if (spark_count > 0) {
		run(PASS_SPARKS, sets[PASS_SPARKS], Vector3i((spark_count + 15) / 16, 1, 1));
	}
	if (air[0].is_valid()) {
		rd->texture_copy(air[1], air[0], Vector3(), Vector3(), Vector3(half), 0, 0, 0, 0);
		run(PASS_AIR, sets[PASS_AIR], (half + Vector3i(3, 3, 3)) / 4);
	}
	rd->draw_command_end_label();
	if (!answer->waiting) {
		answer->waiting = true;
		rd->buffer_get_data_async(sums, callable_mp_static(&MathdotFireAnswer::take).bind(Ref<RefCounted>(answer)), 0, 16);
	}
}

void MathdotFireGas::_start_static(const Ref<RefCounted> &p_gas, const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air) {
	static_cast<MathdotFireGas *>(p_gas.ptr())->_start(p_grid, p_sparks, p_walls, p_air);
}

void MathdotFireGas::_attach_static(const Ref<RefCounted> &p_gas, const TypedArray<RID> &p_materials) {
	static_cast<MathdotFireGas *>(p_gas.ptr())->_attach(p_materials);
}

void MathdotFireGas::_step_static(const Ref<RefCounted> &p_gas, const PackedByteArray &p_params, int p_pressure_rounds, const PackedByteArray &p_walls) {
	static_cast<MathdotFireGas *>(p_gas.ptr())->_step(p_params, p_pressure_rounds, p_walls);
}

void MathdotFireGas::_free_static(const TypedArray<RID> &p_device, const TypedArray<RID> &p_server, bool p_counted) {
	RenderingServer *rs = RenderingServer::get_singleton();
	RenderingDevice *rd = RenderingDevice::get_singleton();
	for (int i = 0; i < p_server.size(); i++) {
		rs->free_rid(p_server[i]);
	}
	if (rd == nullptr) {
		return;
	}
	for (int i = 0; i < p_device.size(); i++) {
		const RID rid = p_device[i];
		if (rid.is_valid()) {
			rd->free_rid(rid);
		}
	}
	if (p_counted && --shared->users == 0) {
		rs->free_rid(shared->server_noise);
		rd->free_rid(shared->noise);
		rd->free_rid(shared->border_sampler);
		rd->free_rid(shared->clamp_sampler);
		rd->free_rid(shared->repeat_sampler);
		for (const RID &shader : shared->shaders) {
			rd->free_rid(shader); // Takes its pipeline along.
		}
		memdelete(shared);
		shared = nullptr;
	}
}

#endif // RD_ENABLED

void MathdotFireGas::start(const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air) {
	grid = p_grid;
	walls_wanted = p_walls;
	air_wanted = p_air;
#ifdef RD_ENABLED
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotFireGas::_start_static).bind(Ref<RefCounted>(this), p_grid, p_sparks, p_walls, p_air));
#endif
}

void MathdotFireGas::attach(const TypedArray<RID> &p_materials) {
#ifdef RD_ENABLED
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotFireGas::_attach_static).bind(Ref<RefCounted>(this), p_materials));
#endif
}

void MathdotFireGas::step(const MathdotGasParams &p_params, int p_pressure_rounds, const PackedByteArray &p_walls) {
#ifdef RD_ENABLED
	PackedByteArray bytes;
	bytes.resize(sizeof(MathdotGasParams));
	memcpy(bytes.ptrw(), &p_params, sizeof(MathdotGasParams));
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotFireGas::_step_static).bind(Ref<RefCounted>(this), bytes, p_pressure_rounds, p_walls));
#endif
}

MathdotFireGas::~MathdotFireGas() {
#ifdef RD_ENABLED
	if (RenderingServer::get_singleton() == nullptr || !counted) {
		return;
	}
	// Freeing a texture also frees the sets made from it.
	TypedArray<RID> device;
	for (const RID &rid : { params, sums, speed[0], speed[1], gas[0], gas[1], once, curl, spread, pressure[0], pressure[1], plus, minus, sparks, walls, solid, air[0], air[1] }) {
		device.push_back(rid);
	}
	TypedArray<RID> server;
	for (const RID &rid : { server_gas, server_speed, server_plus, server_minus, server_sparks, server_air }) {
		if (rid.is_valid()) {
			server.push_back(rid);
		}
	}
	RenderingServer::get_singleton()->call_on_render_thread(callable_mp_static(&MathdotFireGas::_free_static).bind(device, server, counted));
#endif
}
