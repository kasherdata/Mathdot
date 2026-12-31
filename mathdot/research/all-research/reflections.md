# Reflections, glass and gems

44 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### On a branch (2)

<a id="c-traced-reflections"></a>
**Traced reflections: pictures and tests.** Glossy reflections by tracing screen, voxels and sky with a denoiser, for things outside the screen too. From published talks.  
*From its notes:* How it works: research/traced-reflections. … move=0.03 moves the camera by 3 cm per frame, sdfgi=0 leaves only the screen, cell=0.2 makes the voxels coarser, RES=1280x720 in front sets the size. traced-half sends a quarter of the rays. … SDFGI's occlusion is off here, because the software driver used for these pictures doesn't support its texture format (4 bits per channel). … Matte places (yard and hall of the look test, preset reflections): no difference worth the cost.  
*Where:* [`mathdot/checks/traced-reflections`](https://github.com/kasherdata/Mathdot/tree/815ca6a9976520051efcd0754a53a0675ca0a05a/mathdot/checks/traced-reflections), branch `review/claude-cloud-reflections`, commit 815ca6a997, 2026-12-30

<a id="traced-reflections"></a>
**Traced reflections: how they work and where the ideas come from.** Cloud Claude: traced reflections beside screen reflections, checked against a path tracer. Seen on the graphics card later as a visible gain at a cost.  
*From its notes:* Looks are checked against a path tracer, speed isn't measured. … Godot's screen-space reflections only know what is on the screen, and stop at roughness 0.7. … So a polished floor loses the windows and lamps that the camera doesn't show, and a floor that is only a little rough gets a smear. … So the old pixel is looked up twice, once for the floor and once for the mirror image, and the better fit wins.  
*Sources:* [ea.com/frostbite/news/stochastic-screen-space-reflections](https://www.ea.com/frostbite/news/stochastic-screen-space-reflections), [advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-L](https://advances.realtimerendering.com/s2022/SIGGRAPH2022-Advances-Lumen-Wright%20et%20al.pdf), [iryoku.com/next-generation-post-processing-in-call-of-duty-a](https://www.iryoku.com/next-generation-post-processing-in-call-of-duty-advanced-warfare/), [gpuopen.com/manuals/fidelityfx_sdk/techniques/stochastic-scr](https://gpuopen.com/manuals/fidelityfx_sdk/techniques/stochastic-screen-space-reflections/)  
*Where:* [`mathdot/research/traced-reflections`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/research/traced-reflections), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

### Works on paper (25)

<a id="authored-angular-critical-fresnel"></a>
**Authored angular critical Fresnel integration (research only).** Average glass reflection over a cone right across the total-reflection angle, by splitting there. Three times fewer operations than an adaptive method.  
*From its notes:* Promising optional smooth, lossless dielectric interface angular averaging in explicitly authored optical work. … GCC14.2 -O3 -std=c++17 -fno-fast-math -ffp-contract=off. … Hybrid 70,696 nodes vs adaptive ν196,956 (2.79x fewer), adaptive z185,532 (2.62x fewer); direct adaptive1,789,524, often cap reached because difficult endpoint; not sole comparator. … Timings 10 repeated dataset evaluations on cloud: hybrid8.46ms, ν-adaptive24.12ms, z-adaptive19.44ms, direct adaptive254.57ms.  
*Sources:* [pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_T](https://www.pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission), [asidi.cswp.cs.technion.ac.il/wp-content/uploads/sites/142/20](https://asidi.cswp.cs.technion.ac.il/wp-content/uploads/sites/142/2023/03/P103_Math.Comp_.Gauss-Legendre.pdf)  
*Where:* [`mathdot/research/authored-angular-critical-fresnel`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/authored-angular-critical-fresnel), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="authored-slab-internal-reflection"></a>
**Authored dielectric slab: shifted internal reflection/transmission.** Light that bounces inside a glass slab shifts the picture behind it; grouped by texel cells. Optional.  
*From its notes:* Explicit opt-in authored slab and periodic fixed-LOD background texture, cloud CPU proof of concept. … Not a general screen refraction replacement, no actual GPU/PC or engine/default edits. … At TIR from higher-index exterior into lower-index slab, no interior path; external R=1. … Sample savings against shared-polarization baseline, selecting smaller of counts without charging plan creation: ordinary19.2%, grazing33.5%, thin80.3%, thick5.4%, axial32.8%.  
*Sources:* [doi 10.1016/S0030401897001387](https://doi.org/10.1016/S0030401897001387), [nano-optics.ac.nz/planar/articles/fresnel.html](https://nano-optics.ac.nz/planar/articles/fresnel.html), [dlmf.nist.gov/18.22#T1](https://dlmf.nist.gov/18.22#T1), [dlmf.nist.gov/3.5](https://dlmf.nist.gov/3.5)  
*Where:* [`mathdot/research/authored-slab-internal-reflection`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/authored-slab-internal-reflection), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="closeup-gem-dynamic-exit-native"></a>
**Close-up faceted gem — four-read authored directional material.** Close-up faceted gem from a small precomputed texture with four reads per pixel; the two largest exits carry 95 % of the light. For close-ups only.  
*From its notes:* PASS narrow CPU aesthetic gate, REVIEW native device only. … Keep ordinary glossy for normal gameplay, arbitrary view, different cut, local backing/lights, and unsupported lighting. … Cloud headless native only; earlier cloud display socket failure not worked around. … Two largest true exits carry mean94.996% of internal entry throughput; mean finite64 unclosed incident energy .00720.  
*Where:* [`mathdot/research/closeup-gem-dynamic-exit-native`](https://github.com/kasherdata/Mathdot/tree/f9186761441b38e456e2ec4cd5a76b2523fa7bb9/mathdot/research/closeup-gem-dynamic-exit-native), branch `review/closeup-gem-dynamic-exit-native`, commit f918676144, 2026-12-30

<a id="closeup-gem-static-art-baseline"></a>
**Fixed inspection-view gemstone texture — specialist authored art.** A baked picture of the gem's inside for one fixed view, as a cheap baseline.  
*From its notes:* Measured CPU image witness, no native GPU or engine integration. … One original convex clear gemstone (IOR 2.42, 66 planes), fixed original synthetic gold mount and lighting. … Lower 128/64 maps average linear HDR before encoding. … Exact payloads are RGB PNG (NOT an sRGB color texture); interpret UNORM using linear_rgb=12sample.rgb², encoded bilinear interpolation (not linear-light exact).  
*Where:* [`mathdot/research/closeup-gem-static-art-baseline`](https://github.com/kasherdata/Mathdot/tree/8c61810ffd0189ffd9c7ae712062ab1f3a5ed031/mathdot/research/closeup-gem-static-art-baseline), branch `review/closeup-gem-static-art-baseline`, commit 8c61810ffd, 2026-12-30

<a id="convex-spectral-route-transport"></a>
**Real-time spectral transport for authored convex glass/gems: shared facet routes and exact spectral route boundaries.** Glass and gems with true colors: trace one wavelength, reuse its path for the others while they hit the same faces. 35 % of the work, no errors in 57,831 hits.  
*From its notes:* Promising adjustable-quality specialist for real-time convincing glass/gems; … Full candidate visits1,419,197 + explicit two endpoint face-guard comparisons505,444 =47.74% of 4,031,764 baseline; whole-band accepted routing ~65.02%. … Total scans617,183 + neighbor plane tests201,347 + candidate plane attempts57,831 =876,361 /2,479,072 baseline (35.35%). … For 50–98-face gem cases visits 18.5–38.5%, slab84.7–84.9%, prism96.4–97.8%: choose direct-simple path in small cases.  
*Sources:* [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_dispersion/README.md), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md), [github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/DispersionTest), [pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_T](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission) and 2 more in the notes  
*Where:* [`mathdot/research/convex-spectral-route-transport`](https://github.com/kasherdata/Mathdot/tree/c8b7612cdad8632ad2e6d250209879b433fe6443/mathdot/research/convex-spectral-route-transport), branch `review/convex-spectral-route-transport`, commit c8b7612cda, 2026-12-29

<a id="environment-refraction-layered-trace"></a>
**Environment refraction: physically directed rays, guarded plane intersections and selective second opaque layer.** Refraction that bends the ray properly and traces it on the screen, with a second layer where the background is hidden.  
*From its notes:* REVIEW an optional Snell + established screen-space DDA water/material path, and bounded second-layer quality option where hidden background is important. … HOLD adding full-frame planar tile metadata just for refraction. … At full1080p 4×4 tiles129,600, minmax RG32F ~1.04MB; … 3 plane coefficients+2 depth extrema+32-bit ID ≈3.11MB, plus potential per-pixel ID8.29MB, larger reads per tile may erase reduced raw depth lookups.  
*Sources:* [jcgt.org/published/0003/04/04/](https://jcgt.org/published/0003/04/04/), [research.nvidia.com/sites/default/files/pubs/2015-08_An-Adap](https://research.nvidia.com/sites/default/files/pubs/2015-08_An-Adaptive-Acceleration/AcceleratedSSRT_HPG15.pdf)  
*Where:* [`mathdot/research/environment-refraction-layered-trace`](https://github.com/kasherdata/Mathdot/tree/196f79cf01ad45bffcfa5434bb10c3720c880f7d/mathdot/research/environment-refraction-layered-trace), branch `review/environment-refraction-layered-trace`, commit 196f79cf01, 2026-12-29

<a id="faceted-caustic-direction-cache"></a>
**Real-changing-direction cache for virtual faceted crystal caustics.** Light patterns of a crystal, reused for nearby light directions within a strict bound. No general speedup.  
*From its notes:* The 9×12 golden-angle disk rule is not nested with 8 or16, so greater sample count does not guarantee monotone RMS. … Maximum accepted continuous bound 3.44% and3.80%. … Mean residual between consecutive frame changes relative to norm of true live change 3.86%/4.00%; not an actual temporal perception metric; no claim mathematically invisible anchor switch. … Payload: five-anchor 3-layer cropped bank 334,536 bytes modeled RGB32F payload (~.335MB);  
*Where:* [`mathdot/research/faceted-caustic-direction-cache`](https://github.com/kasherdata/Mathdot/tree/379594701d5a2f70c897571e0ba7723272538b6c/mathdot/research/faceted-caustic-direction-cache), branch `review/grumbus-faceted-caustic-direction-cache`, commit 379594701d, 2026-12-30

<a id="faceted-gemstone-optical-paths"></a>
**Faceted virtual gemstone optical paths — research only.** Trace the inside of a gem and spend bounces only on rays that still carry light. Convincing, but far too costly for play.  
*From its notes:* Decision: compelling visible real internal-direction transport vs ordinary material approximations; bounded selective path allocation is substantially better than an equal-work fixed hit limit in these authored scenes. … HOLD runtime integration: very high absolute work, unresolved rays, no shader or GPU, no hardware timing. … Adaptive mean bound .0110234, maximum4.38446 from unresolved rays. … Lower IOR oblique: true12 .03035, true48 .00713; adaptive .000384,2.925M vs8.267M (−64.6%).  
*Where:* [`mathdot/research/faceted-gemstone-optical-paths`](https://github.com/kasherdata/Mathdot/tree/94bb5a8c8160d73ffba0482666b2709b686202b8/mathdot/research/faceted-gemstone-optical-paths), branch `review/faceted-gemstone-optical-paths`, commit 94bb5a8c81, 2026-12-30

<a id="faceted-spectral-caustic"></a>
**Faceted virtual crystal spectral receiver caustics.** Colored light patterns below a crystal, by projecting each facet's beam and measuring exact overlaps with pixels. Keeps energy.  
*From its notes:* At fixed wavelength and solar direction, each Snell interface is planar with constant outward direction. … Entrance aperture coordinates q map to the exit and floor via affine F(q)=b+Aq. … 9-band exact footprint has captured = transmitted − blocked within displayed precision; ordinary 4×4 coverage overshoots by .000231 (with blocker). … 9×16×3 polygons per frame before clipping, vs 101×96×3 reference; not a measured GPU cost.  
*Sources:* [cie.co.at/datatable/cie-1931-colour-matching-functions-2-deg](https://cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer), [pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_T](https://pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)  
*Where:* [`mathdot/research/faceted-spectral-caustic`](https://github.com/kasherdata/Mathdot/tree/a25afb2f6897b45f92b915fa64d3e2aee7f1cbe3/mathdot/research/faceted-spectral-caustic), branch `review/grumbus-faceted-spectral-caustic`, commit a25afb2f68, 2026-12-30

<a id="frosted-surface-positive-footprint"></a>
**Authored frosted dielectric footprint — optional material research.** Frosted glass from a small table with weights that stay positive, for a flat picture behind the glass.  
*From its notes:* Decision: worthwhile conditional authored-plane effect and reusable optical lookup, not a generic screen-space refraction replacement. … No rough backside or interreflection claims. … At 16 taps R2.5 visual synthetic authored architectural grid: 9.80% relative RGB error vs 31.50% optimized covariance Gaussian16. … In 5 coverage mixes and 64 heldout phases, mean alpha error .91–3.70%, mean perceptual roughness squared 1.63–5.67%, explicit same 16-tap frost plus clear exact .243–2.381%.  
*Sources:* [cs.cornell.edu/~srm/publications/EGSR07-btdf.html](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.html), [pubmed.ncbi.nlm.nih.gov/22144527/](https://pubmed.ncbi.nlm.nih.gov/22144527/), [pubmed.ncbi.nlm.nih.gov/18641764/](https://pubmed.ncbi.nlm.nih.gov/18641764/)  
*Where:* [`mathdot/research/frosted-surface-positive-footprint`](https://github.com/kasherdata/Mathdot/tree/250c4eb82158a684f8e28827b7e341462beea5be/mathdot/research/frosted-surface-positive-footprint), branch `review/frosted-surface-positive-footprint`, commit 250c4eb821, 2026-12-30

<a id="gameplay-gem-dynamic-exit-metadata"></a>
**Two baked optical exit directions: fixed close-up specialist.** Store the two strongest exit directions of a gem per view, so lighting may change. Close-up with a fixed camera only.  
*From its notes:* Original cheap live internal exit and fixed-color arbitrary-view atlas were HOLD for ordinary 1–5px gameplay. … Here a single exact authored orthographic camera anchor, fixed cut/IOR and reusable directional transfer instead of static baked radiance. … 256 changed, .5° changed 256 four literal 256×256 panels: ordinary artist-fit / fixed-color stale / dynamic metadata / actual reference. … Exact authored camera mode only recommended default; no inference based on image RMS alone.  
*Related:* [gameplay-gemstone-direction-atlas](#gameplay-gemstone-direction-atlas)  
*Where:* [`mathdot/research/gameplay-gem-dynamic-exit-metadata`](https://github.com/kasherdata/Mathdot/tree/29a87a4998b0586bb652d460c6cf37105b760887/mathdot/research/gameplay-gem-dynamic-exit-metadata), branch `review/gameplay-gem-dynamic-exit-metadata`, commit 29a87a4998, 2026-12-30

<a id="gameplay-gemstone-direction-atlas"></a>
**Cheap direction-baked gemstone: plausible sparkle for fixed-light close-up, HOLD gameplay.** Gem pictures baked for 24 view directions, at most four reads. Good for close-ups with fixed light, not for play.  
*From its notes:* Same high-IOR 2.42 66-plane cut from exact prior gameplay study (#). … Known authored environment, not arbitrary real material. … Raw 2464² RGBA16F = 786,432 bytes (~768KiB) per cut, excluding mipmaps or atlas gaps. … At verified actual 1–5px game jewelry, this visible advantage largely disappears; not worth general new material cost.  
*Related:* [gameplay-gem-dynamic-exit-metadata](#gameplay-gem-dynamic-exit-metadata)  
*Where:* [`mathdot/research/gameplay-gemstone-direction-atlas`](https://github.com/kasherdata/Mathdot/tree/3abc0fe4738f6a3b8a5bc15082dc1ee162ea776a/mathdot/research/gameplay-gemstone-direction-atlas), branch `review/gameplay-gemstone-direction-atlas`, commit 3abc0fe473, 2026-12-30

<a id="gln-ggx-authored-cap"></a>
**Authored sun-cap reflection integration through a reciprocal GGX chart.** Exact reflection of a round sun by a rough surface, to replace noisy sampling of the bright spot in sky mipmaps.  
*From its notes:* A narrow bright sun or authored distant emitter can fall between reflection prefilter samples or disappear in coarse source texels. … This work transforms the split-sum GGX convolution into a bounded one-dimensional integral for an explicitly known spherical constant cap. … For procedural replacement in isolated disjoint known cap, choose constant residual C≈sun color−background; if ignored background variation bounded by δ across cap, extra error ≤δ M per channel.  
*Sources:* [cs.cornell.edu/~srm/publications/EGSR07-btdf.pdf](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.pdf)  
*Where:* [`mathdot/research/gln-ggx-authored-cap`](https://github.com/kasherdata/Mathdot/tree/8d191937c1fdd0f69e0b3484c1326cb835c212d2/mathdot/research/gln-ggx-authored-cap), branch `review/gln-ggx-authored-cap`, commit 8d191937c1, 2026-12-29

<a id="glossy-sample-space-residual"></a>
**Glossy two-bounce sample-space residual cache.** Reuse old light of a glossy two-bounce path only as a guess to subtract, so stale data adds noise but no error.  
*From its notes:* An optional variance-reduction tier for coherent, glossy reflections in a real ray-path backend. … Split U1 and U2 into two uniform square grids (b1×b1, b2×b2). … Storage examples (not including addressing/alignment/mean/metadata and GPU packing): row-only b1=16, 256 RGB16F elements=1,536 bytes/anchor; rank2 b1=16,b2=8 additive 320×RGB16F plus 2×320×RGB16F=5,760 bytes plus bias, means and access metadata; full 16,384×RGB16F=98,304 bytes.  
*Sources:* [arXiv 2005.07547](https://arxiv.org/abs/2005.07547), [jcgt.org/published/0007/04/01/](https://jcgt.org/published/0007/04/01/), [pubmed.ncbi.nlm.nih.gov/16144252/](https://pubmed.ncbi.nlm.nih.gov/16144252/), [link.springer.com/chapter/10.1007/978-1-4842-4427-2_32](https://link.springer.com/chapter/10.1007/978-1-4842-4427-2_32) and 6 more in the notes  
*Where:* [`mathdot/research/glossy-sample-space-residual`](https://github.com/kasherdata/Mathdot/tree/2a549161054afa39aa8402b1ba35751afa691f37/mathdot/research/glossy-sample-space-residual), branch `review/glossy-sample-space-residual`, commit 2a54916105, 2026-12-29

<a id="nested-dielectric-ghost-transfer"></a>
**Nested dielectric ghost transfer — research candidate, not engine patch.** Multiple reflections between parallel glass plates in closed form. Good for layered glass, not for general shapes.  
*From its notes:* Existing screen refraction in scene/resources/material.cpp:1791–1826 is a different single screen-space path. … This proposal is for optional authored ideal dielectric transmission, not a change to WATER, RT-REFLECTIONS, GI-FINAL-GATHER or any active production work. … Fresnel split error ≤1.12e-16, throughput accounting ≤3.78e-15. … Fourth derivative error ≤ W sup/f''''//24 (m4-m3²/v-v²), or single-node second derivative when variance tiny.  
*Sources:* [escholarship.org/content/qt9h83s3m0/qt9h83s3m0_noSplash_693f](https://escholarship.org/content/qt9h83s3m0/qt9h83s3m0_noSplash_693fb7df0433335e068723e435d6a371.pdf), [help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/ac-standard-surface/ac-transmission/arnold_user_guide_ac_transmission_ac_nested_dielectrics_html.html), [pbr-book.org/3ed-2018/Introduction/Photorealistic_Rendering_](https://www.pbr-book.org/3ed-2018/Introduction/Photorealistic_Rendering_and_the_Ray-Tracing_Algorithm), [mitsuba-renderer.org/~wenzel/papers/layered.pdf](https://www.mitsuba-renderer.org/~wenzel/papers/layered.pdf)  
*Where:* [`mathdot/research/nested-dielectric-ghost-transfer`](https://github.com/kasherdata/Mathdot/tree/5702a95bae6d78b5d37550120808cdc854a1e596/mathdot/research/nested-dielectric-ghost-transfer), branch `review/grumbus-nested-dielectric-ghost-transfer`, commit 5702a95bae, 2026-12-29

<a id="periodic-prism-polarization"></a>
**Periodic polarized rectangular-prism paths (HOLD, narrow offline specialist).** Exact light paths with polarization in one special prism.  
*From its notes:* Follows the prior rectangular-prism-fold study (review #) which refused nonplanar partial side reflection. … The present experiment addresses one precisely authored periodic subdomain without generalizing to arbitrary rays or gemstones. … Scalar averaged Fresnel powers underestimated coefficient 5.189e-4 as 7.7166e-5 (85.13% relative); another 1.037e-8 case underestimated 98.96%. … Group same-axis counts together and ignore actual ordering: 2.9387e-6 became 2.8103e-5 (856% over).  
*Sources:* [pubmed.ncbi.nlm.nih.gov/21691348/](https://pubmed.ncbi.nlm.nih.gov/21691348/), [degruyterbrill.com/document/doi/10.1515/aot-2011-0002/html](https://www.degruyterbrill.com/document/doi/10.1515/aot-2011-0002/html)  
*Related:* [weighted-hair-transmission](characters.md#weighted-hair-transmission), [two-interface-polarization](#two-interface-polarization)  
*Where:* [`mathdot/research/periodic-prism-polarization`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/periodic-prism-polarization), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="planar-mirror-guarded-keyframe"></a>
**Authored planar mirrors: exact virtual view, cropped render and bounded keyframe reprojection.** Flat mirrors: draw only the visible part of the mirrored view, and reuse it between frames for parts that provably didn't change.  
*From its notes:* REVIEW optional true cropped planar reflection first; guarded full-resolution keyframe reuse is a specialist quality-at-cost candidate for certified static diffuse/emissive surfaces. … HOLD separate static-only cache and generic full-frame tile reuse. … No claim to invent planar reflection, screen reprojection or oblique projection. … New far plane can include points outside old far (474 explicit 10%-far controls) so preserve separate far cull/clip when necessary.  
*Sources:* [docs.godotengine.org/en/stable/tutorials/rendering/viewports](https://docs.godotengine.org/en/stable/tutorials/rendering/viewports.html), [docs.godotengine.org/en/latest/classes/class_camera3d.html](https://docs.godotengine.org/en/latest/classes/class_camera3d.html), [docs.godotengine.org/en/stable/tutorials/3d/environment_and_](https://docs.godotengine.org/en/stable/tutorials/3d/environment_and_post_processing.html), [docs.godotengine.org/en/latest/tutorials/3d/global_illuminat](https://docs.godotengine.org/en/latest/tutorials/3d/global_illumination/reflection_probes.html) and 3 more in the notes  
*Related:* [guarded-frame-interpolation](speed.md#guarded-frame-interpolation)  
*Where:* [`mathdot/research/planar-mirror-guarded-keyframe`](https://github.com/kasherdata/Mathdot/tree/fff0c796cc7fa4ccedb02ee2b298923695ab60c8/mathdot/research/planar-mirror-guarded-keyframe), branch `review/planar-mirror-guarded-keyframe`, commit fff0c796cc, 2026-12-29

<a id="polarized-skylight-dielectric"></a>
**Guarded polarized skylight reflection on smooth dielectrics (HOLD).** Polarized sky changes how bright reflections on water or glass are; a formula with a safety check.  
*From its notes:* Measurement of the reflection–polarization pattern of the flat water surface under a clear sky at sunset (2001) measures full-sky and reflected polarization patterns; … Liu & Voss, Polarized radiance distribution measurement of skylight II (1997) measures I,Q,U, neutral lines and wavelength dependence. … Gate for unpolarized no-op: B=f P /Rs-Rp//2; if B=.001, orientation correction can be dropped with absolute normalized incident-energy error =.001.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/24514848/](https://pubmed.ncbi.nlm.nih.gov/24514848/), [sciencedirect.com/science/article/pii/S0034425700001966](https://www.sciencedirect.com/science/article/pii/S0034425700001966), [pubmed.ncbi.nlm.nih.gov/18264425/](https://pubmed.ncbi.nlm.nih.gov/18264425/)  
*Related:* [thin-film-phase-footprint](materials.md#thin-film-phase-footprint)  
*Where:* [`mathdot/research/polarized-skylight-dielectric`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/polarized-skylight-dielectric), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="proof-confocal-reflection-pruning"></a>
**Public AI math intake 147 / 139 / 350 / 334 — analytic specular ellipse pruning.** Rays in an elliptic mirror room: skip targets that can't be reached.  
*From its notes:* Bounded strictly convex planar smooth boundary with positive curvature; continuous collar of individually smooth closed convex caustics implies ellipse. … The definition states tangency preserves under ideal specular reflection. … Circular control avoids 2,500,544 (43.6%) across the whole set. … Zero observed false rejects; at aspect12 mixed/rim circular control excluded nothing while ellipse excludes 50.7%/48.8% of segment tests.  
*Sources:* [github.com/openai/math/blob/main/preprints/Rigidity-of-Smoot](https://github.com/openai/math/blob/main/preprints/Rigidity-of-Smooth-Billiards-with-a-Continuous-Caustic-Collar-September-24-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Subpolynomial-que](https://github.com/openai/math/blob/main/preprints/Subpolynomial-query-complexity-for-well-conditioned-log-concave-sampling-September-26-2026/article.pdf), [github.com/openai/math/blob/main/preprints/Sharp-nodal-lengt](https://github.com/openai/math/blob/main/preprints/Sharp-nodal-length-on-smooth-surfaces-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/A-Smooth-Metric-w](https://github.com/openai/math/blob/main/preprints/A-Smooth-Metric-with-No-Local-Isometric-Immersion-into-Three-Space-September-24-2026/paper.pdf)  
*Where:* [`mathdot/research/proof-confocal-reflection-pruning`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/proof-confocal-reflection-pruning), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="rectangular-prism-reflection-fold"></a>
**Guarded folded paths for specular internal reflection in straight dielectric prisms (HOLD).** Reflections inside a straight glass bar by unfolding it into mirrored copies.  
*From its notes:* 5 explicitly unfolds rectangular optical mixing rods into repeated mirror images. … Analytical light-ray tracing in two-dimensional objects for light-extraction problems in light-emitting diodes (Applied Optics 47, 2008) studies multiple reflections in planar polygons and parallels. … Partial leakage counterexample: after five planar side bounces with eta=1.2699, correct first-end power 2.4987e-5; naive scalar-mean Fresnel repeated product 3.5868e-6 (85.65% relative underestimate).  
*Sources:* [degruyterbrill.com/document/doi/10.1515/aot-2011-0002/html](https://www.degruyterbrill.com/document/doi/10.1515/aot-2011-0002/html), [pubmed.ncbi.nlm.nih.gov/18157281/](https://pubmed.ncbi.nlm.nih.gov/18157281/)  
*Where:* [`mathdot/research/rectangular-prism-reflection-fold`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/rectangular-prism-reflection-fold), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="reflected-metal-caustic-apertures"></a>
**Gold ornaments that cast their own reflected light patterns.** A polished gold ring throws a ring of warm light on the wall. Attractive offline pictures; not for general live use.  
*From its notes:* Quality-first result: actual reflected caustics from a physically authored polished curved annular gold reflector make a distinctive ring of warm light on a matte wall, rather than simply a reflection in the gold. … HOLD general runtime and arbitrary rough optics. … Final receiver atlas 384×256 pitch .015625m, x≥−3.2, y≥0 extends far enough to contain all forward-reflected power in all three poses; earlier narrower atlas discarded ~11% in moved pose and was intentionally rerun.  
*Sources:* [pbr-book.org/3ed-2018/Reflection_Models/Specular_Reflection_](https://pbr-book.org/3ed-2018/Reflection_Models/Specular_Reflection_and_Transmission), [pbr-book.org/3ed-2018/Light_Transport_III_Bidirectional_Meth](https://www.pbr-book.org/3ed-2018/Light_Transport_III_Bidirectional_Methods/Stochastic_Progressive_Photon_Mapping), [cs.jhu.edu/~misha/ReadingSeminar/Papers/McGuire09.pdf](https://www.cs.jhu.edu/~misha/ReadingSeminar/Papers/McGuire09.pdf), [pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/The_Li](https://www.pbr-book.org/4ed/Light_Transport_I_Surface_Reflection/The_Light_Transport_Equation)  
*Where:* [`mathdot/research/reflected-metal-caustic-apertures`](https://github.com/kasherdata/Mathdot/tree/a16f9766785e976bccaa17e97a14b43b783b1692/mathdot/research/reflected-metal-caustic-apertures), branch `review/grumbus-reflected-metal-caustic-apertures`, commit a16f976678, 2026-12-30

<a id="reflection-probe-face-radiance-cache"></a>
**Reflection probe face/radiance caching and coherent update budgets.** Reflection probes: redraw only sides that changed and spread the work. Counted, not timed.  
*From its notes:* This independent proposal uses the existing six-view cubemap representation, not another engine's implementation. … For ALWAYS all steps run each visible update; … The capture may still perform bookkeeping for other visible probes; preserve scheduling even when avoiding a draw. … For enclosing sphere radius r and distance dr use 2πq²/(1+sqrt(1-q²)), q=r/d; sum is heuristic.  
*Where:* [`mathdot/research/reflection-probe-face-radiance-cache`](https://github.com/kasherdata/Mathdot/tree/33d189cfd8d0df199187a3638a53ff979fda3c2b/mathdot/research/reflection-probe-face-radiance-cache), branch `review/reflection-probe-face-radiance-cache`, commit 33d189cfd8, 2026-12-29

<a id="spectral-dispersion-edge-integration"></a>
**Higher-quality spectral dispersion at authored angular edges (HOLD, explicit opt-in).** Rainbow edges of glass with exact positions of the color borders.  
*From its notes:* Wyman, Sloan & Shirley, Simple Analytic Approximations to the CIE XYZ Color Matching Functions, JCGT 2 (2013) Eq.4 Table 1 multi-lobe piecewise Gaussian approximation, not exact CIE observer table nor a perceptual DeltaE study. … Error function polynomial approximation A&S 7.1.26, published absolute approximation bound 1.5e-7; ordinary binary64 arithmetic itself not enclosed. … The error function approximation has known absolute bound, lifted to each antiderivative difference.  
*Sources:* [opg.optica.org/josa/abstract.cfm?uri=josa-55-10-1205](https://opg.optica.org/josa/abstract.cfm?uri=josa-55-10-1205), [jcgt.org/published/0002/02/01/](https://www.jcgt.org/published/0002/02/01/)  
*Where:* [`mathdot/research/spectral-dispersion-edge-integration`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/spectral-dispersion-edge-integration), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="two-interface-polarization"></a>
**Two-interface polarization correlation in virtual glass.** Light through two glass surfaces: ignoring polarization is off by at most 2.3 % of the light.  
*From its notes:* For a given synthetic lossless isotropic dielectric path, unpolarized input, known incoming ray and the two actual geometric incidence planes, let Fresnel power transmittances be Ts1,Tp1,Ts2,Tp2. … Only valid transmitted points counted for relative RMS; normal display max entire frame; coverage 100%,100%,78.47%. … source A: relative XYZ RMS .000648%, Y flux relative .000606%; … rotated source B: .005384% relative XYZ RMS, Y flux relative .004879%;17/96,000 pixels differ by1.  
*Sources:* [diglib.eg.org/items/b94dc8de-5c0a-44e0-9f5c-258b4a03199c](https://diglib.eg.org/items/b94dc8de-5c0a-44e0-9f5c-258b4a03199c), [mitsuba.readthedocs.io/en/latest/src/key_topics/polarization](https://mitsuba.readthedocs.io/en/latest/src/key_topics/polarization.html), [cie.co.at/datatable/cie-1931-colour-matching-functions-2-deg](https://cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer)  
*Related:* [periodic-prism-polarization](#periodic-prism-polarization), [weighted-hair-transmission](characters.md#weighted-hair-transmission)  
*Where:* [`mathdot/research/two-interface-polarization`](https://github.com/kasherdata/Mathdot/tree/3ab66961e24d3a1e2e629e0684b02c9a8c0647a6/mathdot/research/two-interface-polarization), branch `review/grumbus-two-interface-polarization`, commit 3ab66961e2, 2026-12-30

<a id="virtual-ice-bubble-optics"></a>
**Authored bubbly virtual ice: internal refractive parallax, quality reference.** Ice with bubbles seen through its surface; keeping the biggest bubbles needs 82 % fewer objects.  
*From its notes:* Seipel & Nivfors, Efficient rendering of multiple refractions and reflections in natural objects, SIGRAD 2006, §3.1 visual features and §3.2 double refraction/normal blending, §3.3 internal reflections; deliberately approximate historic GPU technique. … Bubble cards discussed; no detailed method copied. … Cost proxy only: 82% fewer explicit bubble objects; current research code sums microbubble projected areas per segment, so runtime is not necessarily faster.  
*Sources:* [ep.liu.se/ecp/019/001/ecp01901.pdf](https://ep.liu.se/ecp/019/001/ecp01901.pdf), [d38rqfq1h7iukm.cloudfront.net/media/papers/Jakob2010Radiativ](https://d38rqfq1h7iukm.cloudfront.net/media/papers/Jakob2010Radiative.pdf), [art-science.org/journal/v8n1/v8n1pp35/artsci-v8n1pp35.pdf](https://www.art-science.org/journal/v8n1/v8n1pp35/artsci-v8n1pp35.pdf)  
*Where:* [`mathdot/research/virtual-ice-bubble-optics`](https://github.com/kasherdata/Mathdot/tree/ebeacc3e18aac73c2879c0be84570ea7e2008ebe/mathdot/research/virtual-ice-bubble-optics), branch `review/virtual-ice-bubble-optics`, commit ebeacc3e18, 2026-12-30

### Failed (6)

<a id="faceted-gemstone-path-atlas"></a>
**Guarded authored gemstone path atlas — strong SIMD falsification.** Path atlas for gems loses to a plain vectorized test of all facets.  
*From its notes:* Decision: HOLD broad runtime/CPU optimization. … Screen-space path atlas is clearly unhelpful. … Dynamic radial face lookup is a compact correct-by-guard specialist and beats scalar full-plane scan on this actual ray microbench, but loses to ordinary explicit SIMD plane scans and is slower in end-to-end NumPy study. … Require explicit outward error bounds, safe face-ID range/asset identity, malformed/edge controls before native use.  
*Where:* [`mathdot/research/faceted-gemstone-path-atlas`](https://github.com/kasherdata/Mathdot/tree/1f8e740e22a8f6b2694953275bf0350c828beb27/mathdot/research/faceted-gemstone-path-atlas), branch `review/faceted-gemstone-path-atlas`, commit 1f8e740e22, 2026-12-30

<a id="frontier-rendering-followup"></a>
**Frontier rendering follow-up (CPU research, HOLD).** Many-bounce reflections as a sparse linear system: only easy cases pay off.  
*From its notes:* Convex interpolation table usually loses on this fixture. … At 8 floats, rho=.995, aggregate RMSE .0165383→.0091023 (-45.0%), temporal RMSE .0105636→.0054116 (-48.8%), worst absolute .9766802→.2407932 (-75.3%). … All 60 query values under 1% and all fallback/reference statuses successful, but the refined policy loses in modeled arithmetic on both one-query (47.35M vs warm 30.66M / heavy MG 22.74M) and four-query (47.35M vs warm33.80M / heavy28.44M), worst regret 3.58×/3.28×.  
*Sources:* [doi 10.1137/S1064827596304563](https://doi.org/10.1137/S1064827596304563), [doi 10.1002/nla.741](https://doi.org/10.1002/nla.741), [doi 10.1145/2897824.2925915](https://doi.org/10.1145/2897824.2925915), [doi 10.1111/cgf.12830](https://doi.org/10.1111/cgf.12830) and 6 more in the notes  
*Where:* [`mathdot/research/frontier-rendering-followup`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-followup), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="game-size-gem-baseline-acceptance"></a>
**Game-size gemstone ordinary-first CPU acceptance.** Small gems at game size: ordinary glossy material is enough.  
*Sources:* [docs.godotengine.org/en/4.8/classes/class_standardmaterial3d](https://docs.godotengine.org/en/4.8/classes/class_standardmaterial3d.html), [docs.godotengine.org/en/latest/tutorials/3d/standard_materia](https://docs.godotengine.org/en/latest/tutorials/3d/standard_material_3d.html), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_ior/README.md), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md)  
*Related:* [tinted-clear-layer-native-physical](materials.md#tinted-clear-layer-native-physical), [velvet-drape-source-reference](materials.md#velvet-drape-source-reference), [fabric-sheen-ordinary-gate](materials.md#fabric-sheen-ordinary-gate)  
*Where:* [`mathdot/research/game-size-gem-baseline-acceptance`](https://github.com/kasherdata/Mathdot/tree/aa504636168d240b1af57d38bda60ed32600033b/mathdot/research/game-size-gem-baseline-acceptance), branch `review/game-size-gem-baseline-acceptance`, commit aa50463616, 2026-12-30

<a id="game-size-gem-shifted-layers"></a>
**Cheap shifted inner layers for a clear gem — HOLD.** Two or three shifted inner layers for gems: tiny benefit at 16 to 128 pixels.  
*From its notes:* Measured CPU image witness, not a native renderer or GPU timing. … One original convex clear cut, IOR 2.42, opaque mounted backing, fixed virtual lighting, six training directions and four held-out directions, actual 16/32/64/128 screen-pixel diameter. … The three-layer model improves this metric 10.65% at16 and 5.17% at32, but regresses 1.04% at64 and 10.59% at128; two-layer visually nearly identical in one shown view. … Keep ordinary material; no integration recommendation.  
*Where:* [`mathdot/research/game-size-gem-shifted-layers`](https://github.com/kasherdata/Mathdot/tree/aa0cc750c81cee08daa45997fca38ec2ef090eb5/mathdot/research/game-size-gem-shifted-layers), branch `review/game-size-gem-shifted-layers`, commit aa0cc750c8, 2026-12-30

<a id="gameplay-gemstone-cheap-exit"></a>
**Gameplay-sized gemstone: ordinary material first (HOLD extra shader).** One extra bounce for small gems saves about 1 to 3 % of the error.  
*From its notes:* Stop the earlier column/engraved relief research. … This standalone CPU double-precision synthetic study is not a Godot material benchmark or artist-calibrated real optics. … The best additional cheap approximation beyond ideal zero-bounce fill saves only ~3.3% average display RMS, one group exit saves ~1.15%, single rear plane loses. … Single rear plane wrong on 56–85% first exits; grouped first exits wrong roughly 32–77%.  
*Sources:* [jstage.jst.go.jp/article/digraj/10/0/10_1/_pdf](https://www.jstage.jst.go.jp/article/digraj/10/0/10_1/_pdf), [cwyman.org/papers/sig05_approxISRefr.pdf](https://cwyman.org/papers/sig05_approxISRefr.pdf)  
*Where:* [`mathdot/research/gameplay-gemstone-cheap-exit`](https://github.com/kasherdata/Mathdot/tree/4f6c7780aac30d4ef75abf987f0fb598ebfe2ff7/mathdot/research/gameplay-gemstone-cheap-exit), branch `review/gameplay-gemstone-cheap-exit`, commit 4f6c7780aa, 2026-12-30

<a id="gameplay-size-gem-native-baseline"></a>
**Ordinary gameplay-size gemstone native baseline — STOP/HOLD extra shader.** Compared ordinary gem materials first; no extra shader justified.  
*From its notes:* Decision: no additional optical shader candidate. … Actual ordinary native scene/source ready, but graphical Forward+ capture blocked by isolated cloud display socket limitation. … 32 target actual30.928×31.198 Four actual native camera/gem/light pose updates per mode, rotated cut apparent widths change (e.g. final32 target width24.659 height29.087), same geometry and poses for all. … Actual full1280×720 PNGs4 each mode, geometric mask identifies five actual screen footprints.  
*Sources:* [packages.debian.org/trixie/amd64/mesa-vulkan-drivers/downloa](https://packages.debian.org/trixie/amd64/mesa-vulkan-drivers/download), [packages.debian.org/trixie/amd64/xvfb/download](https://packages.debian.org/trixie/amd64/xvfb/download)  
*Related:* [mineral-thickness-lamp-reference](materials.md#mineral-thickness-lamp-reference)  
*Where:* [`mathdot/research/gameplay-size-gem-native-baseline`](https://github.com/kasherdata/Mathdot/tree/192430c543b886d9359f343655496a405008057b/mathdot/research/gameplay-size-gem-native-baseline), branch `review/gameplay-size-gem-native-baseline`, commit 192430c543, 2026-12-30

## Only for Godot

### Built (2)

<a id="clearcoat-probe-direction-no-sky"></a>
**Clearcoat local reflection direction when environment sky is disabled (REVIEW).** Clearcoat reflections from probes had no direction when the sky was off. Built as a switch in batch 3.  
*From its notes:* Source baseline #; actual GPU/native validation pending. … Narrow renderer correctness candidate, no source changes. … Godot's ReflectionProbe docs explicitly support interior reflection probes and Environment docs describe disabling environment reflections for indoor scenes. … KHR_materials_clearcoat describes a separate clearcoat reflection layer; this is not a proposed glTF importer or new BRDF.  
*Sources:* [docs.godotengine.org/en/4.8/tutorials/3d/global_illumination](https://docs.godotengine.org/en/4.8/tutorials/3d/global_illumination/reflection_probes.html), [docs.godotengine.org/en/latest/tutorials/3d/environment_and_](https://docs.godotengine.org/en/latest/tutorials/3d/environment_and_post_processing.html), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_clearcoat/README.md)  
*Where:* [`mathdot/research/clearcoat-probe-direction-no-sky`](https://github.com/kasherdata/Mathdot/tree/5db57886faf7f30f30546873037268462e6f3c3b/mathdot/research/clearcoat-probe-direction-no-sky), branch `review/clearcoat-probe-direction-no-sky`, commit 5db57886fa, 2026-12-29

<a id="ssr-cone-nested-mip"></a>
**SSR exact cone radius and nested R8 mip-level encoding.** Screen reflections: finer steps for the stored blur level at no extra memory. Built as even_reflection_blur.  
*From its notes:* Two separate opportunities: algebraically simpler existing cone radius, and better use of existing one-byte mip level storage under the same SSR trace policy. … For 960×540 actual half1080p buffer M=9: simple bound5.26683, tight3.89388 vs observed3.89021, select k=3,S≈4.66667. … Ideal F32 quantizer fixed14 RMS .01131→nested .003796 (66.4% lower), tight nonnested .003180 but11995 individually worse than fixed14; nested tiny F32 differences≤1e−6, not exact bit guarantee.  
*Related:* [ssr-cone-radius-algebra](speed.md#ssr-cone-radius-algebra), [ssr-normalized-separable-filter](#ssr-normalized-separable-filter)  
*Where:* [`mathdot/research/ssr-cone-nested-mip`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/ssr-cone-nested-mip), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Works on paper (5)

<a id="reflection-probe-box-exit"></a>
**Reflection-probe box exit: zero-direction robustness and comparative study.** Reflection probes: a division by zero when the ray runs along an axis; a safe form.  
*From its notes:* Source-faithful CPU scalar reproduction (not Vulkan or GLES execution). … This is established parallax-box geometry, not a new lighting effect or proof transplant. … This is not formally certified across all FP32 values, and is slower than the simple guarded division comparator. … LDBL independent ray/face reference and angular error via atan2 of cross magnitude/dot.  
*Sources:* [seblagarde.wordpress.com/2012/09/29/image-based-lighting-app](https://seblagarde.wordpress.com/2012/09/29/image-based-lighting-approaches-and-parallax-corrected-cubemap/#parallaxcorrection)  
*Where:* [`mathdot/research/reflection-probe-box-exit`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/reflection-probe-box-exit), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

<a id="reflection-sky-probe-direction-consistency"></a>
**Identical sky/local probe direction consistency (REVIEW).** Sky and local probes bend rough reflections by different rules, up to 27 degrees apart.  
*From its notes:* Source-backed difference and CPU physical comparison, intent unknown; no runtime engine patch or default change. … Godot ReflectionProbe documentation describes automatic blending to environment at influence edges, and box projection as optional. … Frostbite PBR course notes, listing 22, provide a strong inexpensive dominant GGX direction; … KHR_materials_anisotropy likewise shifts towards normal by squared perceptual roughness in its example.  
*Sources:* [docs.godotengine.org/en/latest/tutorials/3d/global_illuminat](https://docs.godotengine.org/en/latest/tutorials/3d/global_illumination/reflection_probes.html), [media.contentapi.ea.com/content/dam/eacom/frostbite/files/co](https://media.contentapi.ea.com/content/dam/eacom/frostbite/files/course-notes-moving-frostbite-to-pbr-v32.pdf#page=70), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_anisotropy/README.md)  
*Where:* [`mathdot/research/reflection-sky-probe-direction-consistency`](https://github.com/kasherdata/Mathdot/tree/692eb0d421833945834ddfa3d5c4794131149b91/mathdot/research/reflection-sky-probe-direction-consistency), branch `review/reflection-sky-probe-direction-consistency`, commit 692eb0d421, 2026-12-29

<a id="robust-probe-box-lobe-projection"></a>
**Robust reflection-probe box exit and exact same-face directional-lobe mapping.** Safe exit point from a reflection box, and how a rough reflection spreads over the side it hits.  
*From its notes:* L1348–1358 original box projection normalizes ray, computes both signed face quotients, selects positive side only if component0, minimizes all three, computes hit minus capture offset. … L1364–1366 samples octmap probe with roughness-only mip sqrt(roughness)MAX_ROUGHNESS_LOD. … L1407+ ambient paths distinct, not targeted. … Synthetic directional proxy: exact 5×3×7 box walls with procedural checker and HDR highlights; capture offset inside.  
*Sources:* [seblagarde.wordpress.com/2012/09/29/image-based-lighting-app](https://seblagarde.wordpress.com/2012/09/29/image-based-lighting-approaches-and-parallax-corrected-cubemap/), [seblagarde.wordpress.com/wp-content/uploads/2013/08/gdce13_l](https://seblagarde.wordpress.com/wp-content/uploads/2013/08/gdce13_lagarde_harduin_light.pdf), [tobias-franke.eu/publications/hermanns14ssct/](https://www.tobias-franke.eu/publications/hermanns14ssct/)  
*Where:* [`mathdot/research/robust-probe-box-lobe-projection`](https://github.com/kasherdata/Mathdot/tree/c4f48348014dd7fe6315e06e6ae9f7c5a1429fe6/mathdot/research/robust-probe-box-lobe-projection), branch `review/robust-probe-box-lobe-projection`, commit c4f4834801, 2026-12-29

<a id="ssr-normalized-separable-filter"></a>
**Exact once-weighted separable SSR roughness filter.** Screen reflections: weight the two blur directions once at the end, so the blur is the same in both.  
*From its notes:* GPU budget candidate: preserve texture fetches and barriers, remove unnecessary intermediate normalization and repeated nonlinear confidence computations. … Let K_i denote seven constant Gaussian coefficients, p(x,y) RGBA, a=p.a, l=clamp(mip.2,0,1), w(p)=l+(1-l)a. … Existing group 8×8 = 64 invocations, each loads 4 source samples (total 256 fetches), horizontal computes 128 outputs (7 taps each =896 get_weight evals), vertical 64 outputs (448 evals), 2 shared barriers.  
*Sources:* [ieeexplore.ieee.org/abstract/document/341081/](https://ieeexplore.ieee.org/abstract/document/341081/)  
*Related:* [ssr-cone-radius-algebra](speed.md#ssr-cone-radius-algebra), [ssr-cone-nested-mip](#ssr-cone-nested-mip)  
*Where:* [`mathdot/research/ssr-normalized-separable-filter`](https://github.com/kasherdata/Mathdot/tree/c459990e28bf404d46138ac1e448710ceac28d6f/mathdot/research/ssr-normalized-separable-filter), branch `review/ssr-normalized-separable-filter`, commit c459990e28, 2026-12-29

<a id="ssr-scaled-residual-encoding"></a>
**SSR inverse-tone residual representation: CPU compositing witness.** Screen reflections: store very bright values so that half precision keeps them.  
*From its notes:* Existing artistic filtering is the reference, not a claim of correct physical HDR reflection integration. … Clamp not valid for arbitrary signed/out-of-range sources. q relative error per half storage round ≤2⁻¹¹ for normal q; positive weighted averaging propagates relative error without cancellation (for fixed weights). … Normalized error = max absolute channel error / max(1e−8,max channel reference magnitude); finite-only statistics never hide count of nonfinite.  
*Where:* [`mathdot/research/ssr-scaled-residual-encoding`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/ssr-scaled-residual-encoding), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Idea (1)

<a id="frontier-rendering-labs-reflection-cavity"></a>
**Reflection cavity.** Small demo of reflections inside a cavity. No write-up.  
*Related:* [frontier-rendering-labs/procedural-veins](materials.md#frontier-rendering-labs-procedural-veins)  
*Where:* [`mathdot/research/frontier-rendering-labs/reflection-cavity`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/frontier-rendering-labs/reflection-cavity), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31

### Right but tiny (1)

<a id="lightmapped-reflection-probe-saturation-audit"></a>
**Forward+ lightmapped ordinary reflection probe saturation — low-priority HOLD.** Overlapping reflection probes on lightmapped objects can add too strongly. Low priority.  
*From its notes:* Existing standard reflection probes are explicitly a non-goal of Cloud's RT-REFLECTIONS, but shared shader paths remain coordinated, and this note changes none. … No new cluster-range or zero-weight pruning is proposed: current FAILED records those approaches often near measurement noise. … scene shader L1891–2035 evaluates lightmap/lightmap capture when compiled with USE_LIGHTMAP. … No inference from merely having a lightmap resource on an instance; use exact compiled variant.  
*Where:* [`mathdot/research/lightmapped-reflection-probe-saturation-audit`](https://github.com/kasherdata/Mathdot/tree/b00c869d2fabd2906b88e15b8ae4d8b7952fb4da/mathdot/research/lightmapped-reflection-probe-saturation-audit), branch `review/lightmapped-reflection-probe-saturation-audit`, commit b00c869d2f, 2026-12-31

### Failed (2)

<a id="c-ssr-edges"></a>
**Ssr edges.** Cleaner edges for half-size screen reflections: invisible, and worse in one scene. Record and patch only.  
*Related:* [ssr-plane-guided-resolve](#ssr-plane-guided-resolve)  
*Where:* [`mathdot/checks/ssr-edges`](https://github.com/kasherdata/Mathdot/tree/af83b81d55379a8e826ea1888f9a141fd2b89ceb/mathdot/checks/ssr-edges), branch `review/claude-ssr-edges`, commit af83b81d55, 2026-12-31

<a id="ssr-plane-guided-resolve"></a>
**Plane-guided confidence for sharp half-size SSR boundaries.** Half-size reflections: stop them from bleeding over edges. Tried by us: invisible and once worse, dropped.  
*From its notes:* When the camera moves past armor, a wet floor, or a thin silhouette, rough or sharp scene reflections can jump across the edge into a neighboring object. … Thin geometry RMSE .258534 → .062506 (75.8% less); wrong-donor alpha .133450 → .011412 (91.4% less). … Fastguard output metrics exactly matched guarded for this fixture; raw-depth pre-gate bypassed gradient reads in 97.97% parallel, 83.32% thin, 0.30% slanted, 2.15% curved, 0% steep, 100% normal/roughness/indistinguishable.  
*Sources:* [microsoft.com/en-us/research/publication/joint-bilateral-ups](https://www.microsoft.com/en-us/research/publication/joint-bilateral-upsampling/), [h3.gd/stochastic-ssr/](https://h3.gd/stochastic-ssr/), [research.nvidia.com/labs/rtr/publication/schied2017spatiotem](https://research.nvidia.com/labs/rtr/publication/schied2017spatiotemporal/)  
*Related:* [c/ssr-edges](#c-ssr-edges)  
*Where:* [`mathdot/research/ssr-plane-guided-resolve`](https://github.com/kasherdata/Mathdot/tree/85ba657a9c8e609fac4b16327bbf8cd98685cd1a/mathdot/research/ssr-plane-guided-resolve), branch `mathdot-4.8`, commit 85ba657a9c, 2026-12-31
