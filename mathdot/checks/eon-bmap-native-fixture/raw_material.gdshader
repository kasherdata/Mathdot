shader_type spatial;
render_mode unshaded;
uniform sampler2D scalar_map : repeat_enable, filter_linear_mipmap;
uniform vec3 pigment=vec3(0.85);
uniform vec3 light_dir_view=vec3(0.4,0.3,0.86);
uniform float repetitions=8.0;
const float PI2=3.141592653589793;
const float AL=.5-2./(3.*PI2);
const float D=AL-(2./3.-28./(15.*PI2));
float h(float mu){
 float x=1.-clamp(mu,0.,1.);
 return max(0.,AL-x*(.0571085289+x*(.491881867+x*(-.332181442+x*.0714429953))));
}
void fragment(){
 float texel=texture(scalar_map,UV*repetitions).r;
 float B=texel/(1.+AL*texel);
 vec3 n=normalize(NORMAL),v=normalize(VIEW),l=normalize(light_dir_view);
 float ni=max(dot(n,l),0.),no=max(dot(n,v),0.);
 float S=dot(v,l)-ni*no;
 if(S>0.) S/=max(max(ni,no),1.e-7);
 vec3 m=pigment*B;
 vec3 T=m*(pigment-D*m)/(D*(vec3(1.)-D*m));
 // Synthetic unit directional radiance; no environment, specular, or actual native light integration.
 ALBEDO=max(vec3(0.),(pigment+m*(S-AL)+T*h(ni)*h(no))*ni/PI2);
}
