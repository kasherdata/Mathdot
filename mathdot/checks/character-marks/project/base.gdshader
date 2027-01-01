shader_type spatial;
render_mode cull_disabled;
#include "res://dots/character_marks.gdshaderinc"
uniform sampler2D alb:source_color,filter_linear_mipmap_anisotropic;
uniform sampler2D nrm:hint_normal,filter_linear_mipmap_anisotropic;
uniform float rough=.75; uniform float cut=0.0;
void vertex(){ md_cm_rest=CUSTOM3.xyz; md_cm_vertex_wet=md_cm_wet_at_vertex(CUSTOM3); }
void fragment(){ vec4 c=texture(alb,UV); vec3 a=c.rgb; float r=rough; vec3 n=texture(nrm,UV).rgb; float w;
 n=vec3(n.xy,1.0); md_cm_apply(a,r,n,w); ALBEDO=a; ROUGHNESS=r; NORMAL_MAP=n; ALPHA=cut>0.0?c.a:1.0; ALPHA_SCISSOR_THRESHOLD=cut; }
