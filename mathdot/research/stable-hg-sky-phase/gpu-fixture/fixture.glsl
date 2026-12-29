#version 450
layout(local_size_x=64) in;
struct Row { vec4 sun,view,params,meta; };
struct Layer { vec4 values,edge; };
layout(set=0,binding=0,std430) readonly buffer Inputs { Row rows[]; };
layout(set=0,binding=1,std430) writeonly buffer Results { vec4 result[]; };
layout(set=0,binding=2) uniform sampler2DArray cap_tex;
layout(set=0,binding=3,std430) readonly buffer Layers { Layer layers[]; };
layout(push_constant,std430) uniform Params { uint count; uint layer_count; } pc;
const float K=.0795774715459;
const float PI=3.14159265359;
float pdiff(float a,float b,float c,float d) {
 precise float cd=c*d;
 precise float z=fma(a,b,-cd)+fma(-c,d,cd);
 return z;
}
vec3 ccross(vec3 a,vec3 b) {
 return vec3(pdiff(a.y,b.z,a.z,b.y),pdiff(a.z,b.x,a.x,b.z),pdiff(a.x,b.y,a.y,b.x));
}
bool finite3(vec3 v){return !any(isnan(v))&&!any(isinf(v));}
float legacy(vec3 s,vec3 v,float g){return K*(1.0-g*g)/pow(1.0+g*g-2.0*g*dot(s,v),1.5);}
float stable_density(float a,float term){float d=1.0-a;return K*d*(1.0+a)/pow(d*d+a*term,1.5);}
float chord(vec3 u,vec3 v,float a){vec3 d=u-v;return stable_density(a,dot(d,d));}
float cross_density(vec3 u,vec3 v,float a){
 vec3 c=ccross(u,v);float m=sqrt(dot(u,u)*dot(v,v));float D=dot(u,v);
 float term=D>=0.0?2.0*dot(c,c)/(m*(m+D)):2.0*(1.0-D/m);
 return stable_density(a,term);
}
float safe_asinh(float x){float a=abs(x);return sign(x)*log(a+sqrt(1.0+a*a));}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Row row=rows[i];vec3 s=row.sun.xyz,v=row.view.xyz;
 float g=row.params.x,alpha=row.params.y,a=abs(g);int li=int(row.params.z),mode=int(row.params.w);
 bool valid=finite3(s)&&finite3(v)&&abs(dot(s,s)-1.0)<.00002&&abs(dot(v,v)-1.0)<.00002&&a<1.0&&!isnan(g);
 vec4 p=vec4(0),q=vec4(0);
 if(mode==0){
  // Raw legacy diagnostic is restricted to ordinary normalized finite interior params.
  if(valid){
   vec3 u=g<0.0?-s:s;
   float old=legacy(s,v,g),ch=chord(u,v,a),cr=cross_density(u,v,a);
   float hc=a>.9999?cr:ch;
   p=vec4(old,hc,ch,cr);q=vec4(1.0,(!isnan(old)&&!isinf(old))?1.0:0.0,hc>65504.0?1.0:0.0,0.0);
  }
 }else if(mode==1&&valid&&li>=0&&li<int(pc.layer_count)&&alpha>0.0&&alpha<=PI*.5){
  Layer L=layers[li];
  bool metadata=L.values.x==a&&L.values.y==alpha&&L.edge.z==row.meta.x;
  if(metadata){
   vec3 u=g<0.0?-s:s;vec3 cross_result=ccross(u,v);
   float theta=clamp(atan(length(cross_result),dot(u,v)),0.0,PI);
   float z=safe_asinh((theta-alpha)/(1.0-a));
   float x=clamp((z-L.edge.x)/(L.edge.y-L.edge.x),0.0,1.0);
   float texel=x*511.0;vec3 uv=vec3((texel+.5)/512.0,.5,float(li));
   float raw=textureLod(cap_tex,uv,0.0).r;
   int j=min(int(floor(texel)),510);float w=texel-float(j);
   float manual=mix(texelFetch(cap_tex,ivec3(j,0,li),0).r,texelFetch(cap_tex,ivec3(j+1,0,li),0).r,w);
   float mass=exp(L.values.z+L.values.w*raw),mass_manual=exp(L.values.z+L.values.w*manual);
   p=vec4(mass,mass_manual,theta,x);q=vec4(1.0,raw,manual,0.0);
  }
 }
 result[2*i]=p;result[2*i+1]=q;
}
