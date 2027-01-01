// SPDX-License-Identifier: MIT
#pragma once
#include "scene/3d/mesh_instance_3d.h"
#include "scene/3d/light_3d.h"
#include "scene/resources/material.h"
class MathdotWindow3D : public MeshInstance3D {
    GDCLASS(MathdotWindow3D, MeshInstance3D);
    static Ref<ShaderMaterial> shared_material;
    Vector2 aperture_size=Vector2(1.1,1.45);
    float depth=2.5f, dusk=1.f, detail=1.f, dirt=.22f, street_energy=0.f;
    int room_seed=0;
    bool reverse_face=false, flat_comparator=false;
    OmniLight3D *street_light=nullptr;
    void refresh();
protected:
    static void _bind_methods();
    void _notification(int p_what);
public:
    MathdotWindow3D();
    static void release_shared_material() { shared_material.unref(); }
    void set_aperture_size(Vector2 v); Vector2 get_aperture_size() const { return aperture_size; }
    void set_room_depth(float v); float get_room_depth() const { return depth; }
    void set_dusk(float v); float get_dusk() const { return dusk; }
    void set_detail(float v); float get_detail() const { return detail; }
    void set_dirt(float v); float get_dirt() const { return dirt; }
    void set_street_energy(float v); float get_street_energy() const { return street_energy; }
    void set_room_seed(int v); int get_room_seed() const { return room_seed; }
    void set_reverse_face(bool v); bool is_reverse_face() const { return reverse_face; }
    void set_flat_comparator(bool v); bool is_flat_comparator() const { return flat_comparator; }
};
