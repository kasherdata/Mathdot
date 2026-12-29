"""Source placement and nonlinear counterexamples, algebra only."""
import numpy as np
# Source scene_forward_clustered.glsl L2251-2263 AO multi-bounce and L2291-2308 spec occ.
def bounce(albedo,ao):
    a=2.0404*albedo-.3324;b=-4.7951*albedo+.6417;c=2.7552*albedo+.6903
    return np.maximum(ao,((ao*a+b)*ao+c)*ao)
ambient=np.array([.05,.35]);color=np.array([.15,.85]);ao=np.array([.2,.9])
correct=np.mean(ambient*color*bounce(color,ao))
wrong=np.mean(ambient*color*bounce(color,ao.mean()))
print('variable AO correction exact',correct,'mean AO substitution',wrong,'difference',abs(correct-wrong))
# Neutral metallic/roughness means reflective boost disabled; source min(8*luma,1).
exact_spec=np.mean(np.minimum(ambient*8,1));aggregate=np.minimum(ambient.mean()*8,1)
print('nonlinear specular occlusion exact per-texel then average',exact_spec,'aggregate then clamp',aggregate)
# Per-normal negative SH clamping is NOT a raw linear operation, even if polynomial representable.
sh=np.array([-.4,.8]);correct=np.maximum(sh,0).mean();wrong=max(sh.mean(),0)
print('clamp per-normal vs after mean',correct,wrong)
# Static baked linear RGB remains exact under one scalar exposure, not arbitrary SH changes.
base=np.array([.1,.4,.8]);w=np.array([.2,.3,.5]);exposure=1.75
assert abs(np.dot(w,base*exposure)-np.dot(w,base)*exposure)<1e-15
print('static common exposure scaling exact')
