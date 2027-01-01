# Bounded joint horizon/slope prefilter: HOLD / stop general use

**Date:** 2027-01-01. CPU analytic models only; no actual game render, GPU, native engine modification, performance timing or visual quality claim. The user stopped engraved-relief and mesh-simplification work; this is distinct directional self-shadow filtering for a static authored height material at a coarse mip, not another displacement mesh or depth-write candidate. No private assets/source.

## Ordinary method first

Main `mathdot/RESEARCH_LEDGER.md` already describes merged `deep_relief`: relief hit placement for the scene shadow lookup (measured 2.78→1.51 of 255 against real geometry in a prior study) and optional depth write. Main `mathdot/research/FAILED_RESULTS.md` blob c7d37281d2a4489cb4f1eae6caff17fdd07e90d5 says native deep parallax 32 layers compares well against an 800-layer reference; an exact traversal was not visibly closer. Centralized Dots ledger blob 520e9dcbc64ec2fb06269b479035fc18ed7bb47e also includes organic silhouette and roughness studies. Do not modify those. The present subject is the direct diffuse visibility within an authored subpixel height pattern, with fixed view top-down and no macroscopic shadows/occluders.

Established directional prefiltering is the better baseline than ordinary normal or scalar AO alone:
- Sloan & Cohen, Interactive Horizon Mapping (2000), paper first page: https://www.ppsloan.org/publications/bs.pdf — sample and interpolate azimuthal horizon curves.
- Snyder & Nowrouzezahrai, Fast Soft Self-Shadowing on Dynamic Height Fields, EGSR 2008, abstract, §§3–4: https://www.microsoft.com/en-us/research/wp-content/uploads/2017/01/hfvisib.pdf — horizon wedges, multiresolution derivatives and precomputed SH integrals.
- Green (Valve), Efficient Self-Shadowed Radiosity Normal Mapping, SIGGRAPH 2007 course, §§1–3: https://cdn.steamstatic.com/apps/valve/2007/SIGGRAPH2007_EfficientSelfShadowedRadiosityNormalMapping.pdf — preconvolved directional diffuse response, including visibility.
- Oat & Sander, Ambient Aperture Lighting, I3D 2007, Fig.2 and limitations Fig.8: https://www.cse.ust.hk/~psander/docs/aperture.pdf — spherical-cap visibility approximation, unable to closely represent all visible bands.
- Bruneton & Neyret, A survey of nonlinear prefiltering methods for efficient and accurate surface shading (2012), DOI:10.1109/TVCG.2011.81 — separately averaging nonlinear shading inputs can be inaccurate.

The baseline used here is a directly prefiltered eight-entry irradiance lookup over tangent elevation, not a reimplementation of all of the above. It provides the same scalar payload per azimuth as the candidate. The low-complexity normal / mean-horizon comparators only contextualize the study.

## Candidate and bound

At each footprint sample i, directional slope m_i=grad h_i·e, H_i=max(0,m_i, sampled positive-ray secant slopes), w_i=1/(n sqrt(1+|grad h_i|²)), t=tan(light elevation). Direct finite-sample diffuse response divided by cos(elevation) is g(t)=Σ_{H_i≤t}w_i(t−m_i). Since H_i≥m_i, an admitted term is nonnegative. (This is a modeled discretized height-field horizon, not exhaustive continuous geometric ray visibility.)

Sort H_i into two groups of equal count. Four numbers per group: L=min H, U=max H, W=Σw, M=Σwm. Group g=0 for t<L; exact Wt−M at t≥U. Otherwise 0≤g≤WU−M, because each included nonnegative contribution w_i(t−m_i)≤w_i(U−m_i), while any omitted contribution at U is nonnegative. A heuristic linear weight within [L,U] is *not* certified tighter than this interval. Sum the bounds and multiply by actual cos elevation. This requires 8 scalar values per azimuth; two RGBA texels, before spatial interpolation.

For arbitrary azimuth e', if G is a uniform bound on gradient norm (hence a Lipschitz constant of height), each corresponding secant and m shifts at most δ=G||e−e'||. The maximum finite sampled H shifts by at most δ as well, since we use the same distances/point and include the directional derivative. Therefore g_e(t−δ)≤g_e'(t)≤g_e(t+δ). Clamp through group bounds and multiply by actual cos(elevation). If the width≤0.04, test the midpoint, else fallback ordinary azimuth/elevation LUT. This precisely distinguishes nominal fixed-angle success from runtime arbitrary light direction.

## Reproduce

Node.js only, no dependencies, deterministic original periodic functions. Run:
```sh
node fixed.mjs > fixed-replay.json
node angular.mjs > angular-replay.json
```
Stored JSON is from the actual JS computations (in-memory tool runtime); equivalent scripts here. No additional rerun after requested archival. Tiny floating point differences between JS implementations are possible. `fixed.mjs`: 64×64 source samples, 8×8-box footprints, 4 azimuths, 65 elevations (t=0.02+0.78*(i+.5)/65), 512 positive ray secants r=j/256 through two normalized periods plus derivative. Count 3×4×64×65=49,920. Output array comparator order: mean normal, mean-horizon binary, 8 fixed knot direct LUT, 4 adaptive knot (pairs) direct LUT, 2-group estimate. Errors are linear normalized diffuse response, not screen display or actual FPS; temporal metric is adjacent tested elevations within a footprint. GuardRms fields estimate, ordinary on accepted subset. No spatial interpolation.

`angular.mjs`: 32×32 source grid and 4×4 boxes, 8 baked azimuths, quarter and half sector held-out directions, 33 elevations, 256 secants r=j/128. Total 101,376 queries. Ordinary is interpolation of 8 elevation samples and two neighboring azimuths, stored 8 floats/azimuth. Candidate uses nearest bake and rigorous global gradient bound G, then ordinary fallback when uncertainty excessive. No continuous ray proof beyond modeled finite samples, no hardware quantization bound, no view-dependent masking or visibility, no multi-light or BRDF/specular claim. Global G bounds from analytic trigonometric derivatives.

## Measured calculated model output

Fixed azimuth:
- wood 0° ordinary .0181057 RMS, candidate .0062892, 83.17% admitted by width .04 and guarded RMS .0013062 vs ordinary .0139069 on selected subset.
- stone 45° ordinary .0115182, candidate .0206981 (worse), 40.94% width gate. 
- rounded pits 0° ordinary .0072415, candidate .0031451, 86.73% gate.
- All fixed queries zero observed bracket violations; actual width varies widely.

Held-out azimuth (quarter/half between 8 samples):
- wood quarter: ordinary .0226780, hybrid .0224984, 6.167% admit, midpoint unrestricted .0568194.
- wood half: ordinary .0271231, hybrid .0270899, 1.918% admit.
- stone half: ordinary and hybrid .0300171, 0.024% admit.
- pits quarter: ordinary .0145089, hybrid .0145732 (worse), 1.326% admit.
- zero observed bound violations in 101,376 held-out queries. No material visual improvement demonstrated. Largest useful change only ≈0.8% modeled RMS. Broad angular uncertainty destroys nominal fixed-azimuth benefits.

## Runtime realities/disposition

At eight directions * two RGBA16F = 64B/coarse footprint. For 1K material authored at 128² coarse base, full mip chain ~1.33MiB extra uncompressed; not cheap if applied everywhere. Cannot bilinearly interpolate/smooth group coefficients and preserve bounds: sorting changes between texels. Blend *completed interval bounds/outputs* instead, requiring multiple per-texel fetches. Nor can groups be ordinarily averaged for mipmaps; rebake each represented footprint. Direct LUT entries can instead be linearly filtered for equal aligned direction/elevation grid. Arbitrary azimuth guard would also need the ordinary fallback storage or runtime computation, adding cost. Dynamic animated/deforming/different scaled height fields need rebake or exact source gradients; finite rays, perspective foreshortening, disk sun, contact with nearby objects, silhouettes and the specular lobe are not modeled. Scene material baseline and real 14m pictures remain untested.

**HOLD/stop general implementation**. Established directly prefiltered directional visibility likely simpler if such a mip-only material feature is wanted. Authored exact fixed light azimuth and bounded coarse source may merit specialist look only where an actual game-size comparison shows difference over existing native parallax/relief/shadow, but no implementation request or claim now. This is a mathematical interval construction plus negative measured model screen, not a new rendering frontier assertion.


## Independent replay
The coordinator ran both archived scripts using cloud-installed Node. All bound violation counts and gate fractions remained identical; maximum absolute numeric-field difference was 3.365e-5 in a fixed adaptive-knot comparator and 6.94e-18 in the held-out angular output. The ordinary-loses/wins conclusions above are unchanged. Actual replay JSON is included separately; these are computations, not rendered images.
