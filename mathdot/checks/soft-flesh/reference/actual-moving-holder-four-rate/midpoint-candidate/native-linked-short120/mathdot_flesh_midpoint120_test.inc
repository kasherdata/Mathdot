// Isolated neutral fixed-holder midpoint 120-step diagnostic; never production.
#if defined(MATHDOT_CONFORMING_CAPTURE_TEST) && defined(MATHDOT_MIDPOINT120_CPU_CAPTURE_TEST)
#include "midpoint120_test/midpoint120_c_api.h"
#include "core/crypto/crypto_core.h"
#include "core/io/json.h"
#include "core/io/marshalls.h"
#include "core/os/thread.h"
#include "servers/physics_3d/physics_server_3d.h"

namespace {
constexpr int MP120_N=405,MP120_DOF=1215,MP120_T=1536,MP120_CAP=81,MP120_SKIN=258,MP120_FACES=512;
constexpr double MP120_DT=1./60.;
struct Midpoint120Box {
    uint64_t node=0,body=0,shape=0,body_rid=0,shape_rid=0;
    Vector3 center,half;
};
struct Midpoint120CPUState {
    uint64_t owner=0,mesh=0;
    NodePath mesh_path,holder_path;
    Midpoint120Box holder;
    Ref<ArrayMesh> resource;
    Ref<Material> surface_material,override_material;
    PackedInt32Array skin,indices,cap;
    PackedFloat64Array committed_q,committed_v;
    mdmp120_handle*core=nullptr;
    int step=0;
    bool busy=false;
};
Midpoint120CPUState midpoint120_cpu_state;
struct Midpoint120Busy { bool &flag; explicit Midpoint120Busy(bool &p_flag):flag(p_flag){flag=true;} ~Midpoint120Busy(){flag=false;} };
Dictionary midpoint120_refuse(const String &why){ Dictionary d;d["accepted"]=false;d["reason"]=why;return d; }
void midpoint120_cleanup(uint64_t owner){
    if(midpoint120_cpu_state.owner!=owner||owner==0)return;
    mdmp120_destroy(midpoint120_cpu_state.core);midpoint120_cpu_state=Midpoint120CPUState();
}
bool midpoint120_packet(const PackedByteArray&bytes,int count,const char *expected,PackedFloat64Array &out){
    static_assert(sizeof(double)==8);
    if(bytes.size()!=count*8)return false;
    unsigned char hash[32]={};
    if(CryptoCore::sha256(bytes.ptr(),size_t(bytes.size()),hash)!=OK||String::hex_encode_buffer(hash,32)!=String(expected))return false;
    if(out.resize(count)!=OK)return false;
    for(int i=0;i<count;++i){double v=decode_double(bytes.ptr()+8*i);if(!Math::is_finite(v))return false;out.set(i,v);}
    return true;
}
bool midpoint120_box(Node*p_node,Midpoint120Box&r){
    auto*s=Object::cast_to<CollisionShape3D>(p_node);
    if(!s||s->is_disabled()||s->get_transform()!=Transform3D())return false;
    auto*b=Object::cast_to<StaticBody3D>(s->get_parent());
    if(!b||b->get_global_transform().basis!=Basis())return false;
    const Ref<BoxShape3D> shape=s->get_shape();if(shape.is_null())return false;
    PhysicsServer3D*ps=PhysicsServer3D::get_singleton();if(!ps)return false;
    const RID br=b->get_rid(),sr=shape->get_rid();
    if(!br.is_valid()||!sr.is_valid()||ps->body_get_shape_count(br)!=1||ps->body_get_shape(br,0)!=sr||
       b->shape_owner_get_owner(b->shape_find_owner(0))!=s||ps->body_get_shape_transform(br,0)!=Transform3D())return false;
    const Variant transform=ps->body_get_state(br,PS3DE::BODY_STATE_TRANSFORM);
    const Variant extent=ps->shape_get_data(sr);
    if(transform.get_type()!=Variant::TRANSFORM3D||extent.get_type()!=Variant::VECTOR3)return false;
    const Transform3D actual=transform;const Vector3 half=extent;
    const Vector3 expected_center(real_t(-1.08*.065),0,real_t(-.01));
    const Vector3 expected_half(real_t(.25),real_t(.25),real_t(.01));
    if(actual!=b->get_global_transform()||actual!=s->get_global_transform()||actual.basis!=Basis()||
       actual.origin!=expected_center||half!=expected_half||half!=shape->get_size()*real_t(.5)||
       double(actual.origin.z)+double(half.z)!=0.)return false;
    r.node=uint64_t(s->get_instance_id());r.body=uint64_t(b->get_instance_id());r.shape=uint64_t(shape->get_instance_id());
    r.body_rid=br.get_id();r.shape_rid=sr.get_id();r.center=actual.origin;r.half=half;return true;
}
bool midpoint120_same_box(const Midpoint120Box&a,const Midpoint120Box&b){
    return a.node==b.node&&a.body==b.body&&a.shape==b.shape&&a.body_rid==b.body_rid&&a.shape_rid==b.shape_rid&&a.center==b.center&&a.half==b.half;
}
Dictionary midpoint120_box_info(const Midpoint120Box&p){
    Dictionary d;d["shape_node_id"]=int64_t(p.node);d["body_node_id"]=int64_t(p.body);d["shape_resource_id"]=int64_t(p.shape);
    d["body_rid"]=int64_t(p.body_rid);d["shape_rid"]=int64_t(p.shape_rid);
    d["center_x_m"]=double(p.center.x);d["center_y_m"]=double(p.center.y);d["center_z_m"]=double(p.center.z);
    d["half_x_m"]=double(p.half.x);d["half_y_m"]=double(p.half.y);d["half_z_m"]=double(p.half.z);return d;
}
bool midpoint120_in_holder(const PackedFloat64Array&q,const PackedFloat64Array&v,const PackedInt32Array&cap,const Midpoint120Box&b){
    if(q.size()!=MP120_DOF||v.size()!=MP120_DOF||cap.size()!=MP120_CAP)return false;
    bool fixed[MP120_N]={};for(int i:cap){if(i<0||i>=MP120_N||fixed[i])return false;fixed[i]=true;}
    for(int i=0;i<MP120_N;++i){for(int k=0;k<3;++k)if(!Math::is_finite(q[3*i+k])||!Math::is_finite(v[3*i+k]))return false;
        if(Math::abs(q[3*i]-double(b.center.x))>=double(b.half.x)||Math::abs(q[3*i+1]-double(b.center.y))>=double(b.half.y))return false;
        if(fixed[i]){if(q[3*i+2]!=0.||v[3*i+2]!=0.)return false;}else if(q[3*i+2]<=0.)return false;}
    return true;
}
bool midpoint120_resource(const Ref<ArrayMesh>&res,const PackedFloat64Array&q,const PackedInt32Array&skin,const PackedInt32Array&indices){
    if(res.is_null()||res->get_surface_count()!=1||res->surface_get_primitive_type(0)!=Mesh::PRIMITIVE_TRIANGLES||res->get_blend_shape_count()!=0||
       (res->surface_get_format(0)&Mesh::ARRAY_FORMAT_BONES)||(res->surface_get_format(0)&Mesh::ARRAY_FORMAT_WEIGHTS))return false;
    const RID rid=res->get_rid();auto*rs=RS::get_singleton();if(!rs||!rid.is_valid()||rs->mesh_get_surface_count(rid)!=1)return false;
    const Array a=res->surface_get_arrays(0),actual=rs->mesh_surface_get_arrays(rid,0);
    if(a.size()!=Mesh::ARRAY_MAX||actual.size()!=Mesh::ARRAY_MAX||a[Mesh::ARRAY_VERTEX].get_type()!=Variant::PACKED_VECTOR3_ARRAY||
       a[Mesh::ARRAY_INDEX].get_type()!=Variant::PACKED_INT32_ARRAY||a[Mesh::ARRAY_NORMAL].get_type()!=Variant::PACKED_VECTOR3_ARRAY||
       actual[Mesh::ARRAY_VERTEX]!=a[Mesh::ARRAY_VERTEX]||actual[Mesh::ARRAY_INDEX]!=a[Mesh::ARRAY_INDEX]||actual[Mesh::ARRAY_NORMAL]!=a[Mesh::ARRAY_NORMAL])return false;
    const PackedVector3Array vertices=a[Mesh::ARRAY_VERTEX],normals=a[Mesh::ARRAY_NORMAL];const PackedInt32Array faces=a[Mesh::ARRAY_INDEX];
    if(vertices.size()!=MP120_SKIN||normals.size()!=MP120_SKIN||faces!=indices||q.size()!=MP120_DOF||skin.size()!=MP120_SKIN)return false;
    for(int i=0;i<MP120_SKIN;++i){const int k=3*skin[i];if(vertices[i]!=Vector3(q[k],q[k+1],q[k+2])||!normals[i].is_finite()||normals[i].length_squared()<real_t(.9))return false;}
    return true;
}
bool midpoint120_geometry(MeshInstance3D*mesh,const Midpoint120CPUState&s,const Ref<ArrayMesh>&res,const PackedFloat64Array&q){
    return mesh&&uint64_t(mesh->get_instance_id())==s.mesh&&mesh->get_global_transform()==Transform3D()&&mesh->get_mesh().ptr()==res.ptr()&&
       mesh->get_skin().is_null()&&mesh->get_material_override()==s.override_material&&mesh->get_surface_override_material(0).is_null()&&
       mesh->has_meta("material_owner_tag")&&int(mesh->get_meta("material_owner_tag"))==104&&res.is_valid()&&res->surface_get_material(0)==s.surface_material&&
       midpoint120_resource(res,q,s.skin,s.indices);
}
Ref<ArrayMesh> midpoint120_make_mesh(const PackedFloat64Array&q,const Midpoint120CPUState&s){
    PackedVector3Array vertices,normals;vertices.resize(MP120_SKIN);normals.resize(MP120_SKIN);
    for(int i=0;i<MP120_SKIN;++i){const int k=3*s.skin[i];vertices.set(i,Vector3(q[k],q[k+1],q[k+2]));normals.set(i,Vector3());}
    for(int i=0;i<s.indices.size();i+=3){const int a=s.indices[i],b=s.indices[i+1],c=s.indices[i+2];
        const Vector3 n=(vertices[c]-vertices[a]).cross(vertices[b]-vertices[a]);
        if(!n.is_finite()||n.length_squared()<=0)return Ref<ArrayMesh>();
        normals.set(a,normals[a]+n);normals.set(b,normals[b]+n);normals.set(c,normals[c]+n);}
    for(int i=0;i<MP120_SKIN;++i){if(!normals[i].is_finite()||normals[i].length_squared()<=0)return Ref<ArrayMesh>();normals.set(i,normals[i].normalized());}
    Array a;a.resize(Mesh::ARRAY_MAX);a[Mesh::ARRAY_VERTEX]=vertices;a[Mesh::ARRAY_NORMAL]=normals;a[Mesh::ARRAY_INDEX]=s.indices;
    Ref<ArrayMesh> out;out.instantiate();out->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,a);
    if(out->get_surface_count()!=1)return Ref<ArrayMesh>();
    if(s.surface_material.is_valid())out->surface_set_material(0,s.surface_material);
    if(!midpoint120_resource(out,q,s.skin,s.indices))return Ref<ArrayMesh>();
    const Array got=out->surface_get_arrays(0);const PackedVector3Array back=got[Mesh::ARRAY_NORMAL];
    for(int i=0;i<MP120_SKIN;++i)if(back[i].dot(normals[i])<real_t(.99))return Ref<ArrayMesh>();
    return out;
}
bool midpoint120_bytes(const PackedFloat64Array&a,const PackedFloat64Array&b){
    return a.size()==b.size()&&(a.is_empty()||memcmp(a.ptr(),b.ptr(),a.size()*sizeof(double))==0);
}
Dictionary midpoint120_geom_stats(const mdmp120_geometry&g){
    Dictionary d;d["volume_ratio"]=g.volume_ratio;d["min_J"]=g.min_J;d["max_skin"]=g.max_skin;d["max_dome"]=g.max_dome;
    d["max_principal"]=g.max_principal;d["max_all"]=g.max_all;d["min_z_m"]=g.min_z_m;d["max_slide_m"]=g.max_slide_m;return d;
}
Dictionary midpoint120_stats(const mdmp120_stats&r){
    Dictionary d;d["abi_version"]=int64_t(r.abi_version);d["iterations"]=int64_t(r.iterations);d["evaluations"]=int64_t(r.evaluations);
    d["backtracks"]=int64_t(r.backtracks);d["swaps"]=int64_t(r.swaps);d["residual_N"]=r.residual_N;d["max_linear_residual_N"]=r.max_linear_residual_N;
    d["endpoint"]=midpoint120_geom_stats(r.endpoint);d["midpoint"]=midpoint120_geom_stats(r.midpoint);return d;
}
}
Dictionary MathdotFlesh3D::_test_start_midpoint120_cpu(const NodePath&p_mesh,const NodePath&p_holder,const String&p_fixture_json,const PackedByteArray&p_seed,const PackedByteArray&p_bounds){
    if(!Thread::is_main_thread()||active||built||midpoint120_cpu_state.owner!=0)return midpoint120_refuse("fresh isolated inactive main-thread midpoint owner required");
    {MutexLock lock(conforming_capture_mutex);if(conforming_capture_pending)return midpoint120_refuse("other test capture pending");}
    if(!RD::get_singleton()||!RS::get_singleton()||RS::get_singleton()->get_current_rendering_method()!="forward_plus"||
       RS::get_singleton()->get_current_rendering_driver_name()!="vulkan")return midpoint120_refuse("actual Forward+ Vulkan RenderingDevice required");
    if(mdmp120_abi_version()!=MDMP120_ABI_VERSION)return midpoint120_refuse("isolated midpoint ABI version");
    if(p_fixture_json.sha256_text()!="df1929a5fda06764ca6d08925e980d49ce97b2242d17bb4fb4786031f022a1bf")return midpoint120_refuse("exact topology JSON required");
    PackedFloat64Array seed,bounds;
    if(!midpoint120_packet(p_seed,MDMP120_INPUT_COUNT,"40b7224e236afc47de4464afef59d996d6114b9604c4466bc8eb99bc57446c80",seed)||
       !midpoint120_packet(p_bounds,MDMP120_BOUNDS_COUNT,"c95120154882262887e7aae772f1687577fa400b69f110f4cbbe797ad28c2b23",bounds))return midpoint120_refuse("exact finite binary64 seed/bounds required");
    const Variant parsed=JSON::parse_string(p_fixture_json);if(parsed.get_type()!=Variant::DICTIONARY)return midpoint120_refuse("fixture JSON parse");
    const Dictionary data=parsed;const Array pv=data["v"],pt=data["tets"],pc=data["cap"],pb=data["boundary"],ps=data["skin"];
    if(int(data["owner"])!=104||pv.size()!=MP120_N||pt.size()!=MP120_T||pc.size()!=MP120_CAP||pb.size()!=MP120_FACES||ps.size()!=MP120_SKIN)return midpoint120_refuse("fixture dimensions/owner");
    // Numeric rest/q/v come exclusively from the hash-pinned LE packet. JSON is topology only.
    Midpoint120CPUState next;next.owner=uint64_t(get_instance_id());next.mesh_path=p_mesh;next.holder_path=p_holder;
    auto*mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(p_mesh));
    if(!mesh||!midpoint120_box(get_node_or_null(p_holder),next.holder))return midpoint120_refuse("actual neutral mesh and represented finite holder required");
    next.mesh=uint64_t(mesh->get_instance_id());next.resource=mesh->get_mesh();if(next.resource.is_null()||next.resource->get_surface_count()!=1)return midpoint120_refuse("actual ArrayMesh");
    next.surface_material=next.resource->surface_get_material(0);next.override_material=mesh->get_material_override();
    next.committed_q.resize(MP120_DOF);next.committed_v.resize(MP120_DOF);
    for(int i=0;i<MP120_DOF;++i){next.committed_q.set(i,seed[MP120_DOF+i]);next.committed_v.set(i,seed[2*MP120_DOF+i]);}
    int inverse[MP120_N];for(int i=0;i<MP120_N;++i)inverse[i]=-1;
    for(int i=0;i<MP120_SKIN;++i){const int j=ps[i];if(j<0||j>=MP120_N||inverse[j]!=-1)return midpoint120_refuse("unique identity skin");inverse[j]=i;next.skin.push_back(j);}
    for(int i=0;i<MP120_CAP;++i){const int j=pc[i];if(j<0||j>=MP120_N||inverse[j]<0||seed[3*j+2]!=0.)return midpoint120_refuse("planar cap identity");next.cap.push_back(j);}
    for(int i=0;i<MP120_FACES;++i){const Array a=pb[i];if(a.size()!=3)return midpoint120_refuse("boundary face");const int order[3]={0,2,1};for(int k:order){const int j=a[k];if(j<0||j>=MP120_N||inverse[j]<0)return midpoint120_refuse("boundary identity");next.indices.push_back(inverse[j]);}}
    if(!midpoint120_in_holder(next.committed_q,next.committed_v,next.cap,next.holder)||!midpoint120_geometry(mesh,next,next.resource,next.committed_q))
        return midpoint120_refuse("actual initial direct mesh/holder identity");
    char reason[MDMP120_ERROR_MAX]={};if(mdmp120_create(seed.ptr(),seed.size(),bounds.ptr(),bounds.size(),&next.core,reason,sizeof(reason))!=MDMP120_OK)return midpoint120_refuse(String::utf8(reason));
    PackedFloat64Array q,v;q.resize(MP120_DOF);v.resize(MP120_DOF);uint32_t revision=99;
    if(mdmp120_read_committed(next.core,q.ptrw(),q.size(),v.ptrw(),v.size(),&revision)!=MDMP120_OK||revision!=0||!midpoint120_bytes(q,next.committed_q)||!midpoint120_bytes(v,next.committed_v)){mdmp120_destroy(next.core);return midpoint120_refuse("actual core initial readback refused");}
    midpoint120_cpu_state=next;Dictionary out=_test_get_midpoint120_cpu_capture();if(!bool(out["accepted"])){midpoint120_cleanup(next.owner);return out;}
    out["mode"]="actual_linked_midpoint120_cpu_test_only";out["owner"]=int64_t(next.owner);out["skin_ids"]=next.skin;out["indices"]=next.indices;return out;
}
Dictionary MathdotFlesh3D::_test_get_midpoint120_cpu_capture(){
    if(!Thread::is_main_thread())return midpoint120_refuse("main thread only");
    auto&s=midpoint120_cpu_state;if(s.owner!=uint64_t(get_instance_id())||!s.core||active||built)return midpoint120_refuse("no matching inactive midpoint session");
    auto*mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(s.mesh_path));Midpoint120Box holder;
    if(!midpoint120_box(get_node_or_null(s.holder_path),holder)||!midpoint120_same_box(holder,s.holder)||!midpoint120_geometry(mesh,s,s.resource,s.committed_q))return midpoint120_refuse("committed mesh/holder changed externally");
    PackedFloat64Array q,v;q.resize(MP120_DOF);v.resize(MP120_DOF);uint32_t revision=99;
    if(mdmp120_read_committed(s.core,q.ptrw(),q.size(),v.ptrw(),v.size(),&revision)!=MDMP120_OK||revision!=uint32_t(s.step)||
       !midpoint120_bytes(q,s.committed_q)||!midpoint120_bytes(v,s.committed_v)||!midpoint120_in_holder(q,v,s.cap,holder))return midpoint120_refuse("committed core mismatch");
    const Array a=s.resource->surface_get_arrays(0);Dictionary d;d["accepted"]=true;d["committed_step"]=s.step;d["q"]=q;d["v"]=v;
    d["mesh_id"]=int64_t(s.mesh);d["mesh_resource_id"]=int64_t(uint64_t(s.resource->get_instance_id()));d["mesh_rid"]=int64_t(s.resource->get_rid().get_id());
    d["render_vertices"]=a[Mesh::ARRAY_VERTEX];d["render_indices"]=a[Mesh::ARRAY_INDEX];d["render_normals"]=a[Mesh::ARRAY_NORMAL];d["render_surface"]=a;d["holder"]=midpoint120_box_info(holder);return d;
}
Dictionary MathdotFlesh3D::_test_step_midpoint120_cpu(int p_step,double p_dt,bool p_inject_failure){
    if(!Thread::is_main_thread())return midpoint120_refuse("main thread only");
    auto&s=midpoint120_cpu_state;if(s.owner!=uint64_t(get_instance_id())||!s.core||s.busy||active||built||s.step>=MDMP120_MAX_STEPS||p_step!=s.step+1||p_dt!=MP120_DT)
        return midpoint120_refuse("invalid owner or exact sequential 60 Hz diagnostic step");
    const Dictionary before=_test_get_midpoint120_cpu_capture();if(!bool(before["accepted"]))return before;
    Midpoint120Busy transaction(s.busy);
    auto*mesh=Object::cast_to<MeshInstance3D>(get_node_or_null(s.mesh_path));
    char reason[MDMP120_ERROR_MAX]={};if(mdmp120_prepare(s.core,uint32_t(p_step),p_dt,reason,sizeof(reason))!=MDMP120_OK)return midpoint120_refuse(String::utf8(reason));
    PackedFloat64Array q,v,qmid;q.resize(MP120_DOF);v.resize(MP120_DOF);qmid.resize(MP120_DOF);mdmp120_stats stats{};
    auto discard=[&](const String&why){mdmp120_discard(s.core);return midpoint120_refuse(why);};
    if(mdmp120_read_prepared(s.core,q.ptrw(),q.size(),v.ptrw(),v.size(),qmid.ptrw(),qmid.size(),&stats)!=MDMP120_OK||stats.abi_version!=MDMP120_ABI_VERSION||
       !midpoint120_in_holder(q,v,s.cap,s.holder)||!midpoint120_in_holder(qmid,v,s.cap,s.holder))return discard("actual prepared core geometry refused");
    for(int i=0;i<MP120_DOF;++i)if(qmid[i]!=s.committed_q[i]+.5*(q[i]-s.committed_q[i]))return discard("represented true midpoint mismatch");
    const Ref<ArrayMesh> scratch=midpoint120_make_mesh(q,s);if(scratch.is_null()||scratch.ptr()==s.resource.ptr()||scratch->get_rid()==s.resource->get_rid())return discard("scratch direct mesh construction refused");
    Dictionary out=midpoint120_stats(stats);out["attempted_step"]=p_step;out["candidate_q"]=q;out["candidate_v"]=v;out["candidate_qmid"]=qmid;
    out["scratch_mesh_resource_id"]=int64_t(uint64_t(scratch->get_instance_id()));out["scratch_mesh_rid"]=int64_t(scratch->get_rid().get_id());
    if(p_inject_failure){
        if(mdmp120_discard(s.core)!=MDMP120_OK)return midpoint120_refuse("prepared discard refused");
        const Dictionary after=_test_get_midpoint120_cpu_capture();
        const bool unchanged=bool(after["accepted"])&&int(after["committed_step"])==s.step&&after["mesh_id"]==before["mesh_id"]&&
           after["mesh_resource_id"]==before["mesh_resource_id"]&&after["mesh_rid"]==before["mesh_rid"]&&after["holder"]==before["holder"]&&
           midpoint120_bytes(PackedFloat64Array(after["q"]),PackedFloat64Array(before["q"]))&&midpoint120_bytes(PackedFloat64Array(after["v"]),PackedFloat64Array(before["v"]))&&
           after["render_surface"]==before["render_surface"];
        out["accepted"]=false;out["injected_failure"]=true;out["rollback_unchanged"]=unchanged;out["committed_step"]=s.step;out["before"]=before;out["after"]=after;return out;
    }
    // Every source/holder/scratch check precedes the one valid infallible core commit.
    const Ref<ArrayMesh> old=s.resource;mesh->set_mesh(scratch);
    if(!midpoint120_geometry(mesh,s,scratch,q)){mesh->set_mesh(old);return discard("native scratch readback refused");}
    if(mdmp120_commit(s.core,uint32_t(p_step))!=MDMP120_OK){mesh->set_mesh(old);return discard("unexpected core commit refusal");}
    s.resource=scratch;s.committed_q=q;s.committed_v=v;s.step=p_step;
    out["accepted"]=true;out["injected_failure"]=false;out["committed_step"]=s.step;out["committed"]=_test_get_midpoint120_cpu_capture();
    if(!bool(Dictionary(out["committed"])["accepted"])){out["accepted"]=false;out["reason"]="post-commit readback failed; stop diagnostic";return out;}
    return out;
}
Dictionary MathdotFlesh3D::_test_stop_midpoint120_cpu(){
    if(!Thread::is_main_thread()||midpoint120_cpu_state.owner!=uint64_t(get_instance_id())||!midpoint120_cpu_state.core||midpoint120_cpu_state.busy)return midpoint120_refuse("no matching idle midpoint main-thread session");
    midpoint120_cleanup(uint64_t(get_instance_id()));Dictionary d;d["accepted"]=true;return d;
}
#endif
