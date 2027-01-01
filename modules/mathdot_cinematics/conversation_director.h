// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "scene/3d/camera_3d.h"
#include "scene/3d/light_3d.h"
#include "core/variant/typed_array.h"
#include "core/object/object_id.h"
class MathdotConversationDirector3D : public Node3D {
	GDCLASS(MathdotConversationDirector3D,Node3D);
	TypedArray<NodePath> head_paths;
	ObjectID heads[5];
	Camera3D *camera=nullptr;
	ObjectID old_camera;
	OmniLight3D *lamps[5]={};
	Ref<CameraAttributesPractical> attributes;
	struct Shot {Vector3 pos,target;float fov=40;int style=0;float score=-1;};
	Shot best,chosen;
	Vector3 axis,side,midpoint,source_dir=Vector3(1,1,1);
	Color light_tint=Color(1,.83,.65);
	float fill=.6,fade_seconds=.65,tension=0,fade_level=0,elapsed=0,shot_clock=0;
	uint32_t collision_mask=1;
	int count=0,speaker=0,pending=0,index=0;
	bool active=false,closing=false,manual=false,positive_z=false,lock_axis=false,override_on=false,selection=false,has_shot=false,depth_of_field=true;
	Transform3D fixed_transform;
	float fixed_fov=40,last_visibility=0;
	Node3D *head(int i) const;
	Shot candidate(int i) const;
	bool clear_ray(Vector3 from,Vector3 to) const;
	float visibility(const Shot &s,int i) const;
	float score(Shot &s) const;
	void apply_shot(Shot s,bool cut);
	void update_lights(float dt);
	void release_scene();
protected:
	static void _bind_methods();
	void _notification(int what);
public:
	bool begin();
	bool set_speaker(int i,float stress=0);
	bool advance_seconds(float dt);
	void end();
	bool set_fixed_shot(const Transform3D &t,float fov=40);
	void clear_fixed_shot();
	Camera3D *get_camera()const{return camera;}
	bool is_active()const{return active;}
	int get_shot_style()const{return has_shot?chosen.style:-1;}
	float get_visible_fraction()const{return last_visibility;}
	float get_line_side()const{return camera?(camera->get_global_position()-midpoint).dot(side):0;}
	TypedArray<NodePath> get_head_paths()const{return head_paths;}
	void set_head_paths(const TypedArray<NodePath> &v){if(!active)head_paths=v;}
	Vector3 get_source_direction()const{return source_dir;}
	void set_source_direction(Vector3 v){if(v.is_finite()&&v.length_squared()>.00001)source_dir=v.normalized();}
	Color get_light_tint()const{return light_tint;}
	void set_light_tint(Color v){if(v.r>=0&&v.g>=0&&v.b>=0&&Math::is_finite(v.r)&&Math::is_finite(v.g)&&Math::is_finite(v.b))light_tint=v;}
	float get_fill_energy()const{return fill;}
	void set_fill_energy(float v){if(Math::is_finite(v))fill=CLAMP(v,0,2);}
	float get_fade_seconds()const{return fade_seconds;}
	void set_fade_seconds(float v){if(Math::is_finite(v))fade_seconds=CLAMP(v,.2,3);}
	uint32_t get_collision_mask()const{return collision_mask;}
	void set_collision_mask(uint32_t v){collision_mask=v;}
	bool get_positive_z()const{return positive_z;}
	void set_positive_z(bool v){positive_z=v;}
	bool get_manual()const{return manual;}
	void set_manual(bool v){manual=v;set_physics_process(active&&!manual);}
	bool get_depth_of_field()const{return depth_of_field;}
	void set_depth_of_field(bool v){depth_of_field=v;}
};
