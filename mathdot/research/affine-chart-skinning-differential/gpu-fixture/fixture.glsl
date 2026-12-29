#version 450
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
struct Bone { vec4 p; vec4 u; vec4 v; vec4 n; ivec4 w; };
layout(set=0,binding=0,std430) readonly buffer Bones { Bone data[]; } bones;
layout(set=0,binding=1,std430) readonly buffer Polynomial { vec4 data[]; } poly;
layout(set=0,binding=2,std430) readonly buffer Points { ivec4 data[]; } points;
layout(set=0,binding=3,std430) writeonly buffer Output { vec4 data[]; } output_rows;
layout(push_constant,std430) uniform Params { uint count; uint z0; uint z1; uint z2; } params;
vec3 norm_safe(vec3 v){float l=length(v);return l>1e-15?v/l:vec3(0);}
bool finite3(vec3 v){return !any(isnan(v))&&!any(isinf(v));}
void main(){
 uint idx=gl_GlobalInvocationID.x;if(idx>=params.count)return;
 ivec4 point=points.data[idx];uint base=uint(point.x)*8u,cb=uint(point.x)*6u;
 float x=float(point.y)/16.0,y=float(point.z)/16.0;
 vec3 p=vec3(0),u=vec3(0),v=vec3(0),n=vec3(0),du=vec3(0),dv=vec3(0);
 uint ints[8];bool legal=point.w==1&&abs(point.y)<=16&&abs(point.z)<=16;int total=0;
 for(uint j=0;j<8u;j++){ivec4 w=bones.data[base+j].w;int z=w.x+w.y*point.y+w.z*point.z;legal=legal&&z>=0&&z<=65535;total+=z;ints[j]=uint(clamp(z,0,65535));}
 legal=legal&&total==65535;
 for(uint j=0;j<8u;j++){
  Bone q=bones.data[base+j];uint k=j&~1u;vec2 w2=unpackUnorm2x16(ints[k]|(ints[k+1u]<<16));float w=w2[j&1u];
  vec3 at=q.p.xyz+q.u.xyz*x+q.v.xyz*y;
  p+=w*at;u+=q.u.xyz*w;v+=q.v.xyz*w;n+=q.n.xyz*w;
  du+=q.u.xyz*w+at*(float(q.w.y)*(16.0/65535.0));
  dv+=q.v.xyz*w+at*(float(q.w.z)*(16.0/65535.0));
 }
 // Source-grounded ordinary Mathdot LBS comparator: weighted matrix cofactor for local z normal,
 // mirrored determinant sign; degenerate cofactor fallback to weighted normal column.
 vec3 frozen=cross(u,v);float det=dot(frozen,n);vec3 ordinary=length(frozen)>1e-15?norm_safe(frozen*(det<0?-1.0:1.0)):norm_safe(n);
 vec3 d=cross(du,dv);
 vec3 c0=poly.data[cb+0u].xyz,c1=poly.data[cb+1u].xyz,c2=poly.data[cb+2u].xyz,c3=poly.data[cb+3u].xyz,c4=poly.data[cb+4u].xyz,c5=poly.data[cb+5u].xyz;
 vec3 p2=c0+c1*x+c2*y+c3*(x*x)+c4*(x*y)+c5*(y*y);
 vec3 a=c1+c3*(2.0*x)+c4*y,b=c2+c5*(2.0*y)+c4*x,e=cross(a,b);
 legal=legal&&det>.05&&length(d)>.05&&length(e)>.05&&finite3(p2)&&finite3(e)&&finite3(p)&&finite3(ordinary);
 uint offset=idx*4u;
 output_rows.data[offset]=vec4(p,det);
 output_rows.data[offset+1u]=vec4(ordinary,length(d));
 output_rows.data[offset+2u]=vec4(legal?p2:p,legal?1.0:0.0);
 output_rows.data[offset+3u]=vec4(legal?norm_safe(e):ordinary,legal?length(norm_safe(d)-norm_safe(e)):0);
}
