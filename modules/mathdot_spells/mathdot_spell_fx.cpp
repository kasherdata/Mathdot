// SPDX-License-Identifier: MIT
#include "mathdot_spell_fx.h"
#include "core/object/class_db.h"
using namespace mathdot_spells;
void MathdotSpellFX3D::_bind_methods() {
	ClassDB::bind_method(D_METHOD("prepare_light"),&MathdotSpellFX3D::prepare_light);
	ClassDB::bind_method(D_METHOD("start","gather","release","hit","fade","seed"),&MathdotSpellFX3D::start,DEFVAL(.35),DEFVAL(.2),DEFVAL(.16),DEFVAL(.75),DEFVAL(0));
	ClassDB::bind_method(D_METHOD("advance_seconds","delta"),&MathdotSpellFX3D::advance_seconds);
	ClassDB::bind_method(D_METHOD("stop"),&MathdotSpellFX3D::stop);
#define BIND_RW(name) ClassDB::bind_method(D_METHOD("set_" #name,"value"),&MathdotSpellFX3D::set_##name); ClassDB::bind_method(D_METHOD("get_" #name),&MathdotSpellFX3D::get_##name)
	BIND_RW(quality);BIND_RW(tint);BIND_RW(light_energy);BIND_RW(light_radius);BIND_RW(manual);BIND_RW(shadows);
#undef BIND_RW
	ADD_PROPERTY(PropertyInfo(Variant::INT,"quality",PROPERTY_HINT_RANGE,"0,2,1"),"set_quality","get_quality");
	ADD_PROPERTY(PropertyInfo(Variant::COLOR,"tint",PROPERTY_HINT_COLOR_NO_ALPHA),"set_tint","get_tint");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"light_energy",PROPERTY_HINT_RANGE,"0.01,20,0.01"),"set_light_energy","get_light_energy");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT,"light_radius",PROPERTY_HINT_RANGE,"0.1,25,0.1"),"set_light_radius","get_light_radius");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"manual"),"set_manual","get_manual");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"shadows"),"set_shadows","get_shadows");
	ClassDB::bind_method(D_METHOD("is_active"),&MathdotSpellFX3D::is_active);
#define BIND_GET(name) ClassDB::bind_method(D_METHOD("get_" #name),&MathdotSpellFX3D::get_##name)
	BIND_GET(phase);BIND_GET(progress);BIND_GET(alpha);BIND_GET(scale_factor);BIND_GET(current_energy);BIND_GET(elapsed);BIND_GET(spell_light);
#undef BIND_GET
}
void MathdotSpellFX3D::_notification(int what) {
	if(what==NOTIFICATION_READY){set_process(false);}
	else if(what==NOTIFICATION_PROCESS && active && !manual){advance_seconds(get_process_delta_time());}
	else if(what==NOTIFICATION_EXIT_TREE){active=false;set_process(false);if(omni)omni->hide();}
}
bool MathdotSpellFX3D::prepare_light(){
	if(!is_inside_tree())return false;
	if(!omni){omni=memnew(OmniLight3D);omni->set_name("SpellLight");add_child(omni,false,INTERNAL_MODE_BACK);omni->set_param(Light3D::PARAM_ENERGY,0);omni->hide();}
	return true;
}
bool MathdotSpellFX3D::start(double gather,double release,double hit,double fade,int p_seed) {
	Durations proposed{gather,release,hit,fade};
	if(!proposed.valid()||!is_inside_tree())return false;
	if(!prepare_light())return false;
	durations=proposed;elapsed=0;seed=unsigned(p_seed);active=true;
	set_process(!manual);update_state();return true;
}
bool MathdotSpellFX3D::advance_seconds(double dt) {
	if(!active||!std::isfinite(dt)||dt<0)return false;
	elapsed=std::min(durations.total(),elapsed+dt);
	update_state();return true;
}
void MathdotSpellFX3D::stop(){elapsed=durations.total();active=false;sample=Sample{};set_process(false);if(omni){omni->set_param(Light3D::PARAM_ENERGY,0);omni->hide();}}
void MathdotSpellFX3D::update_state(){
	sample=evaluate(elapsed,durations,seed);
	if(sample.phase==DONE){stop();return;}
	if(omni){omni->set_color(tint);omni->set_param(Light3D::PARAM_ENERGY,real_t(get_current_energy()));omni->set_param(Light3D::PARAM_RANGE,real_t(radius));omni->set_shadow(shadows&&quality==2);omni->show();}
}
void MathdotSpellFX3D::set_quality(int q){quality=std::clamp(q,0,2);if(omni)omni->set_shadow(shadows&&quality==2);}
void MathdotSpellFX3D::set_tint(const Color &c){if(std::isfinite(c.r)&&std::isfinite(c.g)&&std::isfinite(c.b)&&c.r>=0&&c.g>=0&&c.b>=0){tint=Color(c.r,c.g,c.b,1);if(omni)omni->set_color(tint);}}
void MathdotSpellFX3D::set_light_energy(double e){if(std::isfinite(e)&&e>=.01&&e<=20)max_energy=e;if(active)update_state();}
void MathdotSpellFX3D::set_light_radius(double r){if(std::isfinite(r)&&r>=.1&&r<=25)radius=r;if(active)update_state();}
void MathdotSpellFX3D::set_manual(bool v){manual=v;set_process(active&&!manual);}
void MathdotSpellFX3D::set_shadows(bool v){shadows=v;if(omni)omni->set_shadow(shadows&&quality==2);}

