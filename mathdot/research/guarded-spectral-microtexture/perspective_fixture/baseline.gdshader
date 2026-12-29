shader_type spatial;
render_mode unshaded,cull_disabled,fog_disabled;
uniform sampler2D tri_tex : filter_linear_mipmap,repeat_enable;
uniform sampler2D aniso_tex : filter_linear_mipmap_anisotropic,repeat_enable;
uniform bool anisotropic = false;
void fragment(){
	vec2 dx=dFdx(UV),dy=dFdy(UV);
	float v=anisotropic?textureGrad(aniso_tex,UV,dx,dy).r:textureGrad(tri_tex,UV,dx,dy).r;
	ALBEDO=vec3(0.10,0.12,0.14)+v*vec3(0.65,0.42,0.31);
}
