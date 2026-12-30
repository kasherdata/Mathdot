#version 450
// Isolated direct-specular fixture. No native renderer integration or GPU execution.
// R16F separate or RG16F paired textures; explicit selected LOD0, linear sampler clamp-to-edge.
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2D pairAtlas;
layout(set=0,binding=1) uniform sampler2D atlas0;
layout(set=0,binding=2) uniform sampler2D atlas1;
struct Query { vec4 V; vec4 L; uvec4 ctrl; }; // ctrl.x: full-period footprint proven, ctrl.y authored material identity valid
layout(std430,set=0,binding=3) readonly buffer Input { Query Q[]; } inputQ;
layout(std430,set=0,binding=4) writeonly buffer Output { vec4 R[]; } outputQ;
// A single fixed material per dispatch, actual alpha=roughness^2, not material perceptual roughness.
layout(std140,set=0,binding=5) uniform Material {
 vec4 alpha; vec4 weights; // original authored lobes
 vec4 fitAlpha; vec4 fitWeights; // fitted 2,3,4 baseline paired with selected visibility/target
 vec4 author; // fraction, F0, minZ=slope/sqrt(1+slope^2), conePad
 vec4 table; // chordMax, maxThetaDeg, lastRegularThetaDeg, authorEligible
} M;
layout(push_constant) uniform Params { uint count; uint reserved0; uint reserved1; uint reserved2; } P;
layout(constant_id=0) const uint MODE=0u; // 0 fitted direct, 1 raw pore mass Dbar, 2 preweighted total D atlas
layout(constant_id=1) const uint VIS=0u; // 0 actual native Hammon approx V, 1 exact correlated isotropic Smith visibility
layout(constant_id=2) const uint TABLE=0u; // 0 direct chord RG, 1 angle RG, 2 chord R16F split, 3 angle split
layout(constant_id=3) const uint K=2u; // matched fit lobe count
const float PI=3.141592653589793;
bool finite3(vec3 a){return !any(isnan(a))&&!any(isinf(a));}
float D(float h,vec3 H,float a){
 // stable F32 equivalent of Godot D_GGX using dot(cross(N,H),cross(N,H)); N=(0,0,1)
 float k=a/(dot(H.xy,H.xy)+(h*a)*(h*a));
 return k*k/PI;
}
float visibility(float l,float v,float a){
 if(VIS==0u)return .5/mix(2.0*l*v,l+v,a); // source-shaped native actual
 float aa=a*a;
 float sv=sqrt(max(0.0,v*v+aa*(1.0-v*v)));
 float sl=sqrt(max(0.0,l*l+aa*(1.0-l*l)));
 return .5/(l*sv+v*sl); // exact Smith V=G/(4 NdotL NdotV)
}
float fit(float v,float l,float h,vec3 H,float f){
 float z=0.0;
 for(uint j=0u;j<K;j++){float a=M.fitAlpha[j];z+=M.fitWeights[j]*D(h,H,a)*visibility(l,v,a);}
 return z*l*f;
}
float indexCoord(float h,int n){
 if(TABLE==0u||TABLE==2u){
   // Uniform chord. h derived from actual F32 half-vector, no approximate output-half cNdotH.
   return sqrt(max(0.0,2.0*(1.0-h)))/M.table.x*float(n-1);
 }else{
   float t=degrees(acos(clamp(h,0.0,1.0)));
   // Original half-degree angle grid last endpoint is irregular. Remap exactly.
   if(t<=M.table.z)return t*2.0;
   return float(n-2)+(t-M.table.z)/(M.table.y-M.table.z);
 }
}
vec2 sampleAtlas(float h){
 int n=(TABLE<2u)?textureSize(pairAtlas,0).x:textureSize(atlas0,0).x;
 float u=(clamp(indexCoord(h,n),0.0,float(n-1))+.5)/float(n);
 if(TABLE<2u)return textureLod(pairAtlas,vec2(u,.5),0.0).rg;
 return vec2(textureLod(atlas0,vec2(u,.5),0.0).r,textureLod(atlas1,vec2(u,.5),0.0).r);
}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=P.count)return;Query q=inputQ.Q[i];
 vec3 V=q.V.xyz,L=q.L.xyz;
 // Inputs are supplied in author local tangent frame, no inferred normal/material identity.
 bool valid=finite3(V)&&finite3(L)&&abs(dot(V,V)-1.0)<.0001&&abs(dot(L,L)-1.0)<.0001&&V.z>0.0&&L.z>0.0;
 if(!valid||dot(V+L,V+L)<1e-10){outputQ.R[i]=vec4(0.0,0.0,0.0,1.0);return;}
 vec3 H=normalize(V+L);float h=clamp(H.z,0.0,1.0),vh=clamp(dot(V,H),0.0,1.0),p=1.0-vh,p2=p*p;
 float f=M.author.y+(1.0-M.author.y)*p2*p2*p;
 bool selected=MODE!=0u&&M.table.w>0.5&&q.ctrl.x!=0u&&q.ctrl.y!=0u&&V.z>M.author.z+M.author.w&&L.z>M.author.z+M.author.w;
 // invalid/grazing/flat/unsupported material flags bypass the authored LUT, never extrapolate.
 float z=0.0;uint samples=0u;
 if(selected){
   vec2 d=sampleAtlas(h);samples=TABLE<2u?1u:2u;
   for(int j=0;j<2;j++){float a=M.alpha[j];float weightedD;
    if(MODE==2u)weightedD=d[j]; // fixed authored fraction and weights already packed
    else weightedD=M.weights[j]*mix(D(h,H,a),d[j],M.author.x);
    z+=weightedD*visibility(L.z,V.z,a);
   }
   z*=L.z*f;
 }else z=fit(V.z,L.z,h,H,f);
 outputQ.R[i]=vec4(z,selected?1.0:0.0,float(samples),0.0);
}
