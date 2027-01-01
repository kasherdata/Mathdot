# Bounded oscillatory shutter bright-pass (conditional specialist HOLD)

Cross-lane synthesis from three primary sources at pinned OpenAI release: [Navier–Stokes III L7644–7682](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Robust-blowup-in-unforced-3D-Navier-Stokes-III-Pressure-feedback-in-a-viscous-shear-flow-December-28-2026/build/main.tex#L7644-L7682) gives oscillatory primitive expansion by amplitude derivatives; [Newtonian IV L1800–1920](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/Universal-computation-and-algorithmic-randomness-in-Newtonian-gravity-December-29-2026/build/main.tex#L1800-L1920) isolates harmonic projection and threshold dwell time; [arithmetic XXII L46047–46073](https://github.com/openai/math/blob/a2bbc6fd79ca59f967fa6599169d1e688ca75185/preprints/The-arithmetic-tensor-curve-December-30-2026/XXII/paper.tex#L46047-L46073) relates positive-part overflow to positive averaging. These are source techniques, not authors' claims for graphics.

Original specialist construction: authored constant-envelope phase f(t)=a+b cos(w t+p), residual g(t)=c cos(v t+q), threshold included in a, unit shutter interval. First clipped carrier arcs are analytic. Integrate f over its positive arcs A and g over the same set using stable midpoint-sinc cosine integrals. Because x↦max(x,0) is convex,
0 ≤ (f+g)_+−f_+−g 1_(f>0) ≤ |c| 1_(|f|≤|c|).
Thus integral lies between F=∫_A(f+g) and F+|c| times dwell fraction in [−|c|, |c|]; dwell from two ordinary analytic single-harmonic arc measures. Clamp lower to zero. Narrow bound admits midpoint, otherwise ordinary supersampling fallback. Not valid for arbitrary unknown phase, envelope, cutout, disocclusion, visible geometry, actual path trace, general material, or screen motion without an authored exact carrier model. Analytical continuous certificate; no guarantee GPU evaluation precision yet.

## Root actual CPU numerical witness
Run `python3 shutter_hinge.py`. 800 seeded synthetic two-cosine cases across 4 residual-amplitude tiers, frequency w up to40 rad/shutter, v up to120, varied offsets and phases; reference ordinary densely bracketed sign roots + analytic integration, cross-checked 32,768 midpoint samples (maximum absolute difference 1.12e−8); no claim bracketing guarantees arbitrary degenerate roots. Exact single-carrier and constant sign controls. Bound width≤.004 and ≤8 positive intervals gate: 610/800 admitted (76.25%); 0 observed interval misses, admitted max actual error .001802, mean 3.43 positive intervals per case, maximum7.

|Method|RMS|
|---|---:|
|First carrier only|.010624|
|16 midpoint taps|.014884|
|32 midpoint taps|.002545|
|64 midpoint taps|.0005483|
|Bound midpoint always|.008673|
|Bound midpoint + 64-tap fallback|.0004703|
|Admitted-only midpoint|.0003662|
|Strong ordinary adaptive signed-interval exact integration|.0000003004|

Hybrid RMS 14.2% lower than 64 taps in this test and skips the 64-tap fallback on 76.25%, but guard/analytic arc and trig cost not measured. Worst hybrid error .004740 unchanged from 64 taps. Strong ordinary adaptive baseline analytically integrates sign-certified intervals using local derivative and second-derivative bounds; mean 146.95 nodes/max545, maximum estimated absolute quadrature error bound .00002876 with floating tolerance, much more accurate than hybrid. This is operation-count evidence only, not execution speed. Generalized material and actual game-size motion/occlusion/render comparison required. Narrow candidate for authored procedural glints or emissive pulses with variable secondary wave, not a replacement for TAA, motion blur, or established analytic integration. HOLD.
