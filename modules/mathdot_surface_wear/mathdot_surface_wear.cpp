// SPDX-License-Identifier: MIT
#include "mathdot_surface_wear.h"
#include "wear_geometry.h"
#include "wear_shader_code.h"

#include "core/io/file_access.h"
#include "core/io/image.h"
#include "core/io/resource_loader.h"
#include "core/io/resource_saver.h"
#include "core/object/class_db.h"
#include <cstring>

namespace {
struct SourceSurface {
	Array arrays;
	PackedInt32Array indices;
	int face_offset = 0;
	int triangle_count = 0;
};

template <class T> T gather(const T &p_input, const PackedInt32Array &p_indices, int p_stride = 1) {
	T out;
	out.resize(p_indices.size() * p_stride);
	for (int i = 0; i < p_indices.size(); ++i) {
		for (int j = 0; j < p_stride; ++j) {
			out.set(i * p_stride + j, p_input[p_indices[i] * p_stride + j]);
		}
	}
	return out;
}
}

Ref<MathdotSurfaceWearData> MathdotSurfaceWear::bake() const {
	ERR_FAIL_COND_V_MSG(source_mesh.is_null(), Ref<MathdotSurfaceWearData>(), "Assign a source mesh before baking wear.");
	ERR_FAIL_COND_V_MSG(source_mesh->get_blend_shape_count() != 0, Ref<MathdotSurfaceWearData>(), "Blend shapes are not supported by the static wear baker.");
	ERR_FAIL_COND_V_MSG(chart_resolution < 8 || chart_resolution > 64 || !std::isfinite(bake_distance) || bake_distance < 0.0001f || bake_distance > 10000.0f || !std::isfinite(crease_degrees) || crease_degrees < 1.0f || crease_degrees > 179.0f, Ref<MathdotSurfaceWearData>(), "Invalid wear bake settings.");
	std::vector<SourceSurface> surfaces;
	std::vector<mathdot_wear::Face> faces;
	int surface_count = source_mesh->get_surface_count();
	int dropped_lods = 0;
	int atlas_side = 4096 / (chart_resolution + 2);
	const int max_faces = atlas_side * atlas_side;
	for (int s = 0; s < surface_count; ++s) {
		ERR_FAIL_COND_V_MSG(source_mesh->surface_get_primitive_type(s) != Mesh::PRIMITIVE_TRIANGLES, Ref<MathdotSurfaceWearData>(), "Wear requires triangle surfaces.");
		dropped_lods += source_mesh->surface_get_lods(s).size();
		SourceSurface surface;
		surface.arrays = source_mesh->surface_get_arrays(s);
		ERR_FAIL_COND_V_MSG(surface.arrays.size() != Mesh::ARRAY_MAX || surface.arrays[Mesh::ARRAY_VERTEX].get_type() != Variant::PACKED_VECTOR3_ARRAY, Ref<MathdotSurfaceWearData>(), "Wear requires 3D vertex arrays.");
		for (int slot = Mesh::ARRAY_CUSTOM0; slot <= Mesh::ARRAY_WEIGHTS; ++slot) {
			ERR_FAIL_COND_V_MSG(surface.arrays[slot].get_type() != Variant::NIL, Ref<MathdotSurfaceWearData>(), "Existing custom vertex data or skinning is not silently discarded.");
		}
		PackedVector3Array positions = surface.arrays[Mesh::ARRAY_VERTEX];
		ERR_FAIL_COND_V_MSG(positions.is_empty(), Ref<MathdotSurfaceWearData>(), "Empty surface.");
		if (surface.arrays[Mesh::ARRAY_INDEX].get_type() != Variant::NIL) {
			surface.indices = surface.arrays[Mesh::ARRAY_INDEX];
		}
		if (surface.indices.is_empty()) {
			ERR_FAIL_COND_V_MSG(positions.size() > max_faces * 3, Ref<MathdotSurfaceWearData>(), "Triangle atlas capacity exceeded.");
			surface.indices.resize(positions.size());
			for (int i = 0; i < positions.size(); ++i) {
				surface.indices.set(i, i);
			}
		}
		ERR_FAIL_COND_V_MSG(surface.indices.size() % 3 != 0, Ref<MathdotSurfaceWearData>(), "Incomplete triangle list.");
		surface.face_offset = (int)faces.size();
		surface.triangle_count = surface.indices.size() / 3;
		ERR_FAIL_COND_V_MSG(surface.triangle_count < 1 || surface.triangle_count > max_faces - surface.face_offset, Ref<MathdotSurfaceWearData>(), "Wear atlas exceeds 4096 pixels per axis; lower chart resolution or split mesh.");
		for (int i = 0; i < surface.indices.size(); i += 3) {
			mathdot_wear::Face f;
			for (int j = 0; j < 3; ++j) {
				const int index = surface.indices[i + j];
				ERR_FAIL_INDEX_V(index, positions.size(), Ref<MathdotSurfaceWearData>());
				Vector3 p = positions[index];
				f.p[j] = { (double)p.x, (double)p.y, (double)p.z };
			}
			faces.push_back(f);
		}
		surfaces.push_back(surface);
	}
	if (dropped_lods > 0) {
		WARN_PRINT("The worn copy keeps only the most detailed version of the mesh; its simpler versions for far views are left out.");
	}
	mathdot_wear::Features features;
	ERR_FAIL_COND_V_MSG(!mathdot_wear::classify(faces, crease_degrees, boundary_exposed, features), Ref<MathdotSurfaceWearData>(), "Invalid mesh geometry.");
	mathdot_wear::Atlas atlas;
	ERR_FAIL_COND_V_MSG(!mathdot_wear::bake(faces, chart_resolution, bake_distance, features, atlas), Ref<MathdotSurfaceWearData>(), "Unable to allocate bounded triangle charts.");

	Ref<ArrayMesh> output;
	output.instantiate();
	output->set_name(source_mesh->get_name() + " (surface wear)");
	output->set_lightmap_size_hint(source_mesh->get_lightmap_size_hint());
	Ref<ArrayMesh> source_array = source_mesh;
	if (source_array.is_valid()) {
		output->set_custom_aabb(source_array->get_custom_aabb());
		// Identical base triangles, no deformation; original optimized shadow mesh stays shared/read-only.
		if (source_array->get_shadow_mesh().is_valid()) {
			output->set_shadow_mesh(source_array->get_shadow_mesh());
		}
	}

	for (int s = 0; s < surface_count; ++s) {
		const SourceSurface &src = surfaces[s];
		Array arrays;
		arrays.resize(Mesh::ARRAY_MAX);
		arrays[Mesh::ARRAY_VERTEX] = gather(PackedVector3Array(src.arrays[Mesh::ARRAY_VERTEX]), src.indices);
		if (src.arrays[Mesh::ARRAY_NORMAL].get_type() != Variant::NIL) {
			arrays[Mesh::ARRAY_NORMAL] = gather(PackedVector3Array(src.arrays[Mesh::ARRAY_NORMAL]), src.indices);
		}
		if (src.arrays[Mesh::ARRAY_TANGENT].get_type() != Variant::NIL) {
			arrays[Mesh::ARRAY_TANGENT] = gather(PackedFloat32Array(src.arrays[Mesh::ARRAY_TANGENT]), src.indices, 4);
		}
		if (src.arrays[Mesh::ARRAY_COLOR].get_type() != Variant::NIL) {
			arrays[Mesh::ARRAY_COLOR] = gather(PackedColorArray(src.arrays[Mesh::ARRAY_COLOR]), src.indices);
		}
		if (src.arrays[Mesh::ARRAY_TEX_UV].get_type() != Variant::NIL) {
			arrays[Mesh::ARRAY_TEX_UV] = gather(PackedVector2Array(src.arrays[Mesh::ARRAY_TEX_UV]), src.indices);
		}
		if (src.arrays[Mesh::ARRAY_TEX_UV2].get_type() != Variant::NIL) {
			arrays[Mesh::ARRAY_TEX_UV2] = gather(PackedVector2Array(src.arrays[Mesh::ARRAY_TEX_UV2]), src.indices);
		}
		PackedFloat32Array uv;
		uv.resize(src.indices.size() * 2);
		for (int i = 0; i < src.triangle_count; ++i) {
			for (int j = 0; j < 3; ++j) {
				auto point = atlas.uv(src.face_offset + i, j);
				uv.set((i * 3 + j) * 2, (float)point[0]);
				uv.set((i * 3 + j) * 2 + 1, (float)point[1]);
			}
		}
		arrays[Mesh::ARRAY_CUSTOM0] = uv;
		output->add_surface_from_arrays(Mesh::PRIMITIVE_TRIANGLES, arrays, TypedArray<Array>(), Dictionary(), uint64_t(Mesh::ARRAY_CUSTOM_RG_FLOAT) << Mesh::ARRAY_FORMAT_CUSTOM0_SHIFT);
		ERR_FAIL_COND_V(output->get_surface_count() != s + 1, Ref<MathdotSurfaceWearData>());
		output->surface_set_material(s, source_mesh->surface_get_material(s));
		if (source_array.is_valid()) {
			output->surface_set_name(s, source_array->surface_get_name(s));
		}
	}
	PackedByteArray bytes;
	bytes.resize(atlas.rgba.size());
	memcpy(bytes.ptrw(), atlas.rgba.data(), atlas.rgba.size());
	Ref<Image> image = Image::create_from_data(atlas.width, atlas.height, false, Image::FORMAT_RGBA8, bytes);
	ERR_FAIL_COND_V(image.is_null(), Ref<MathdotSurfaceWearData>());
		Dictionary stats;
	stats["triangles"] = (int)faces.size();
	stats["exposed_edges"] = (int)features.exposed.size();
	stats["sheltered_edges"] = (int)features.sheltered.size();
	stats["skipped_nonmanifold_edges"] = features.skipped_nonmanifold;
	stats["skipped_ambiguous_edges"] = features.skipped_winding;
	stats["dropped_lods"] = dropped_lods;
	stats["degenerate_faces"] = features.degenerate_faces;
	stats["atlas_width"] = atlas.width;
	stats["atlas_height"] = atlas.height;
	stats["atlas_bytes"] = (int64_t)atlas.rgba.size();
	Ref<MathdotSurfaceWearData> result;
	result.instantiate();
	result->set_mesh(output);
	result->set_atlas_image(image);
	result->set_bake_distance(bake_distance);
	result->set_statistics(stats);
	return result;
}

Error MathdotSurfaceWear::save_beside_source() const {
	ERR_FAIL_COND_V_MSG(source_mesh.is_null(), ERR_INVALID_PARAMETER, "Assign a source mesh.");
	String source = source_mesh->get_path().get_slice("::", 0);
	// Embedded imported meshes point to their originating asset; require a real project file.
	ERR_FAIL_COND_V_MSG(!source.begins_with("res://") || !FileAccess::exists(source), ERR_INVALID_PARAMETER, "Save the source mesh or assign a mesh imported from a project file first.");
	const String path = source.get_basename() + ".wear.res";
	ERR_FAIL_COND_V_MSG(path == source || FileAccess::exists(path) || ResourceLoader::exists(path), ERR_ALREADY_EXISTS, "Wear output already exists; rename it explicitly before baking another result.");
	Ref<MathdotSurfaceWearData> result = bake();
	ERR_FAIL_COND_V(result.is_null(), ERR_INVALID_DATA);
	// No FLAG_CHANGE_PATH: never change the source mesh/material resource paths.
	return ResourceSaver::save(result, path, ResourceSaver::FLAG_NONE);
}

Ref<ShaderInclude> MathdotSurfaceWear::get_shader_include() {
	Ref<ShaderInclude> result;
	result.instantiate();
	result->set_code(String::utf8(MATHDOT_WEAR_SHADER_CODE));
	return result;
}

Ref<ImageTexture> MathdotSurfaceWearData::get_atlas() const {
	if (cached_atlas.is_null() && atlas_image.is_valid()) {
		cached_atlas = ImageTexture::create_from_image(atlas_image);
	}
	return cached_atlas;
}

void MathdotSurfaceWearData::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_mesh", "mesh"), &MathdotSurfaceWearData::set_mesh);
	ClassDB::bind_method(D_METHOD("get_mesh"), &MathdotSurfaceWearData::get_mesh);
	ClassDB::bind_method(D_METHOD("set_atlas_image", "image"), &MathdotSurfaceWearData::set_atlas_image);
	ClassDB::bind_method(D_METHOD("get_atlas_image"), &MathdotSurfaceWearData::get_atlas_image);
	ClassDB::bind_method(D_METHOD("get_atlas"), &MathdotSurfaceWearData::get_atlas);
	ClassDB::bind_method(D_METHOD("set_bake_distance", "bake_distance"), &MathdotSurfaceWearData::set_bake_distance);
	ClassDB::bind_method(D_METHOD("get_bake_distance"), &MathdotSurfaceWearData::get_bake_distance);
	ClassDB::bind_method(D_METHOD("set_statistics", "statistics"), &MathdotSurfaceWearData::set_statistics);
	ClassDB::bind_method(D_METHOD("get_statistics"), &MathdotSurfaceWearData::get_statistics);
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "mesh", PROPERTY_HINT_RESOURCE_TYPE, "ArrayMesh"), "set_mesh", "get_mesh");
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "atlas_image", PROPERTY_HINT_RESOURCE_TYPE, "Image"), "set_atlas_image", "get_atlas_image");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "bake_distance"), "set_bake_distance", "get_bake_distance");
	ADD_PROPERTY(PropertyInfo(Variant::DICTIONARY, "statistics"), "set_statistics", "get_statistics");
}

void MathdotSurfaceWear::_bind_methods() {
	ClassDB::bind_method(D_METHOD("set_source_mesh", "mesh"), &MathdotSurfaceWear::set_source_mesh);
	ClassDB::bind_method(D_METHOD("get_source_mesh"), &MathdotSurfaceWear::get_source_mesh);
	ClassDB::bind_method(D_METHOD("set_chart_resolution", "resolution"), &MathdotSurfaceWear::set_chart_resolution);
	ClassDB::bind_method(D_METHOD("get_chart_resolution"), &MathdotSurfaceWear::get_chart_resolution);
	ClassDB::bind_method(D_METHOD("set_bake_distance", "distance"), &MathdotSurfaceWear::set_bake_distance);
	ClassDB::bind_method(D_METHOD("get_bake_distance"), &MathdotSurfaceWear::get_bake_distance);
	ClassDB::bind_method(D_METHOD("set_crease_degrees", "degrees"), &MathdotSurfaceWear::set_crease_degrees);
	ClassDB::bind_method(D_METHOD("get_crease_degrees"), &MathdotSurfaceWear::get_crease_degrees);
	ClassDB::bind_method(D_METHOD("set_boundary_exposed", "enabled"), &MathdotSurfaceWear::set_boundary_exposed);
	ClassDB::bind_method(D_METHOD("get_boundary_exposed"), &MathdotSurfaceWear::get_boundary_exposed);
	ClassDB::bind_method(D_METHOD("bake"), &MathdotSurfaceWear::bake);
	ClassDB::bind_method(D_METHOD("save_beside_source"), &MathdotSurfaceWear::save_beside_source);
	ClassDB::bind_method(D_METHOD("get_save_button"), &MathdotSurfaceWear::get_save_button);
	ClassDB::bind_static_method("MathdotSurfaceWear", D_METHOD("get_shader_include"), &MathdotSurfaceWear::get_shader_include);
	ADD_PROPERTY(PropertyInfo(Variant::OBJECT, "source_mesh", PROPERTY_HINT_RESOURCE_TYPE, "Mesh"), "set_source_mesh", "get_source_mesh");
	ADD_PROPERTY(PropertyInfo(Variant::INT, "chart_resolution", PROPERTY_HINT_RANGE, "8,64,1"), "set_chart_resolution", "get_chart_resolution");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "bake_distance", PROPERTY_HINT_RANGE, "0.001,10,0.001,or_greater,suffix:m"), "set_bake_distance", "get_bake_distance");
	ADD_PROPERTY(PropertyInfo(Variant::FLOAT, "crease_degrees", PROPERTY_HINT_RANGE, "1,179,1,suffix:°"), "set_crease_degrees", "get_crease_degrees");
	ADD_PROPERTY(PropertyInfo(Variant::BOOL, "boundary_exposed"), "set_boundary_exposed", "get_boundary_exposed");
	ADD_PROPERTY(PropertyInfo(Variant::CALLABLE, "bake_to_file", PROPERTY_HINT_TOOL_BUTTON, "Bake beside source", PROPERTY_USAGE_EDITOR), "", "get_save_button");
}
