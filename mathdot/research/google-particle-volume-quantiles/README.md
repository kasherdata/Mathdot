# Google Bézier inverse-transform transfer: uniform tapered ring and stable circular particle spread

**Research only.** Optional new uniform-volume mode for 3D homothetic ring/conical emitters, separate stable flatness-zero circular spread specialization. Existing distributions/defaults unchanged. No engine source edits, PC/GPU/native test or measured performance. Preserve intentional authored emission patterns and seeded sequence compatibility; changing distribution is not a bug fix to old default.

## Actual proof-body receipt

Google DeepMind formal-papers-2026 pin f9d1bd914e884d4f49573abc7aa3f2ba82fec413, [arXiv:2606.23841v1 Computational Framework for Bézier Distributions](https://arxiv.org/abs/2606.23841), Esteban Leiva, Andrés L. Medaglia, Luis F. Zuluaga. Publisher README blob 75aa1f9117ab9ea4b6c8b9cfa8a88a1d204e75a9. Actual selected Lean bodies under `arxiv/2606.23841/Papers/arxiv_2606_23841/`:
* `BezierConvolution.lean` 1067d89af44969597652517d1f939df765b27c32 L196–290: definition `bezierQuantile`, `bezierCdf_bezierQuantile`/left inverse and full `map_volume_Icc_bezierQuantile_eq_bezierMeasure` proof via CDF equality. This is direct finite inverse-transform technique.
* `BezierDistribution.lean` 964970a1956d0ae21ddab88184b3220170255c3a L153–184 selected monotonic polynomial argument and L250–291 inverse parameter definition and strict monotonic map inverse proofs.
* `BezierCurve.lean` fc27485a6ab9cbcb4f76d38c69e33ebe5b741f5e selected derivative definitions/statement L213–247. 
No explicit sorry/admit/axiom/unsafe tokens in selected module texts; dependencies not audited, no Lean execution or independent proof validator. This study derives a simple actual cubic Bézier distribution for source geometry rather than arbitrary curve fitting/optimization. One new P2 source, current lane count826/11003 pending owner consolidation.

## Actual Mathdot source

Pinned Mathdot 80acbce3de5f80060be41e9946275293a84d410a verified current via compare endpoint:
* `scene/resources/particle_process_material.cpp` 39f0a6833f31c7fc8fcd45577d8e3c8e4d1a3ff9 L593–605 GPU random recurrence returns seed modulo65536/65535; L749–817 initial position, L756–770 optional even sphere volume, L788–814 ring. Native ring bottom radius clamped≥.001, top=max(bottom−tan(90°−angle)*height,0), y shaped by power exponent max(minR/maxR,.5), then conditional radial sqrt of uniform squared annular radius scaled by linear outer-radius ratio. Ring branch is independent of existing even_distribution switch. L896–933 GPU direction: 2D separate; 3D legacy draws two angles, optional even_distribution consumes two more draws, chooses cone angle by acos of sampled cosine, scales angular-plane y with flatness then length/normalize and sincos. Final orientation and normalize unchanged.
* `scene/3d/cpu_particles_3d.cpp` 1f1694d46ebc23f9ab645a3479d58276a2b0bba5 L890–922 similar optional circular direction and L1003–1022 same ring height heuristic and radial conditional, CPU RNG separate. L1741 cone angle editor hint0–90°.
* `doc/classes/ParticleProcessMaterial.xml` e2f510bf0f7b7b69a068b8adbb54887b95d660ac L209–222 ring angle/radii/height semantics, L552–554 ring or cylinder emission. `doc/classes/ProjectSettings.xml` 7ab869cd5fbdb6995df4cb1747de062149c79f80 L3368–3370 even_distribution default false specifically documents sphere and direction. Do not silently redefine historical ring behavior for existing projects. CPU2D and disable-Z projection excluded.

## Exact cubic Bézier frustum distribution

Scope positive height, bottom a>0, top b≥0, finite nonnegative radii, inner fraction f=inner/a with 0≤f<1 (f=1 is zero volume surface, separate semantics). Homothetic circular cross-sections radius r(y)=(1−y)a+yb for y∈[0,1]. Annular area π(1−f²)r(y)², so uniform volume requires normalized height PDF 3r(y)²/S, S=a²+ab+b². This is exactly cubic Bézier CDF with x controls (0,1/3,2/3,1) and z controls (0,a²/S,(a²+ab)/S,1); derivative is 3/S times quadratic Bernstein expansion of r². Nonnegative derivative, strict monotonicity except possible endpoint derivative zero. CDF:
```
F(y)=y * (a²+a*r(y)+r(y)²)/S
```
For uniform q, if a≠b use r³=(1−q)a³+q b³ and naïve y=(r−a)/(b−a). Near cylinder this quotient catastrophically cancels in F32. Factor differences of cubes instead:
```
y=q*S/(r²+ra+a²)
```
Normalize a,b by max(a,b)>0 before cubes and squares, map source random u to q=1−u for narrowing (a>=b), q=u for widening (source convention). Exact endpoints q=0 or1 returned; cylinder a==b returns q, matching existing source mathematical convention. Stable quantile times height; do not silently accept invalid nonfinite radii or degenerate surface. Once y known, conditional radial area sample uses same existing sqrt and azimuth, or normalized formula radius=r(y)*sqrt(f²+(1−f²)v). Candidate normalized radial formula is a separate algebraic evaluation; source uses base radius times linear ratio and actual compiled F32 may differ. Projection/shape scaling/offset and arbitrary transform semantics unchanged; uniform affine transformation of a uniform volume is still uniform if invertible. Nonhomothetic inner radius or noncircular/custom emitter not this distribution. Widening beyond editor range modeled stress only unless explicitly supported. Extreme scales need finite product, zero-height/base-invalid guard, no claiming current properties arbitrary.

Uniform-volume correction changes point distribution intentionally, not seed count: same three random draws per ring (height, angle, radial), same u direction convention, next RNG state unchanged. Old authored style remains default; consider explicit uniform frustum mode separate from existing global sphere/spread setting. Ring currently uses one pow; new method one cube-root pow plus arithmetic, quality not assumed faster. For cone a=1,b=0 ideal height mean1/4 and lower-half volume87.5%, while historical power skew .5 mean1/3 and lower-half mass75%.

## Independent optional circular spread (flatness exactly zero only)

For a uniform spherical cap with max polar angle α∈[0,π], cosθ uniform on [cosα,1]. Source optional even_distribution chooses θ via acos then angular-plane length/divide and sin/cos, followed by rotation. For flatness=0, direct spherical pair:
```
d = 2 sin²(α/2)
q = u*d ;  tail = 2-q
z=1-q ; radial=sqrt(q*tail)
direction=(radial*cosφ,radial*sinφ,z)
```
For α>π/2 use complementary chart c2=2 cos²(α/2), q=u(2−c2), tail=2(1−u)+u*c2, z=tail−1, radial=sqrt(q*tail). Avoid cancellation as cosα rounds to±1 near endpoints, especially tiny spread and full-sphere back direction. Only one half-angle trig per chart, reuse source around-angle trig. Keep final native orientation/normalization behavior and both legacy random draws before these cap draws; no claim compiler currently actually executes unused legacy trig. Flatness>0 changes angular-plane shape, direct unflattened distribution not equivalent; explicit negative control difference .273 for flatness .5. Nonfinite/unsupported α or 2D/disable-Z fallback. Source tiny denominator clamp creates slight difference even in real arithmetic when θ<1e-6; this is separate accuracy mode, not bit-equivalent prior positions.

## Results (cloud CPU/V8 model, no native)

`node witness.js`. F64 direct CDF and independently bisected inverse (explicit endpoints), F32 separate-round pow/geometry proxy, GPU RNG model positive Schrage seeds and 65536 discrete quantiles, no actual CPU RNG/texture/compiler proof.
* 22 taper ratios 0 through1e6 incl exact and adjacent float cylinder, all 65536 source height random values each =1,441,792 queries. Independent 22,550 de Casteljau CDF evaluations agree to 3.33e-16. Native heuristic max CDF discrepancy .1481482, stable inverse max5.912e-7, max independent bisection height error1.673e-7, zero raw stable output outside [0,1]. Naïve cubic subtract/inverse near cylinder max CDF .583322, three out-of-range values. Exact cylinder old and new q agree. Near-equal cylinder old errors already tiny, specialized uniform mode not necessary for existing aesthetics.
* 54 joint setups (6 taper ratios, f=0,.5,.99, scales .001,1,1e6), 4096 particles each =221,184. Same modeled source RNG final state every particle. No out-of-support annular radius observed (tolerance1e-6), max conditional radial CDF error1.05e-5 near thin annulus, height/radial dependence diagnostic max |E[Qv]−E[Q]E[v]| .000544. Ten height-volume bins aggregate chi-square proxy historical13745.75 versus corrected179.09 (same seed across cases, not independent significance test). Uniformity error of legacy height heuristic is structural, not just random seed.
* Circular cap 14 spread angles 0 to180°, 16,384 RNG pairs each =229,376. Original source-like F32 mix/trig proxy collapses 67,463 nonzero cap draws to exactly axial zero radial component at very small angles; direct half-angle charts zero in this model, worst sampled vector error4.98e-7 vs historical3.72e-4. For α=.01°, old collapses all nonzero draws, improved max1.523e-8. Explicit angle/quantile endpoints show near-back α179.99°,u=1 old error1.770e-4, simple one-chart direct also1.772e-4, two-chart stable1.107e-7. At α180°,u=1 stable1.200e-7 vs old2.503e-6. The source uses approximate pi, reference same numeric literal. GPU GLSL mix may lower differently/FMA, so modeled historical errors are not observed native defects. Moderate angles both methods finite accurate in proxy; no claim universal speed or exact previous direction.

## Claude handoff / disposition

Optional uniform volume choice for 3D tapered ring if visible effect merits; unchanged prior mode and seeded legacy appearance. Exact GPU/CPU native tests histogram against cubic target, actual bounded support incl hollow/taper apex, inner==outer surface exclusion, height zero, near-cylinder ULP, source cone angle endpoints and out-of-range parameters, arbitrary axes/transforms, CPU/GPU statistical agreement not seed equality, editor property compatibility. Confirm same number/random stream draws, no unrelated effects. Compare closed form to robust bisection and source heuristic; actual renderer particles/camera scenes and performance if desired.
Separate optional stable circular cone method only with exact flatness0, valid finite angle and current even_distribution path; include 0, very narrow spread, near180° and full sphere, source GPU and CPU orientation, explicit flatness>0 fallback byte equality, native compile and use actual random seeds. Profile emission work under high particle count; theoretical removal of acos/length/θ sincos does not imply a measured frame gain; compiler optimization and other stages may dominate. No attempt to alter particle SDF, sorting, shape transform or other active research. No visuals or native result claimed.
