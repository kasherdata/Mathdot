shader_type spatial;
render_mode cull_back, depth_draw_opaque;
uniform float radiance = 0.4;
uniform float fade_amount = 1.0;
void fragment() {
    float rim = pow(1.0-abs(dot(normalize(NORMAL),normalize(VIEW))),2.5);
    float bands = smoothstep(0.25,0.95,UV.y);
    vec3 c = mix(vec3(0.025,0.18,0.29),vec3(0.33,0.77,0.91),rim*0.8+bands*.18);
    ALBEDO = c;
    METALLIC = 0.14;
    ROUGHNESS = 0.19;
    EMISSION = c*radiance*(0.25+rim*0.65);
    ALPHA = fade_amount;
}
