// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/node_3d.h"
#include "scene/3d/light_3d.h"
#include "spell_timing.h"
class MathdotSpellFX3D : public Node3D {
	GDCLASS(MathdotSpellFX3D,Node3D);
	mathdot_spells::Durations durations;
	mathdot_spells::Sample sample;
	OmniLight3D *omni=nullptr;
	double elapsed=0;
	double max_energy=3;
	double radius=4;
	int quality=1;
	unsigned seed=0;
	Color tint=Color(1,1,1);
	bool active=false;
	bool manual=false;
	bool shadows=false;
	void update_state();
protected:
	static void _bind_methods();
	void _notification(int what);
public:
	bool prepare_light();
	bool start(double gather=.35,double release=.2,double hit=.16,double fade=.75,int p_seed=0);
	bool advance_seconds(double dt);
	void stop();
	void set_quality(int q);
	int get_quality() const{return quality;}
	void set_tint(const Color &c);
	Color get_tint() const{return tint;}
	void set_light_energy(double e);
	double get_light_energy() const{return max_energy;}
	void set_light_radius(double r);
	double get_light_radius() const{return radius;}
	void set_manual(bool p_manual);
	bool get_manual() const{return manual;}
	void set_shadows(bool p_enabled);
	bool get_shadows() const{return shadows;}
	bool is_active() const{return active;}
	int get_phase() const{return sample.phase;}
	double get_progress() const{return sample.u;}
	double get_alpha() const{return sample.alpha;}
	double get_scale_factor() const{return sample.scale;}
	double get_current_energy() const{return active?sample.light*max_energy:0.;}
	double get_elapsed() const{return elapsed;}
	OmniLight3D *get_spell_light() const{return omni;}
};

