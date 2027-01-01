// SPDX-License-Identifier: MIT
#include "conversation_director.h"
#include "core/object/class_db.h"
#include "scene/main/viewport.h"
#include "scene/resources/3d/world_3d.h"
#include "servers/physics_3d/direct_states/physics_direct_space_state_3d.h"
void MathdotConversationDirector3D::_bind_methods(){
#define RW(n) ClassDB::bind_method(D_METHOD("set_" #n,"value"),&MathdotConversationDirector3D::set_##n);ClassDB::bind_method(D_METHOD("get_" #n),&MathdotConversationDirector3D::get_##n)
	RW(head_paths);RW(source_direction);RW(light_tint);RW(fill_energy);RW(fade_seconds);RW(collision_mask);RW(positive_z);RW(manual);RW(depth_of_field);
#undef RW
	ADD_PROPERTY(PropertyInfo(Variant::ARRAY,"head_paths",PROPERTY_HINT_ARRAY_TYPE,"NodePath"),"set_head_paths","get_head_paths");
	ADD_PROPERTY(PropertyInfo(Variant::VECTOR3,"source_direction"),"set_source_direction","get_source_direction");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR,"light_tint",PROPERTY_HINT_COLOR_NO_ALPHA),"set_light_tint","get_light_tint");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"fill_energy",PROPERTY_HINT_RANGE,"0,2,.01"),"set_fill_energy","get_fill_energy");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"fade_seconds",PROPERTY_HINT_RANGE,".2,3,.01"),"set_fade_seconds","get_fade_seconds");
	ADD_PROPERTY(PropertyInfo(Variant::INT,"collision_mask",PROPERTY_HINT_LAYERS_3D_PHYSICS),"set_collision_mask","get_collision_mask");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"positive_z"),"set_positive_z","get_positive_z");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"manual"),"set_manual","get_manual");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"depth_of_field"),"set_depth_of_field","get_depth_of_field");
	ClassDB::bind_method(D_METHOD("begin"),&MathdotConversationDirector3D::begin);
	ClassDB::bind_method(D_METHOD("set_speaker","index","tension"),&MathdotConversationDirector3D::set_speaker,DEFVAL(0.0));
	ClassDB::bind_method(D_METHOD("advance_seconds","delta"),&MathdotConversationDirector3D::advance_seconds);
	ClassDB::bind_method(D_METHOD("end"),&MathdotConversationDirector3D::end);
	ClassDB::bind_method(D_METHOD("set_fixed_shot","transform","fov"),&MathdotConversationDirector3D::set_fixed_shot,DEFVAL(40.0));
	ClassDB::bind_method(D_METHOD("clear_fixed_shot"),&MathdotConversationDirector3D::clear_fixed_shot);
	ClassDB::bind_method(D_METHOD("is_active"),&MathdotConversationDirector3D::is_active);
	ClassDB::bind_method(D_METHOD("get_camera"),&MathdotConversationDirector3D::get_camera);
	ClassDB::bind_method(D_METHOD("get_shot_style"),&MathdotConversationDirector3D::get_shot_style);
	ClassDB::bind_method(D_METHOD("get_visible_fraction"),&MathdotConversationDirector3D::get_visible_fraction);
	ClassDB::bind_method(D_METHOD("get_line_side"),&MathdotConversationDirector3D::get_line_side);
}
void MathdotConversationDirector3D::_notification(int what){
	if(what==NOTIFICATION_READY)set_physics_process(false);
	else if(what==NOTIFICATION_PHYSICS_PROCESS&&active&&!manual)advance_seconds(get_physics_process_delta_time());
	else if(what==NOTIFICATION_EXIT_TREE){active=false;set_physics_process(false);}
}
Node3D *MathdotConversationDirector3D::head(int i)const{
	return i>=0&&i<count?Object::cast_to<Node3D>(ObjectDB::get_instance(heads[i])):nullptr;
}
bool MathdotConversationDirector3D::begin(){
	if(!is_inside_tree()||active||head_paths.size()<2||head_paths.size()>5)return false;
	count=head_paths.size();
	for(int i=0;i<count;i++){
		Node3D *n=Object::cast_to<Node3D>(get_node_or_null(head_paths[i]));
		if(!n)return false;
		for(int j=0;j<i;j++)if(heads[j]==n->get_instance_id())return false;
		heads[i]=n->get_instance_id();
	}
	axis=head(1)->get_global_position()-head(0)->get_global_position();axis.y=0;
	if(axis.length_squared()<.04)return false;
	axis.normalize();side=axis.cross(Vector3(0,1,0)).normalized();
	midpoint=(head(0)->get_global_position()+head(1)->get_global_position())*.5;
	if(Camera3D *prior=get_viewport()->get_camera_3d()){old_camera=prior->get_instance_id();if((prior->get_global_position()-midpoint).dot(side)<0)side=-side;}
	else old_camera=ObjectID();
	if(!camera){camera=memnew(Camera3D);add_child(camera,false,INTERNAL_MODE_BACK);camera->set_as_top_level(true);}
	attributes.instantiate();camera->set_attributes(attributes);
	for(int i=0;i<count;i++){
		if(!lamps[i]){lamps[i]=memnew(OmniLight3D);add_child(lamps[i],false,INTERNAL_MODE_BACK);lamps[i]->set_as_top_level(true);}
		lamps[i]->set_param(Light3D::PARAM_RANGE,2.4);lamps[i]->set_param(Light3D::PARAM_SIZE,.35);
		lamps[i]->set_param(Light3D::PARAM_ENERGY,0);lamps[i]->set_param(Light3D::PARAM_INDIRECT_ENERGY,0);
		lamps[i]->set_param(Light3D::PARAM_SPECULAR,.65);lamps[i]->set_shadow(false);lamps[i]->hide();
	}
	active=true;closing=false;fade_level=0;elapsed=0;shot_clock=0;speaker=0;tension=0;has_shot=false;override_on=false;last_visibility=0;
	set_speaker(0,0);set_physics_process(!manual);return true;
}
bool MathdotConversationDirector3D::set_speaker(int i,float stress){
	if(!active||closing||i<0||i>=count||!Math::is_finite(stress))return false;
	speaker=i;tension=CLAMP(stress,0,1);if(!override_on){last_visibility=0;index=0;best=Shot();selection=true;}return true;
}
MathdotConversationDirector3D::Shot MathdotConversationDirector3D::candidate(int i)const{
	Shot s;Vector3 a=head(speaker)->get_global_position(),center;int listener=(speaker==0?1:0);
	float dist=1e10;Vector3 facing=head(speaker)->get_global_basis().get_column(2).normalized()*(positive_z?1:-1);
	for(int j=0;j<count;j++){Vector3 p=head(j)->get_global_position();center+=p;if(j!=speaker){float cost=a.distance_squared_to(p)/(0.08f+MAX(0.0f,float(facing.dot((p-a).normalized()))));if(cost<dist){dist=cost;listener=j;}}}
	center/=count;Vector3 b=head(listener)->get_global_position(),towards=b-a;towards.y=0;
	if(towards.length_squared()<.01)towards=axis;else towards.normalize();
	Vector3 sideways=side;float span=1;
	for(int j=0;j<count;j++)span=MAX(span,head(j)->get_global_position().distance_to(center)*2);
	int type=i%4;float extra=i/4*.55;
	s.style=type;
	if(type==0){s.pos=center+sideways*(MAX(3.4f,span*1.7f)+extra)+Vector3(0,.35,0);s.target=center-Vector3(0,.43,0);s.fov=46;}
	else if(type==1){s.target=(a+b)*.5-Vector3(0,.28,0);s.pos=(a+b)*.5+sideways*(MAX(2.55f,a.distance_to(b)*1.6f)+extra)+Vector3(0,.08,0);s.fov=42;}
	else if(type==2){s.target=a-Vector3(0,.18,0);s.pos=b+towards*.7+sideways*(.58+extra)+Vector3(0,.05,0);s.fov=38;}
	else{s.target=a-Vector3(0,.035,0);s.pos=a+towards*(1.15+extra)+sideways*(.55+extra*.4)+Vector3(0,.04,0);s.fov=25;}
	// Keep the fixed axis side, even when the active pair changes.
	float signed_side=(s.pos-midpoint).dot(side);
	if(signed_side<.30)s.pos+=side*(.30-signed_side);
	return s;
}
bool MathdotConversationDirector3D::clear_ray(Vector3 from,Vector3 to)const{
	if(!get_world_3d().is_valid()||!from.is_finite()||!to.is_finite())return false;
	auto *space=get_world_3d()->get_direct_space_state();if(!space)return false;
	PS3DT::RayParameters q;q.from=from;q.to=to;q.collision_mask=collision_mask;q.hit_from_inside=true;
	PS3DT::RayResult result;return !space->intersect_ray(q,result);
}
float MathdotConversationDirector3D::visibility(const Shot &s,int i)const{
	Node3D *n=head(i);if(!n)return 0;
	Vector3 p=n->get_global_position(),right=n->get_global_basis().get_column(0).normalized();
	Vector3 f=(s.target-s.pos).normalized(),r=f.cross(Vector3(0,1,0)).normalized(),u=r.cross(f);
	Vector3 d=p-s.pos;float z=d.dot(f);if(z<.1)return 0;
	float half=std::tan(Math::deg_to_rad(s.fov)*.5f);
	float aspect=1.7778;
	if(get_viewport()){Vector2 sz=get_viewport()->get_visible_rect().size;if(sz.y>0)aspect=sz.x/sz.y;}
	if(Math::abs(d.dot(r))>z*half*aspect*.91||Math::abs(d.dot(u))>z*half*.88)return 0;
	int hits=0;
	for(Vector3 offset:{Vector3(),right*.075,-right*.075,Vector3(0,.075,0),Vector3(0,-.075,0)}){if(clear_ray(s.pos,p+offset))hits++;}
	return hits/5.0f;
}
float MathdotConversationDirector3D::score(Shot &s)const{
	float vis=visibility(s,speaker);
	if(vis<.99)return -1;
	Vector3 a=head(speaker)->get_global_position(),forward=head(speaker)->get_global_basis().get_column(2).normalized()*(positive_z?1:-1);
	float face=forward.dot((s.pos-a).normalized());if(face<-.1)return -1;
	for(int j=0;j<count;j++){if(j==speaker)continue;Vector3 d=head(j)->get_global_position()-s.pos;if(d.length()<.43)return -1;}
	if(s.style<=1){int visible_count=0;for(int j=0;j<count;j++)if(visibility(s,j)>.79)visible_count++;if(visible_count<2||(s.style==0&&visible_count<count))return -1;}
	int preferred=tension>.72?3:tension>.36?2:has_shot?1:0;
	return 2.0+face+(s.style==preferred?2.5:0)-.025*s.pos.distance_to(a);
}
void MathdotConversationDirector3D::apply_shot(Shot s,bool cut){
	chosen=s;has_shot=true;shot_clock=0;
	if(cut){camera->set_global_transform(Transform3D(Basis(),s.pos).looking_at(s.target,Vector3(0,1,0)));camera->set_fov(s.fov);camera->make_current();}
}
bool MathdotConversationDirector3D::set_fixed_shot(const Transform3D &t,float fov){
	if(!active||!t.is_finite()||!Math::is_finite(fov)||fov<15||fov>90||Math::abs(t.basis.determinant())<.001)return false;
	override_on=true;selection=false;fixed_transform=t.orthonormalized();fixed_fov=fov;
	Shot s;s.pos=t.origin;s.target=t.origin-t.basis.get_column(2).normalized()*2;s.fov=fov;s.style=4;apply_shot(s,true);camera->set_global_transform(fixed_transform);return true;
}
void MathdotConversationDirector3D::clear_fixed_shot(){if(active){override_on=false;set_speaker(speaker,tension);}}
void MathdotConversationDirector3D::update_lights(float dt){
	fade_level=CLAMP(fade_level+(closing?-dt:has_shot?dt:0)/fade_seconds,0,1);
	for(int i=0;i<count;i++){if(!lamps[i]||!head(i))continue;
		Vector3 p=head(i)->get_global_position(),view=(camera->get_global_position()-p).normalized();
		Vector3 motivated=(source_dir.normalized()*.75+view*.55+Vector3(0,.35,0)).normalized();
		if(motivated.length_squared()<.01)motivated=Vector3(0,1,0);
		lamps[i]->set_global_position(p+motivated*.85);lamps[i]->set_color(light_tint);
		float eased=fade_level*fade_level*(3-2*fade_level);
		lamps[i]->set_param(Light3D::PARAM_ENERGY,fill*eased*(i==speaker?1.0:.72));lamps[i]->set_visible(eased>.0001&&has_shot);
	}
}
bool MathdotConversationDirector3D::advance_seconds(float dt){
	if(!active||!Math::is_finite(dt)||dt<0||dt>.25)return false;
	for(int i=0;i<count;i++)if(!head(i)){release_scene();return false;}
	elapsed+=dt;shot_clock+=dt;
	if(selection&&!closing){Shot test=candidate(index);test.score=score(test);if(test.score>best.score)best=test;
		if(++index==8){selection=false;if(best.score>=0)apply_shot(best,true);
			else if(!has_shot||last_visibility<.99){
				has_shot=false;last_visibility=0;
				if(auto *prior=Object::cast_to<Camera3D>(ObjectDB::get_instance(old_camera)))prior->make_current();
				else camera->clear_current(false);
				best=Shot();index=0;selection=true;
			}
		}
	}
	if(has_shot&&!override_on&&!closing&&!selection){
		Vector3 drift=side*(.012*std::sin(shot_clock*.9))+Vector3(0,.006*std::sin(shot_clock*.7),0);
		Shot moved=chosen;moved.pos+=drift;
		last_visibility=visibility(moved,speaker);
		if((moved.pos-midpoint).dot(side)>.25&&last_visibility>.99){camera->set_global_transform(Transform3D(Basis(),moved.pos).looking_at(chosen.target,Vector3(0,1,0)));}
		else last_visibility=visibility(chosen,speaker);
		if(last_visibility<.99&&!selection){best=Shot();index=0;selection=true;}
	}else if(has_shot&&!selection)last_visibility=visibility(chosen,speaker);
	if(has_shot){float focus=camera->get_global_position().distance_to(head(speaker)->get_global_position());
		attributes->set_dof_blur_far_enabled(depth_of_field&&chosen.style>=2&&chosen.style<=3);
		attributes->set_dof_blur_far_distance(focus+.55);attributes->set_dof_blur_far_transition(1.25);
		attributes->set_dof_blur_near_enabled(false);attributes->set_dof_blur_amount(.08);
	}
	update_lights(dt);if(closing&&fade_level<=1e-6f)release_scene();
	return true;
}
void MathdotConversationDirector3D::end(){if(active){closing=true;selection=false;}}
void MathdotConversationDirector3D::release_scene(){
	for(auto *l:lamps)if(l){l->set_param(Light3D::PARAM_ENERGY,0);l->hide();}
	if(auto *prior=Object::cast_to<Camera3D>(ObjectDB::get_instance(old_camera)))prior->make_current();
	else if(camera)camera->clear_current(false);
	active=false;has_shot=false;selection=false;closing=false;set_physics_process(false);
}
