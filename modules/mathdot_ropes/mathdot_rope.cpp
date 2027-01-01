// SPDX-License-Identifier: MIT
#include "mathdot_rope.h"
#include "core/object/class_db.h"
#include "scene/resources/mesh.h"
using namespace mathdot_ropes;
static V rv(Vector3 v){return {v.x,v.y,v.z};}
static Vector3 gv(V v){return Vector3(v.x,v.y,v.z);}
void MathdotRope3D::_bind_methods(){
	ClassDB::bind_method(D_METHOD("configure","start","end","both","length","segments"),&MathdotRope3D::configure,DEFVAL(16));
	ClassDB::bind_method(D_METHOD("set_anchor_positions","start","end"),&MathdotRope3D::set_anchor_positions);
	ClassDB::bind_method(D_METHOD("set_wind","acceleration"),&MathdotRope3D::set_wind);
	ClassDB::bind_method(D_METHOD("apply_impulse","point","velocity"),&MathdotRope3D::apply_impulse);
	ClassDB::bind_method(D_METHOD("advance","seconds"),&MathdotRope3D::advance);
	ClassDB::bind_method(D_METHOD("set_automatic","value"),&MathdotRope3D::set_automatic);
	ClassDB::bind_method(D_METHOD("is_automatic"),&MathdotRope3D::is_automatic);
	ClassDB::bind_method(D_METHOD("is_worker_pending"),&MathdotRope3D::is_worker_pending);
	ClassDB::bind_method(D_METHOD("is_sleeping"),&MathdotRope3D::is_sleeping);
	ClassDB::bind_method(D_METHOD("is_overstretched"),&MathdotRope3D::is_overstretched);
	ClassDB::bind_method(D_METHOD("get_ticks"),&MathdotRope3D::get_ticks);
	ClassDB::bind_method(D_METHOD("get_current_length"),&MathdotRope3D::get_current_length);
	ClassDB::bind_method(D_METHOD("get_points"),&MathdotRope3D::get_points);
	ClassDB::bind_method(D_METHOD("tube_arrays","sides","radius","twist"),&MathdotRope3D::tube_arrays);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"automatic"),"set_automatic","is_automatic");
	ADD_SIGNAL(MethodInfo("points_changed"));
}
void MathdotRope3D::update_processing(){if(is_inside_tree())set_physics_process(has_task()||(automatic&&solver.configured&&!solver.asleep));}
MathdotRope3D::~MathdotRope3D(){
	// Teardown only: retain task storage until pool is finished. No scene objects
	// are touched by the worker. Physics ticks never wait on an unfinished task.
	if(has_task())WorkerThreadPool::get_singleton()->wait_for_task_completion(task);
}
void MathdotRope3D::run_worker(void *data){
	Work *w=static_cast<Work *>(data);w->steps=w->result.advance(w->dt);
}
bool MathdotRope3D::queue_command(int kind,V a,V b){
	if(command_count>=int(commands.size()))return false;
	commands[command_count++]={kind,a,b};return true;
}
void MathdotRope3D::consume(){
	WorkerThreadPool::get_singleton()->wait_for_task_completion(task);
	task=WorkerThreadPool::INVALID_TASK_ID;
	solver=work.result;
	// Commands arriving while the immutable snapshot ran are replayed in
	// arrival order; no moving-anchor result is discarded every frame.
	for(int i=0;i<command_count;i++){
		const Command &c=commands[i];
		if(c.kind==0)solver.anchors(c.a,c.b);
		else if(c.kind==1)solver.set_wind(c.a);
		else solver.impulse(c.a,c.b);
	}
	command_count=0;
	emit_signal(SNAME("points_changed"));
}
void MathdotRope3D::pump(double dt){
	WorkerThreadPool *pool=WorkerThreadPool::get_singleton();
	if(automatic)pending_seconds=std::min(.1,pending_seconds+dt);
	if(has_task()){
		if(!pool->is_task_completed(task))return;
		consume();
	}
	if(automatic&&solver.configured&&!solver.asleep&&pending_seconds>0){
		work.result=solver;work.dt=pending_seconds;work.steps=0;pending_seconds=0;
		task=pool->add_native_task(&MathdotRope3D::run_worker,&work,false,"Mathdot rope physics");
	}
	if(solver.asleep||!automatic)pending_seconds=0;
	update_processing();
}
void MathdotRope3D::_notification(int p_what){
	if(p_what==NOTIFICATION_READY)update_processing();
	if(p_what==NOTIFICATION_PHYSICS_PROCESS)pump(get_physics_process_delta_time());
}
bool MathdotRope3D::configure(Vector3 a,Vector3 b,bool both,double length,int segments){
	if(has_task()||!solver.reset(rv(a),rv(b),both,length,segments))return false;
	update_processing();emit_signal(SNAME("points_changed"));return true;
}
bool MathdotRope3D::set_anchor_positions(Vector3 a,Vector3 b){
	if(!solver.configured||!a.is_finite()||!b.is_finite())return false;
	if(has_task())return queue_command(0,rv(a),rv(b));
	if(!solver.anchors(rv(a),rv(b)))return false;
	update_processing();return true;
}
bool MathdotRope3D::set_wind(Vector3 v){
	if(!v.is_finite()||rv(v).norm()>100)return false;
	if(has_task())return queue_command(1,rv(v),{});
	if(!solver.set_wind(rv(v)))return false;
	update_processing();return true;
}
bool MathdotRope3D::apply_impulse(Vector3 p,Vector3 v){
	if(!solver.configured||!p.is_finite()||!v.is_finite()||rv(v).norm()>100)return false;
	if(has_task())return queue_command(2,rv(p),rv(v));
	if(!solver.impulse(rv(p),rv(v)))return false;
	update_processing();return true;
}
int MathdotRope3D::advance(double seconds){
	// Intended for manual mode and deterministic tests. Explicit busy state
	// prevents mutating a live worker snapshot.
	if(has_task())return -1;
	int count=solver.advance(seconds);update_processing();if(count)emit_signal(SNAME("points_changed"));return count;
}
void MathdotRope3D::set_automatic(bool value){automatic=value;update_processing();}
PackedVector3Array MathdotRope3D::get_points() const {
	PackedVector3Array points;if(!solver.configured)return points;
	points.resize(solver.n+1);for(int i=0;i<=solver.n;i++)points.set(i,gv(solver.x[i]));return points;
}
Dictionary MathdotRope3D::tube_arrays(int sides,double radius,double twist) const {
	Dictionary out;
	if(!solver.configured||sides<3||sides>16||!std::isfinite(radius)||radius<=0||radius>1||!std::isfinite(twist))return out;
	PackedVector3Array verts,normals;PackedVector2Array uv;PackedInt32Array indices;
	const int stride=sides+1;
	Vector3 frame=Vector3(1,0,0),prev_t;
	for(int i=0;i<=solver.n;i++){
		Vector3 center=gv(solver.x[i]);
		Vector3 t=(gv(solver.x[std::min(i+1,solver.n)])-gv(solver.x[std::max(i-1,0)])).normalized();
		if(t.length_squared()<1e-8)t=i?prev_t:Vector3(0,-1,0);
		if(i){Vector3 axis=prev_t.cross(t);double l=axis.length();if(l>1e-6)frame=frame.rotated(axis/l,Math::atan2(l,double(prev_t.dot(t))));}
		frame=(frame-t*frame.dot(t)).normalized();
		if(frame.length_squared()<1e-8)frame=t.cross(Math::abs(t.x)<.9?Vector3(1,0,0):Vector3(0,1,0)).normalized();
		Vector3 other=t.cross(frame).normalized();prev_t=t;
		for(int j=0;j<=sides;j++){
			double theta=2*std::acos(-1.0)*j/sides+twist*double(i)/solver.n;
			Vector3 normal=frame*Math::cos(theta)+other*Math::sin(theta);
			verts.push_back(center+normal*radius);normals.push_back(normal);uv.push_back(Vector2(double(j)/sides,double(i)/solver.n));
			if(i<solver.n&&j<sides){
				int k=i*stride+j;indices.push_back(k);indices.push_back(k+stride);indices.push_back(k+1);indices.push_back(k+1);indices.push_back(k+stride);indices.push_back(k+stride+1);
			}
		}
	}
	Array arrays;arrays.resize(Mesh::ARRAY_MAX);arrays[Mesh::ARRAY_VERTEX]=verts;arrays[Mesh::ARRAY_NORMAL]=normals;arrays[Mesh::ARRAY_TEX_UV]=uv;arrays[Mesh::ARRAY_INDEX]=indices;
	out["arrays"]=arrays;return out;
}
