shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;
uniform float width = 0.018;
void vertex() { VERTEX += NORMAL * width; }
void fragment() { ALBEDO = vec3(0.05, 0.03, 0.06); }
