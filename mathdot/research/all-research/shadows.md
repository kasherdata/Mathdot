# Shadows

25 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="c-applied-research-5"></a>
**Applied research, batch 5.** Relief mapping hands the found hit position to the shadow lookup, so shadows bend over stones. Against real geometry the error falls from 2.78 to 1.51 of 255. Nearly free; writing depth costs more.  
*From its notes:* The shader piece deep_relief gives flat surfaces depth from a height texture. … Until now, shadows and things that touch the surface still saw it as flat. … That one, the glow of the sun and brushed metal are in FAILED_RESULTS.md. … On a Radeon RX 9060 XT with Direct3D 12, the same table reads 2.71 and 4.16 %, 2.32 and 3.49 %, 1.45 and 2.12 %.  
*Where:* [`mathdot/checks/applied-research-5`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/applied-research-5), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### On a branch (2)

<a id="c-lamp-shadows"></a>
**Shadows for every lamp.** Shadows for every lamp without a shadow map each: one shared ray budget through the depth buffer plus small maps. First version was timed on a Radeon RX 9060 XT.  
*From its notes:* In official Godot, a lamp only casts shadows if it has a shadow map, and each map has to be drawn again whenever something moves in its light. … So games give most lamps none, and people and furniture seem to float in a lamp-lit room. … This setting gives a shadow to all lamps without a map. … Turn off Shadow Contact Shadows Allow on it (in a script: light.shadow_contact_shadows_allow = false).  
*Where:* [`mathdot/checks/lamp-shadows`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/checks/lamp-shadows), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

<a id="lamp-shadows"></a>
**Lamp shadows: how they work.** Cloud Claude: shadows for any number of lamps from one shared budget. Each pixel picks one lamp by chance, brighter ones more often, and the result is smoothed.  
*From its notes:* The idea of one shared budget for all lamps is public knowledge (MegaLights, and Wyman's work before it); the code here was written from the papers below. … Each pixel goes once through the lamps in its cluster, computes how much light each would give, and keeps one by chance, brighter ones more often. … One pass over a list of unknown length is enough for that (Chao, 1982; … Something counts as in the way if the ray passes behind it by less than thickness.  
*Where:* [`mathdot/research/lamp-shadows`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/research/lamp-shadows), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

### Works on paper (14)

<a id="area-light-kinetic-silhouettes"></a>
**Rectangular area lights: certified convex visibility and kinetic silhouette transport.** Exact soft shadows of a rectangular lamp behind convex things, reusing the outline between neighbor points. Narrow.  
*From its notes:* At current Mathdot servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:1031–1127, area light optionally performs center shadow-atlas blocker search, mean blocker depth / penumbra scaling, rotated disk shadow comparisons, or ordinary omni PCF. … Furnished hull15,936→12,216, pair orientations35,888→24,816 (-30.9%); curved22,208→18,832 and45,584→38,672 (-15.2%); thin with =4 candidate pre-gate21,888→18,908 and83,932→69,852 (-16.8%).  
*Sources:* [doi 10.1145/1186822.1073327](https://doi.org/10.1145/1186822.1073327), [diglib.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9](https://diglib.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9), [cs.dartmouth.edu/~wjarosz/publications/nowrouzezahrai14visib](https://cs.dartmouth.edu/~wjarosz/publications/nowrouzezahrai14visibility.html), [download.nvidia.com/developer/presentations/2005/SIGGRAPH/PC](https://download.nvidia.com/developer/presentations/2005/SIGGRAPH/PCSS.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/area-light-kinetic-silhouettes`](https://github.com/kasherdata/Mathdot/tree/0909a2972e79e77d317e5655dfab37075456738c/mathdot/research/area-light-kinetic-silhouettes), branch `review/grumbus-area-light-kinetic-silhouettes`, commit 0909a2972e, 2026-12-29

<a id="bounded-deep-rgb-visibility"></a>
**Bounded deep RGB visibility with conditional log/spectral compression.** Colored shadows through several glass layers in fixed memory, compressed only where a bound allows it.  
*From its notes:* L4528–4539 shared shadow material and alternate mesh selection must preserve any new material-dependent shadow policy. … Finite-precision positive summation has explicit error bound: for n representable nonnegative terms, sequential round-to-nearest relative sum error ≤γ_(n-1)=(n-1)u/(1-(n-1)u) when no under/overflow. … Strong linear compressor: all 148,173 same depth queries, zero observed direct/rank linear exceed ε; max tested chord point error ≤.004993.  
*Sources:* [graphics.stanford.edu/papers/deepshadows/](https://graphics.stanford.edu/papers/deepshadows/), [cemyuksel.com/research/deepopacity/](https://cemyuksel.com/research/deepopacity/)  
*Where:* [`mathdot/research/bounded-deep-rgb-visibility`](https://github.com/kasherdata/Mathdot/tree/e241e7dd35f3dd4dabb1d9d75ce529995a0dc55b/mathdot/research/bounded-deep-rgb-visibility), branch `review/bounded-deep-rgb-visibility`, commit e241e7dd35, 2026-12-29

<a id="budgeted-pcf"></a>
**Contribution-budgeted PCF shadow taps: matched-work controls.** How far a shadow average can still move after the first few reads. Mathematically right; use ordinary stratified reads.  
*From its notes:* This extends it to nonzero approximate contributions, does not duplicate the source precision proof. … No PC, engine edits, main writes, or actual GPU timings. … By triangle inequality, total pixel linear radiance error ≤ sum of charged U_i terms. … Interpretation: in skewed scene sorted retained mean ε=.003 has similar wave-max work to fixed4 (0.354 vs0.333) with display error .000114 vs .001572 and temporal display .000159 vs fixed4; fixed spread4 is worse in this witness.  
*Where:* [`mathdot/research/budgeted-pcf`](https://github.com/kasherdata/Mathdot/tree/5b2d121196548ed47fdfad6d08f251b3d4fe8c69/mathdot/research/budgeted-pcf), branch `review/grumbus-budgeted-pcf`, commit 5b2d121196, 2026-12-29

<a id="capsule-contact-shadow-angular-slices"></a>
**Authored local capsule contact shadow: finite angular slices (REVIEW ONLY).** Soft contact shadow of a body made of capsules, exact per angular slice. For characters without shadow maps.  
*Sources:* [diglib.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9](https://diglib.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9), [docs.godotengine.org/en/latest/tutorials/3d/lights_and_shado](https://docs.godotengine.org/en/latest/tutorials/3d/lights_and_shadows.html)  
*Where:* [`mathdot/research/capsule-contact-shadow-angular-slices`](https://github.com/kasherdata/Mathdot/tree/81f8ba313747d7cecee82f0a96f8aedb0a6e57f9/mathdot/research/capsule-contact-shadow-angular-slices), branch `review/capsule-contact-shadow-angular-slices`, commit 81f8ba3137, 2026-12-29

<a id="extruded-relief-exact-horizon"></a>
**Extruded relief: exact cross-groove horizon and bounded finite-sun diffuse visibility.** Exact share of a round sun visible from inside straight grooves. For authored grooves near the camera.  
*From its notes:* Recommendation: authored specialist, optional near-camera direct-light material, HOLD engine integration. … Store one FP32 t, one FP32 A, 16-bit signed d with padding ~12 bytes/record; two sided start/count pairs packed plus tangent may use ~12–20 bytes/profile segment. ~2.3–2.8 KiB/profile plus textures/metadata; not measured. … At .27°, maximum error relative to I0 .004385%, mean absolute disk-area normalized 4.15e-6, center-direction approximation .04196 mean and .44383 max.  
*Sources:* [dblp.uni-trier.de/rec/journals/vc/Max88.html](https://dblp.uni-trier.de/rec/journals/vc/Max88.html), [ppsloan.org/publications/bs.pdf](https://www.ppsloan.org/publications/bs.pdf), [yiningkarlli.com/projects/shadowterminator.html](https://www.yiningkarlli.com/projects/shadowterminator.html), [link.springer.com/chapter/10.1007/978-1-4842-4427-2_12](https://link.springer.com/chapter/10.1007/978-1-4842-4427-2_12)  
*Where:* [`mathdot/research/extruded-relief-exact-horizon`](https://github.com/kasherdata/Mathdot/tree/aae334e6c5a6a9217dd698f25050498ea309b79f/mathdot/research/extruded-relief-exact-horizon), branch `review/extruded-relief-exact-horizon`, commit aae334e6c5, 2026-12-29

<a id="frontier-disk-visibility"></a>
**Analytic projected circular blocker visibility (CPU local area-light research).** Exact share of a round lamp behind round blockers. Fast for a few blockers, not above eight.  
*From its notes:* Restrict emitter to a uniformly weighted unit disk in a common projection plane, with a finite set of circular blockers whose coordinates/radii are already provided. … Visibility = 1 − clipped union area / pi. … Exact max discrepancy to quadrature4.082e-6 (reference discretization); eight analytic invariants incl concentric, disjoint, nested/duplicate, full cover, tangent: zero observed error. … Exact is a useful authored low-capacity specialist, not robust faster at n=8 here.  
*Sources:* [doi 10.1145/1186822.1073327](https://doi.org/10.1145/1186822.1073327), [diglib7.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9](https://diglib7.eg.org/items/b4d101ec-840e-4269-b549-ef16ea70d8f9)  
*Related:* [frontier-weighted-disk](#frontier-weighted-disk)  
*Where:* [`mathdot/research/frontier-disk-visibility`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-disk-visibility), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-sg-cap"></a>
**Spherical-Gaussian cap visibility (CPU research prototype).** Share of a soft light lobe hidden behind a round blocker, in one integral.  
*From its notes:* Normalized spherical Gaussian / von Mises–Fisher lobe of concentration k. … Radial variable t=k(1-r·w) has a truncated exponential density; azimuth is uniform. … Remaining 24-point Gauss–Legendre estimate is empirical not a certified global error bound. … Warmed repeated CPU scalar medians root run 71.5→62ms (Bessel16 110ms); worker 431.5→389ms; timings host/build-dependent, include routing and per-query setup, exclude common precomputed weights.  
*Sources:* [doi 10.1111/j.1467-8659.2012.03052.x](https://doi.org/10.1111/j.1467-8659.2012.03052.x), [doi 10.1145/3072959.3073694](https://doi.org/10.1145/3072959.3073694), [cs.dartmouth.edu/~wjarosz/publications/belcour18integrating.](https://cs.dartmouth.edu/~wjarosz/publications/belcour18integrating.html), [yusuketokuyoshi.com/papers/2025/A_Numerically_Stable_Impleme](https://yusuketokuyoshi.com/papers/2025/A_Numerically_Stable_Implementation_of_the_von_Mises-Fisher_Distribution_on_S2.pdf)  
*Related:* [frontier-weighted-disk](#frontier-weighted-disk)  
*Where:* [`mathdot/research/frontier-sg-cap`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-sg-cap), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-weighted-disk"></a>
**Radially weighted circular visibility (restricted CPU follow-up).** Share of an unevenly bright round lamp behind round blockers. Fast for one blocker only.  
*From its notes:* In a plane disk emitter, let radial weight w(t)=c0+c1t+c2t², t=x²+y², nonnegative on [0,1]. … Green field F=(-y,x)g(t), g=c0/2+c1t/4+c2t²/6 has curl w. … Worst analytic error ≤4.66e-6 vs discretized oracle. … Worker observed small-set speedup, but root alternating high-resolution repeated CPU timings show analytic faster only n1 and slower n4+; sum category medians weighted256 35.68ms vs weighted analytic95.28ms.  
*Related:* [frontier-disk-visibility](#frontier-disk-visibility), [frontier-sg-cap](#frontier-sg-cap)  
*Where:* [`mathdot/research/frontier-weighted-disk`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-weighted-disk), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="gln-nearest-pcf-pushforward"></a>
**GL_n proof-technique transfer: finite nearest-shadow texel pushforward.** Several shadow samples that land in one texel need one read, weighted.  
*From its notes:* Mathdot base # (source read only); independent from approximate cumulative PCF budget and native zero-contribution gates. … Degenerate K=0 native single center remains untouched. … Better radius-uniform fixed grid: if r+m.5 texel per axis, support spans at most 2×2 integer cells (four compares); if r+m1, at most3×3 (nine). … Naive per-pixel conditional shadow grouping regresses wave-branch proxy in mixed phase: 1.33× directional and1.41× omni, despite lane savings.  
*Sources:* [github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/Bernstein.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/IntegratedBernstein.lean)  
*Related:* [sss-positive-kernel-aggregation](speed.md#sss-positive-kernel-aggregation), [alpha8-single-cell-hardware-fixture](antialiasing.md#alpha8-single-cell-hardware-fixture)  
*Where:* [`mathdot/research/gln-nearest-pcf-pushforward`](https://github.com/kasherdata/Mathdot/tree/160e2f4a15f1f13b2aa82fd27ec75c71857115bd/mathdot/research/gln-nearest-pcf-pushforward), branch `review/grumbus-gln-nearest-pcf-pushforward`, commit 160e2f4a15, 2026-12-29

<a id="guarded-adaptive-visibility"></a>
**Guarded adaptive visibility (HOLD).** Shadow of a lamp made of many points: stop tracing once the unknown share is small. 12 to 58 % fewer rays in the model, slightly larger error.  
*From its notes:* No GPU timing or physical irradiance claim. … Let V be exactly known visible mass and U unknown mass. … This is probabilistic NOT a deterministic error bound: the result includes a real accepted error above tolerance. … Gated work proxy −58.26% vs fixed CP; −11.76% vs ungated, at slightly larger error and more rays.  
*Sources:* [doi 10.1214/20-AOS1991](https://doi.org/10.1214/20-AOS1991), [doi 10.1093/biomet/26.4.404](https://doi.org/10.1093/biomet/26.4.404), [doi 10.1145/1399504.1360632](https://doi.org/10.1145/1399504.1360632)  
*Where:* [`mathdot/research/guarded-adaptive-visibility`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/guarded-adaptive-visibility), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="joint-glass-shadow-sampling"></a>
**Joint finite-sun colored glass transmission and opaque visibility.** Colored glass and solid blockers in front of a wide sun must be sampled together, spread by tint. Visible quality chance; no speed claim.  
*From its notes:* Our authored geometry and conditional experiments are original, stratification/rearrangement themselves standard. … 1,800 motion probes across 9 actual frames: ordinary joint16 .0294925 vs tint .0123017 (58.3% lower), joint32 .0158217 vs tint .00840922. … Motion residual .0245460→.0148038 (39.7%). … Held-out 8 seeds ×250 different source/blocker/receiver probes: joint16 .0258942 vs tint .00899363 (65.3% lower); joint32 .0141224 vs tint .00630389.  
*Sources:* [math.utoronto.ca/almut/MAT1000/LL-1.pdf](https://www.math.utoronto.ca/almut/MAT1000/LL-1.pdf), [pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficienc](https://pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficiency)  
*Where:* [`mathdot/research/joint-glass-shadow-sampling`](https://github.com/kasherdata/Mathdot/tree/9174694ca7bc6135a81af957728e3f21d83f293c/mathdot/research/joint-glass-shadow-sampling), branch `review/grumbus-joint-glass-shadow-sampling`, commit 9174694ca7, 2026-12-30

<a id="shadow-planar-coverage-certificate"></a>
**Shadow-only exact planar coverage certificate (HOLD actual GPU).** Fewer triangles for flat parts in shadow maps with exactly the same cover.  
*From its notes:* Goal: remove redundant planar triangle setup/index/vertex work in regular shadow casting, without changing a visible mesh, color LOD, regular camera depth prepass, shadow receiver algorithm, light map, or material. … No PC/GPU/engine changes; no idea137, soft-shadow, or D3D12 work. … Even the already coarsest source LOD baseline, not full color mesh, shows 97.89% triangle and95.93% unique referenced position reduction for this specialized synthetic asset set.  
*Sources:* [meshoptimizer.org/](https://meshoptimizer.org/), [docs.vulkan.org/spec/latest/chapters/primsrast.html](https://docs.vulkan.org/spec/latest/chapters/primsrast.html), [graphics.stanford.edu/papers/silmap/](https://graphics.stanford.edu/papers/silmap/)  
*Where:* [`mathdot/research/shadow-planar-coverage-certificate`](https://github.com/kasherdata/Mathdot/tree/863a170b9d6f20536bf2b741147f8b4884261197/mathdot/research/shadow-planar-coverage-certificate), branch `review/shadow-planar-coverage-certificate`, commit 863a170b9d, 2026-12-29

<a id="spot-shadow-exact-partial-cache"></a>
**Exact spot-shadow atlas partial updates and static-depth cache admission (research only).** Update only the changed parts of a lamp's shadow map: with one moving object 7 % of the map and 13 % of the pixel work.  
*From its notes:* Current Mathdot main # fetched before publication. … Preserve atlas pad/guard depth pixels if relevant. … At 256D16 page32 crowded case, middle cost weighting: fixed full100%, pages79.6%, always static59.1%, myopic79.6%, online64.1% (40 static uses). … Across48 ×3 proxy regimes online always below full baseline (range12.2–97.6% of full by weighting), but often worse than best fixed candidate, so use real profile learning and conservative fallback rather than promise optimal selector.  
*Sources:* [cescg.org/wp-content/uploads/2025/04/Sakmary-Resolution-Matc](https://cescg.org/wp-content/uploads/2025/04/Sakmary-Resolution-Matched-Virtual-Shadow-Maps.pdf), [developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/cha](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-19-deferred-shading-tabula-rasa)  
*Where:* [`mathdot/research/spot-shadow-exact-partial-cache`](https://github.com/kasherdata/Mathdot/tree/22d45f8fa700798dd16b9bace83f953341fa04c2/mathdot/research/spot-shadow-exact-partial-cache), branch `review/spot-shadow-exact-partial-cache`, commit 22d45f8fa7, 2026-12-29

<a id="stained-glass-transmission"></a>
**Stained glass that colors the room: direct transmitted shadows and correlated penumbrae.** Colored light patches with soft edges from stained glass, exact for panes made of simple shapes.  
*From its notes:* Recommendation: visible quality feature first, specialized analytic path optional. … Ordinary colored/transmitted shadow mapping is already the main visual upgrade. … For each exact subrectangle integrate angle-dependent attenuation and Lambert with 2×2 positive Gauss–Legendre quadrature; compare 8×8 on same exact cells as stronger reference and independent uniformly sampled dense64²/128² source rays. … No theorem that 2×2 always reaches measured tiny error.  
*Sources:* [graphics.stanford.edu/papers/deepshadows/](https://graphics.stanford.edu/papers/deepshadows/), [research.nvidia.com/publication/2011-02_colored-stochastic-s](https://research.nvidia.com/publication/2011-02_colored-stochastic-shadow-maps)  
*Related:* [real-sun-stained-surface-fixture](materials.md#real-sun-stained-surface-fixture), [c/stained-glass-daylight](nature.md#c-stained-glass-daylight), [spectral-stained-glass-pairs](materials.md#spectral-stained-glass-pairs)  
*Where:* [`mathdot/research/stained-glass-transmission`](https://github.com/kasherdata/Mathdot/tree/cd228d69f97f006762f30198f6b45f14277817e9/mathdot/research/stained-glass-transmission), branch `review/grumbus-stained-glass-transmission`, commit cd228d69f9, 2026-12-30

### Failed (1)

<a id="analytic-tint-strata"></a>
**Analytic circular-cell tint strata for actual directional-light visibility.** Exact sampling of colored cells for the sun's disk; a reused list of ordinary directions is faster.  
*From its notes:* Improvement 79.7%/79.7%/75.1% at same actual visibility calls. … Precomputed direction ordinary is far cheaper, candidate approx2.4×/7.9×/10.1× slower in this CPU test. … Motion 9 frames with actual source+blocker movement and second pane appearing, 1,440 held-out probes vs16,384-ray actual reference: joint16 RMS .0294702→.0115280 (60.9% lower), joint32 .0158573→.00860182 (45.8% lower). … Motion frame increments residual RMS .0243191→.01152784 (52.6% lower), not perceptual threshold.  
*Sources:* [pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficienc](https://pbr-book.org/4ed/Monte_Carlo_Integration/Improving_Efficiency), [math.utoronto.ca/almut/MAT1000/LL-1.pdf](https://www.math.utoronto.ca/almut/MAT1000/LL-1.pdf)  
*Where:* [`mathdot/research/analytic-tint-strata`](https://github.com/kasherdata/Mathdot/tree/bf0928bed68dee278d9da7c788a0fc9d456e15a8/mathdot/research/analytic-tint-strata), branch `review/grumbus-analytic-tint-strata`, commit bf0928bed6, 2026-12-30

## Only for Godot

### Built (2)

<a id="c-spot-softness"></a>
**Perspective-correct spot lamp softness (brief 141).** Spot lamp shadow softness ignores perspective; corrected behind a switch.  
*From its notes:* Enable rendering/lights_and_shadows/positional_shadow/correct_spot_softness (off by default) and restart. … Both RD Forward+ and Mobile use the shared spot-light shader and compile its alternative branch when this setting is true. … No-size spots, omni, area and directional lights keep their existing code. … Near=far shadow projections are invalid and keep the legacy branch rather than introducing a new projection policy.  
*Where:* [`mathdot/checks/spot-softness`](https://github.com/kasherdata/Mathdot/tree/2d4f6489292e3340fac122def9e9c9533d5d5122/mathdot/checks/spot-softness), branch `review/picture-quality-136-138-141`, commit 2d4f648929, 2026-12-27

<a id="directional-pcf-zero-weight-pruning"></a>
**Directional PCF zero-weight shadow sampling elimination (review candidate).** Don't read the second sun shadow map when its weight is zero. Same picture; on by default since it was timed.  
*From its notes:* Goal: avoid GPU comparison-texture reads that are provably unused, while retaining the exact existing PCF filter and directional shadow quality. … Distinct from previous soft-shadow quality experiments (#137); this is a zero-weight arithmetic/control-flow audit, not a new shadow kernel. … Actual shader uses reversed smoothstep edge order, GLSL spec defines results as undefined for edge0=edge1. … At actual160 FPS (~6.25ms), measure directional shadow/light pass and real frame.  
*Sources:* [gpuopen.com/learn/rdna-performance-guide/](https://gpuopen.com/learn/rdna-performance-guide/)  
*Related:* [decal-zero-weight-companion-samples](speed.md#decal-zero-weight-companion-samples)  
*Where:* [`mathdot/research/directional-pcf-zero-weight-pruning`](https://github.com/kasherdata/Mathdot/tree/c28f83cbc96d046190525aa3b0b12523b54b6e23/mathdot/research/directional-pcf-zero-weight-pruning), branch `review/directional-pcf-zero-weight-pruning`, commit c28f83cbc9, 2026-12-29

### Ran on a graphics card (2)

<a id="spot-blocker-search-bound"></a>
**Follow-up to #141: bounded blocker search.** Soft spot light shadows: smaller search for blockers. Real Vulkan tests show no steady win.  
*From its notes:* Current opt-in candidate is not a consistent winner (see actual Vulkan results). … Source concept: Fernando, Percentage-Closer Soft Shadows (SIGGRAPH 2005), average blocker depth assumes approximately parallel planes, not a complete solution to multilayer area visibility. … Near single half-plane base→wide RMS .081304→.018583, adjacent-step error .03791→.01916, false fully lit610→0; middle/far identical .011595/.004250. … Relevance-only proposal fails close contact .704921.  
*Sources:* [download.nvidia.com/developer/presentations/2005/SIGGRAPH/PC](https://download.nvidia.com/developer/presentations/2005/SIGGRAPH/PCSS.pdf)  
*Where:* [`mathdot/research/spot-blocker-search-bound`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/spot-blocker-search-bound), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="spot-softness-vulkan"></a>
**Perspective spotlight softness (#141) — actual Radeon GPU gate.** Softer spot light shadows measured on a Radeon card: better in part, one edge still about a quarter too narrow, and slower.  
*From its notes:* No new engine code in the default branch. … This isolated build tests the existing optional reviewed change, not soft sun #137. … B2 remains 27% too narrow: search radius s is smaller than the final filtering radius 3s, causing truncated lit-side penumbra; measured 10% crossing -1.038, 90% +.4624 versus symmetric ±1.0306. … Positive S=.5 B4 .221→.301ms, B6 .223→.269ms.  
*Where:* [`mathdot/research/spot-softness-vulkan`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/spot-softness-vulkan), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (2)

<a id="omni-projector-relative-gradient"></a>
**Omni projector gradients in relative dual-paraboloid coordinates.** Pictures thrown by a round lamp use inexact texture slopes near the seam; a more stable formula.  
*From its notes:* Fake gradient itself ≤.5 texel per component for zero delta, so LOD0 generally unaffected. … Coherent receiver grid 15×96×72=103,680 samples, actual adjacent represented position differences, local ray z=.2,1,5, tilted camera transform, camera scales0,10,100,1000,10000; synthetic 512² texture sine/checker mip pyramid, bilinear/trilinear scalar sampling with idealized LOD, same fixed reference center for all. … Camera≤100 source max RMS1.83e−5, already excellent.  
*Where:* [`mathdot/research/omni-projector-relative-gradient`](https://github.com/kasherdata/Mathdot/tree/7e39aacc730b68dee256e18bc45cf3bf82555be1/mathdot/research/omni-projector-relative-gradient), branch `review/grumbus-omni-projector-relative-gradient`, commit 7e39aacc73, 2026-12-29

<a id="spotlight-angular-precision"></a>
**Spotlight angular precision: stable narrow cones and compensated raw-vector geometry.** Very narrow spot lights lose accuracy at the cone edge; a stable way to compute the angle.  
*From its notes:* Half factor then multiplies radial attenuation. … Preserve radial factor, angular floor and exponent, shadows, projector, negative colors, BRDF, other direction uses. … Still loses tiny angle when dot or CPU cosine rounds to1. … Given a validated relative bound ε1, interval ρ∈[ρ̂/(1+ε),ρ̂/(1−ε)] with outward rounding, clamp and use monotonic F to bound attenuation; if lower≥1, exact zero outside, if interval overlaps threshold use quality tolerance or fallback.  
*Sources:* [personales.unican.es/segurajj/numsoft12/abstractmuller.pdf](https://personales.unican.es/segurajj/numsoft12/abstractmuller.pdf), [leanprover-community.github.io/mathlib4_docs/Batteries/Data/](https://leanprover-community.github.io/mathlib4_docs/Batteries/Data/Float/ErrorFree.html)  
*Where:* [`mathdot/research/spotlight-angular-precision`](https://github.com/kasherdata/Mathdot/tree/99f1a8493d1e774f2a468894e4bcd26d3ef399de/mathdot/research/spotlight-angular-precision), branch `review/grumbus-spotlight-angular-precision`, commit 99f1a8493d, 2026-12-29

### Right but tiny (1)

<a id="omni-pcf-exact-chart-crossing"></a>
**Exact dual-paraboloid chart crossing for omni PCF shadow taps.** Lamp shadow samples across the seam of the two half maps land slightly wrong. The exact place changes the picture hardly at all.  
*From its notes:* Practical visible quality candidate in some strong point-light blur cases, not a universal shadow improvement. … Independent source-based analytic derivation and compiled CPU shadow-filter model; direct Vulkan acceptance needed. … Compare raw shadow-factor MAE/RMSE and frame-to-frame difference error against this analytic reference. … Strong blur temporal-delta MAE improves11.63%/9.59%/7.98% in those settings.  
*Sources:* [doi 10.1111/cgf.13850](https://doi.org/10.1111/cgf.13850), [diglib.eg.org/items/9dc45d57-0c1c-4926-a482-8cd540d47dc8](https://diglib.eg.org/items/9dc45d57-0c1c-4926-a482-8cd540d47dc8)  
*Where:* [`mathdot/research/omni-pcf-exact-chart-crossing`](https://github.com/kasherdata/Mathdot/tree/b9277e3607fa891d0187a47ad3c19c4f84ad51df/mathdot/research/omni-pcf-exact-chart-crossing), branch `review/omni-pcf-exact-chart-crossing`, commit b9277e3607, 2026-12-29
