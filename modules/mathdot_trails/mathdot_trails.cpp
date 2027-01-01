// SPDX-License-Identifier: MIT
#include "mathdot_trails.h"
#include "core/io/marshalls.h"
#include "core/object/class_db.h"
#include "scene/3d/camera_3d.h"
#include "scene/main/viewport.h"
#include "servers/rendering/rendering_server.h"

using namespace mathdot_trails;
static V3 mv(Vector3 v) {return {v.x,v.y,v.z};}
static Vector3 gv(V3 v) {return Vector3(v.x,v.y,v.z);}
static PackedVector3Array packed_vertices(const std::vector<Vertex> &vv) {
	PackedVector3Array result;
	result.resize(vv.size());
	for(size_t i=0;i<vv.size();++i) result.set(i,gv(vv[i].pos));
	return result;
}

void MathdotRibbonBuffer::upload(Node3D *owner,const std::vector<Vertex> &vertices,Color color) {
	if(!owner->is_inside_tree()) return;
	int count=int(vertices.size());
	ERR_FAIL_COND(count>32768);
	if(!instance && !count) return;
	if(!instance) {
		instance=memnew(MeshInstance3D);
		owner->add_child(instance,false,Node::INTERNAL_MODE_BACK);
		// The ribbon is made in world space. If it followed its owner, physics interpolation
		// would shift it and temporal smoothing would see motion where there is none.
		instance->set_as_top_level(true);
		instance->set_global_transform(Transform3D());
		instance->set_physics_interpolation_mode(Node::PHYSICS_INTERPOLATION_MODE_OFF);
		instance->set_cast_shadows_setting(GeometryInstance3D::SHADOW_CASTING_SETTING_OFF);
		material.instantiate();
		material->set_shading_mode(BaseMaterial3D::SHADING_MODE_UNSHADED);
		material->set_transparency(BaseMaterial3D::TRANSPARENCY_ALPHA);
		material->set_blend_mode(BaseMaterial3D::BLEND_MODE_MIX);
		material->set_cull_mode(BaseMaterial3D::CULL_DISABLED);
		material->set_flag(BaseMaterial3D::FLAG_ALBEDO_FROM_VERTEX_COLOR,true);
	}
	instance->set_visible(count>0);
	if(!count) return;
	material->set_albedo(color);
	if(count>capacity) {
		capacity=std::max(96,capacity);
		while(capacity<count) capacity*=2;
		// Always a multiple of three; unused vertices form degenerate triangles.
		PackedVector3Array zero_vertices;zero_vertices.resize(capacity);
		PackedColorArray zero_colors;zero_colors.resize(capacity);
		Array arrays;arrays.resize(Mesh::ARRAY_MAX);
		arrays[Mesh::ARRAY_VERTEX]=zero_vertices;
		arrays[Mesh::ARRAY_COLOR]=zero_colors;
		mesh.instantiate();
		mesh->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,arrays,TypedArray<Array>(),Dictionary(),Mesh::ARRAY_FLAG_USE_DYNAMIC_UPDATE);
		mesh->surface_set_material(0,material);
		instance->set_mesh(mesh);
		previous=0;
	}
	const int changed=std::max(previous,count);
	const BitField<Mesh::ArrayFormat> fmt=mesh->surface_get_format(0);
	RenderingServer *rs=RenderingServer::get_singleton();
	const auto rf=BitField<RSE::ArrayFormat>(uint64_t(fmt));
	const uint32_t stride=rs->mesh_surface_get_format_vertex_stride(rf,capacity);
	const uint32_t attribute_stride=rs->mesh_surface_get_format_attribute_stride(rf,capacity);
	const uint32_t offset=rs->mesh_surface_get_format_offset(rf,capacity,Mesh::ARRAY_VERTEX);
	const uint32_t color_offset=rs->mesh_surface_get_format_offset(rf,capacity,Mesh::ARRAY_COLOR);
	ERR_FAIL_COND(stride!=12||attribute_stride!=4||offset||color_offset);
	positions.resize(changed*stride);
	attributes.resize(changed*attribute_stride);
	uint8_t *pv=positions.ptrw(),*pa=attributes.ptrw();
	AABB box;
	for(int i=0;i<changed;++i) {
		Vector3 p=i<count?gv(vertices[i].pos):Vector3();
		if(i<count) { if(i==0) box=AABB(p,Vector3());else box.expand_to(p); }
		encode_float(float(p.x),pv+i*stride);
		encode_float(float(p.y),pv+i*stride+4);
		encode_float(float(p.z),pv+i*stride+8);
		pa[i*4]=pa[i*4+1]=pa[i*4+2]=255;
		pa[i*4+3]=i<count?uint8_t(CLAMP(vertices[i].alpha,0.,1.)*255+0.5):0;
	}
	mesh->surface_update_vertex_region(0,0,positions);
	mesh->surface_update_attribute_region(0,0,attributes);
	instance->set_custom_aabb(box.grow(0.01));
	previous=count;
}

#define TRAIL_BIND(CLASS, NAME, TYPE, HINT, HINTSTR) \
	ClassDB::bind_method(D_METHOD("set_" #NAME,"value"),&CLASS::set_##NAME); \
	ClassDB::bind_method(D_METHOD("get_" #NAME),&CLASS::get_##NAME); \
	ADD_PROPERTY(PropertyInfo(Variant::TYPE,#NAME,HINT,HINTSTR),"set_" #NAME,"get_" #NAME)
#define TRAIL_ENABLE(CLASS) \
	ClassDB::bind_method(D_METHOD("set_enabled","value"),&CLASS::set_enabled); \
	ClassDB::bind_method(D_METHOD("is_enabled"),&CLASS::is_enabled); \
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"enabled"),"set_enabled","is_enabled")

void MathdotWeaponTrail3D::_bind_methods() {
	TRAIL_ENABLE(MathdotWeaponTrail3D);
	TRAIL_BIND(MathdotWeaponTrail3D,blade_base,NODE_PATH,PROPERTY_HINT_NODE_PATH_VALID_TYPES,"Node3D");
	TRAIL_BIND(MathdotWeaponTrail3D,blade_tip,NODE_PATH,PROPERTY_HINT_NODE_PATH_VALID_TYPES,"Node3D");
	TRAIL_BIND(MathdotWeaponTrail3D,lifetime,FLOAT,PROPERTY_HINT_RANGE,"0.02,2,0.01,suffix:s");
	TRAIL_BIND(MathdotWeaponTrail3D,sample_rate,FLOAT,PROPERTY_HINT_RANGE,"30,480,1,suffix:Hz");
	TRAIL_BIND(MathdotWeaponTrail3D,width,FLOAT,PROPERTY_HINT_RANGE,"0,3,0.01");
	TRAIL_BIND(MathdotWeaponTrail3D,end_width,FLOAT,PROPERTY_HINT_RANGE,"0,3,0.01");
	TRAIL_BIND(MathdotWeaponTrail3D,color,COLOR,PROPERTY_HINT_NONE,"");
	ClassDB::bind_method(D_METHOD("set_emitting","value"),&MathdotWeaponTrail3D::set_emitting);
	ClassDB::bind_method(D_METHOD("is_emitting"),&MathdotWeaponTrail3D::is_emitting);
	ADD_PROPERTY(PropertyInfo(Variant::BOOL,"emitting"),"set_emitting","is_emitting");
	ClassDB::bind_method(D_METHOD("clear"),&MathdotWeaponTrail3D::clear);
	ClassDB::bind_method(D_METHOD("sample_blade","base","tip","time_seconds"),&MathdotWeaponTrail3D::sample_blade);
	ClassDB::bind_method(D_METHOD("get_sampled_edges"),&MathdotWeaponTrail3D::get_sampled_edges);
	ClassDB::bind_method(D_METHOD("get_ribbon_vertices"),&MathdotWeaponTrail3D::get_ribbon_vertices);
}
void MathdotWeaponTrail3D::set_enabled(bool v) {enabled=v;if(!v)clear();}
void MathdotWeaponTrail3D::set_emitting(bool v) {if(emitting&&!v)history.finish(1./sample_rate);emitting=v;}
void MathdotWeaponTrail3D::set_end_width(double v) {if(std::isfinite(v))end_width=CLAMP(v,0.,3.);}
void MathdotWeaponTrail3D::set_lifetime(double v) {if(std::isfinite(v))lifetime=CLAMP(v,0.02,2.0);}
void MathdotWeaponTrail3D::set_sample_rate(double v) {if(std::isfinite(v)){sample_rate=CLAMP(v,30.,480.);clear();}}
void MathdotWeaponTrail3D::set_width(double v) {if(std::isfinite(v))width=CLAMP(v,0.,3.);}
void MathdotWeaponTrail3D::clear() {elapsed=0;history.clear();edges.clear();triangles.clear();buffer.upload(this,triangles,color);}
void MathdotWeaponTrail3D::sample_blade(Vector3 base,Vector3 tip,double time_seconds) {
	if(!enabled||!emitting||!std::isfinite(time_seconds)||!base.is_finite()||!tip.is_finite()) return;
	history.push({mv(base),mv(tip),time_seconds},1./sample_rate,lifetime);
	elapsed=std::max(elapsed,time_seconds);
	refresh();
}
void MathdotWeaponTrail3D::refresh() {
	history.get(elapsed,1./sample_rate,lifetime,edges);
	triangles.clear();
	ribbon(edges,elapsed,lifetime,triangles,true,width,1.,end_width,1.5/sample_rate);
	buffer.upload(this,triangles,color);
}
PackedVector3Array MathdotWeaponTrail3D::get_sampled_edges() const {
	PackedVector3Array result;
	for(const Edge &e:edges){result.push_back(gv(e.a));result.push_back(gv(e.b));}
	return result;
}
PackedVector3Array MathdotWeaponTrail3D::get_ribbon_vertices() const {return packed_vertices(triangles);}
void MathdotWeaponTrail3D::_notification(int p_what) {
	if(p_what==NOTIFICATION_READY) set_process(true);
	if(p_what==NOTIFICATION_PROCESS&&enabled) {
		elapsed+=get_process_delta_time();
		Node3D *a=blade_base.is_empty()?nullptr:Object::cast_to<Node3D>(get_node_or_null(blade_base));
		Node3D *b=blade_tip.is_empty()?nullptr:Object::cast_to<Node3D>(get_node_or_null(blade_tip));
		if(emitting&&a&&b) sample_blade(a->get_global_position(),b->get_global_position(),elapsed);
		else refresh();
	}
}
void MathdotLightning3D::_bind_methods() {
	TRAIL_ENABLE(MathdotLightning3D);
	TRAIL_BIND(MathdotLightning3D,target_paths,ARRAY,PROPERTY_HINT_NONE,"");
	TRAIL_BIND(MathdotLightning3D,points,PACKED_VECTOR3_ARRAY,PROPERTY_HINT_NONE,"");
	TRAIL_BIND(MathdotLightning3D,seed,INT,PROPERTY_HINT_NONE,"");
	TRAIL_BIND(MathdotLightning3D,segments,INT,PROPERTY_HINT_RANGE,"2,64,1");
	TRAIL_BIND(MathdotLightning3D,branch_count,INT,PROPERTY_HINT_RANGE,"0,8,1");
	TRAIL_BIND(MathdotLightning3D,light_count,INT,PROPERTY_HINT_RANGE,"0,16,1");
	TRAIL_BIND(MathdotLightning3D,flicker_hz,FLOAT,PROPERTY_HINT_RANGE,"0,60,1,suffix:Hz");
	TRAIL_BIND(MathdotLightning3D,width,FLOAT,PROPERTY_HINT_RANGE,"0.001,1,0.001,suffix:m");
	TRAIL_BIND(MathdotLightning3D,displacement,FLOAT,PROPERTY_HINT_RANGE,"0,0.35,0.01");
	TRAIL_BIND(MathdotLightning3D,light_energy,FLOAT,PROPERTY_HINT_RANGE,"0,16,0.01");
	TRAIL_BIND(MathdotLightning3D,light_range,FLOAT,PROPERTY_HINT_RANGE,"0.05,20,0.05,suffix:m");
	TRAIL_BIND(MathdotLightning3D,color,COLOR,PROPERTY_HINT_NONE,"");
	ClassDB::bind_method(D_METHOD("rebuild","tick"),&MathdotLightning3D::rebuild);
	ClassDB::bind_method(D_METHOD("get_bolt_paths"),&MathdotLightning3D::get_bolt_paths);
	ClassDB::bind_method(D_METHOD("get_ribbon_vertices"),&MathdotLightning3D::get_ribbon_vertices);
}
#undef TRAIL_BIND
#undef TRAIL_ENABLE
void MathdotLightning3D::set_flicker_hz(double v){if(std::isfinite(v))flicker_hz=CLAMP(v,0.,60.);}
void MathdotLightning3D::set_width(double v){if(std::isfinite(v))width=CLAMP(v,0.001,1.);}
void MathdotLightning3D::set_displacement(double v){if(std::isfinite(v))displacement=CLAMP(v,0.,0.35);}
void MathdotLightning3D::set_light_energy(double v){if(std::isfinite(v))light_energy=CLAMP(v,0.,16.);}
void MathdotLightning3D::set_light_range(double v){if(std::isfinite(v))light_range=CLAMP(v,0.05,20.);}
void MathdotLightning3D::set_enabled(bool v){enabled=v;if(!v)refresh(0);}
void MathdotLightning3D::rebuild(int tick){refresh(uint32_t(tick));}
void MathdotLightning3D::refresh(uint32_t tick) {
	targets.clear();
	if(enabled) {
		if(target_paths.is_empty()) {
			for(int i=0;i<points.size()&&i<33;++i) if(points[i].is_finite())targets.push_back(mv(points[i]));else{targets.clear();break;}
		} else if(is_inside_tree()) {
			for(int i=0;i<target_paths.size()&&i<33;++i) {
				NodePath path=target_paths[i];
				Node3D *n=Object::cast_to<Node3D>(get_node_or_null(path));
				if(!n){targets.clear();break;}
				targets.push_back(mv(n->get_global_position()));
			}
		}
	}
	triangles.clear();
	bolt(targets,uint32_t(seed),tick,segments,branch_count,displacement,paths);
	Vector3 eye=Vector3(0,5,10);
	if(is_inside_tree()&&get_viewport()&&get_viewport()->get_camera_3d()) eye=get_viewport()->get_camera_3d()->get_global_position();
	Random rng(uint32_t(seed)^tick);
	double flicker=(flicker_hz>0)?0.75+0.25*(0.5+0.5*rng.signed_value()):1.;
	for(size_t i=0;i<paths.size();++i) {
		bool main_path=i%(branch_count+1)==0;
		facing_edges(paths[i],mv(eye),width*(main_path?1.:0.45),edges);
		ribbon(edges,0,1,triangles,false,1.,flicker*(main_path?1.:0.65));
	}
	buffer.upload(this,triangles,color);
	int want=triangles.empty()?0:light_count;
	if(!is_inside_tree()) return;
	while(lights.size()<want){
		OmniLight3D *l=memnew(OmniLight3D);
		add_child(l,false,Node::INTERNAL_MODE_BACK);lights.push_back(l);
		l->set_shadow(false);
	}
	// Uniform arc-length distribution on primary bolt only, rather than clustering
	// all lights in short segments. Reuse objects; disabled ones are invisible.
	double length=0;
	for(size_t i=0;i<paths.size();i+=branch_count+1)for(size_t j=1;j<paths[i].size();++j)length+=(paths[i][j]-paths[i][j-1]).length();
	for(int n=0;n<lights.size();++n){
		OmniLight3D *light=lights[n];light->set_visible(n<want);
		if(n>=want)continue;
		double distance=length*(n+0.5)/want;
		V3 place=targets.front();
		bool found=false;
		for(size_t i=0;i<paths.size()&&!found;i+=branch_count+1)for(size_t j=1;j<paths[i].size();++j){
			V3 a=paths[i][j-1],d=paths[i][j]-a;double seg=d.length();
			if(distance<=seg && seg>0){place=a+d*(distance/seg);found=true;break;}
			distance-=seg;place=paths[i][j];
		}
		light->set_global_position(gv(place));
		light->set_color(Color(color.r,color.g,color.b));
		light->set_param(Light3D::PARAM_ENERGY,light_energy*flicker/want);
		light->set_param(Light3D::PARAM_RANGE,light_range);
	}
}
Array MathdotLightning3D::get_bolt_paths() const {
	Array result;
	for(const auto &p:paths){PackedVector3Array path;for(V3 v:p) path.push_back(gv(v));result.push_back(path);}
	return result;
}
PackedVector3Array MathdotLightning3D::get_ribbon_vertices() const {return packed_vertices(triangles);}
void MathdotLightning3D::_notification(int p_what){
	if(p_what==NOTIFICATION_READY)set_process(true);
	if(p_what==NOTIFICATION_PROCESS&&enabled){elapsed+=get_process_delta_time();refresh(uint32_t(std::floor(elapsed*flicker_hz)));}
}
