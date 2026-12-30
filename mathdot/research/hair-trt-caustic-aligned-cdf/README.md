# Circular-fiber R / TRT glints: caustic mass integration, aligned HDR table, and normalized CDF filtering

**Research-only handoff to Claude/owner.** Current source and swarm board fetched before branching at `ac0e24adbae937785a19ff09f02256884a2acc6b`. Cloud CPU only; no owner PC, engine/source/default/shared board/ledger/main changes, private hair assets or third-party shader code. Separate from prior `review/hair-tt-farfield-lut` transmission study: this covers white surface reflection **R** and colored internal reflection **TRT**, with split caustic glints that merge as incidence becomes axial. TT enters only an optical energy control. Not a full Marschner/Disney hair material or dense hair-card solution.

## Actual native baseline and public primary work

Current shared light include `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl` blob `2449897c99e8b445f24aef0a15e0639c1e0cc0d0`, lines 62–75 anisotropic surface GGX D/V, 269–296 selects that NDF/visibility with Schlick Fresnel, and 247–248 optional backlight complement. This is an ordinary surface-lobe approximation (useful for authored hair cards), not distinct refracted paths through a circular fiber. No engine edits; shared shader is reserved.

- [Marschner et al., Light Scattering from Human Hair Fibers, SIGGRAPH 2003](https://graphics.ucsd.edu/~henrik/papers/hair/) / [author page](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html): measured multiple highlights, R/TT/TRT, fold caustics, cuticle/ellipticity effects. Our mathematical branch integral and coordinate tier independently implement a deliberately narrower smooth circular far-field model; not a copy of their shader, not measured biological reflectance.
- [Chiang et al., Practical and Controllable Hair and Fur Model for Production Path Tracing](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/) uses energy-conserving near-field paths, logistic roughness and higher-order scattering. This experiment does not reproduce that complete model.
- [Epic public Hair Shading Model](https://dev.epicgames.com/documentation/en-us/unreal-engine/shading-models-in-unreal-engine) and [Digital Humans hair-card material discussion](https://dev.epicgames.com/documentation/en-us/unreal-engine/digital-humans?application_version=4.27) describe differently colored highlights and coverage/strand authoring. [Unity HDRP Hair Master Stack](https://docs.unity.cn/Packages/com.unity.render-pipelines.high-definition%4017.1/manual/hair-master-stack-reference.html) explicitly distinguishes approximate cards and physical strand material. Feature benchmark, no proprietary code.

## Exact smooth optical reference and branch-mass calculation

For unit strand tangent T, incident propagation direction D (negative of conventional light direction L), outgoing V. Smooth circular dielectric fiber conserves signed axial propagation component, so this azimuth density is conditional on compatible cones. μ=|D·T|. η index; s=√(1−μ²), s_t=√(1−(μ/η)²), effective normal-plane index e=η s_t/s. Let impact h uniform over [−1,1], γ_i=asin(h), γ_t=asin(h/e). Angle δ measured about back/source direction (zero means reflected toward source), symmetric circular fiber. Reflection p=0 and internal reflection p=2:

δ_p = 2p γ_t − 2γ_i, interpreted on periodic normal plane.

Fresnel ci=s cos γ_i, ct=s_t cos γ_t; unpolarized F. Single internal chord in diameter units ℓ=cosγ_t/s_t. R weight F (no spectral pigment), TRT weight (1−F)² F exp(−2τ_RGB ℓ), where τ is authored diameter absorption optical depth, not albedo/roughness. Thus TRT colored by two absorbing internal chords, R remains light-colored. Smooth R has closed angular density F cos(δ/2)/4. TRT angular derivative 4/[e √(1−(h/e)²)]−2/√(1−h²) vanishes at h_c²=(4−e²)/3 when 1<e<2. There may be three roots for one outgoing direction; fold density diverges ideally at critical direction. At e=2, folds merge, and for e>2 there is no nonzero fold pair. For η in [1.45,1.65] tested, merge axial μ_c=√((4−η²)/3), e.g. .72973 at η=1.55.

**Independent reference:** explicit 3D geometric ray intersection/entry refraction, direct reflection, chord → internal reflection → chord → external refraction, with per-interface Fresnel and Beer absorption. 262,144 deterministic impacts, 4096-bin periodic azimuth histogram, Gaussian convolution via FFT (σ illustrative angular roughness). One-million-impact convergence controls. For true circular fibers all relevant path escape conditions passed. No actual rough individual microgeometry, cuticle tilt, longitudinal scattering distribution, hair-to-hair interactions, geometry visibility. This is a physically meaningful isolated azimuthal component conditional on unit intercepted incident flux, not total BSDF.

**Avoid singular Jacobian sampling:** split γ=asin(h) into monotonic intervals with endpoints at ±asin(h_c), invert bin edges on each interval by bounded bisection. Integrate physical weight cosγ dγ/2 over each corresponding impact interval using Gauss–Legendre. Sum branch masses and divide by bin width. No pointwise division by the vanishing derivative; finite density after angular roughness convolution. For each basis R,TRT channel this preserves total optical path energy in ideal quadrature even as folds merge. The reference directly measures ray histograms; the analytic branch method is independent of 3D ray tracing.

432 conditions: 3 IORs, nine axial settings including each merge±.001/.025, 4 absorption palettes, four azimuthal Gaussian widths .006/.02/.08/.25. Branch vs independent ray histogram mean relative L2 .01187%, worst .10360%; geometric ray histogram refinement to 1,048,576 impacts worst .05005% on narrow representative cases, branch 12→24 integration nodes relative L2 ≤3.27e−16. Sampled R+TT+TRT per-channel integrated energy ≤.950221 (missing higher orders/absorption, not normalized to force excess brightness). This study does not claim total energy of a layered game shader; must allocate path contributions without double-adding to existing lobes.

Point-Jacobian bin-center evaluation in the same smooth model genuinely fails: TRT mean 6.349% L2, worst 40.104%, maximum integrated energy error 17.984%. Narrow failure example η=1.55, μ=.704726, fold offset .0100rad, σ=.006: direct point density misses/interpolates singular mass despite same physical optics. Do not evaluate 1/vanishing Jacobian with arbitrary clamp as a production solution.

## Strong practical author controls

Current Forward+ style anisotropic GGX D/V/F using source equations, card normal facing projected observer, strand tangent axial. Fit roughness, anisotropy and nonnegative RGB amplitude separately for each isolated combined R+TRT target (oracle advantage). Full azimuth native-style card mean rel L2 66.10%, worst 86.88% (card front-only response cannot represent cylinder directions). A separate more generous **front-hemisphere** fit/ref comparison over selected 30 cases still mean 31.71%, worst 61.34%. Actual material can tune normal maps and multiple art-directed highlights; no claim about final native render.

Strong empirical **two glints** comparator: analytic caustic-centered pair of periodic Gaussians with multiple width options plus broad central Gaussian, nonnegative per-channel amplitudes fitted directly to every reference. This is deliberately stronger than a fixed hand-authored dual highlight. TRT mean14.38% rel L2, worst59.04%; narrow σ=.006 mean26.07%, worst59.04%. Multiple roots, asymmetrical contribution around fold, sharply changing merger make simple twin highlights imperfect; broad/other cases can be quite acceptable.

## New compact coordinate math: align moving fold peaks

Plain azimuth/axis table samples move the peaks across texture coordinates as μ changes, smearing a sharp colored glint or jumping pixel colors between angle rows. Our authored TRT-only warp aligns folded peaks without a runtime acos/asin/asinh in the point coordinate:
- Query x=sin(|δ|/2)=√((1−cosδ)/2), with dot of projected view and source directly. Derive caustic chord x_c=sin(c/2)=sin(2γ_t−γ_i) at h_c; use products of h_c, h_c/e and square-root cosines, no inverse trig. x_c=0 at merged/no-fold region.
- Use local chord-width scale s_x=.5σ√(1−x_c²), minimum numerical epsilon; map distance from fold to rational r=d/(s_x+d). Normalize separately left/right to fit domain, place peak at u0=.35 x_c/(x_c+s_x). As x_c→0, u0→0 smoothly and right warp centers on merged peak. This concentrates samples near caustic, trades some far-tail resolution. Axial grid can be critical-aware with half of nodes on each side of μ_c and quadratic clustering near transition, or uniform/slope control. Table generation computes exact inverse warp offline.
- Per fixed authored η, absorption RGB, σ palette, angle/dot lookup of TRT-only compressed shape; no expensive impact inversion, ray tracing, Fresnel integration per game light. Separate R below. σ is illustrative azimuth roughness, NOT directly Godot StandardMaterial3D roughness. Dynamic width/η/absorption changes require separate palette generation or validated interpolation; no generic unsupported material selection.

2,808 independent held-out LUT conditions (13 IOR/pigment/roughness palette groups × 3 resolutions ×4 warp pairs ×18 held-out axial settings including eight near merger). FP16 represented texels, ideal interpolation. Point TRT:
| Table | Ordinary uniform/chord mean / worst rel L2 | Critical-axial + aligned chord mean / worst rel L2 |
|---|---:|---:|
| 17×129 | 9.298% /60.63% | 2.884% /14.66% |
| 33×257 | 4.778% /41.91% | 1.044% /13.71% |
| 65×513 | 1.522% /19.19% | .388% /7.043% |

Critical axial clustering **alone** with plain chord can be worse (65×513 mean2.226% worst29.68%), so not a universal grid improvement. The combined warp reduces moving-glint errors but even at 65×513 retains hard cases. Table memory RGBA16F nominal ~66 KiB at 33×257 or ~260.5 KiB at65×513.

### Failed joint packing / corrected TRT density and R

**Important failed variants retained:** using same aggressive TRT warp for broad R lobe in alpha is catastrophically wrong (48–64% average R shape error, energy losses ~58–76%). Also raw FP16 TRT density can underflow the dark pigment/grazing physical energy entirely (100% relative integrated loss), even while aggregate L2 hides low-energy channels. Do not publish one joint raw RGBA table as physical solution.

Corrected storage: per-row normalize TRT shape by its positive half-domain energy, encode normalized density RGB in FP16, store separate FP32 per-channel half-energy 1D scale (tiny), interpolate and multiply. This removes raw underflow (observed max normalized shape ≤37.94, representable). On original 13 palette groups:
- 65×513 critical-aligned normalized TRT mean .3864%, worst7.027%; energy max error5.933% (actual warp distorts integrated mass).
- 33×257 critical-aligned mean1.036%, worst13.715%, energy max15.999%. Uniform/chord normalized energy max .4837% at33×257 / .1422% at65×513, but moving glint shape substantially worse.
- Separate ordinary **angle** R table 33×257 mean .1330%, worst1.8938%, R energy max1.699%; not packed into TRT warp. Exact smooth R analytic formula max shape .146% on σ=.006; 3-point GH angular blur max1.283% across tested widths (narrow .0309%), 5-point max .7506%, 9-point max .4107%, negligible integrated energy errors (~4e−7). R is cheap to treat separately; choose direct analytic narrow, ordinary angle texture or small quadrature depending hardware/width, not pretend several Fresnel evaluations free.

**Point mass correction optional:** for each μ, integrated piecewise-interpolated normalized shape after inverse warp (8-node GL per warp segment), then bake effective Ehalf/shape-integral scale into dense 129/257-node FP32 amplitude table. Same shader lookup count as row amplitude. Six representative new palette groups ×23 independently seeded μ settings, correction restores 33×257 max integrated energy .490% vs13.41%, 65×513 .1415% vs8.289%. But shape worsens in some cases: 65×513 mean .8248→.9866%, worst8.676→10.553%; 33×257 mean2.068→2.750%, worst12.04→15.54%. Not universal promotion; tradeoff between conserving energy and local peak amplitude. CDF filtered tier below is intrinsically stronger for mass, point correction is opt-in with independently measured material/angle quality.

## Normalized CDF finite angular footprint tier

Treat a pixel/light's explicitly **uniform azimuth interval** δ±w. Build periodic cumulative half-domain mass C(δ) from positive angles and normalize each RGB channel by its physical half-energy E. Monotone FP16 normalized CDF, separate FP32 E as above. For arbitrary signed δ, periodic accumulated mass F(δ)=E*(1+sign(wrapδ) C(|wrapδ|)+2 floor((δ+π)/(2π))). Difference of F at interval endpoints divided by 2w equals average density. Interpolation of monotone CDF in monotone warp at fixed μ retains monotonicity; endpoints interpolate actual half-energy. Thus in ideal arithmetic the interpolated distribution is nonnegative and total integrated mass is exactly interpolated energy, not arbitrary peaks. This is a physically constrained **finite angular footprint**, not the correct infinitesimal derivative or arbitrary pixel distribution. FP16 values/ideal interpolation tested, actual GPU subtraction/rounding still needs verification. Raw dark energy remains FP32 separately; do not apply CDF warp to R broad lobe.

Same 2,808 held-out groups × uniform azimuth half-width .01,.05,.2 rad:
| 65×513 TRT CDF | Mean rel L2 at .01 / .05 / .2 | Worst rel L2 at .01 / .05 / .2 |
|---|---:|---:|
| Critical axial, plain chord | 1.528% / .3535% / .1143% | 19.484% /3.900% /1.147% |
| Critical axial, aligned chord | 1.096% / .5354% / .2123% | 5.927% /4.387% /2.828% |

Max interpolated TRT energy error at65×513 .1542% across tested widths, zero negative outputs. Float32 CDF modestly improves mean narrow interpolation (aligned .01 mean1.012%) but does not solve remaining warp/discretization shape misses. Plain chord wider-footprint CDF is often better because it spends resolution outside glint peak; use conditional authored LOD (aligned for tested narrow, ordinary for wider) with calibrated thresholds. Mean-center point LUT instead of integrated footprint averages roughly 28.6–30.2% error at .05rad, 69–70% at .2rad. Subpixel/light integration matters. A single chosen material could use one CDF warp for expected width; using both doubles memory and should only be justified by quality measurements. R separately analytic/ordinary angular filter; aligned CDF R fails too (40–48% mean), don't use it for R.

### Dynamic glint control

Synthetic 81-frame axial sweep μ .42→.87 through fold merge, three changing azimuth paths per frame, 2 palettes ×3 roughnesses. 33×257 uncorrected angular density (before normalized scale correction) plain uniform/chord point TRT mean7.915% /worst20.087%, critical-axis/chord even worse10.411% /25.297%; critical+aligned mean .602% /worst .8695%. Maximum RGB temporal difference error vs model .02886→.002756. For finite .01rad CDF mean5.211%→.8900%; .05rad mean1.154%→.2801%. This is controlled arc-view glint motion, not measured temporal stability of actual TAA/full gameplay. Normalization/mass correction has distinct trade-offs above; report separate controls, do not imply all metrics same candidate.

![Synthetic TRT caustic heatmap and strand illustrations](comparison.svg)

Heatmap (axial angle/time vs azimuth) shows twin colored glints approaching and merging, exact branch-mass optical reference vs normalized plain and aligned table. Below, identical synthetic strand geometry and illumination, R-only vs R+TRT using fine normalized TRT table and separate analytic R-GH blur, and 33×257 normalized approximation. Display uses illustrative authored longitudinal shift/width gates to distinguish white and colored highlights, **not validated longitudinal scattering**; no multiple scattering, strand occlusion, coverage, hair shadow or final hero render. Open/download SVG if viewer restricts embedded images.

## Strong geometry/model falsification

Independent 3D **elliptical** cylinder reflection/path tracing with same nominal diameter and input axes. Ratios .6/.8/1/1.25/1.6, 4 axial settings, 3 absorptions, 3 blur levels. Circular's TRT azimuth prediction max rel L2:
- ratio .6: 779%; TIR up to71.3%, ratio .8: 251%; TIR61.5%.
- ratios1.25/1.6: 103%/111%; circular ratio1 independent control <.01035%.
- Even 0.98/1.02 axis ratios (only 2% difference) in independent 5 views/2 absorption/4 roughness groups: σ=.006 max85.46%/85.97% TRT shape error; at σ=.25 still11.01%/17.20%; ratio1.02 TIR up to6.80%. Narrow fold caustics extraordinarily sensitive to geometry. **No general near-circular shortcut**, let alone guessing cross-section from hairstyle, ethnicity or hair kink. Only explicitly circular modeled fiber geometry or separately calibrated synthetic effective profile; actual eccentricity needs a different model or broad empirical art control. Dense overlapping layers/multiple scattering, texture coverage, specular occlusion, nonuniform/elliptical flattened hero cards not established. No automatic application to all character hair.

## Reproduction

Python 3+NumPy; Pillow visual only. Run from disposable copy:
```
python probe.py > regenerated-base.json
python lookup.py > regenerated-warp-summary.json
python lookup.py raw > regenerated-complete-warp.json
python controls.py > regenerated-controls.json
python near_circle.py > regenerated-near-circle.json
python corrected.py > regenerated-corrected.json
python mass.py > regenerated-mass.json
python visual.py > regenerated-comparison.svg
```
Committed compact base/warp summaries include columns, values rounded to ten significant digits; raw scripts regenerate complete records. Other files preserve raw control data. No engine/GPU test.

## Performance and quality acceptance for Claude/owner

1. Explicit fixed-roughness circular-strand/validated effective group opt-in only. R white and TRT colored path strength/absorption, strand tangent and cross-section identity, actual longitudinal and projected coverage normalization. Standard hair cards approximate layer geometry and opacity; tangent texture alone doesn't establish circumference, individual strand optics or uniform angle footprint. Preserve existing material outside valid modeled scope. No accidental extra specular lobe on top of ordinary anisotropic reflection or old TT branch: actual fixed path energy reserve (R+TT+TRT≤1 in modeled fibers) and higher-order/absorption must be allocated. Primary R/TRT shift in longitudinal direction from tilted cuticle differs; actual coefficients, tilt, width and directional normalization require separately validated full fiber material and actual view/light sign convention. This is not a replacement for complete hair BRDF, grooms, hair shadows or path tracing.
2. Point/near hero quality: ordinary analytic/narrow R or small independent R table; normalized aligned TRT shape one filtered RGB/RGBA16F 2D sample plus FP32 energy-amplitude 1D sample, algebraic sqrt/dot/rational warp. Optional mass-corrected amplitude table same sample count but extra memory (~4KiB at257 RGBA32F); if shape worsens, choose CDF or existing art direction. No runtime branch inversion, Fresnel integration or angular FFT; coordinate cost/texture read overhead unmeasured. 33×257 ~66 KiB and 65×513 ~260.5 KiB per fixed palette, separate R table small/analytic; actual cache, register pressure and GPU latency matter. Fine/realistic narrow glints need appropriate antialiasing or can shimmer.
3. Finite angular footprint quality: normalized CDF at two signed endpoints + FP32 energy lookup, no arbitrary max clamp for singular mass. Determine actual angular footprint and validity of roughly uniform distribution (e.g. controlled ray/geometry/light proxy), account for wrap and total mass, validate actual texture interpolation weights, quantization and coordinate errors; narrow use aligned, wider plain chord only after measured eligibility. Don't assume arbitrary pixel motion/roughness/multimodal tangent distributions have uniform azimuth. CDF table separate from density if both used, memory/quality toggle; higher precision FP32 if GPU tests warrant.
4. Real hardware A/B later by Claude: circular-cylinder authored wisps first with reference path-traced single fiber or measured effective swatch, then compatible hero hair only. Compare same geometry/color/exposure moving small/large frontal and grazing light, animate head closeup with TAA off/on, white primary vs colored secondary highlight location/extent, dark vs light absorption, fold merger and motion flicker, hair silhouette/shadows, noncircular/dense cards negative controls. Actual measured cross-section and selected roughness should justify model. Preserve geometric coverage/alpha, existing skin/cloth, normal/tangent conventions and unsupported fallbacks. Add actual longitudinal/multiple scattering and path energy accounting before claiming physical full hair. 
5. User game currently GPU-limited ~160fps (6.25ms); adjustable quality cost welcome, not mandatory no-cost. Report actual GPU timestamps and frame p50/p95 in real packed party scene, visible eligible pixel/light coverage, texture/occupancy, cost of warp vs simpler art cards, quality at same exposure and actual motion. A meaningful validated colored glint option can cost measured extra time if owner chooses; existing default unchanged. No hardware speed claim based on conceptual operation count.
6. Research-only unique review branch; no shared source ownership transfer, no PC, no private assets or proprietary implementation.

