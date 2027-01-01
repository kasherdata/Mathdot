"""Synthetic per-page minimum mip request for fronto-parallel plane samples.
Not Mathdot actual texture streaming or GPU derivative measurement."""
import numpy as np
rng=np.random.default_rng(20270101)
n,m=3200,64
# local ratio=texel density times camera distance/focal length;
# local sample spacing is authored positive; no grazing, anisotropic footprint etc.
base=2.0**rng.uniform(-2,8,(n,1))
variation=rng.uniform(0,.20,(n,1))*rng.uniform(-1,1,(n,m))
ratio=base*(1+variation)
reference=np.floor(np.log2(ratio.min(axis=1))).astype(int)
# Ordinary direct threshold compare: floor(log2(ratio)) via the normalized
# significand exponent; no approximant needed.
ordinary=np.frexp(ratio.min(axis=1))[1]-1
assert np.array_equal(reference,ordinary)
# Restrict profile transferred from the band theorem only in spirit:
# represented exact local log2 approximation to nearest eighth step.
for steps in (4,8,16):
 approx=(np.rint(np.log2(ratio)*steps)/steps).min(axis=1)
 e=.5/steps
 lo=np.floor(approx-e).astype(int)
 hi=np.floor(approx+e).astype(int)
 admit=lo==hi
 naive=np.floor(approx).astype(int)
 assert np.all(lo<=reference) and np.all(hi>=reference)
 assert np.array_equal(naive[admit],reference[admit])
 print('steps/octave',steps,'certified',int(admit.sum()),'/',n,'observed misses',int(np.sum(naive[admit]!=reference[admit])),'ungated wrong',int(np.sum(naive!=reference)),'too coarse',int(np.sum(naive>reference)),'too fine',int(np.sum(naive<reference)))
print('ordinary exact exponent',int(np.sum(ordinary==reference)),'/',n,'no classification refusals')
# Introduce unresolved true footprint: same approximate UV ratio is not
# enough to decide real derivative when projected surface is edge on.
