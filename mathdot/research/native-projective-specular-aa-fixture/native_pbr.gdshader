shader_type spatial;
render_mode ambient_light_disabled, cull_disabled, depth_draw_opaque;
uniform vec3 curve=vec3(.10,0.,.14);
uniform vec2 tilt=vec2(0.);
uniform float world_per_pixel=.005;
uniform vec3 f0=vec3(.87,.49,.13);
uniform vec3 base_color=vec3(.10,.045,.008);
uniform float roughness_value=.08;
varying vec2 patch_xy;
void vertex(){
    patch_xy=VERTEX.xy/world_per_pixel;
}
void fragment(){
    vec3 raw=vec3(curve.x*patch_xy.x+curve.y*patch_xy.y+tilt.x,curve.y*patch_xy.x+curve.z*patch_xy.y+tilt.y,1.);
    // Identity world/model basis, camera looking along -Z: same view normal axes.
    NORMAL=normalize(raw);
    ALBEDO=f0;
    METALLIC=1.;
    ROUGHNESS=roughness_value;
    SPECULAR=.5;
    EMISSION=base_color;
}
