#version 450
layout(local_size_x=64) in;
struct Case { vec4 E; vec4 P; vec4 O; uvec4 R; uvec4 C; };
layout(set=0,binding=0,std430) readonly buffer In { Case rows[]; };
struct Out { vec4 base; vec4 coat; vec4 guard_base; vec4 guard_coat; vec4 oct_uv; vec4 color_base; vec4 color_coat; };
layout(set=0,binding=1,std430) writeonly buffer Result { Out fits[]; };
layout(push_constant,std430) uniform Params { uint count; uint z0; uint z1; uint z2; } pc;
vec3 source_base(vec3 E,vec3 P,vec3 O,vec3 R) {
 vec3 nrdir=normalize(R);
 vec3 rbmax=(E-P)/nrdir, rbmin=(-E-P)/nrdir;
 vec3 rbminmax=mix(rbmin,rbmax,greaterThan(nrdir,vec3(0.0)));
 float fa=min(min(rbminmax.x,rbminmax.y),rbminmax.z);
 return P+nrdir*fa-O;
}
vec3 source_coat(vec3 E,vec3 P,vec3 O,vec3 C) {
 vec3 nrdir=normalize(C);
 vec3 rbmax=(E-P)/nrdir, rbmin=(-E-P)/nrdir;
 vec3 rbminmax=mix(rbmin,rbmax,greaterThan(nrdir,vec3(0.0)));
 float fa=min(min(rbminmax.x,rbminmax.y),rbminmax.z);
 return P+nrdir*fa-O;
}
bool finite3(vec3 x){return !any(isnan(x))&&!any(isinf(x));}
vec4 guarded(vec3 E,vec3 P,vec3 O,vec3 R){
 if(!finite3(E)||!finite3(P)||!finite3(O)||!finite3(R)||any(lessThanEqual(E,vec3(0)))||any(greaterThan(abs(P),E))||any(greaterThanEqual(abs(O),E)))return vec4(0);
 float best=3.402823466e38;int k=-1;
 for(int i=0;i<3;i++)if(R[i]!=0.0){
  float wall=R[i]>0.0?E[i]:-E[i];
  float t=(wall-P[i])/R[i];
  if(t>=0.0&&t<best){best=t;k=i;}
 }
 if(k<0)return vec4(0);
 vec3 q=fma(R,vec3(best),P-O);q[k]=(R[k]>0.0?E[k]:-E[k])-O[k];
 float norm=dot(abs(q),vec3(1));
 if(!finite3(q)||isnan(norm)||isinf(norm)||norm==0.0)return vec4(0);
 return vec4(normalize(q),1.0);
}
vec4 report_dir(vec3 q){
 if(!finite3(q)||dot(abs(q),vec3(1))==0.0)return vec4(0);
 vec3 d=normalize(q); if(!finite3(d))return vec4(0);
 return vec4(d,1.0);
}
vec2 oct(vec3 n){
 n/=dot(abs(n),vec3(1));
 n.xy=n.z>=0.0?n.xy:(1.0-abs(n.yx))*mix(vec2(-1.0),vec2(1.0),greaterThanEqual(n.xy,vec2(0)));
 return n.xy*.5+.5;
}
// Seam-continuous analytic radiance surrogate, not actual capture.
vec3 color(vec3 d){return vec3(.5+.45*sin(11.0*d.x+3.0*d.y),.5+.45*sin(9.0*d.y-2.0*d.z),.5+.45*cos(7.0*d.z+5.0*d.x));}
void main(){
 uint i=gl_GlobalInvocationID.x;if(i>=pc.count)return;
 Case c=rows[i];vec3 r=uintBitsToFloat(c.R.xyz),co=uintBitsToFloat(c.C.xyz);
 vec4 b=report_dir(source_base(c.E.xyz,c.P.xyz,c.O.xyz,r)),a=report_dir(source_coat(c.E.xyz,c.P.xyz,c.O.xyz,co));
 vec4 g=guarded(c.E.xyz,c.P.xyz,c.O.xyz,r),h=guarded(c.E.xyz,c.P.xyz,c.O.xyz,co);
 fits[i].base=b;fits[i].coat=a;fits[i].guard_base=g;fits[i].guard_coat=h;
 fits[i].oct_uv=vec4(g.w>0.0?oct(g.xyz):vec2(-1),h.w>0.0?oct(h.xyz):vec2(-1));
 fits[i].color_base=vec4(g.w>0.0?color(g.xyz):vec3(-1),g.w);
 fits[i].color_coat=vec4(h.w>0.0?color(h.xyz):vec3(-1),h.w);
}
