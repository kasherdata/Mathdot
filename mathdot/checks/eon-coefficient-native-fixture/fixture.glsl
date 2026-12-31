#[compute]
#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2DArray base_tex;
layout(set=0,binding=1) uniform sampler2DArray U_tex;
layout(set=0,binding=2) uniform sampler2DArray m_tex;
layout(set=0,binding=3) uniform sampler2DArray T_tex;
layout(set=0,binding=4) uniform sampler2DArray c_tex;
layout(set=0,binding=5,std430) readonly buffer Queries{vec4 q[];};
layout(set=0,binding=6,std430) writeonly buffer Outputs{vec4 outv[];};
const float PI=3.141592653589793;
const float AL=.5-2./(3.*PI), BE=2./3.-28./(15.*PI), D=AL-BE;
float h(float mu){
 float x=1.-clamp(mu,0.,1.);
 // Published EON angular approximation, mathematically transformed to h=alpha-g.
 return max(0.,AL-x*(.0571085289+x*(.491881867+x*(-.332181442+x*.0714429953))));
}
float schlick(float x){float y=1.-x,y2=y*y;return y2*y2*y;}
vec3 coeff_t(vec3 c,vec3 m){return m*(c-D*m)/(D*(1.-D*m));}
vec3 ordinaryEon(vec4 a,float S,float H){
 float A=1./(1.+AL*a.w),B=a.w*A;
 vec3 m=a.rgb*B;return a.rgb*A+m*S+coeff_t(a.rgb,m)*H;
}
vec3 burley(vec4 a,vec3 V,vec3 L){
 float fd90=a.w*(1.+dot(V,L))-.5;
 return a.rgb*(1.+fd90*schlick(V.y))*(1.+fd90*schlick(L.y));
}
void main(){
 uint id=gl_GlobalInvocationID.x;if(id>=uint(q.length()/3))return;
 int j=int(id)*3,k=int(id)*4;
 vec4 uv=q[j],vv=q[j+1],ll=q[j+2];vec3 V=vv.xyz,L=ll.xyz;
 // w in vv: positive = co-normal validity; w in ll = pre-certified compact eligibility.
 bool valid=vv.w>.5;
 vec3 coord=vec3(uv.xy,uv.z);
 vec4 b=textureLod(base_tex,coord,uv.w);
 float S=dot(V,L)-V.y*L.y;
 if(S>0.)S/=max(max(V.y,L.y),1.e-7);
 float hi=h(L.y),ho=h(V.y),H=hi*ho;
 vec3 u=textureLod(U_tex,coord,uv.w).rgb;
 vec3 m=textureLod(m_tex,coord,uv.w).rgb;
 vec3 t=textureLod(T_tex,coord,uv.w).rgb;
 vec3 c=textureLod(c_tex,coord,uv.w).rgb;
 // q.w flags: ll.w<0 marks analytic furnace query. Gate positive in furnace uses same map metadata.
 bool furnace=ll.w<-.5;bool compact=abs(ll.w)>.5;
 if(furnace){
  // exact projected mean of published quartic h; coefficient mismatch with exact D is tiny.
  float hm=AL-2.*(.0571085289/6.+.491881867/12.-.332181442/20.+.0714429953/30.);
  float Sm=AL-ho;
  vec3 full=u+m*(1.+Sm)+t*ho*hm;
  vec3 c6=max(c-AL*m,vec3(0.))+m*Sm+coeff_t(c,m)*ho*hm;
  vec3 m0=b.rgb*b.w/(1.+AL*b.w);
  vec3 o=b.rgb-AL*m0+m0*Sm+coeff_t(b.rgb,m0)*ho*hm;
  outv[k]=vec4(full,valid?1.:-1.);outv[k+1]=vec4(c6,compact?1.:0.);outv[k+2]=vec4(o,0.);
  outv[k+3]=vec4(0.,0.,0.,0.);return;
 }
 vec3 exact=(u+m*(1.+S)+t*H)*L.y/PI;
 vec3 six=(max(c-AL*m,vec3(0.))+m*S+coeff_t(c,m)*H)*L.y/PI;
 vec3 ordinary=ordinaryEon(b,S,H)*L.y/PI;
 vec3 native=burley(b,V,L)*L.y/PI;
 outv[k]=vec4(valid?exact:ordinary,valid?1.:-1.);
 outv[k+1]=vec4(valid&&compact?six:ordinary,valid&&compact?1.:0.);
 outv[k+2]=vec4(ordinary,0.);outv[k+3]=vec4(native,0.);
}
