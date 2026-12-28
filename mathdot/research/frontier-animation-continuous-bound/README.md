# Continuous orientation bound for linear quaternion key reduction

**Status: standalone V8 research, HOLD engine integration.** The optional experiment below is a deliberately narrow, plain-linear orientation reducer with an ideal-arithmetic continuous-segment bound and guarded metadata. It does not change native animation, compression, physics, assets, importer defaults or runtime. A coordinating lane independently reproduced the native witnesses below; its exact native logs/fixture are kept separately. The new bounded algorithm itself has **not** been executed through native engine interpolation or measured on skeletons.

Source checked byte-identically at Mathdot base [aa6cc283](https://github.com/kasherdata/Mathdot/commit/aa6cc2832665e24c6793a1aba6980add43378853), `scene/resources/animation.cpp` blob c57f0f12f2f500f02d74d597913af4a0ff90807b.

## Three distinct native limitations

1. **Eased linear keys.** [Native optimizer](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L4364-L4402) checks the quaternion key at raw relative time; [actual playback](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L2730-L2741) applies the first key's transition/ease. Rotation and position optimization ([rotation](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L4435-L4456), [position](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L4405-L4433)) do not inspect transition values. Three keys at 0, .5 and 1 seconds, 0, 30 and 60 degrees about one axis, first transition 2, middle transition 1: optimizer removes the middle key. At .5 the original is 30 degrees and the reduced curve is 15 degrees, because ease(.5,2)=.25. Coordinating native run confirmed three to two keys and 30 → 15 degrees, as well as a position witness 1.0 → .5 and ordinary linear controls. This does **not** prove the default importer produces such easing; it is a valid programmatic/authored Animation case.
2. **Looped compression with missing endpoints.** [Uncompressed loop-aware fetch](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L2700-L2715) wraps between last and first keys. Compressed extraction [clamps time](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L5479-L5496) and interpolates its own stored frames, without that loop-aware fetch. Coordinating native loop test with keys inside the clip and no explicit seam endpoints measured max .5 discrepancy; no-wrap control exact, explicit seam endpoints max 7.629e-6. Compression adds intra-page finalizers, but not an independent preservation of every loop seam. Native [compress](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/scene/resources/animation.cpp#L5350-L5357) also forces interpolation LINEAR; decoder uses slerp/lerp. The documented compression API is lossy and opt-in; cubic, nearest and eased tracks cannot be assumed lossless. Do not change compressor defaults or describe every lossy use as a defect.
3. **Transition-free quaternion key-point bound versus continuous motion.** The existing comment at line 4363 describes a bound on *removed keys*. It does not promise the continuous interval. Four keys at time proportional to angles [0,29,139,168] degrees, with ordinary unit rotations about Z. For the two internal keys add a perpendicular S³ component: q' = cos(.0098/2) q_z + sin(.0098/2) (1,0,0,0), with q ordering x,y,z,w. The first trial to the 139-degree key is within .0071804 radians at the 29-degree key; the complete span meets .0098 at both interior keys, below .01. But the source slerp between the two interior keys bulges out of the reference geodesic. Midpoint error .011048319 radians exceeds .01. Coordinating native run independently observed four to two keys, .009800000116 maximum at removed keys, .0110483197495 maximum at t=.5 (1001 native samples). This is a concrete sparse authored-motion limitation, not evidence that all ordinary dense imported clips violate the key tolerance.

## Mathematics

Primary background: [K. Shoemake, Animating Rotation with Quaternion Curves, SIGGRAPH 1985](https://doi.org/10.1145/325334.325242), and [U. Ramer, An iterative procedure for the polygonal approximation of plane curves, 1972](https://doi.org/10.1016/S0146-664X(72)80017-0). We use classical S³ geodesic interpolation, a basic second-derivative interpolation remainder, and a block-splitting idea; no claim of a previously undiscovered theorem.

For a time interval shared by one original linear rotation segment and a candidate span, rescale time to u in [0,1]. Lift each unit quaternion curve continuously to S³ using the shortest arc; choose the sign of the complete candidate interval to align its start to the original start. Let source and candidate angular spans on S³ be o and c (half the SO(3) angular spans). Their ideal normalized great-circle curves q_o and q_c satisfy

    q_o'' = -o^2 q_o,     q_c'' = -c^2 q_c.

Set f=q_o-q_c. Then

    f'' = -o^2 f + (c^2-o^2) q_c
        = -c^2 f + (c^2-o^2) q_o.

Let F = max ||f||, E = max chord norm of f at the two endpoints. The norm of the linear endpoint interpolant never exceeds E. By the ordinary interpolation remainder for a twice differentiable vector-valued curve, the difference from this interpolant has supremum at most max ||f''||/8. The sharper of the two identities yields

    F <= E + [min(o^2,c^2) F + |o^2-c^2|]/8
    F <= (E + |o^2-c^2|/8) / (1 - min(o^2,c^2)/8)

when the denominator is positive. This captures identical paths exactly in ideal arithmetic (E=0 and equal speeds). Compare the upper chord to the desired orientation bound through angular distance <= 4 asin(F/2) for F<=sqrt(2); otherwise use the trivial pi cap. Refuse if candidate turn reaches 170 degrees or a source interval has ambiguous near-half-turn sign. The formula is for the shared **subinterval**, not the entire candidate span without subdivision at source key times.

Godot's [Quaternion::slerp](https://github.com/kasherdata/Mathdot/blob/aa6cc2832665e24c6793a1aba6980add43378853/core/math/quaternion.cpp#L126-L165) uses raw linear blend for very close quaternions (1-dot <= 1e-5). Model the **normalized orientation** of that blend. At S³ separation theta, its angle parameter phi(t)=atan2(t sin(theta),1-t+t cos(theta)). Derivative sin(theta)/||lerp||² lies between sin(theta) and 2 tan(theta/2). Since phi(t)-theta*t vanishes at both endpoints, the SO(3) angle discrepancy versus exact slerp is at most max(theta-sin(theta),2tan(theta/2)-theta). Add source and candidate margins whenever this branch is used, plus a small numerical reporting slack. This does not certify quaternion length, actual float32 arithmetic, or Godot skeleton transform matrix error; those remain native gates.

The prototype tries blocks of at most 256 source intervals, checks the bound on each original subinterval, and splits at the worst failing interval until accepted. It is not minimum-key optimization. Because first/last keys remain, the plain linear loop gap with missing endpoint keys is unchanged in the **uncompressed** model. The prototype refuses looped tracks with a key at length, pingpong wraps, non-linear/nearest modes, nonunit transition, compressed keys, duplicate/out-of-range time, and nonunit/nonfinite quaternion. These are intentionally conservative refusals, not assertions that those cases can never be optimized. Do not invoke native optimize or compress on a rejected track and call it bounded.

For a future separate vector-position/scale reducer with unit transitions, the difference between original and candidate linear interpolation is affine on every source subinterval. Convexity of its Euclidean norm means the maximum absolute positional error is at an original key time. This is a useful direct positional bound, unlike treating local velocity-ratio thresholds as an absolute pose error. It is not implemented or benchmarked here.

## Reproduce

Run in Node.js, no dependencies:

    node run.cjs > regenerated-results.json

Recorded results were independently repeated in fresh V8 function evaluations and serialized byte-identically. The model uses normalized binary64 quaternion orientation and Godot-like shortest-arc/near-linear selection, not actual engine C++ or a formal outward-rounded arithmetic certificate. Work counts are candidate interpolation/endpoint checks, not identical operation cost or elapsed time.

192 deterministic tracks, seeds 101..124, eight families, 24,311 initial keys, 386,480 independent 16-sample-per-source-interval orientation comparisons (plus seam samples). Baseline 3020 retained keys, 348772 interpolation checks; bounded 3521 retained, 117825 endpoint checks. Baseline exceeded tolerance in eight sparse curvature tracks; bounded route had zero sampled tolerance or stated-bound violations. A separate set of 120 span attempts with distinct seeds retained 119 finite evaluated bounds, 12535 dense comparisons; one ambiguous/large-angle refusal was excluded rather than called certified, zero observed bound violations. Nine malformed/unsupported metadata controls retain every key. Twenty-four uncompressed loop offset cases preserve first/last keys.

| Family | Original keys | Key-only retained | Bounded retained | Key-only work / bounded work | Baseline violations / bounded |
| --- | ---: | ---: | ---: | ---: | ---: |
| constant sweep | 1518 | 113 | 136 | 19191 / 4426 | 0 / 0 |
| smooth multiaxis | 7968 | 881 | 1180 | 44604 / 46740 | 0 / 0 |
| loop offsets | 1368 | 1007 | 1080 | 1462 / 8572 | 0 / 0 |
| sign-flip sweep | 4008 | 111 | 133 | 142238 / 11930 | 0 / 0 |
| small motion | 1518 | 48 | 48 | 50685 / 1494 | 0 / 0 |
| abrupt motion | 7608 | 585 | 661 | 90345 / 43850 | 0 / 0 |
| sparse curvature | 96 | 48 | 56 | 72 / 88 | 8 / 0 |
| sparse random | 227 | 227 | 227 | 175 / 725 | 0 / 0 |

Exact four-key witness: baseline [0,3] max .011048319, bounded [0,2,3] max .007180387, certified ideal bound .008123795; full rejected span bound .011082488. Sparse-curvature family worst baseline .01042316, bounded .00997551. Smooth multiaxis RMS .00651038 → .00435407 rad but more retained keys. Some smooth paths reduce repeated search work considerably; others take more checks and store more keys. No native timing or memory claim, and no universal speedup.

## Next acceptance gates

First prefer an explicit offline validator/report and skip unsupported tracks rather than altering native importer/compression defaults. For a usable reducer, evaluate actual native uncompressed Animation copies with exact key timestamps, transitions and loop semantics, near-linear branch and binary32 roundoff guard, dense held-out samples, and save/reload. Add whole-skeleton end-effector error on authored clips: per-bone orientation tolerance is not automatically world-space pose tolerance because hierarchy errors can accumulate. Measure native offline reduction time, retained storage and playback performance at matched accuracy; compare against stock key-only path. For compressed tracks, keep a separate gate for loop seams, transitions, nonlinear interpolation and key-time quantization; do not treat this uncompressed reducer as a compression fix. Leave all renderer/physics/navigation and importer defaults untouched.
