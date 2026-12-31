/**************************************************************************/
/*  fork_jolt_world.h                                                     */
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

#include "core/config/project_settings.h"
#include "core/os/os.h"
#include "modules/jolt_physics/jolt_project_settings.h"
#include "servers/physics_3d/physics_server_3d.h"
#include "servers/physics_3d/physics_server_3d_manager.h"

namespace ForkJoltWorld {

// Jolt's servers share a list of finished jobs, so all tests use a single one.
struct Server {
	PhysicsServer3D *server = nullptr;

	Server() {
		server = PhysicsServer3DManager::get_singleton()->new_server(PhysicsServer3DManager::JOLT_PHYSICS_NAME);
		server->init();
	}

	~Server() {
		// Finished jobs are only cleaned up after the step of an active space. An empty one starts no new jobs.
		RID empty_space = server->space_create();
		server->space_set_active(empty_space, true);
		OS::get_singleton()->delay_usec(20000);
		server->step(0.01);
		server->free_rid(empty_space);
		server->finish();
		memdelete(server);
	}
};

// A space of its own. Every body is a ball of 2 kg with a radius of 0.5 m.
struct World {
	const String setting;
	const Variant previous = ProjectSettings::get_singleton()->get_setting(setting);
	PhysicsServer3D *server = nullptr;
	RID space;
	RID shape;
	LocalVector<RID> rids;
	int step_count = 0;
	static constexpr double MASS = 2.0;
	static constexpr double STEP = 1.0 / 60.0;

	World(const Server &p_server, const String &p_setting, bool p_enabled, real_t p_gravity = 0.0) :
			setting(p_setting) {
		server = p_server.server;
		ProjectSettings::get_singleton()->set_setting(setting, p_enabled);
		JoltProjectSettings::read_settings();
		space = server->space_create();
		server->space_set_active(space, true);
		server->area_set_param(space, PS3DE::AREA_PARAM_GRAVITY, p_gravity);
		server->area_set_param(space, PS3DE::AREA_PARAM_GRAVITY_VECTOR, Vector3(0, -1, 0));
		shape = server->sphere_shape_create();
		server->shape_set_data(shape, 0.5);
	}

	RID add_body(const Transform3D &p_transform) {
		RID body = server->body_create();
		server->body_set_mode(body, PS3DE::BODY_MODE_RIGID);
		server->body_add_shape(body, shape);
		server->body_set_collision_layer(body, 0);
		server->body_set_collision_mask(body, 0);
		server->body_set_param(body, PS3DE::BODY_PARAM_MASS, MASS);
		server->body_set_param(body, PS3DE::BODY_PARAM_LINEAR_DAMP_MODE, PS3DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP_MODE, PS3DE::BODY_DAMP_MODE_REPLACE);
		server->body_set_param(body, PS3DE::BODY_PARAM_LINEAR_DAMP, 0.0);
		server->body_set_param(body, PS3DE::BODY_PARAM_ANGULAR_DAMP, 0.0);
		server->body_set_state(body, PS3DE::BODY_STATE_TRANSFORM, p_transform);
		server->body_set_state(body, PS3DE::BODY_STATE_CAN_SLEEP, false);
		server->body_set_space(body, space);
		rids.push_back(body);
		return body;
	}

	Transform3D get_transform(RID p_body) const { return server->body_get_state(p_body, PS3DE::BODY_STATE_TRANSFORM); }
	double get_y(RID p_body) const { return get_transform(p_body).origin.y; }
	double get_angle(RID p_body) const { return get_transform(p_body).basis.get_euler().y; }

	void step(double p_step = STEP) {
		server->sync();
		server->flush_queries();
		server->end_sync();
		server->step(p_step);
		// Without the pauses of a game, Jolt's unfinished tasks pile up until its job system runs out of room.
		if (++step_count % 8 == 0) {
			OS::get_singleton()->delay_usec(500);
		}
	}

	~World() {
		for (int i = (int)rids.size() - 1; i >= 0; i--) {
			server->free_rid(rids[i]);
		}
		server->free_rid(shape);
		server->free_rid(space);
		ProjectSettings::get_singleton()->set_setting(setting, previous);
		JoltProjectSettings::read_settings();
	}
};

} // namespace ForkJoltWorld
