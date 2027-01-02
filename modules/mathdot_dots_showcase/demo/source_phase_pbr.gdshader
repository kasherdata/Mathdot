shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D source_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D source_rough : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D source_ao : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0);
uniform vec3 plane_normal = vec3(0.,1.,0.);
uniform vec3 tex_scale = vec3(1.);
uniform vec3 tex_offset = vec3(0.);
uniform float blend_sharp = 1.;
uniform float rough_factor = 0.9;
uniform float metallic_value = 0.;
uniform float specular_value = 0.5;
uniform float normal_strength = 1.;
uniform float ao_light = 0.;
varying vec3 original_world;
vec4 sample_tri(sampler2D tex, vec3 q, vec3 w){
	return texture(tex,q.xy)*w.z+texture(tex,q.xz)*w.y+texture(tex,q.zy*vec2(-1.,1.))*w.x;
}
void vertex(){
	// UV2.x is signed actual height above the fixed original plane, INCLUDING
	// the 2mm anti-z-fight offset. No source phase movement with displacement.
	original_world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz-plane_normal*UV2.x;
}
void fragment(){
	vec3 n=normalize(plane_normal);
	vec3 a=abs(n);
	vec3 w=pow(a,vec3(blend_sharp)); w/=dot(w,vec3(1.));
	vec3 q=(original_world*tex_scale+tex_offset)*vec3(1.,-1.,1.);
	vec3 t=normalize(vec3(a.y+a.z,0.,-a.x));
	vec3 b=normalize(vec3(0.,a.x+a.z,-a.y));
	// Match this engine revision's StandardMaterial3D world triplanar TBN.
	// The real geometry alone supplies depth, silhouette and occlusion. Do
	// not add low-frequency height slopes again to the source normal map.
	NORMAL=normalize(mat3(VIEW_MATRIX)*n);
	TANGENT=normalize(mat3(VIEW_MATRIX)*t);
	BINORMAL=normalize(mat3(VIEW_MATRIX)*b);
	ALBEDO=sample_tri(base_color,q,w).rgb*tint.rgb;
	ROUGHNESS=sample_tri(source_rough,q,w).r*rough_factor;
	METALLIC=metallic_value;
	SPECULAR=specular_value;
	AO=sample_tri(source_ao,q,w).r;
	AO_LIGHT_AFFECT=ao_light;
	NORMAL_MAP=sample_tri(source_normal,q,w).rgb;
	NORMAL_MAP_DEPTH=normal_strength;
}
