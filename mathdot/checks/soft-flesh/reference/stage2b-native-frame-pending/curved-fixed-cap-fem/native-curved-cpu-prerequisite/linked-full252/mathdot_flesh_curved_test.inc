// Test-only neutral direct skin/finite front plate integration, no production path.
#if defined(MATHDOT_CONFORMING_CAPTURE_TEST) && defined(MATHDOT_CURVED_CPU_CAPTURE_TEST)
#include "curved_test/mathdot_curved_cpu_test_core.h"
#include "core/io/json.h"
#include "core/os/thread.h"
#include "servers/physics_3d/physics_server_3d.h"

namespace {
constexpr int CURVED_N=405, CURVED_DOF=1215, CURVED_T=1536, CURVED_CAP=81, CURVED_SKIN=258, CURVED_FACES=512;
struct CurvedBox {
    uint64_t node=0, body=0, shape=0, body_rid=0, shape_rid=0;
    Vector3 center, half;
};
struct CurvedCPUState {
    uint64_t owner=0, mesh=0;
    NodePath mesh_path,holder_path,plate_path;
    CurvedBox holder,plate;
    Ref<ArrayMesh> resource;
    Ref<Material> material;
    PackedInt32Array skin,indices;
    PackedFloat64Array committed_q,committed_v;
    void *core=nullptr;
    int step=0;
    double plane=0.;
    bool busy=false;
};
CurvedCPUState curved_cpu_state;
struct CurvedBusy { bool &flag; explicit CurvedBusy(bool &p_flag):flag(p_flag){flag=true;} ~CurvedBusy(){flag=false;} };
Dictionary curved_refuse(const String &why){
    Dictionary d;d["accepted"]=false;d["reason"]=why;return d;
}
void curved_cleanup(uint64_t owner){
    if(curved_cpu_state.owner!=owner||owner==0)return;
    mathdot_curved_cpu_destroy(curved_cpu_state.core);
    curved_cpu_state=CurvedCPUState();
}
bool curved_box(Node *p_node,CurvedBox &r){
    auto *s=Object::cast_to<CollisionShape3D>(p_node);
    if(!s||s->is_disabled()||s->get_transform()!=Transform3D())return false;
    auto *b=Object::cast_to<StaticBody3D>(s->get_parent());
    if(!b||b->get_global_transform().basis!=Basis())return false;
    const Ref<BoxShape3D> shape=s->get_shape();
    if(shape.is_null())return false;
    PhysicsServer3D *ps=PhysicsServer3D::get_singleton();
    if(!ps)return false;
    const RID br=b->get_rid(),sr=shape->get_rid();
    if(!br.is_valid()||!sr.is_valid()||ps->body_get_shape_count(br)!=1||ps->body_get_shape(br,0)!=sr||
       b->shape_owner_get_owner(b->shape_find_owner(0))!=s||ps->body_get_shape_transform(br,0)!=Transform3D())return false;
    const Variant transform=ps->body_get_state(br,PS3DE::BODY_STATE_TRANSFORM);
    const Variant extent=ps->shape_get_data(sr);
    if(transform.get_type()!=Variant::TRANSFORM3D||extent.get_type()!=Variant::VECTOR3)return false;
    const Transform3D actual=transform;
    const Vector3 half=extent;
    if(actual!=b->get_global_transform()||actual!=s->get_global_transform()||actual.basis!=Basis()||
       half!=shape->get_size()*real_t(.5)||!half.is_finite()||!actual.origin.is_finite()||
       half.x<=0||half.y<=0||half.z<=0||actual.origin.x!=0||actual.origin.y!=0)return false;
    r.node=uint64_t(s->get_instance_id());r.body=uint64_t(b->get_instance_id());r.shape=uint64_t(shape->get_instance_id());
    r.body_rid=br.get_id();r.shape_rid=sr.get_id();r.center=actual.origin;r.half=half;return true;
}
bool curved_same_box(const CurvedBox&a,const CurvedBox&b){
    return a.node==b.node&&a.body==b.body&&a.shape==b.shape&&a.body_rid==b.body_rid&&a.shape_rid==b.shape_rid&&a.half==b.half;
}
double curved_plane(const CurvedBox &p){return double(p.center.z)-double(p.half.z);}
Dictionary curved_box_info(const CurvedBox&p){
    Dictionary d;d["shape_node_id"]=int64_t(p.node);d["body_node_id"]=int64_t(p.body);d["shape_resource_id"]=int64_t(p.shape);
    d["body_rid"]=int64_t(p.body_rid);d["shape_rid"]=int64_t(p.shape_rid);
    d["center_z_m"]=double(p.center.z);d["half_z_m"]=double(p.half.z);d["half_x_m"]=double(p.half.x);d["half_y_m"]=double(p.half.y);return d;
}
bool curved_geometry(MeshInstance3D*mesh,const Ref<ArrayMesh>&res,const PackedFloat64Array&q,const PackedInt32Array&skin,const PackedInt32Array&indices){
    if(!mesh||mesh->get_global_transform()!=Transform3D()||res.is_null()||mesh->get_mesh().ptr()!=res.ptr()||mesh->get_skin().is_valid()||
       res->get_surface_count()!=1||res->surface_get_primitive_type(0)!=Mesh::PRIMITIVE_TRIANGLES||res->get_blend_shape_count()!=0)return false;
    const Array arrays=res->surface_get_arrays(0);
    if(arrays.size()!=Mesh::ARRAY_MAX||arrays[Mesh::ARRAY_VERTEX].get_type()!=Variant::PACKED_VECTOR3_ARRAY||
       arrays[Mesh::ARRAY_INDEX].get_type()!=Variant::PACKED_INT32_ARRAY)return false;
    if((res->surface_get_format(0)&Mesh::ARRAY_FORMAT_BONES)||(res->surface_get_format(0)&Mesh::ARRAY_FORMAT_WEIGHTS))return false;
    const PackedVector3Array vertices=arrays[Mesh::ARRAY_VERTEX];
    const PackedInt32Array faces=arrays[Mesh::ARRAY_INDEX];
    if(vertices.size()!=CURVED_SKIN||faces!=indices||q.size()!=CURVED_DOF||skin.size()!=CURVED_SKIN)return false;
    for(int i=0;i<CURVED_SKIN;++i){const int k=3*skin[i];if(vertices[i]!=Vector3(q[k],q[k+1],q[k+2]))return false;}
    return true;
}
Ref<ArrayMesh> curved_mesh(const PackedFloat64Array&q,const PackedInt32Array&skin,const PackedInt32Array&indices,const Ref<Material>&material){
    PackedVector3Array vertices,normals;vertices.resize(CURVED_SKIN);normals.resize(CURVED_SKIN);
    for(int i=0;i<CURVED_SKIN;++i){const int k=3*skin[i];vertices.set(i,Vector3(q[k],q[k+1],q[k+2]));normals.set(i,Vector3());}
    for(int i=0;i<indices.size();i+=3){
        const int a=indices[i],b=indices[i+1],c=indices[i+2];
        // Godot clockwise indices; reverse cross recovers outward RH surface direction.
        const Vector3 n=(vertices[c]-vertices[a]).cross(vertices[b]-vertices[a]);
        if(!n.is_finite()||n.length_squared()<=0)return Ref<ArrayMesh>();
        normals.set(a,normals[a]+n);normals.set(b,normals[b]+n);normals.set(c,normals[c]+n);
    }
    for(int i=0;i<CURVED_SKIN;++i){if(!normals[i].is_finite()||normals[i].length_squared()<=0)return Ref<ArrayMesh>();normals.set(i,normals[i].normalized());}
    Array a;a.resize(Mesh::ARRAY_MAX);a[Mesh::ARRAY_VERTEX]=vertices;a[Mesh::ARRAY_NORMAL]=normals;a[Mesh::ARRAY_INDEX]=indices;
    Ref<ArrayMesh> out;out.instantiate();out->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,a);
    if(out->get_surface_count()!=1)return Ref<ArrayMesh>();
    if(material.is_valid())out->surface_set_material(0,material);
    const Array got=out->surface_get_arrays(0);
    if(got.size()!=Mesh::ARRAY_MAX||PackedVector3Array(got[Mesh::ARRAY_VERTEX])!=vertices||PackedInt32Array(got[Mesh::ARRAY_INDEX])!=indices)return Ref<ArrayMesh>();
    const PackedVector3Array back_normals=got[Mesh::ARRAY_NORMAL];
    if(back_normals.size()!=CURVED_SKIN)return Ref<ArrayMesh>();
    for(int i=0;i<CURVED_SKIN;++i)if(!back_normals[i].is_finite()||back_normals[i].length_squared()<real_t(.9)||back_normals[i].dot(normals[i])<real_t(.99))return Ref<ArrayMesh>();
    return out;
}
bool curved_bytes_equal(const PackedFloat64Array&a,const PackedFloat64Array&b){
    return a.size()==b.size()&&(a.is_empty()||memcmp(a.ptr(),b.ptr(),a.size()*sizeof(double))==0);
}
Dictionary curved_stats(const MathdotCurvedCPUStats&r){
    Dictionary d;d["residual_N"]=r.residual_N;d["upper_force_N"]=r.upper_force_N;d["lower_force_N"]=r.lower_force_N;
    d["complementarity_J"]=r.complementarity_J;d["min_J"]=r.min_J;d["volume_ratio"]=r.volume_ratio;d["linear_residual_N"]=r.linear_residual_N;
    d["touch"]=int64_t(r.touch);d["loaded"]=int64_t(r.loaded);d["newton"]=int64_t(r.newton);d["pcg"]=int64_t(r.pcg);d["blocked"]=int64_t(r.blocked);d["backtracks"]=int64_t(r.backtracks);
    d["release_warm_start_retry"]=bool(r.release_warm_start_retry);d["stable_line_search_retry"]=bool(r.stable_line_search_retry);d["stable_cap_then_warm_retry"]=bool(r.stable_cap_then_warm_retry);
    d["retry_reason"]=r.stable_cap_then_warm_retry?"original_line_search_refusal_then_stable_Newton_cap_then_prior_active_warm":"ordinary_existing_route";
    Array events;
    for(uint32_t i=0;i<r.stable_event_count;++i){
        const auto&a=r.stable_events[i];Dictionary e;e["iteration"]=int64_t(a.iteration);e["ties"]=int64_t(a.ties);e["alpha"]=a.alpha;e["delta_m"]=a.delta_m;
        e["direct_difference_J"]=a.direct_difference_J;e["stable_difference_J"]=a.stable_difference_J;e["reserve_J"]=a.reserve_J;e["directional_J"]=a.directional_J;e["strict_rhs_J"]=a.strict_rhs_J;e["condition_inf"]=a.condition_inf;e["inverse_residual_inf"]=a.inverse_residual_inf;e["energy_ulp_J"]=a.energy_ulp_J;e["coordinate_limit_m"]=a.coordinate_limit_m;events.push_back(e);
    }
    d["stable_events"]=events;return d;
}
bool curved_contact_info(const CurvedCPUState&s,Dictionary&out){
    MathdotCurvedCPUContactState state{};
    if(!mathdot_curved_cpu_read_contact(s.core,&state)||bool(state.valid)!=(s.step>0))return false;
    if(state.valid){if(state.plane_m!=s.plane||!Math::is_finite(state.upper_force_N)||state.upper_force_N<0.)return false;}
    else if(state.loaded!=0||state.plane_m!=0.||state.upper_force_N!=0.)return false;
    bool boundary[CURVED_N]={};for(int i=0;i<s.skin.size();++i)boundary[s.skin[i]]=true;
    PackedByteArray mask;mask.resize(CURVED_DOF);uint32_t count=0;
    for(int k=0;k<CURVED_DOF;++k){
        const uint8_t a=state.positive_upper_mask[k];if(a>1)return false;mask.set(k,a);
        if(a){if(!state.valid||k%3!=2||!boundary[k/3]||s.committed_q[k]!=state.plane_m||state.plane_m<=0.)return false;++count;}
    }
    if(count!=state.loaded||(count>0)!=(state.upper_force_N>0.))return false;
    out["valid"]=bool(state.valid);out["loaded"]=int64_t(state.loaded);out["plane_m"]=state.plane_m;out["upper_force_N"]=state.upper_force_N;out["positive_upper_mask"]=mask;return true;
}
double curved_smooth(double a,double b,double t){const double u=CLAMP((t-a)/(b-a),0.,1.);return u*u*(3.-2.*u);}
double curved_nominal(int step){const double t=double(step)/60.;return .065+.002-.027*(curved_smooth(.3,2.,t)-curved_smooth(3.,4.2,t));}
}
Dictionary MathdotFlesh3D::_test_start_curved_cpu(const NodePath &p_mesh,const NodePath &p_holder,const NodePath &p_plate,const String &p_fixture_json){
    if(!Thread::is_main_thread()||active||built||curved_cpu_state.owner!=0)return curved_refuse("fresh isolated inactive main-thread curved test owner required");
    { MutexLock lock(conforming_capture_mutex);if(conforming_capture_pending)return curved_refuse("other test capture pending"); }
    if(!RD::get_singleton())return curved_refuse("Forward+ or Mobile RenderingDevice required");
    if(p_fixture_json.sha256_text()!="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf")return curved_refuse("exact N4 fixture text required");
    const Variant parsed=JSON::parse_string(p_fixture_json);if(parsed.get_type()!=Variant::DICTIONARY)return curved_refuse("fixture JSON parse");
    const Dictionary data=parsed;const Array pv=data["v"],pt=data["tets"],pc=data["cap"],pb=data["boundary"],ps=data["skin"];
    if(int(data["owner"])!=104||pv.size()!=CURVED_N||pt.size()!=CURVED_T||pc.size()!=CURVED_CAP||pb.size()!=CURVED_FACES||ps.size()!=CURVED_SKIN)return curved_refuse("fixture dimensions/owner");
    CurvedCPUState next;next.owner=uint64_t(get_instance_id());next.mesh_path=p_mesh;next.holder_path=p_holder;next.plate_path=p_plate;
    auto* mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(p_mesh));
    if(!mesh||!mesh->has_meta("material_owner_tag")||int(mesh->get_meta("material_owner_tag"))!=104||
       !curved_box(get_node_or_null(p_holder),next.holder)||!curved_box(get_node_or_null(p_plate),next.plate))return curved_refuse("actual distinct fixture nodes/owner tag");
    if(next.holder.body==next.plate.body||next.holder.node==next.plate.node||next.holder.body_rid==next.plate.body_rid||
       next.holder.shape_rid==next.plate.shape_rid||double(next.holder.center.z)+double(next.holder.half.z)!=0.||
       next.holder.half.x<real_t(.065)||next.holder.half.y<real_t(.065)||next.holder.half.z!=real_t(.01)||
       next.plate.half!=Vector3(.125,.125,.01))return curved_refuse("finite holder/plate ownership and geometry");
    next.mesh=uint64_t(mesh->get_instance_id());next.resource=mesh->get_mesh();if(next.resource.is_null())return curved_refuse("actual ArrayMesh");
    if(next.resource->get_surface_count()!=1)return curved_refuse("one surface required");
    next.material=next.resource->surface_get_material(0);
    next.committed_q.resize(CURVED_DOF);next.committed_v.resize(CURVED_DOF);
    Vector<uint32_t> cells,cap,skin_ids;cells.resize(4*CURVED_T);cap.resize(CURVED_CAP);skin_ids.resize(CURVED_SKIN);
    int inverse[CURVED_N];for(int i=0;i<CURVED_N;++i)inverse[i]=-1;
    for(int i=0;i<CURVED_N;++i){
        const Array a=pv[i];if(a.size()!=3)return curved_refuse("fixture vertex");
        for(int k=0;k<3;++k){next.committed_q.set(3*i+k,double(a[k]));next.committed_v.set(3*i+k,0.);}
    }
    for(int i=0;i<CURVED_T;++i){const Array a=pt[i];if(a.size()!=4)return curved_refuse("fixture tet");for(int k=0;k<4;++k){const int j=a[k];if(j<0||j>=CURVED_N)return curved_refuse("tet vertex");cells.set(4*i+k,uint32_t(j));}}
    for(int i=0;i<CURVED_SKIN;++i){const int j=ps[i];if(j<0||j>=CURVED_N||inverse[j]!=-1)return curved_refuse("unique identity skin");inverse[j]=i;next.skin.push_back(j);skin_ids.set(i,uint32_t(j));}
    for(int i=0;i<CURVED_CAP;++i){const int j=pc[i];if(j<0||j>=CURVED_N||inverse[j]<0||next.committed_q[3*j+2]!=0.)return curved_refuse("planar cap identity");cap.set(i,uint32_t(j));}
    for(int i=0;i<CURVED_FACES;++i){
        const Array a=pb[i];if(a.size()!=3)return curved_refuse("boundary face");
        const int order[3]={0,2,1};for(int k:order){const int j=a[k];if(j<0||j>=CURVED_N||inverse[j]<0)return curved_refuse("boundary identity");next.indices.push_back(inverse[j]);}
    }
    if(!curved_geometry(mesh,next.resource,next.committed_q,next.skin,next.indices))return curved_refuse("actual initial direct mesh identity");
    char reason[256]={};next.core=mathdot_curved_cpu_create(next.committed_q.ptr(),cells.ptr(),cap.ptr(),skin_ids.ptr(),reason,sizeof(reason));
    if(!next.core)return curved_refuse(String::utf8(reason));
    next.plane=curved_plane(next.plate);curved_cpu_state=next;
    Dictionary d;d["accepted"]=true;d["mode"]="actual_linked_curved_cpu_test_only";d["committed_step"]=0;d["owner"]=int64_t(next.owner);d["mesh_id"]=int64_t(next.mesh);
    d["holder"]=curved_box_info(next.holder);d["plate"]=curved_box_info(next.plate);d["q"]=next.committed_q;d["v"]=next.committed_v;d["skin_ids"]=next.skin;d["indices"]=next.indices;d["long_double_digits"]=int64_t(mathdot_curved_cpu_extended_digits());
    Dictionary contact;if(!curved_contact_info(curved_cpu_state,contact)){curved_cleanup(next.owner);return curved_refuse("initial committed contact state");}d["contact_state"]=contact;return d;
}
Dictionary MathdotFlesh3D::_test_get_curved_cpu_capture(){
    if(!Thread::is_main_thread())return curved_refuse("main thread only");
    auto &s=curved_cpu_state;if(s.owner!=uint64_t(get_instance_id())||!s.core)return curved_refuse("no matching curved session");
    auto *mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(s.mesh_path));
    if(!mesh||uint64_t(mesh->get_instance_id())!=s.mesh||!curved_geometry(mesh,s.resource,s.committed_q,s.skin,s.indices))return curved_refuse("committed mesh changed externally");
    PackedFloat64Array q,v;q.resize(CURVED_DOF);v.resize(CURVED_DOF);
    if(!mathdot_curved_cpu_read(s.core,q.ptrw(),v.ptrw())||!curved_bytes_equal(q,s.committed_q)||!curved_bytes_equal(v,s.committed_v))return curved_refuse("committed core mismatch");
    const Array a=s.resource->surface_get_arrays(0);Dictionary d;d["accepted"]=true;d["committed_step"]=s.step;d["plane_m"]=s.plane;d["q"]=q;d["v"]=v;
    d["mesh_id"]=int64_t(s.mesh);d["mesh_resource_id"]=int64_t(uint64_t(s.resource->get_instance_id()));d["render_vertices"]=a[Mesh::ARRAY_VERTEX];d["render_indices"]=a[Mesh::ARRAY_INDEX];d["render_normals"]=a[Mesh::ARRAY_NORMAL];d["holder"]=curved_box_info(s.holder);d["plate"]=curved_box_info(s.plate);
    Dictionary contact;if(!curved_contact_info(s,contact))return curved_refuse("committed contact state readback");d["contact_state"]=contact;return d;
}
Dictionary MathdotFlesh3D::_test_step_curved_cpu(int p_step,bool p_inject_failure){
    if(!Thread::is_main_thread())return curved_refuse("main thread only");
    auto &s=curved_cpu_state;if(s.owner!=uint64_t(get_instance_id())||!s.core||s.busy||active||built||p_step!=s.step+1||p_step<1||p_step>252)return curved_refuse("invalid owner or fixed full252 sequence");
    const Dictionary before=_test_get_curved_cpu_capture();if(!bool(before["accepted"]))return before;
    CurvedBusy transaction(s.busy);
    auto *mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(s.mesh_path));
    CurvedBox holder,plate;
    if(!curved_box(get_node_or_null(s.holder_path),holder)||!curved_box(get_node_or_null(s.plate_path),plate)||!curved_same_box(holder,s.holder)||!curved_same_box(plate,s.plate)||holder.center!=s.holder.center)return curved_refuse("actual collider identity/holder changed");
    const double plane=curved_plane(plate),expected=curved_nominal(p_step);
    // Provenance only: actual represented plane drives all contact equations.
    // This bound is NOT a penetration or stationarity tolerance.
    if(Math::abs(plane-expected)>1e-8||double(plate.center.z)!=double(real_t(expected+.01))||double(plate.half.z)!=double(real_t(.01))||plane<.04||plane>.06700001)return curved_refuse("actual represented full press-release schedule mismatch");
    PackedFloat64Array q,v;q.resize(CURVED_DOF);v.resize(CURVED_DOF);MathdotCurvedCPUStats stats{};char reason[256]={};
    if(!mathdot_curved_cpu_prepare(s.core,plane,q.ptrw(),v.ptrw(),&stats,reason,sizeof(reason)))return curved_refuse(String::utf8(reason));
    bool boundary[CURVED_N]={};for(int i=0;i<s.skin.size();++i)boundary[s.skin[i]]=true;
    for(int i=0;i<CURVED_N;++i)if((q[3*i+2]==plane||q[3*i+2]==0.)&&!boundary[i]){mathdot_curved_cpu_discard(s.core);return curved_refuse("contact not on actual boundary");}
    Ref<ArrayMesh> scratch=curved_mesh(q,s.skin,s.indices,s.material);
    if(scratch.is_null()){mathdot_curved_cpu_discard(s.core);return curved_refuse("scratch direct mesh construction refused");}
    Dictionary out=curved_stats(stats);out["attempted_step"]=p_step;out["plane_m"]=plane;out["nominal_plane_m"]=expected;out["plate"]=curved_box_info(plate);out["holder"]=curved_box_info(holder);
    out["candidate_q"]=q;out["candidate_v"]=v;
    if(p_inject_failure){
        mathdot_curved_cpu_discard(s.core);const Dictionary after=_test_get_curved_cpu_capture();
        const bool unchanged=bool(after["accepted"])&&int(after["committed_step"])==s.step&&int64_t(after["mesh_resource_id"])==int64_t(before["mesh_resource_id"])&&
            curved_bytes_equal(PackedFloat64Array(after["q"]),PackedFloat64Array(before["q"]))&&curved_bytes_equal(PackedFloat64Array(after["v"]),PackedFloat64Array(before["v"]))&&
            after["render_vertices"]==before["render_vertices"]&&after["render_indices"]==before["render_indices"]&&after["render_normals"]==before["render_normals"]&&after["contact_state"]==before["contact_state"]&&after["plane_m"]==before["plane_m"];
        out["accepted"]=false;out["injected_failure"]=true;out["rollback_unchanged"]=unchanged;out["committed_step"]=s.step;out["before"]=before;out["after"]=after;return out;
    }
    const Ref<ArrayMesh> old=s.resource;mesh->set_mesh(scratch);
    if(!curved_geometry(mesh,scratch,q,s.skin,s.indices)){mesh->set_mesh(old);mathdot_curved_cpu_discard(s.core);return curved_refuse("native scratch readback refused");}
    if(!mathdot_curved_cpu_commit(s.core)){mesh->set_mesh(old);mathdot_curved_cpu_discard(s.core);return curved_refuse("core commit refused");}
    s.resource=scratch;s.committed_q=q;s.committed_v=v;s.step=p_step;s.plane=plane;s.plate=plate;
    out["accepted"]=true;out["injected_failure"]=false;out["committed_step"]=s.step;out["committed"]=_test_get_curved_cpu_capture();return out;
}
Dictionary MathdotFlesh3D::_test_stop_curved_cpu(){
    if(!Thread::is_main_thread()||curved_cpu_state.owner!=uint64_t(get_instance_id())||!curved_cpu_state.core||curved_cpu_state.busy)return curved_refuse("no matching idle curved main-thread session");
    curved_cleanup(uint64_t(get_instance_id()));Dictionary d;d["accepted"]=true;return d;
}
#endif
