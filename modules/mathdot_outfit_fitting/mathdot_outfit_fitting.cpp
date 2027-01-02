#include "mathdot_outfit_fitting.h"
#include "outfit_core.h"
#include "core/object/class_db.h"

namespace {
namespace of = mathdot_outfit;
Dictionary fail(const String &reason) {
	Dictionary d;
	d["ok"] = false;
	d["reason"] = reason;
	return d;
}
of::V3 vec(Vector3 x) { return { double(x.x), double(x.y), double(x.z) }; }
Vector3 vec(of::V3 x) { return Vector3(real_t(x.x), real_t(x.y), real_t(x.z)); }
bool read_int(const Variant &v, int &out) {
	if (v.get_type() != Variant::INT) { return false; }
	int64_t wide = v;
	if (wide < INT32_MIN || wide > INT32_MAX) { return false; }
	out = int(wide); return true;
}
bool read_real(const Variant &v, double &out) {
	if (v.get_type() != Variant::FLOAT && v.get_type() != Variant::INT) { return false; }
	out = double(v); return std::isfinite(out);
}
bool mesh_supported(const Ref<ArrayMesh> &m, int max_surfaces) {
	if (m.is_null() || m->get_surface_count() < 1 || m->get_surface_count() > max_surfaces || m->get_blend_shape_count() != 0) { return false; }
	for (int i = 0; i < m->get_surface_count(); ++i) {
		if (m->surface_get_primitive_type(i) != Mesh::PRIMITIVE_TRIANGLES || !m->surface_get_lods(i).is_empty() || (m->surface_get_format(i) & Mesh::ARRAY_FLAG_USE_2D_VERTICES)) { return false; }
	}
	return true;
}
bool read_geometry(const Array &a, std::vector<of::V3> &positions, std::vector<of::Tri> &faces) {
	if (a.size() != Mesh::ARRAY_MAX || a[Mesh::ARRAY_VERTEX].get_type()!=Variant::PACKED_VECTOR3_ARRAY || a[Mesh::ARRAY_INDEX].get_type()!=Variant::PACKED_INT32_ARRAY) { return false; }
	PackedVector3Array p = a[Mesh::ARRAY_VERTEX];
	PackedInt32Array index = a[Mesh::ARRAY_INDEX];
	if (p.is_empty() || size_t(p.size()) > of::MAX_VERTICES || index.is_empty() || index.size()%3 != 0 || size_t(index.size()/3)>of::MAX_FACES) { return false; }
	positions.reserve(p.size()); faces.reserve(index.size()/3);
	for (int i=0;i<p.size();++i) { positions.push_back(vec(p[i])); }
	for (int i=0;i<index.size();i+=3) { faces.push_back({index[i],index[i+1],index[i+2]}); }
	return true;
}
bool read_regions(const Variant &v,std::vector<int> &out,size_t n) {
	if (v.get_type()!=Variant::PACKED_INT32_ARRAY) { return false; }
	PackedInt32Array values=v;
	if (size_t(values.size())!=n) { return false; }
	out.reserve(n); for (int i=0;i<values.size();++i) { out.push_back(values[i]); }
	return true;
}
bool target_skin(const Array &a,const of::Body &body,int width,std::vector<of::Weights> &out) {
	if (a[Mesh::ARRAY_BONES].get_type()!=Variant::PACKED_INT32_ARRAY || a[Mesh::ARRAY_WEIGHTS].get_type()!=Variant::PACKED_FLOAT32_ARRAY) { return false; }
	PackedInt32Array bones=a[Mesh::ARRAY_BONES]; PackedFloat32Array weights=a[Mesh::ARRAY_WEIGHTS];
	if (size_t(bones.size())!=body.positions.size()*width || bones.size()!=weights.size()) { return false; }
	out.resize(body.positions.size());
	for (size_t i=0;i<out.size();++i) {
		out[i].reserve(width);
		for (int k=0;k<width;++k) { int off=int(i*width)+k; out[i].emplace_back(bones[off],weights[off]); }
	}
	return true;
}
bool read_anchor(const Dictionary &d,of::Anchor &a) {
	if (!read_int(d.get("face",Variant()),a.face) || d.get("bary",Variant()).get_type()!=Variant::VECTOR3 || !read_real(d.get("offset",Variant()),a.offset) || !read_int(d.get("region",Variant()),a.region)) { return false; }
	a.bary=vec(Vector3(d["bary"])); return true;
}
bool read_mapping(const Variant &v,size_t size,std::vector<of::Correspondence> &out) {
	if (v.get_type()!=Variant::DICTIONARY) { return false; }
	Dictionary d=v;
	if (d.get("face",Variant()).get_type()!=Variant::PACKED_INT32_ARRAY || d.get("bary",Variant()).get_type()!=Variant::PACKED_VECTOR3_ARRAY || d.get("offset",Variant()).get_type()!=Variant::PACKED_FLOAT32_ARRAY || d.get("region",Variant()).get_type()!=Variant::PACKED_INT32_ARRAY || d.get("rigid_group",Variant()).get_type()!=Variant::PACKED_INT32_ARRAY) { return false; }
	PackedInt32Array face=d["face"], region=d["region"], group=d["rigid_group"];
	PackedVector3Array bary=d["bary"]; PackedFloat32Array offset=d["offset"];
	if (size_t(face.size())!=size || size_t(bary.size())!=size || size_t(offset.size())!=size || size_t(region.size())!=size || size_t(group.size())!=size) { return false; }
	out.reserve(size);
	for (size_t i=0;i<size;++i) { int j=int(i); out.push_back({{face[j],vec(bary[j]),offset[j],region[j]},group[j]}); }
	return true;
}
} // namespace

void MathdotOutfitFitting::_bind_methods() {
	ClassDB::bind_method(D_METHOD("fit","source_body","target_body","garment","recipe"), &MathdotOutfitFitting::fit);
	ClassDB::bind_method(D_METHOD("fit_layered","source_body","target_body","layers","qa_recipe","proposal"), &MathdotOutfitFitting::fit_layered);
}

Dictionary MathdotOutfitFitting::fit(const Ref<ArrayMesh> &p_source_body,const Ref<ArrayMesh> &p_target_body,const Ref<ArrayMesh> &p_garment,const Dictionary &p_recipe) const {
	return fit_with_offset(p_source_body,p_target_body,p_garment,p_recipe,0);
}

Dictionary MathdotOutfitFitting::fit_with_offset(const Ref<ArrayMesh> &p_source_body,const Ref<ArrayMesh> &p_target_body,const Ref<ArrayMesh> &p_garment,const Dictionary &p_recipe,double p_target_offset) const {
	if (!mesh_supported(p_source_body,1) || !mesh_supported(p_target_body,1) || !mesh_supported(p_garment,int(of::MAX_SURFACES))) { return fail("Stage 1 requires indexed 3D triangle ArrayMesh, a one-surface same-topology body, no LODs or blend shapes"); }
	if (p_recipe.get("surface_maps",Variant()).get_type()!=Variant::ARRAY || p_recipe.get("rigid_groups",Variant()).get_type()!=Variant::ARRAY || p_recipe.get("target_bind_map",Variant()).get_type()!=Variant::PACKED_INT32_ARRAY) { return fail("missing/malformed surface_maps, rigid_groups, or target_bind_map"); }
	of::Options options;
	options.target_offset_addition = p_target_offset;
	if (!read_int(p_recipe.get("destination_bind_count",Variant()),options.destination_bind_count) || !read_int(p_recipe.get("max_influences",4),options.max_influences) || !read_real(p_recipe.get("max_dropped_mass",.02),options.max_dropped_mass) || !read_real(p_recipe.get("source_match_tolerance",.0001),options.source_match_tolerance) || !read_real(p_recipe.get("max_rigid_radius",.5),options.max_rigid_radius)) { return fail("malformed recipe options"); }
	PackedInt32Array bind_map=p_recipe["target_bind_map"];
	if (bind_map.size()>65536 || bind_map.is_empty()) { return fail("invalid bind map size"); }
	for (int i=0;i<bind_map.size();++i) { options.target_bind_map.push_back(bind_map[i]); }
	if (!of::valid_options(options)) { return fail("invalid recipe option bounds or noninjective bind map"); }
	of::Body source,target;
	Array source_arrays=p_source_body->surface_get_arrays(0), target_arrays=p_target_body->surface_get_arrays(0);
	if (!read_geometry(source_arrays,source.positions,source.faces) || !read_geometry(target_arrays,target.positions,target.faces) || !read_regions(p_recipe.get("source_face_regions",Variant()),source.regions,source.faces.size()) || !read_regions(p_recipe.get("target_face_regions",Variant()),target.regions,target.faces.size()) || !target_skin(target_arrays,target,(p_target_body->surface_get_format(0)&Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS)?8:4,target.weights)) { return fail("unsupported body geometry, face region, or target skin arrays"); }
	Array mappings=p_recipe["surface_maps"], groups_in=p_recipe["rigid_groups"];
	if (mappings.size()!=p_garment->get_surface_count() || size_t(groups_in.size())>of::MAX_VERTICES) { return fail("recipe surface/group count mismatch"); }
	std::vector<of::RigidGroup> groups;
	groups.reserve(groups_in.size());
	for (int i=0;i<groups_in.size();++i) {
		if (groups_in[i].get_type()!=Variant::DICTIONARY) { return fail("malformed rigid group"); }
		Dictionary d=groups_in[i]; of::RigidGroup g;
		if (!read_anchor(d,g.anchor)||!read_int(d.get("body_bind",Variant()),g.body_bind)) { return fail("rigid group must explicitly provide face, bary, offset, region and body_bind"); }
		// The surface correspondence offset is packed binary32, so canonicalize group offset to the same representation.
		g.anchor.offset=double(float(g.anchor.offset));
		groups.push_back(g);
	}
	std::vector<of::Surface> garment;
	std::vector<Array> original_arrays;
	garment.reserve(mappings.size()); original_arrays.reserve(mappings.size());
	size_t vertex_total=0, face_total=0;
	for (int i=0;i<mappings.size();++i) {
		Array a=p_garment->surface_get_arrays(i); of::Surface g;
		if (!read_geometry(a,g.positions,g.faces) || g.positions.size()>of::MAX_VERTICES-vertex_total || g.faces.size()>of::MAX_FACES-face_total || !read_mapping(mappings[i],g.positions.size(),g.correspondence)) { return fail("unsupported garment geometry, mapping arrays, or total bounds"); }
		vertex_total+=g.positions.size(); face_total+=g.faces.size();
		if (a[Mesh::ARRAY_NORMAL].get_type()!=Variant::NIL) {
			if (a[Mesh::ARRAY_NORMAL].get_type()!=Variant::PACKED_VECTOR3_ARRAY) { return fail("malformed garment normal attribute"); }
			PackedVector3Array normals=a[Mesh::ARRAY_NORMAL]; if (size_t(normals.size())!=g.positions.size()) { return fail("garment normal count mismatch"); }
			for (int j=0;j<normals.size();++j) { g.source_normals.push_back(vec(normals[j])); }
		}
		if (a[Mesh::ARRAY_TEX_UV].get_type()!=Variant::NIL) {
			if (a[Mesh::ARRAY_TEX_UV].get_type()!=Variant::PACKED_VECTOR2_ARRAY) { return fail("malformed garment UV attribute"); }
			PackedVector2Array uv=a[Mesh::ARRAY_TEX_UV]; if (size_t(uv.size())!=g.positions.size()) { return fail("garment UV count mismatch"); }
			for (int j=0;j<uv.size();++j) { Vector2 q=uv[j]; g.uv.push_back({double(q.x),double(q.y)}); }
		} else if (a[Mesh::ARRAY_TANGENT].get_type()!=Variant::NIL) { return fail("garment tangents lack an authored UV chart"); }
		garment.push_back(std::move(g)); original_arrays.push_back(a.duplicate());
	}
	const of::Result result=of::fit(source,target,garment,groups,options);
	if (!result.ok) { return fail(String(result.reason)); }
	Ref<ArrayMesh> fitted; fitted.instantiate();
	for (size_t si=0;si<result.surfaces.size();++si) {
		const of::FittedSurface &d=result.surfaces[si]; Array a=original_arrays[si];
		const int n=int(d.positions.size()), width=options.max_influences;
		PackedVector3Array p, normals; PackedInt32Array bones; PackedFloat32Array weights,tangents;
		p.resize(n); normals.resize(n); bones.resize(n*width); weights.resize(n*width);
		if (!d.tangents.empty()) { tangents.resize(n*4); }
		for (int j=0;j<n;++j) {
			p.set(j,vec(d.positions[j])); normals.set(j,vec(d.normals[j]));
			for (int k=0;k<width;++k) {
				bool present=size_t(k)<d.weights[j].size();
				bones.set(j*width+k,present?d.weights[j][k].first:0);
				weights.set(j*width+k,present?float(d.weights[j][k].second):0.f);
			}
			if (!d.tangents.empty()) { for (int k=0;k<4;++k) { tangents.set(j*4+k,float(d.tangents[j][k])); } }
		}
		a[Mesh::ARRAY_VERTEX]=p; a[Mesh::ARRAY_NORMAL]=normals; a[Mesh::ARRAY_BONES]=bones; a[Mesh::ARRAY_WEIGHTS]=weights;
		a[Mesh::ARRAY_TANGENT]=d.tangents.empty()?Variant():Variant(tangents);
		uint64_t flags=uint64_t(0), input=uint64_t(p_garment->surface_get_format(int(si)));
		// Preserve custom attribute format bits, not compression or an obsolete target width.
		for (int shift : {Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT,Mesh::ARRAY_FORMAT_CUSTOM1_SHIFT,Mesh::ARRAY_FORMAT_CUSTOM2_SHIFT,Mesh::ARRAY_FORMAT_CUSTOM3_SHIFT}) { flags|=input&(uint64_t(Mesh::ARRAY_FORMAT_CUSTOM_MASK)<<shift); }
		if (width==8) { flags|=uint64_t(Mesh::ARRAY_FLAG_USE_8_BONE_WEIGHTS); }
		fitted->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES,a,TypedArray<Array>(),Dictionary(),BitField<Mesh::ArrayFormat>(flags));
		if (fitted->get_surface_count()!=int(si)+1) { return fail("native ArrayMesh creation failed; no output returned"); }
		fitted->surface_set_name(int(si),p_garment->surface_get_name(int(si)));
		fitted->surface_set_material(int(si),p_garment->surface_get_material(int(si)));
	}
	Dictionary d;
	d["ok"]=true; d["mesh"]=fitted; d["vertex_count"]=int(vertex_total); d["rigid_vertices"]=result.rigid_vertices; d["max_dropped_mass"]=result.max_dropped_mass;
	return d;
}
