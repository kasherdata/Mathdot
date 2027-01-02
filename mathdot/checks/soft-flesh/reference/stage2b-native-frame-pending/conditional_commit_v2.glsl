#version 450
// Test-only ordered per-bank commit. Dispatch after native SHOW and barrier.
// Every bank's exact allocation is validated on CPU before the first commit dispatch. No
// simulation/renderer consumes committed buffers until the final barrier.
layout(local_size_x=64,local_size_y=1,local_size_z=1) in;
layout(std430,set=0,binding=0) readonly buffer Status {
    uvec4 data; // reason, node, stage, completed
    uvec4 frame; // generation, expected steps, injection, reserved
} status_in;
layout(std430,set=0,binding=1) readonly buffer Staged { uint data[]; } staged;
layout(std430,set=0,binding=2) writeonly buffer Committed { uint data[]; } committed;
layout(push_constant,std430) uniform Commit { uint words; uint generation; uint steps; uint reserved; } p;
void main() {
    if(status_in.data.x!=0u||status_in.data.y!=0xffffffffu||
       status_in.data.z!=4u||status_in.data.w!=p.steps||
       p.steps==0u||p.steps>128u||status_in.frame.x!=p.generation||
       status_in.frame.y!=p.steps||status_in.frame.z!=0xffffffffu||
       status_in.frame.w!=0u||p.reserved!=0u||
       !(p.words==1u||p.words==4u||p.words==12u||p.words==24u||
         p.words==32u||p.words==64u||p.words==96u||p.words==288u))return;
    uint i=gl_GlobalInvocationID.x;
    if(i<p.words)committed.data[i]=staged.data[i];
}

