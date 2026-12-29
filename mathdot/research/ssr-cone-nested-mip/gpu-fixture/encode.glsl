#version 450
layout(local_size_x=64) in;
struct Input { vec4 a,b; }; // h,W,m,scale; H,k,revision,bound
layout(set=0,binding=0,std430) readonly buffer Inputs { Input rows[]; };
layout(set=0,binding=1,std430) writeonly buffer Raw { vec4 reports[]; };
layout(set=0,binding=2) uniform sampler2D normal_roughness;
layout(r8,set=0,binding=3) writeonly uniform image2D lod_bytes;
layout(push_constant,std430) uniform PC { uint count; } pc;
const float PI=3.14159265359;
float mip(float r,float h,float W,float m) {
 return clamp(log2(r*W/16.0+1.0),0.0,m)*pow(clamp(1.25-h,0.0,1.0),0.2);
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input x=rows[i];float h=x.a.x,W=x.a.y,m=x.a.z,scale=x.a.w;
 float rough=texelFetch(normal_roughness,ivec2(int(i),0),0).a;
 if(rough>.5)rough=1.0-rough;rough/=(127.0/255.0);
 float old=0.0,stable=0.0,ro=0.0,rn=0.0;bool trace_active=rough>0.001&&rough<0.7;
 if(trace_active){
  float theta=min(rough,0.999)*PI*.5;
  precise float a=2.0*tan(theta)*h;
  precise float a2=a*a;precise float fh2=4.0*h*h;
  precise float rr=(a*(sqrt(a2+fh2)-a))/(4.0*h);
  ro=rr;float s=sin(theta);rn=h*s/(1.0+s);
  old=mip(ro,h,W,m);stable=mip(rn,h,W,m);
 }
 bool old_valid=!isnan(old)&&!isinf(old)&&!isnan(ro)&&!isinf(ro);
 bool supported=!isnan(stable)&&!isinf(stable)&&stable>=0.0&&stable<=scale&&scale>=x.b.w;
 // h=0 legacy quotient has no defined finite output. Record it, do not intentionally
 // convert a nonfinite legacy value to UNORM. Sentinel zero is diagnostic only.
 imageStore(lod_bytes,ivec2(int(i),0),vec4(old_valid?old/14.0:0.0));
 imageStore(lod_bytes,ivec2(int(i),1),vec4(stable/14.0));
 imageStore(lod_bytes,ivec2(int(i),2),vec4(supported?stable/scale:0.0));
 reports[2*i]=vec4(old,stable,rough,old_valid?1.0:0.0);
 reports[2*i+1]=vec4(ro,rn,trace_active?1.0:0.0,supported?1.0:0.0);
}
