#[compute]
#version 450
// Research-only matched sampler fixture. Same normalized color coordinates as existing tonemap.
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(set=0,binding=0) uniform sampler3D lut_tex;
layout(set=0,binding=1,std430) readonly buffer InputColors { vec4 colors[]; } inputs;
layout(set=0,binding=2,std430) writeonly buffer OutputColors { vec4 results[]; } outputs;
layout(push_constant,std430) uniform Params { uint count; uint pad0; uint pad1; uint pad2; } params;
void swap_if(inout int i,inout int j,vec3 f) { if(f[i]<f[j]){int t=i;i=j;j=t;} }
void make_simplex(vec3 c,ivec3 sz,out ivec3 p0,out ivec3 p1,out ivec3 p2,out ivec3 p3,out vec4 w){
 vec3 q=clamp(clamp(c,vec3(0.0),vec3(1.0))*vec3(sz)-vec3(0.5),vec3(0.0),vec3(sz-ivec3(1)));
 ivec3 lo=ivec3(floor(q)),hi=min(lo+ivec3(1),sz-ivec3(1));
 vec3 f=q-vec3(lo);
 int ax=0,ay=1,az=2;
 swap_if(ax,ay,f);swap_if(ay,az,f);swap_if(ax,ay,f);
 p0=lo;p1=lo;p1[ax]=hi[ax];p2=p1;p2[ay]=hi[ay];p3=hi;
 w=vec4(1.0-f[ax],f[ax]-f[ay],f[ay]-f[az],f[az]);
}
vec3 pair_sample(ivec3 a,ivec3 b,float wa,float wb,ivec3 sz){
 float mass=wa+wb;
 if(mass==0.0)return vec3(0.0);
 float t=wb/mass;
 vec3 coord=(mix(vec3(a),vec3(b),t)+vec3(0.5))/vec3(sz);
 return mass*textureLod(lut_tex,coord,0.0).rgb;
}
void main(){
 uint i=gl_GlobalInvocationID.x;
 if(i>=params.count)return;
 vec3 c=clamp(inputs.colors[i].rgb,vec3(0.0),vec3(1.0));
 ivec3 sz=textureSize(lut_tex,0),p0,p1,p2,p3;vec4 w;
 make_simplex(c,sz,p0,p1,p2,p3,w);
 vec3 tri=textureLod(lut_tex,c,0.0).rgb;
 vec3 tetra=w.x*texelFetch(lut_tex,p0,0).rgb+w.y*texelFetch(lut_tex,p1,0).rgb+w.z*texelFetch(lut_tex,p2,0).rgb+w.w*texelFetch(lut_tex,p3,0).rgb;
 vec3 pair=pair_sample(p0,p1,w.x,w.y,sz)+pair_sample(p2,p3,w.z,w.w,sz);
 float reads=float(w.x+w.y>0.0)+float(w.z+w.w>0.0);
 outputs.results[i*3u]=vec4(tri,1.0);
 outputs.results[i*3u+1u]=vec4(tetra,4.0);
 outputs.results[i*3u+2u]=vec4(pair,reads);
}
