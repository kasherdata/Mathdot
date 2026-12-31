#version 450
layout(local_size_x=64) in;
layout(set=0,binding=0) uniform sampler2D nearest_map;
layout(set=0,binding=1) uniform sampler2D linear_map;
layout(set=0,binding=2,std430) readonly buffer Queries { vec2 uv[]; };
layout(set=0,binding=3,std430) writeonly buffer Results { vec4 out_rg[]; };
layout(push_constant,std430) uniform Constants { uvec4 args; } pc;
void main() {
    uint i=gl_GlobalInvocationID.x;
    if(i>=pc.args.x)return;
    out_rg[i]=vec4(textureLod(nearest_map,uv[i],0.0).rg,textureLod(linear_map,uv[i],0.0).rg);
}
