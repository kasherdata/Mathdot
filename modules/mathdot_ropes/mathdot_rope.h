// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "rope_core.h"
#include "core/object/worker_thread_pool.h"

class MathdotRope3D : public Node3D {
	GDCLASS(MathdotRope3D, Node3D);
	mathdot_ropes::Rope solver;
	bool automatic=true;
	struct Work { mathdot_ropes::Rope result; double dt=0; int steps=0; } work;
	struct Command { int kind=0; mathdot_ropes::V a,b; };
	std::array<Command,64> commands{};
	int command_count=0;
	WorkerThreadPool::TaskID task=WorkerThreadPool::INVALID_TASK_ID;
	double pending_seconds=0;
	static void run_worker(void *data);
	void pump(double dt);
	void consume();
	bool queue_command(int kind,mathdot_ropes::V a,mathdot_ropes::V b);
	bool has_task() const {return task!=WorkerThreadPool::INVALID_TASK_ID;}
	void update_processing();
protected:
	static void _bind_methods();
	void _notification(int p_what);
public:
	~MathdotRope3D();
	bool is_worker_pending() const {return has_task();}
	bool configure(Vector3 a,Vector3 b,bool both,double length,int segments=16);
	bool set_anchor_positions(Vector3 a,Vector3 b);
	bool set_wind(Vector3 acceleration);
	bool apply_impulse(Vector3 point,Vector3 velocity);
	int advance(double seconds);
	void set_automatic(bool value);
	bool is_automatic() const {return automatic;}
	bool is_sleeping() const {return solver.asleep&&!has_task();}
	bool is_overstretched() const {return solver.overstretched;}
	uint64_t get_ticks() const {return solver.ticks;}
	double get_current_length() const {return solver.total();}
	PackedVector3Array get_points() const;
	Dictionary tube_arrays(int sides,double radius,double twist) const;
};
