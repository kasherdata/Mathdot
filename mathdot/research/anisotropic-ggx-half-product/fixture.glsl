#version 450
#extension GL_EXT_shader_explicit_arithmetic_types_float16 : require
#extension GL_EXT_shader_16bit_storage : require
layout(local_size_x=1) in;
layout(set=0,binding=0,std430) readonly buffer A { vec4 values[]; };
layout(set=0,binding=1,std430) writeonly buffer B { vec4 out_values[]; };
#define half float16_t
#define M_PI 3.14159265359
#define saturateHalf(x) min(float16_t(x),float16_t(65504.0))
half D_GGX_anisotropic(half cos_theta_m, half alpha_x, half alpha_y, half cos_phi, half sin_phi) {
 half alpha2=alpha_x*alpha_y;
 vec3 v=vec3(alpha_y*cos_phi, alpha_x*sin_phi, alpha2*cos_theta_m);
 float v2=dot(v,v);
 half w2=half(float(alpha2)/v2);
 return alpha2*w2*w2*half(1.0/M_PI);
}
float promoted(float r,float a,vec3 H){
 float alpha_ggx=r*r;float aspect=sqrt(1.0-a*.9);float ax=alpha_ggx/aspect,ay=alpha_ggx*aspect;
 float a2=ax*ay;vec3 v=vec3(ay*H.x,ax*H.y,a2*H.z);float v2=dot(v,v);
 float w2=a2/v2;
 return min(a2*w2*w2*(1.0/M_PI),65504.0);
}
void main(){
 vec4 a=values[0],h=values[1];half r=half(a.x),an=half(a.y);
 half alpha_ggx=r*r;half aspect=sqrt(half(1.0)-an*half(0.9));
 half ax=alpha_ggx/aspect,ay=alpha_ggx*aspect;
 half D=D_GGX_anisotropic(half(h.z),ax,ay,half(h.x),half(h.y));
 out_values[0]=vec4(float(D),float(saturateHalf(D)),float(half(promoted(float(r),float(an),vec3(f16vec3(h.xyz))))),0);
}
