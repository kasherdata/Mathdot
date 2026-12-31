#version 450
layout(local_size_x=64) in;
struct Input { vec4 camera,root,policy; vec4 affine; };
layout(set=0,binding=0,std430) readonly buffer Rows { Input rows[]; };
layout(set=0,binding=1,std430) writeonly buffer Out { vec4 values[]; };
layout(set=0,binding=2) uniform sampler2D depth_sample;
layout(rgba16f,set=0,binding=3) writeonly uniform image2D blur_half;
layout(push_constant,std430) uniform Params { uint count; } pc;
float source_depth(float r,float n,float far,bool ortho) {
 precise float d=r*2.0-1.0;
 if(ortho)return -(d*(far-n)-(far+n))/2.0;
 precise float v=(far+n)+d*(far-n);
 return 2.0*n*far/v;
}
float source_blur(float z,float u,float s,bool ena_n,bool ena_f,int mode) {
 float uf=mode==4?u*1.2:u;
 if(ena_n&&z<u){
  if(mode==1||mode==3)return -(1.0-smoothstep(u*.5,u,z))*s;
  precise float d=abs(u-z);return -(d/(u-d))*s;
 }
 if(ena_f&&z>uf){
  if(mode==1)return smoothstep(uf,uf*1.5,z)*s;
  precise float d=abs(uf-z);return (d/(uf+d))*s;
 }
 return 0.0;
}
float side(float c,bool ena_n,bool ena_f){return ((c<0.0&&ena_n)||(c>0.0&&ena_f))?c:0.0;}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Input x=rows[i];float r=texelFetch(depth_sample,ivec2(int(i),0),0).r;
 float n=x.camera.x,far=x.camera.y,u=x.camera.z,s=x.camera.w;
 bool ena_n=x.policy.x>0.5,ena_f=x.policy.y>0.5;int mode=int(x.policy.z);
 float old=source_blur(source_depth(r,n,far,mode==2),u,s,ena_n,ena_f,mode);
 float stable=old,affine=old,candidate=old,chosen=old;int status=0;
 if(mode==0&&r>=0.0&&r<=1.0&&n>0.0&&far>n&&u>0.0&&s>=0.0&&x.root.z>0.0){
  float inv=fma(r,1.0/n-1.0/far,1.0/far);float z=1.0/inv;
  stable=side((z-u)/z*s,ena_n,ena_f);
  affine=side(fma(r,x.affine.y,x.affine.x),ena_n,ena_f);
  precise float res=x.root.x-r;
  precise float residual=res+x.root.y;
  precise float raw=residual*x.root.z;
  candidate=side(raw,ena_n,ena_f);
  if(!isinf(candidate)&&!isnan(candidate)&&abs(candidate)<=65504.0){chosen=candidate;status=1;}
  else status=2; // Refusal, preserve source choice; overflow remains unresolved.
 }
 values[2*i]=vec4(old,stable,affine,candidate);
 values[2*i+1]=vec4(chosen,float(status),float(floatBitsToUint(chosen)==floatBitsToUint(old)),r);
 imageStore(blur_half,ivec2(int(i),0),vec4(old,stable,affine,chosen));
}
