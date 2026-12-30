#version 450
layout(set=0,binding=0) uniform sampler2D base_color_ao; // sRGB RGB, linear A
layout(set=0,binding=1) uniform sampler2D base_normal_rm; // normalXY rough metal, linear
layout(set=0,binding=2,std430) readonly buffer Waves {uint words[];} data;
layout(push_constant,std430) uniform Params {uint wave_count;uint seed;float detail_period;float cell_size;} pc;
layout(location=0) in vec2 uv;
layout(location=0) out vec4 color_ao;
layout(location=1) out vec4 normal_rm;
const float TAU=6.283185307179586;
vec2 cmul(vec2 a,vec2 b){return vec2(a.x*b.x-a.y*b.y,a.x*b.y+a.y*b.x);}
float real_product(vec2 a,vec2 b){return a.x*b.x-a.y*b.y;}
uint phase_index(ivec2 c,uint i){
 uint h=(uint(c.x)*0x9e3779b1u)^(uint(c.y)*0x85ebca77u)^(i*0xc2b2ae35u)^pc.seed;
 h=(h^(h>>16u))*0x7feb352du;h=(h^(h>>15u))*0x846ca68bu;h=h^(h>>16u);return h&7u;
}
vec2 root8(uint i){
 const float q=0.7071067811865475;
 const vec2 roots[8]=vec2[8](vec2(1,0),vec2(q,q),vec2(0,1),vec2(-q,q),vec2(-1,0),vec2(-q,-q),vec2(0,-1),vec2(q,-q));
 return roots[i];
}
float sincpi(float x){float a=3.141592653589793*x;return abs(a)<1e-5?1.0:sin(a)/a;}
void main(){
 vec4 baseC=texture(base_color_ao,uv),baseN=texture(base_normal_rm,uv);
 vec2 p=uv*pc.detail_period-0.5,dfx=dFdx(p),dfy=dFdy(p);
 vec2 xy=2.0*baseN.xy-1.0;
 vec2 slope=xy/max(sqrt(max(0.0,1.0-dot(xy,xy))),0.2);slope.y=-slope.y; // row-down physical coordinate
 vec3 rgb=baseC.rgb;float rough=baseN.z,ao=baseC.a;
 ivec2 g=ivec2(floor(p/pc.cell_size));vec2 t=fract(p/pc.cell_size),h=t*t*t*(10.0+t*(-15.0+6.0*t)),dh=30.0*t*t*(t-1.0)*(t-1.0)/pc.cell_size;
 vec4 w=vec4((1.0-h.x)*(1.0-h.y),h.x*(1.0-h.y),(1.0-h.x)*h.y,h.x*h.y);
 vec4 wx=vec4(-dh.x*(1.0-h.y),dh.x*(1.0-h.y),-dh.x*h.y,dh.x*h.y);
 vec4 wy=vec4(-(1.0-h.x)*dh.y,-h.x*dh.y,(1.0-h.x)*dh.y,h.x*dh.y);
 float S=sqrt(dot(w,w));float sx=dot(w,wx)/S,sy=dot(w,wy)/S;
 vec4 q=w/S,qx=wx/S-w*sx/(S*S),qy=wy/S-w*sy/(S*S);
 for(uint i=0u;i<pc.wave_count;++i){
  uint off=8u*i, packed=data.words[off];ivec2 ki=ivec2(int(packed<<16u)>>16,int(packed)>>16);
  vec2 k=vec2(ki);float kn=length(k),omega=TAU*kn/pc.detail_period;vec2 u=k/kn;
  float theta=TAU*dot(k,p)/pc.detail_period;vec2 P=vec2(cos(theta),sin(theta)),Z,Zx=vec2(0),Zy=vec2(0);
#ifdef PERIODIC_RECT
  // exact average of each unclamped periodic scalar wave on a parallelogram
  // parameterized by pixel derivatives; NOT filter-after-shading / nonlinear normals.
  float att=sincpi(dot(k,dfx)/pc.detail_period)*sincpi(dot(k,dfy)/pc.detail_period);
  Z=root8(phase_index(ivec2(0),i))*att;
#else
  // Quintic normalized overlapping independent phases. No footprint filter here;
  // prototype point evaluation only. No GPU-ready claim.
  vec2 r0=root8(phase_index(g,i)),r1=root8(phase_index(g+ivec2(1,0),i)),r2=root8(phase_index(g+ivec2(0,1),i)),r3=root8(phase_index(g+ivec2(1,1),i));
  Z=q.x*r0+q.y*r1+q.z*r2+q.w*r3;
  Zx=qx.x*r0+qx.y*r1+qx.z*r2+qx.w*r3;
  Zy=qy.x*r0+qy.y*r1+qy.z*r2+qy.w*r3;
#endif
  vec2 z=cmul(P,Z),zx=cmul(P,Zx),zy=cmul(P,Zy);
  rgb+=2.0*vec3(real_product(unpackHalf2x16(data.words[off+1u]),z),real_product(unpackHalf2x16(data.words[off+2u]),z),real_product(unpackHalf2x16(data.words[off+3u]),z));
  rough+=2.0*real_product(unpackHalf2x16(data.words[off+4u]),z);
  ao+=2.0*real_product(unpackHalf2x16(data.words[off+5u]),z);
  vec2 L=unpackHalf2x16(data.words[off+6u]),T=unpackHalf2x16(data.words[off+7u]);
  float l=2.0*real_product(L,z),tr=2.0*real_product(T,z);
  vec2 H=vec2(L.y,-L.x)/omega;
  slope+=l*u+tr*vec2(-u.y,u.x)+2.0*vec2(real_product(H,zx),real_product(H,zy));
 }
 slope.y=-slope.y;vec2 nxy=slope*inversesqrt(1.0+dot(slope,slope));
 color_ao=vec4(clamp(rgb,0,1),clamp(ao,0,1));normal_rm=vec4(nxy*.5+.5,clamp(rough,0,1),baseN.w);
}
