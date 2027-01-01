// SPDX-License-Identifier: MIT
#pragma once
#include "scene/main/node.h"
#include "scene/resources/mesh.h"
#include "scene/resources/image_texture.h"
#include "scene/resources/shader_include.h"
#include "core/variant/callable.h"

class MathdotSurfaceWearData : public Resource {
	GDCLASS(MathdotSurfaceWearData, Resource);

	Ref<ArrayMesh> mesh;
	Ref<Image> atlas_image;
	mutable Ref<ImageTexture> cached_atlas;
	float bake_distance = 0.25f;
	Dictionary statistics;

protected:
	static void _bind_methods();

public:
	void set_mesh(const Ref<ArrayMesh> &p_mesh) { mesh = p_mesh; }
	Ref<ArrayMesh> get_mesh() const { return mesh; }
	void set_atlas_image(const Ref<Image> &p_image) { atlas_image = p_image; cached_atlas.unref(); }
	Ref<Image> get_atlas_image() const { return atlas_image; }
	Ref<ImageTexture> get_atlas() const;
	void set_bake_distance(float p_distance) { bake_distance = p_distance; }
	float get_bake_distance() const { return bake_distance; }
	void set_statistics(const Dictionary &p_statistics) { statistics = p_statistics; }
	Dictionary get_statistics() const { return statistics; }
};

class MathdotSurfaceWear : public Node {
	GDCLASS(MathdotSurfaceWear, Node);

	Ref<Mesh> source_mesh;
	int chart_resolution = 32;
	float bake_distance = 0.25f;
	float crease_degrees = 35.0f;
	bool boundary_exposed = true;

protected:
	static void _bind_methods();

public:
	void set_source_mesh(const Ref<Mesh> &p_mesh) { source_mesh = p_mesh; }
	Ref<Mesh> get_source_mesh() const { return source_mesh; }
	void set_chart_resolution(int p_resolution) { chart_resolution = p_resolution; }
	int get_chart_resolution() const { return chart_resolution; }
	void set_bake_distance(float p_distance) { bake_distance = p_distance; }
	float get_bake_distance() const { return bake_distance; }
	void set_crease_degrees(float p_degrees) { crease_degrees = p_degrees; }
	float get_crease_degrees() const { return crease_degrees; }
	void set_boundary_exposed(bool p_boundary) { boundary_exposed = p_boundary; }
	bool get_boundary_exposed() const { return boundary_exposed; }

	Ref<MathdotSurfaceWearData> bake() const;
	Error save_beside_source() const;
	Callable get_save_button() const { return Callable(this, StringName("save_beside_source")); }
	static Ref<ShaderInclude> get_shader_include();
};
