/**************************************************************************/
/*  fire_gas.h                                                            */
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

#include "core/math/vector4.h"
#include "core/object/ref_counted.h"
#include "core/os/mutex.h"
#include "core/variant/typed_array.h"

#ifdef RD_ENABLED
#include "servers/rendering/rendering_device.h"
#endif

// The numbers that all steps read. The layout is the one in fire_common.glsl.
struct MathdotGasParams {
	static constexpr int MAX_STIRS = 8;
	float box_min[4];
	float box_size[4];
	int32_t grid[4];
	float up[4];
	float shift[4];
	float wind[4];
	float forces[4];
	float flow[4];
	float burn[4];
	float yields[4];
	float source[4];
	float source_at[4];
	float source_push[4];
	float source_rate[4];
	float sparks[4];
	int32_t counts[4];
	float stir_at[MAX_STIRS][4];
	float stir_push[MAX_STIRS][4];
};

// What came back from the graphics card. It has a life of its own, because an answer
// can still be on its way when the gas is gone.
class MathdotFireAnswer : public RefCounted {
	GDSOFTCLASS(MathdotFireAnswer, RefCounted);

public:
	Mutex mutex;
	Vector4 flames;
	bool measured = false;
	bool waiting = false; // Only touched by the rendering thread.

	static void take(const PackedByteArray &p_data, const Ref<RefCounted> &p_answer);
};

// A box of moving gas on the graphics card: speed, heat, smoke, fuel and tone in every cell.
class MathdotFireGas : public RefCounted {
	GDSOFTCLASS(MathdotFireGas, RefCounted);

public:
	static constexpr int NOISE_SIZE = 32;

	void start(const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air);
	// Hands the gas to materials: a volume, its shadow or sparks.
	void attach(const TypedArray<RID> &p_materials);
	// Walls are only sent when they changed.
	void step(const MathdotGasParams &p_params, int p_pressure_rounds, const PackedByteArray &p_walls);

	// Middle of the flames in the box's own space, and how much flame there is in cubic meters.
	// A few pictures old.
	Vector4 get_flames() const;
	bool has_flames() const;

	Vector3i get_grid() const { return grid; }
	bool has_walls() const { return walls_wanted; }
	bool has_air() const { return air_wanted; }
	uint64_t last_frame = 0; // For gas that several nodes share.
	double time = 0.0;
	double waiting = 0.0;
	bool warm = false;

	MathdotFireGas();
	~MathdotFireGas();

private:
	Vector3i grid;
	bool walls_wanted = false;
	bool air_wanted = false;
	Ref<MathdotFireAnswer> answer;

#ifdef RD_ENABLED
	enum Pass {
		PASS_SOLID,
		PASS_CURL,
		PASS_MOVE,
		PASS_SPREAD,
		PASS_PRESSURE,
		PASS_SETTLE,
		PASS_CARRY_A,
		PASS_CARRY_B,
		PASS_LIGHT,
		PASS_MEASURE,
		PASS_TOTAL,
		PASS_SPARKS,
		PASS_AIR,
		PASS_MAX,
	};

	struct Pipelines {
		RID shaders[PASS_MAX];
		RID pipelines[PASS_MAX];
		RID border_sampler;
		RID clamp_sampler;
		RID repeat_sampler;
		RID noise;
		RID server_noise;
		int users = 0;
		bool ok = false;
	};
	static Pipelines *shared; // Only touched by the rendering thread.

	RID params;
	RID sums;
	RID speed[2];
	RID gas[2];
	RID once;
	RID curl;
	RID spread;
	RID pressure[2];
	RID plus;
	RID minus;
	RID sparks;
	RID walls;
	RID solid;
	RID air[2];
	RID sets[PASS_MAX];
	RID pressure_back;
	RID server_gas;
	RID server_speed;
	RID server_plus;
	RID server_minus;
	RID server_sparks;
	RID server_air;
	int spark_count = 0;
	bool ready = false;
	bool counted = false;

	static bool _asks_for_walls(int p_pass);
	static bool _start_shared();
	static PackedByteArray _make_noise();
	RID _make_texture(int p_format, const Vector3i &p_size);
	void _start(const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air);
	void _attach(const TypedArray<RID> &p_materials);
	void _step(const PackedByteArray &p_params, int p_pressure_rounds, const PackedByteArray &p_walls);

	static void _start_static(const Ref<RefCounted> &p_gas, const Vector3i &p_grid, int p_sparks, bool p_walls, bool p_air);
	static void _attach_static(const Ref<RefCounted> &p_gas, const TypedArray<RID> &p_materials);
	static void _step_static(const Ref<RefCounted> &p_gas, const PackedByteArray &p_params, int p_pressure_rounds, const PackedByteArray &p_walls);
	static void _free_static(const TypedArray<RID> &p_device, const TypedArray<RID> &p_server, bool p_counted);
#endif
};
