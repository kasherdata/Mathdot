# Original fixture generator; reads exact MIT-licensed native shader at pinned source.
import hashlib,sys
from pathlib import Path
EXPECTED='fd072378b8a6d3248d7533d68cdede2af6a47946'
def generate(native,kind='native',affine=False):
    b=native.encode('utf8')
    sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
    if sha!=EXPECTED:raise ValueError('native shader blob mismatch '+sha)
    s=native.replace('#[compute]\n','',1).replace('#VERSION_DEFINES','#define MATHDOT_RD_AFFINE_TANGENT_FRAME' if affine else '// fixture 3D, default native choices',1)
    if kind=='offset':
        old='vec2 inverse_transform_offset;'
        assert s.count(old)==1
        s=s.replace(old,old+'\n uint first_group;')
        old='uint index = gl_GlobalInvocationID.x;'
        assert s.count(old)==1
        s=s.replace(old,'uint index = gl_GlobalInvocationID.x + params.first_group * 64u;')
    elif kind=='mask':
        old='void main() {\n\tuint index = gl_GlobalInvocationID.x;'
        assert s.count(old)==1
        s=s.replace(old,'layout(set=3,binding=0,std430) readonly buffer DirtyGroups { uint words[]; } dirty_groups;\n'+old+'\n uint group=gl_WorkGroupID.x; if ((dirty_groups.words[group>>5u] & (1u<<(group&31u)))==0u) return;')
    elif kind!='native':raise ValueError(kind)
    return s
if __name__=='__main__':
    # Read pinned native skeleton.glsl, print shader, never edit original.
    print(generate(Path(sys.argv[1]).read_text(),sys.argv[2],len(sys.argv)>3 and sys.argv[3]=='affine'),end='')
