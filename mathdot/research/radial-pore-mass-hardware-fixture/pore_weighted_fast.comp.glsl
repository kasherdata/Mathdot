#version 450
// Compact fixed authored weighted chord variant. One direct-specular fixture only.
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2D weightedRG16;
struct Q { vec4 V; vec4 L; uvec4 ctrl; };
layout(std430,set=0,binding=1) readonly buffer Inputs { Q x[]; } I;
layout(std430,set=0,binding=2) writeonly buffer Outputs { vec4 y[]; } O;
layout(std140,set=0,binding=3) uniform Params {
 vec4 alphaCone; // original alpha0,alpha1,minZ,conePad
 vec4 fitAlpha; vec4 fitWeights; // fitted visibility model paired with target
 vec4 atlasUV; // precomputed q-to-texcoord scale=(N-1)/(N*chordMax), offset=.5/N, eligible, F0
} M;
layout(push_constant) uniform Count { uint n; } C;
layout(constant_id=0) const uint MODE=0u; // fit vs weighted mass
layout(constant_id=1) const uint VIS=0u; // native approx vs exact Smith
layout(constant_id=2) const uint K=2u;
const float PI=3.141592653589793;
bool finite3(vec3 a){return !any(isnan(a))&&!any(isinf(a));}
vec2 vis2(float v,float l,vec2 a){
 if(VIS==0u)return vec2(.5)/mix(vec2(2.0*v*l),vec2(v+l),a);
 vec2 aa=a*a,sv=sqrt(max(vec2(0),vec2(v*v)+aa*(1-v*v))),sl=sqrt(max(vec2(0),vec2(l*l)+aa*(1-l*l)));
 return vec2(.5)/(l*sv+v*sl);
}
vec2 D2(vec3 H,vec2 a){vec2 p=H.z*a,k=a/(vec2(dot(H.xy,H.xy))+p*p);return k*k/PI;}
float fallback(vec3 H,float v,float l){
 if(K==2u)return dot(M.fitWeights.xy*D2(H,M.fitAlpha.xy),vis2(v,l,M.fitAlpha.xy));
 float z=0;for(uint j=0u;j<K;j++){float a=M.fitAlpha[j];z+=M.fitWeights[j]*D2(H,vec2(a)).x*vis2(v,l,vec2(a)).x;}return z;
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=C.n)return;Q q=I.x[i];vec3 V=q.V.xyz,L=q.L.xyz;
 if(!finite3(V)||!finite3(L)||abs(dot(V,V)-1.0)>.0001||abs(dot(L,L)-1.0)>.0001||V.z<=0.0||L.z<=0.0||dot(V+L,V+L)<1e-10){O.y[i]=vec4(0,0,0,1);return;}
 vec3 H=normalize(V+L);float vh=clamp(dot(V,H),0.0,1.0),p=1.0-vh,p2=p*p,f=M.atlasUV.w+(1.0-M.atlasUV.w)*p2*p2*p;
 bool selected=MODE==1u&&M.atlasUV.z>0.5&&q.ctrl.x!=0u&&q.ctrl.y!=0u&&min(V.z,L.z)>M.alphaCone.z+M.alphaCone.w;
 float z;
 if(selected){
  float x=sqrt(max(0.0,2.0*(1.0-clamp(H.z,0.0,1.0))));
  vec2 d=textureLod(weightedRG16,vec2(x*M.atlasUV.x+M.atlasUV.y,.5),0.0).rg;
  z=dot(d,vis2(V.z,L.z,M.alphaCone.xy)); // no selected-path GGX D, loop, weights, table size query, acos, or divide for indexing
 }else z=fallback(H,V.z,L.z);
 O.y[i]=vec4(z*L.z*f,selected?1.0:0.0,selected?1.0:0.0,0);
}
