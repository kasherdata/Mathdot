#[compute]
#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2DArray r_tex;
layout(set=0,binding=1) uniform sampler2DArray b_tex;
layout(set=0,binding=2,std430) readonly buffer Query{vec4 q[];};
layout(set=0,binding=3,std430) writeonly buffer Output{vec4 outv[];};
const float PI=3.141592653589793;
const float AL=.5-2./(3.*PI),BE=2./3.-28./(15.*PI),D=AL-BE;
const float BSCALE=1./(1.+AL);
float h(float mu){
 float x=1.-clamp(mu,0.,1.);
 return max(0.,AL-x*(.0571085289+x*(.491881867+x*(-.332181442+x*.0714429953))));
}
vec3 compensation(vec3 c,vec3 m){
 // Both variants use same exact white shortcut, fair ALU comparison.
 if(all(equal(c,vec3(1.))))return m/D;
 return m*(c-D*m)/(D*(1.-D*m));
}
vec3 eval_eon(float B,vec3 c,vec3 V,vec3 L,bool furnace){
 vec3 m=c*B;float ho=h(V.y);
 if(furnace){
  float hm=AL-2.*(.0571085289/6.+.491881867/12.-.332181442/20.+.0714429953/30.);
  return c-m*ho+compensation(c,m)*ho*hm;
 }
 float S=dot(V,L)-V.y*L.y;
 if(S>0.)S/=max(max(V.y,L.y),1.e-7);
 return (c+m*(S-AL)+compensation(c,m)*h(L.y)*ho)*L.y/PI;
}
void main(){
 uint id=gl_GlobalInvocationID.x;if(id>=uint(q.length()/4))return;
 int j=int(id)*4,k=int(id)*3;
 vec4 uv=q[j],vv=q[j+1],ll=q[j+2],cc=q[j+3];
 // vv.w co-normal provenance; cc.w compact certificate eligibility; ll.w analytic furnace mode.
 bool ok=vv.w>.5 && cc.w>.5;
 bool furnace=ll.w>.5;
 vec3 coord=vec3(uv.xy,uv.z);
 float r=textureLod(r_tex,coord,uv.w).r;
 float B=textureLod(b_tex,coord,uv.w).r*BSCALE;
 vec3 p=eval_eon(r/(1.+AL*r),cc.rgb,vv.xyz,ll.xyz,furnace);
 vec3 t=eval_eon(B,cc.rgb,vv.xyz,ll.xyz,furnace);
 outv[k]=vec4(p,0.);
 outv[k+1]=vec4(ok?t:p,ok?1.:0.);
 outv[k+2]=vec4(t,0.);
}
