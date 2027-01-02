# Anthropic formal-math r13 — correlated stochastic transparency (REJECT)

Source-screened, not proof-verified: pin anthropics/formal-math `6bb031d7ecd6f25331359cd20e5d4333f389da9b`. Independent lane reviewed 12 previously unlisted source bodies (1,061 returned lines, 494 selected lines), targeted total 152/6,480. The source topics are ordinary probability independence and covariance, not a novel graphics proof. No renderer code changes. Transparency work remains reserved to Cloud Claude.

## Idea and ordinary method first
Published stochastic transparency estimates alpha-blending with random per-layer coverage. See [Enderton et al., §3.1](https://enderton.org/eric/pub/stochtransp-tvcg.pdf#page=2) and [stratified sampling follow-up](https://research.nvidia.com/publication/2011-06_stratified-sampling-stochastic-transparency). Ordinary independently drawn uniform sample subsets and sorted alpha blend/depth peeling are baselines. A candidate uses a cheap contiguous cyclic run of K covered samples, independent random rotation per layer, preserving mean alpha but introducing pair correlation.

For alpha a and N samples, k=floor(Na), f=Na-k, and K=k+Bernoulli(f). Two distinct covered samples have probability p11=a² for IID, [k(k-1)+2kf]/[N(N-1)] for uniform random K-subsets, and (1-f)g(k,d)+f g(k+1,d) for cyclic masks at separation d, with g(K,d)=[max(0,K-d)+max(0,K-(N-d))]/N. Starting from constant background b, let m=b, q=p=b². Back-to-front recurrence for one layer color c:
- m'=ac+(1-a)m
- q'=a c²+(1-a)q
- p'=p11 c²+2(a-p11)cm+(1-2a+p11)p.
Resolved variance is (q-m²)/N + sum[d=1..N-1](p(d)-m²)/N.

The independently run attached `verify.js` generates 4,096 scalar synthetic stacks, 1, 4, 12 or 6 layers, across N=4,8,16. Deterministic random stream and layer order are explicit in source. It also enumerates masks on 32 separate two-layer N=4 stacks for both stratified alternatives (64 comparisons); treats the finite sample expectation exactly in the model, numerical arithmetic in binary64. The lane used a separate deterministic draw ordering, so do not call the values bitwise identical. Root results below in linear-light RMS (IID / ordinary uniform subset / cyclic):
- N=4, group 0 (1 layers): 0.109079 / 0.051247 / 0.051247; cyclic worse in 0/1024; ordinary <= IID 1024/1024.
- N=4, group 1 (4 layers): 0.104539 / 0.075093 / 0.076442; cyclic worse in 568/1024; ordinary <= IID 1024/1024.
- N=4, group 2 (12 layers): 0.139421 / 0.118011 / 0.118011; cyclic worse in 0/1024; ordinary <= IID 1024/1024.
- N=4, group 3 (6 layers): 0.211557 / 0.149192 / 0.153267; cyclic worse in 1024/1024; ordinary <= IID 1024/1024.
- N=8, group 0 (1 layers): 0.077131 / 0.025232 / 0.025232; cyclic worse in 0/1024; ordinary <= IID 1024/1024.
- N=8, group 1 (4 layers): 0.073920 / 0.047834 / 0.057611; cyclic worse in 946/1024; ordinary <= IID 1024/1024.
- N=8, group 2 (12 layers): 0.098586 / 0.074603 / 0.075915; cyclic worse in 1016/1024; ordinary <= IID 1024/1024.
- N=8, group 3 (6 layers): 0.149594 / 0.096665 / 0.120752; cyclic worse in 1024/1024; ordinary <= IID 1024/1024.
- N=16, group 0 (1 layers): 0.054540 / 0.012587 / 0.012587; cyclic worse in 0/1024; ordinary <= IID 1024/1024.
- N=16, group 1 (4 layers): 0.052269 / 0.031870 / 0.052187; cyclic worse in 1024/1024; ordinary <= IID 1024/1024.
- N=16, group 2 (12 layers): 0.069711 / 0.049082 / 0.058291; cyclic worse in 1024/1024; ordinary <= IID 1024/1024.
- N=16, group 3 (6 layers): 0.105779 / 0.064576 / 0.110683; cyclic worse in 1024/1024; ordinary <= IID 1024/1024.
Root brute agreement maximum mean error 5.551115123125783e-16, variance 1.0547118733938987e-15. At N16 cyclic is worse on every multilayer fixture. Lane independent N16 four layers .052499/.031679/.051825 and contrasting six .107165/.063362/.108150, corroborating direction. Sharing a single threshold between layers has even more serious persistent opacity bias: expected color for front-to-back ordering is sum c_i max(0,a_i-max earlier a)+background*(1-max a); not ordinary alpha blend.

**Disposition REJECT general cyclic shortcut.** Both calculations favor ordinary stratified coverage on overlapping layers. No measured visible or hardware result, no new quality claim; revisit only if the already reserved transparency implementation needs a specific diagnostic. Actual sample positions, spatially varying materials, GPU masks, temporal noise and real game hair/foliage remain untested.

## Source selection
Relative to lattices/proof/QL/Prob at pinned commit:
- Pmf/Covariance.lean c3ff9cba30c8be0f8331f11a375f33ee10338d99 L22–65
- Pmf/Draws.lean 3e5fcfa02ff4692aa823488f56020c2dad7a4204 L29–43 (meta tools only)
- Pmf/Indep.lean 647746d01a6d5e00f705b4001afbb931b0dcfc4f L23–64
- Pmf/Mean.lean ac4fb11a5e224fd77a8420d30c6596cd733332cf L33–87
- Pmf/Pi.lean 6ffa65ba03cb47576eaa9e727c6ec2d327cf996f L23–74
- Pmf/Resample.lean 5ca80bdb47da651c0d0177f7ee08015daf85bb8e L20–58
- Pmf/Samples.lean 46e56f661969c8138568af6c78a3833c2f20a411 L19–41
- Tail/Hoeffding.lean b37c6f78e00c19afba57ebddfbbc6afd3716fd77 L26–105 (independence assumption)
- Tail/Counted.lean 0a56c4e4f894db4d2466035daa9c8e3d1d0faa88 L25–48
- Tail/Successes.lean a030683669ea71b7424f2f1937052c057212f416 L24–76
- Tail/Trials.lean 3462d529c70cfb32e858226b7adbf41d8883cf01 L21–36
- Measure/Indep.lean 5bbc8addd1966f7785ae1913c35b04b2df22bb1c L23–73.
