#!/usr/bin/env python3
"""Generate the exact-source baseline and one partial-cache candidate in a disposable fixture."""
import argparse, hashlib, pathlib, re, json
EXPECTED = "fd072378b8a6d3248d7533d68cdede2af6a47946"
p=argparse.ArgumentParser()
p.add_argument("source",type=pathlib.Path)
p.add_argument("out",type=pathlib.Path)
a=p.parse_args()
data=a.source.read_bytes()
oid=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
if oid != EXPECTED:
    raise SystemExit(f"Refuse unexpected skeleton.glsl blob {oid}; expected {EXPECTED}. Do not silently transplant.")
s=data.decode("utf-8")
assert s.count("#[compute]")==1 and s.count("#VERSION_DEFINES")==1
base=s.replace("#[compute]","").replace("#VERSION_DEFINES","")
i=base.index("void blend_bone(")
j=base.index("// The blended bone",i)
orig=base[i:j]
start=orig.index("mat3 bone =")
end=orig.index("q = normalize(q);")+len("q = normalize(q);")
factor=orig[start:end]
assert "dot(q, blend_real)" not in factor and "weight" not in factor
partial="""void blend_cached_bone(uint bone_row, float weight) {
    if (weight <= 0.0) {
        return;
    }
    uint k = (bone_row / 3u) * 4u;
    vec4 q = bone_cache.data[k];
    vec4 c0 = bone_cache.data[k+1u];
    vec4 c1 = bone_cache.data[k+2u];
    vec4 c2 = bone_cache.data[k+3u];
    if (dot(q, blend_real) < 0.0) {
        q = -q;
    }
    vec3 t = vec3(c0.w, c1.w, c2.w);
    blend_real += q * weight;
    blend_dual += 0.5 * vec4(t * q.w + cross(t, q.xyz), -dot(t, q.xyz)) * weight;
    blend_scale += mat3(c0.xyz, c1.xyz, c2.xyz) * weight;
}

"""
candidate=base[:i]+partial+base[j:]
cache_decl="""layout(set = 2, binding = 1, std430) buffer restrict readonly PreparedBoneData {
    vec4 data[];
} bone_cache;

"""
assert candidate.count("bone_transforms;")==1
candidate=candidate.replace("bone_transforms;","bone_transforms;\n"+cache_decl,1)
pattern=r"blend_bone\(bone_transforms\.data\[(bones_(?:01|23)\.[xy])\], bone_transforms\.data\[\1 \+ 1\], bone_transforms\.data\[\1 \+ 2\], (weights_(?:01|23)\.[xy])\);"
candidate,n=re.subn(pattern,r"blend_cached_bone(\1, \2);",candidate)
assert n==8, n
assert "blend_bone(" not in candidate
prep="""#version 450
layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;
layout(set = 0, binding = 0, std430) buffer restrict readonly BoneRows { vec4 data[]; } bone_transforms;
layout(set = 0, binding = 1, std430) buffer restrict writeonly BoneFactors { vec4 data[]; } bone_cache;
layout(push_constant, std430) uniform Params { uint bone_count; uint pad0; uint pad1; uint pad2; } params;
void main() {
    uint i=gl_GlobalInvocationID.x;
    if(i>=params.bone_count) return;
    vec4 row_x=bone_transforms.data[3u*i],row_y=bone_transforms.data[3u*i+1u],row_z=bone_transforms.data[3u*i+2u];
"""+factor+"""
    mat3 residual=transpose(mat3(x,y,z))*bone;
    uint k=4u*i;
    bone_cache.data[k]=q;
    bone_cache.data[k+1u]=vec4(residual[0],row_x.w);
    bone_cache.data[k+2u]=vec4(residual[1],row_y.w);
    bone_cache.data[k+3u]=vec4(residual[2],row_z.w);
}
"""
a.out.mkdir(parents=True,exist_ok=True)
for name,source in (("baseline.comp",base),("candidate.comp",candidate),("prepare.comp",prep)):
    (a.out/name).write_text(source,encoding="utf-8")
(a.out/"source-manifest.json").write_text(json.dumps({"baseline_blob":oid,"replacement_calls":n,"files":{name:hashlib.sha256(src.encode()).hexdigest() for name,src in (("baseline.comp",base),("candidate.comp",candidate),("prepare.comp",prep))}},indent=2)+"\n")
