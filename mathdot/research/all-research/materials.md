# Materials and highlights

112 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (3)

<a id="bent-normal-spherical-lens"></a>
**Bent-normal specular occlusion: exact spherical lens and tiny offline LUT.** Exact overlap of two cones on a sphere for how much a crevice hides a reflection, in a tiny table (5 KB, error .0036). Built as the bent normals switch.  
*From its notes:* An opt-in practical visual-quality candidate for metals, polished surfaces and authored bent-normal materials near crevices, walls, overlapping hair masses, armor, skin/material boundaries. … Existing smoothstep max error 0.155202 (15.52 percentage points of indirect specular visibility); … 33×17×9 R8_UNORM (axes t,q,v, contiguous t first) = 5,049 bytes, max error .003552 (modeled phase .003528), RMSE .000519; no .005. … 65×33×17 R16 = 72,930 bytes, max .000976.  
*Sources:* [cse.ust.hk/~psander/docs/aperture.pdf](https://www.cse.ust.hk/~psander/docs/aperture.pdf), [advances.realtimerendering.com/s2006/index.html](https://advances.realtimerendering.com/s2006/index.html), [pmc.ncbi.nlm.nih.gov/articles/PMC3369321/](https://pmc.ncbi.nlm.nih.gov/articles/PMC3369321/)  
*Related:* [bent-normal-cosine-lens-gpu](#bent-normal-cosine-lens-gpu)  
*Where:* [`mathdot/research/bent-normal-spherical-lens`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/bent-normal-spherical-lens), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-metal-fresnel"></a>
**Metal Fresnel correction: opt-in renderer review (brief 119).** Metal reflections with the dip near 82 degrees (F82), including environment light through a third table value. Off by default.  
*From its notes:* This review branch implements the optional metal F82 lobe and preserves the independently runnable original numerical reference. … It is not a release or a claim of end-to-end GPU parity. … Iron meets the proposed error limit of 1.0. … The atlas is 128×256 RGBA32F, with the exact old 64×64 RGB block at its original scale and C in its formerly unused fourth component.  
*Sources:* [doi 10.1103/PhysRevB.9.5056](https://doi.org/10.1103/PhysRevB.9.5056), [doi 10.1038/s41597-023-02898-2](https://doi.org/10.1038/s41597-023-02898-2), [doi 10.25039/CIE.DS.hjfjmt59](https://doi.org/10.25039/CIE.DS.hjfjmt59), [doi 10.2312/mam.20191305](https://doi.org/10.2312/mam.20191305) and 5 more in the notes  
*Where:* [`mathdot/checks/metal-fresnel`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/metal-fresnel), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="cloth-sheen-certified-basis"></a>
**Authored cloth sheen: normalized multiply basis, certified energy envelope, optional full-visibility table.** Cloth sheen as one normalized term with a guaranteed energy limit. Became the cloth_sheen shader piece.  
*From its notes:* 8 integer basis powers × 4 grids (32×128 through 256×512) checked on dense uniform/logarithmic/seeded view points, zero observed enclosure violations. m=8 grazing direction energy ~1.669 is genuinely above one (uncolored); certified cell upper ~1.674. … Direct FP16 g without square-root encoding and coarse sqrt-coordinate can fail disastrously at grazing (16 samples mean 555% relative L2; … 128×R16F=256 bytes nominal, or RG16F=512 bytes including future energy reserve.  
*Sources:* [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md), [blog.selfshadow.com/publications/s2017-shading-course/imagew](https://blog.selfshadow.com/publications/s2017-shading-course/imageworks/s2017_pbs_imageworks_sheen.pdf), [google.github.io/filament/Filament.html](https://google.github.io/filament/Filament.html), [disneyanimation.com/publications/practical-volumetric-sheen/](https://disneyanimation.com/publications/practical-volumetric-sheen/)  
*Related:* [ordinary-first-fabric-sheen-proposal](#ordinary-first-fabric-sheen-proposal)  
*Where:* [`mathdot/research/cloth-sheen-certified-basis`](https://github.com/kasherdata/Mathdot/tree/f6ccfb7b83c4e6188c8b2ce96004ffda08df245d/mathdot/research/cloth-sheen-certified-basis), branch `review/cloth-sheen-certified-basis`, commit f6ccfb7b83, 2026-12-29

### Ran on a graphics card (5)

<a id="angular-glint-vulkan-acceptance"></a>
**Authored angular glint: standalone Vulkan numerical acceptance.** Compact angular glint profile checked in Vulkan: 45 % less error and 49 % less flicker than the ordinary filtered lobe at 8 numbers. Numbers only, no scene.  
*From its notes:* At 8 floats, rho=.995 previous synthetic CPU aggregate RMSE .0165383→.0091023 (-45.0%), temporal .0105636→.0054116 (-48.8%), worst .9766802→.2407932 (-75.3%). … Existing angular-glint-lab had headless shader syntax validation, not real GPU. … Host process deadline 180 seconds recommended. … cases.bin 772×48 little endian: two float32 vec4 (moments c1..c4 real,imag), u32x4 (tag,family,clip,frame).  
*Sources:* [sep.sites.stanford.edu/publications/theses/maximum-entropy-s](https://sep.sites.stanford.edu/publications/theses/maximum-entropy-spectral-analysis-sep-6-1975), [epubs.siam.org/doi/10.1137/S0036144501392194](https://epubs.siam.org/doi/10.1137/S0036144501392194), [cs.cornell.edu/~pramook/papers/elliptical-hair.pdf](https://www.cs.cornell.edu/~pramook/papers/elliptical-hair.pdf)  
*Where:* [`mathdot/research/angular-glint-vulkan-acceptance`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/angular-glint-vulkan-acceptance), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-vulkan-ggx-compact-quad"></a>
**Compact quadrature plan: actual Vulkan validation.** The reflection table with a plan 97 % smaller, sent to the card.  
*From its notes:* Passed numerical gate, proposed optional compact offline bake mode. … Expanded original verified quadrature remains the high-accuracy reference and can be preferable for heavily reused resident inputs. … 96.91% smaller, 32.35x less), then evaluates outer nodes on GPU. … Plan file write ~1.96ms vs previous7.24ms.  
*Related:* [leaf-btdf-hardware-fixture](nature.md#leaf-btdf-hardware-fixture)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/vulkan-ggx-compact-quad`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/vulkan-ggx-compact-quad), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-vulkan-ggx-convergence"></a>
**Actual Vulkan GGX convergence and compensated accumulation.** Careful summing on the card cuts rounding error about 23 times at 2,048 samples; costs about a quarter more time.  
*From its notes:* Bosun MathLab contribution PR2 snapshot # is exactly additive to previous ledger. … Root reran its original independent Gauss-Legendre witness (60 selected and stress texels, second measure 15), observed 48→96 convergence 1.29712e-9, independent measure difference 4.28128e-11 on moderate cases, finite 2048 max coefficient integral error .0170189, 11/60 .01, 24/60 .001. … Fixed 32×32 LUT at sample counts 2048/8192/32768. … 32768 1.912e-4→8.600e-8 (~2223× smaller rounding discrepancy).  
*Related:* [offline-gpu-math-workshop/vulkan-ggx-pilot](#offline-gpu-math-workshop-vulkan-ggx-pilot)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/vulkan-ggx-convergence`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/vulkan-ggx-convergence), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-vulkan-ggx-pilot"></a>
**Real Vulkan offline GGX LUT pilot (no additional compute SDK).** First run on the card: about 7 times faster than the processor.  
*From its notes:* A fixed, nonshipping offline workshop sample, standard GGX single-scatter integral from the preceding CPU/HIP reference. … CPU double is the finite-sample acceptance oracle. … CPU64 calculation wall6.35/6.38ms, CPU32 warmed approximately4.46/3.91ms median of last three. … GPU warmed dispatch+sync+readback ~0.604/0.593ms median last three, ~6.6–7.4× faster for this specific warmed computation; wall timings, not isolated GPU events or actual game throughput.  
*Related:* [offline-gpu-math-workshop/vulkan-ggx-transformed-quad](#offline-gpu-math-workshop-vulkan-ggx-transformed-quad), [offline-gpu-math-workshop/vulkan-ggx-convergence](#offline-gpu-math-workshop-vulkan-ggx-convergence), [google-math-corpus-inventory/hull-interior-filter](math.md#google-math-corpus-inventory-hull-interior-filter)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/vulkan-ggx-pilot`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/vulkan-ggx-pilot), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-vulkan-ggx-transformed-quad"></a>
**Real Vulkan transformed GGX quadrature (fixed offline prototype).** The version with fewer samples: about 50 to 60 times faster than four processor threads once warm.  
*From its notes:* Numerical gate passed on actual AMD Radeon RX 9060 XT / Vulkan 1.4.367 Forward+. … Three launches: after first dispatch, typical warm GPU dispatch+sync+readback ~.211–.283ms (one .395ms outlier). … One-off cold use is not necessarily faster: Python CPU64 prep ~366ms, file writing ~7ms, GPU load/validate/device/compile/upload setup ~204–277ms, including upload 7–10ms. … CPU already prepared = ~13ms vs GPU cold 200ms.  
*Related:* [offline-gpu-math-workshop/vulkan-ggx-pilot](#offline-gpu-math-workshop-vulkan-ggx-pilot)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/vulkan-ggx-transformed-quad`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/vulkan-ggx-transformed-quad), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (63)

<a id="affine-area-projector-moments"></a>
**Affine rectangular area projector moments — restricted research.** A textured area light sampled at one point can miss detail; linear terms of the polygon integral give a better average in moderate views only.  
*From its notes:* Called when texture_rect nonzero, even after horizon clipping; sample premultiplies alpha. … Kernel K=(nx x+ny y+nz)/q², color L=A+gx x+gy y. … Strong reference 64×64 Gauss direct integration over full clamped cosine kernel and texture; independently compare 32×32 (all moderate admitted agree within 1e-5; near-large/horizon stress references often disagree, not proof of exact values there). … Direct 2×2,4×4,8×8 and ideal exact form-factor point are strong comparators.  
*Sources:* [ugr.es/~curena/publ/2013-egsr/ufk-2013-spherical-rectangles.](https://www.ugr.es/~curena/publ/2013-egsr/ufk-2013-spherical-rectangles.pdf), [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/)  
*Where:* [`mathdot/research/affine-area-projector-moments`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/affine-area-projector-moments), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="anisotropic-area-ltc-local-warp"></a>
**Near-normal anisotropic area-light reflections using the existing isotropic LTC tables.** Area light reflections on brushed metal seen nearly head-on, by warping the light and using the normal isotropic table. Only for that view range.  
*From its notes:* REVIEW an opt-in cheap specialist for untextured, glossy, strongly anisotropic materials viewed nearly head-on. … Not a replacement for full anisotropic LTC. … Deterministic 64×64 Gauss-Legendre grid mapped with asinh around projected mirror ray and approximate lobe widths. … 60 convergence rechecks at 112×112 nodes, max5.18e−8, RMSE6.68e−9.  
*Sources:* [arXiv 2203.11904](https://arxiv.org/abs/2203.11904), [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [github.com/AakashKT/LTC-Anisotropic/tree/aa4db7c54516bfd7a62](https://github.com/AakashKT/LTC-Anisotropic/tree/aa4db7c54516bfd7a62a7773cd0964764c1e93c7)  
*Where:* [`mathdot/research/anisotropic-area-ltc-local-warp`](https://github.com/kasherdata/Mathdot/tree/6638e64e5a852fbf1179a99d87eb6c4a5c82946c/mathdot/research/anisotropic-area-ltc-local-warp), branch `review/anisotropic-area-ltc-local-warp`, commit 6638e64e5a, 2026-12-29

<a id="anisotropic-ggx-half-product"></a>
**Mobile anisotropic GGX: half intermediates and deferred narrowing.** On phones, half precision breaks stretched highlights. Keep a few products in full precision. Doesn't concern Forward+.  
*From its notes:* No driver, GPU, scene or engine default change. … Exact aligned dielectric r=.02 D~1.99e6, real product~19,882 and therefore representable, isolated D cap would product~655 (97% lower). r=.01 true product~318,106, not representable; no automatic fix. … Actual-shaped raw half source 33,866 nonfinite on representable targets; r.125 promoted entire product then one conversion recovers all these, retains old branch above, max0.323% normalized error overall; promoted branch max0.090%.  
*Sources:* [google.github.io/filament/Filament.html](https://google.github.io/filament/Filament.html), [jcgt.org/published/0010/02/02/paper.pdf](https://www.jcgt.org/published/0010/02/02/paper.pdf)  
*Related:* [mobile-direct-light-accumulation](#mobile-direct-light-accumulation)  
*Where:* [`mathdot/research/anisotropic-ggx-half-product`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/anisotropic-ggx-half-product), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="authored-height-detail-chart"></a>
**Height-amplitude detail layers with chart-aware derivatives.** Add detail bumps in real height units, so strength fits stretched textures. For new materials only.  
*From its notes:* Optional authored physical height semantics, not automatic upgrade of legacy normal blending. … Cloud CPU only, no GPU or source/default changes. … Constant affine base plane position P(u,v)=A x (3×2 columns independent), n normalized cross(Au,Av). … Native 1m precomputed constant affine chart FP32 normal calculations, 6 alternating passes: exact cross vs precomputed dual normal max angular3.76e−7, CPU16.93ms vs13.66ms; ordinary weighted gradient14.08ms.  
*Sources:* [jcgt.org/published/0009/03/04/paper.pdf](https://jcgt.org/published/0009/03/04/paper.pdf), [blog.selfshadow.com/publications/blending-in-detail/](https://blog.selfshadow.com/publications/blending-in-detail/)  
*Where:* [`mathdot/research/authored-height-detail-chart`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/authored-height-detail-chart), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="authored-layered-patina-flakes"></a>
**Authored layered virtual patina and flaking on curved bronze armor.** Real flaking layers on bronze armor for hero close-ups, 1.6 times the triangles.  
*From its notes:* This is a stylized, original virtual material, not a photograph, chemistry model, measured copper optics, or a real-life substrate treatment. … Deterministic hash intentionally wraps uint32, and NumPy may print a scalar multiplication overflow warning. … Full actual reference shadow-hit rate 6.17%, 9.28%, 6.99% for the three views. … Top map represents 32.19% exposed bronze, 18.76% oxide and 46.66% paint top over its square, no underside or paint edge at vertical top projection.  
*Sources:* [graphics.stanford.edu/papers/patina/](https://graphics.stanford.edu/papers/patina/), [research.cs.cornell.edu/layered-sg14/](https://research.cs.cornell.edu/layered-sg14/)  
*Related:* [authored-layered-scale-armor-fidelity](geometry.md#authored-layered-scale-armor-fidelity)  
*Where:* [`mathdot/research/authored-layered-patina-flakes`](https://github.com/kasherdata/Mathdot/tree/70d3872f5f2fedc6d34340aa53edaa9f7d9a41f4/mathdot/research/authored-layered-patina-flakes), branch `review/authored-layered-patina-flakes`, commit 70d3872f5f, 2026-12-30

<a id="authored-scratch-cavity-footprint"></a>
**Authored directional scratch cavity: exact subpixel footprint and safe phase averaging.** V-shaped scratches with several bounces, exact when near, averaged when far (from .1 % error at two groove widths). For polished authored grooves.  
*From its notes:* Decision: worth an authored polished microgroove specialist, not a general rough metal BRDF or engine replacement. … At width2 whole-groove error .0106% and abs RMS2.07e-6; width8 .0946%, width25 .00372%. … Sobol256 21.63% and67.03%; native oracle 79.55% and100%. … V/L variation across the footprint: synthetic narrow retro test .12 width with ±0.5° perturb scale yields 18.13% normalized error (abs .00533); ±2°78.51%, whereas fixed-direction baseline dense ray sampling .000322 rel.  
*Sources:* [cs.jhu.edu/~misha/ReadingSeminar/Papers/Bosch04.pdf](https://www.cs.jhu.edu/~misha/ReadingSeminar/Papers/Bosch04.pdf), [minhkim.org/siggraphasia2018p3/index.html](https://www.minhkim.org/siggraphasia2018p3/index.html), [vclab.kaist.ac.kr/siggraphasia2018p3/vscattering_author.pdf](https://vclab.kaist.ac.kr/siggraphasia2018p3/vscattering_author.pdf), [rgl.epfl.ch/publications/Yan2014Rendering](https://rgl.epfl.ch/publications/Yan2014Rendering) and 1 more in the notes  
*Related:* [c/scratch-cavity-native-fixture](#c-scratch-cavity-native-fixture)  
*Where:* [`mathdot/research/authored-scratch-cavity-footprint`](https://github.com/kasherdata/Mathdot/tree/f59a93cbb7732719d5e5400cb7ad061c2f31e6ac/mathdot/research/authored-scratch-cavity-footprint), branch `review/authored-scratch-cavity-footprint`, commit f59a93cbb7, 2026-12-30

<a id="authored-weave-compact-conditional"></a>
**Compact conditional authored weave (research / no engine changes).** Woven cloth highlights in a 22 to 24 KB table with conditional ranks; silk works, narrow glints fail (over 100 % worst case).  
*From its notes:* Follow-up to authored-weave-halfvector-transport at #; this review branch starts from that prior research commit, not a renderer edit. … The reference is the same authored periodic opaque height envelope of crimped warp/weft yarns, anisotropic GGX single scattering + diffuse + Charlie-like fuzz and actual heightfield ray visibility. … No PC, hardware timing, or proprietary code. … Choose ν=.12; sample uniformly in u, not θ_D.  
*Sources:* [cs.princeton.edu/~smr/papers/brdf_change_of_variables/](https://www.cs.princeton.edu/~smr/papers/brdf_change_of_variables/), [gfx.cs.princeton.edu/proj/appear/](https://gfx.cs.princeton.edu/proj/appear/), [cs.cornell.edu/~srm/publications/TOG12-cloth.html](https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html), [cs.cornell.edu/projects/ctcloth/](https://www.cs.cornell.edu/projects/ctcloth/)  
*Related:* [c/authored-weave-native-fixture](#c-authored-weave-native-fixture)  
*Where:* [`mathdot/research/authored-weave-compact-conditional`](https://github.com/kasherdata/Mathdot/tree/332ce8ebb03d98fb7c5d596a2c6321923dc57c9b/mathdot/research/authored-weave-compact-conditional), branch `review/authored-weave-compact-conditional`, commit 332ce8ebb0, 2026-12-29

<a id="authored-weave-halfvector-transport"></a>
**Authored periodic weave: visibility-aware half-vector transport (research / HOLD).** Highlights of woven yarns with their own shadows, tabulated by half vector. Low-rank error 3 to 12 %; ordinary normal maps are off by 28 to 138 %. Parent of the two weave entries above.  
*From its notes:* The branch has a Hessian norm bound M=aπ²+aπ(8/(3sqrt(3)w))+8(h+a)/w². … A direct light-azimuth sweep at fixed θ55° and two views: silk factor vs absolute-angle table vs fitted macro spec L2 = 6.78/12.77/76.02%, 4.62/10.79/85.97%. … Actual rolled cylindrical cloth (analytic radial yarn height, actual rays) showed ~10.5–39% planar prediction error at radius/pitch4, ~7.4–20.9% at8, ~4.8–9.35% at16, ~2.96–4.4% at64 incl spatial quadrature effects.  
*Sources:* [cs.cornell.edu/~srm/publications/TOG12-cloth.html](https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html), [iman.sadeghi.com/A-Practical-Microcylinder-Appearance-Model-](https://iman.sadeghi.com/A-Practical-Microcylinder-Appearance-Model-for-Cloth-Rendering/), [diglib.eg.org/items/6e97e60c-dcfb-4c07-86d8-8d4c9196e217](https://diglib.eg.org/items/6e97e60c-dcfb-4c07-86d8-8d4c9196e217), [kuiwuchn.github.io/rtfr.html](https://kuiwuchn.github.io/rtfr.html) and 2 more in the notes  
*Where:* [`mathdot/research/authored-weave-halfvector-transport`](https://github.com/kasherdata/Mathdot/tree/332ce8ebb03d98fb7c5d596a2c6321923dc57c9b/mathdot/research/authored-weave-halfvector-transport), branch `review/authored-weave-compact-conditional`, commit 332ce8ebb0, 2026-12-29

<a id="bent-normal-cosine-lens-gpu"></a>
**Bent-normal cosine-domain LUT: remove runtime acos for GPU-budget A/B.** Reflection hiding from bent normals through a 10 to 73 KB table without any arc cosine, error under .005.  
*From its notes:* 33×17×9 R16 = 10,098 bytes; max absolute visibility error 0.004919 (phase rounded .004929), zero .005; close to threshold so prefer larger candidate if quality target is strict. … 65×33×9 R16 = 38,610 bytes; max .002878 (phase .002926), zero .005. … 65×33×17 R16=72,930 bytes; max .002574 (phase .002624), zero .005. … 33×17×9 R8=5,049 bytes fails one .005 case (.005094; .005104 phase), so do not promote this size.  
*Sources:* [cse.ust.hk/~psander/docs/aperture.pdf](https://www.cse.ust.hk/~psander/docs/aperture.pdf), [pmc.ncbi.nlm.nih.gov/articles/PMC3369321/](https://pmc.ncbi.nlm.nih.gov/articles/PMC3369321/)  
*Related:* [bent-normal-spherical-lens](#bent-normal-spherical-lens)  
*Where:* [`mathdot/research/bent-normal-cosine-lens-gpu`](https://github.com/kasherdata/Mathdot/tree/10cdc23a4c55dacea6cd0e94ca63c37d38bee14e/mathdot/research/bent-normal-cosine-lens-gpu), branch `review/bent-normal-cosine-lens-gpu`, commit 10cdc23a4c, 2026-12-29

<a id="binary-direct-lighting-filmstrip"></a>
**Binary authored material mixtures: direct-light filmstrip.** If each texel is one of two known materials, shade both and mix by share, instead of mixing roughness and normals. Exact for direct light.  
*From its notes:* HOLD for specialist material API and GPU proof. … Rendered comparison frame 4, reference/import roughness/moment/oracle/dual class panels all displayed through the same Reinhard-like mapping. … Tone metric is RMSE after common display mapping; temporal metric is error difference across successive frames rather than full perceptual flicker metric. … Binary plate: R8 coverage display RMSE 0.00030123, linear RMSE 0.0022042, max HDR-channel error 0.034760.  
*Sources:* [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.](https://docs.godotengine.org/en/latest/tutorials/3d/3d_antialiasing.html)  
*Related:* [native-direct-binary-material-variants](#native-direct-binary-material-variants)  
*Where:* [`mathdot/research/binary-direct-lighting-filmstrip`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/binary-direct-lighting-filmstrip), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="brushed-metal-energy-appearance"></a>
**Gameplay-size brushed rough metal: anisotropic directional energy.** Energy that rough brushed metal loses to repeated bounces, by direction. Small at game size.  
*From its notes:* Native GGX anis direct D/G uses aspect sqrt(1−.9 anisotropy), ax=rough²/aspect, ay=rough²aspect; the specular contribution multiplies energy_compensation. … Metallic F90=1 in this authored full-metal domain; … Optional warped DFG also lacks anis inputs. … Actual visible source-shaped native under-compensation darkens brushed region relative to full paths even at this small display scale (native max21–29/255 for anis cases, 2-axis max13–19).  
*Sources:* [eheitzresearch.wordpress.com/240-2/](https://eheitzresearch.wordpress.com/240-2/), [jo.dreggn.org/2016_microfacets.pdf](https://jo.dreggn.org/2016_microfacets.pdf), [google.github.io/filament/Filament.html](https://google.github.io/filament/Filament.html)  
*Related:* [ggx-multiple-scatter-azimuth](#ggx-multiple-scatter-azimuth)  
*Where:* [`mathdot/research/brushed-metal-energy-appearance`](https://github.com/kasherdata/Mathdot/tree/e32184014768852b588c16976442c4f5df1650c9/mathdot/research/brushed-metal-energy-appearance), branch `review/grumbus-brushed-metal-energy-appearance`, commit e321840147, 2026-12-30

<a id="burley-diffuse-halfvector-free"></a>
**Burley diffuse-only lighting without an explicit half vector.** Burley diffuse light without computing the half vector. Same result, tiny saving.  
*From its notes:* For directional scene_forward_clustered.glsl:2808–2810 A=0 if soft shadows disabled, otherwise packed directional size. … Omni/spot in shared lights: size starts0 and set if corresponding soft shadow and positive authored size (496–503,806–811). … Strong full highp normalized baseline also needed; exact quotient can have same end result at lower nominal work but no speed guarantee. … Therefore no claim of common game failure frequency.  
*Sources:* [disneyanimation.com/publications/physically-based-shading-at](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/)  
*Related:* [f82-direct-band-certificate](#f82-direct-band-certificate)  
*Where:* [`mathdot/research/burley-diffuse-halfvector-free`](https://github.com/kasherdata/Mathdot/tree/99bb39ff0d4d666845326dce8cca0b1ddbd0e555/mathdot/research/burley-diffuse-halfvector-free), branch `review/grumbus-burley-diffuse-halfvector-free`, commit 99bb39ff0d, 2026-12-29

<a id="c-authored-weave-native-fixture"></a>
**Authored periodic weave — isolated 24KB warped direct hardware fixture.** A 24 KB table for woven cloth highlights, packed for real hardware sampling. Error about 3.4 to 6.5 % on the cases it accepts; best for silk. Ready to run on a graphics card, not run.  
*From its notes:* Silk-like authored material is the promising practical candidate. … Linen modest, velvet normal-only wins, narrow glint/flat/curved/phase-unresolved materials remain outside this quality tier. … 64×64 actual synthetic heightfield samples: opaque 2×2 periodic envelope of crimped warp/weft top yarns, analytic local normals/tangents/color/area, direct anisotropic GGX with height-correlated Smith and local diffuse plus authored Charlie-like fuzz, fresh geometric shadow ray marches.  
*Sources:* [cs.cornell.edu/~srm/publications/TOG12-cloth.html](https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html), [cs.princeton.edu/~smr/papers/brdf_change_of_variables/](https://www.cs.princeton.edu/~smr/papers/brdf_change_of_variables/), [gfx.cs.princeton.edu/proj/appear/](https://gfx.cs.princeton.edu/proj/appear/)  
*Related:* [authored-weave-compact-conditional](#authored-weave-compact-conditional)  
*Where:* [`mathdot/checks/authored-weave-native-fixture`](https://github.com/kasherdata/Mathdot/tree/2244e75f1e31b11156af05276a10689762c9fd79/mathdot/checks/authored-weave-native-fixture), branch `review/authored-weave-native-fixture`, commit 2244e75f1e, 2026-12-30

<a id="c-eon-bmap-native-fixture"></a>
**One-map authored EON B-roughness native BC7 fixture.** Mipmaps of rough matte materials (EON diffuse) lose color; storing one extra compressed map with the right averaged coefficient cuts far-away error (LOD 4: .32 to .03 %). Small to begin with. Hardware test ready, not run.  
*From its notes:* Optional research-only material/import technique. … Original white LOD4.1 relative projected RMS raw r .3207%, B .0288%, temporal derivative .7219% → .1948%. … LOD6.5 .3326%→.0139%, motion .7708%→.0383%. … Actual independent negative controls mixed pigment correlated with r: scalar proxy fails 11.36% projected RMS; mixed normal ±2° 7.85%, ±5°12.63%, ±15°24.75% (visibility-inclusive adversarial near horizon).  
*Sources:* [jcgt.org/published/0014/01/06/](https://jcgt.org/published/0014/01/06/), [learn.microsoft.com/windows/win32/direct3d11/bc7-format](https://learn.microsoft.com/windows/win32/direct3d11/bc7-format)  
*Related:* [eon-bc7-positive-coefficients](#eon-bc7-positive-coefficients), [rough-diffuse-coefficient-mips](#rough-diffuse-coefficient-mips), [c/eon-coefficient-native-fixture](#c-eon-coefficient-native-fixture)  
*Where:* [`mathdot/checks/eon-bmap-native-fixture`](https://github.com/kasherdata/Mathdot/tree/0b95d1ac24ee00728010f668e34fae310d2d4675/mathdot/checks/eon-bmap-native-fixture), branch `review/eon-bmap-native-fixture`, commit 0b95d1ac24, 2026-12-30

<a id="c-eon-coefficient-native-fixture"></a>
**EON co-normal coefficient mip hardware fixture.** Same idea with full coefficient maps: correlated color and roughness at LOD 4 is off by .05 % instead of 2.7 %. Hardware test ready, not run.  
*From its notes:* No production, PC, F82 or claimed source changes. … At binary LOD4.1 moving sequence positive9 FP16+published quartic relative RMS .0402%, ordinary EON7.17%, Burley12.90%; adjacent-time derivative error .0935%/13.77%/29.91%. … At binary random LODs, positive9 .0586% vs ordinary9.14%. … Smooth ordinary EON already .0122% and wins over full9 floor .030%, so select ordinary.  
*Sources:* [jcgt.org/published/0014/01/06/](https://jcgt.org/published/0014/01/06/)  
*Related:* [c/eon-bmap-native-fixture](#c-eon-bmap-native-fixture)  
*Where:* [`mathdot/checks/eon-coefficient-native-fixture`](https://github.com/kasherdata/Mathdot/tree/f6a92bd896a2e47096c4bc1726eca92c3050e069/mathdot/checks/eon-coefficient-native-fixture), branch `review/eon-coefficient-native-fixture`, commit f6a92bd896, 2026-12-30

<a id="c-isotropic-dust-native-fixture"></a>
**Isotropic dust material — isolated RG16F hardware acceptance fixture.** A thin dust layer on a material from a small transport table; matched table error at most .32 %, but mixing up tables gives up to 10 %. Not run on hardware.  
*From its notes:* No native engine patch, no game/PC/GPU dispatch, no real powder measurements, no frame-time claim. … Each of 20 profiles is 16×16, nonuniform cosine grid x_i=.035+.96(1-cos(pi i/15))/2. … RG16F 16×320, raw little-endian 20,480 bytes. … On 14 paired profile cases, wrong-table relative L2 up to2.76% and single-query relative error up to10.41%, while correctly paired max .3182% L2.  
*Sources:* [graphics.stanford.edu/papers/subsurface/](https://graphics.stanford.edu/papers/subsurface/), [cave.cs.columbia.edu/old/publications/pdfs/Sun_TVCG07.pdf](https://cave.cs.columbia.edu/old/publications/pdfs/Sun_TVCG07.pdf), [onlinelibrary.wiley.com/doi/full/10.1111/cgf.14348](https://onlinelibrary.wiley.com/doi/full/10.1111/cgf.14348)  
*Related:* [isotropic-dust-layer-transport](#isotropic-dust-layer-transport)  
*Where:* [`mathdot/checks/isotropic-dust-native-fixture`](https://github.com/kasherdata/Mathdot/tree/ee9204c23f36194dd922c00b079d40c25e9091fa/mathdot/checks/isotropic-dust-native-fixture), branch `review/isotropic-dust-native-fixture`, commit ee9204c23f, 2026-12-30

<a id="c-scratch-cavity-native-fixture"></a>
**Authored scratch compact hardware fixture — research, HOLD general runtime.** Compact table for metal scratches with several bounces in the groove. Selected error near zero, against 20 to 146 % for a whole-groove shortcut. For authored scratches only; not run on hardware.  
*From its notes:* Its independent 3D endcap/2D reflection controls, visual SVG, and full derivation remain there. … Right-angle retroreflection at near widths .025/.12/.5 periods, selected relative RMS ~2e−8/2.1e−7/8.4e−7 vs whole groove 146%/60.4%/20.55%, optimistic fitted normal/anisotropic GGX 85.3%/81.1%/80.9%. … At 8 periods whole groove ~.095%; at 25 ~.0037% in right-angle retro prior. … 5820 rows, expected size input 1,024,320 bytes, output 279,360 bytes.  
*Sources:* [minhkim.org/siggraphasia2018p3/index.html](https://www.minhkim.org/siggraphasia2018p3/index.html)  
*Related:* [authored-scratch-cavity-footprint](#authored-scratch-cavity-footprint)  
*Where:* [`mathdot/checks/scratch-cavity-native-fixture`](https://github.com/kasherdata/Mathdot/tree/da5879a36064fe68f19eca3283d189f33eb0a39c/mathdot/checks/scratch-cavity-native-fixture), branch `review/scratch-cavity-native-fixture`, commit da5879a360, 2026-12-30

<a id="conditional-normalmap-microglints"></a>
**Actual mapped microglints: bounded distribution vs conditional radiance cache.** Sparkle from real normal maps: filtering the shaded light beats compact statistics of normals.  
*From its notes:* Decision: HOLD compact empirical clusters as a general normal-map replacement. … Independently sample 96 actual moving footprints at double reference subtexel density (384×384 actual normal-map queries for width24), tone RMS .000980/.001260, worst1% .003345/.003547 main. … Logical dense work only ~8–9% reduced vs 36,864 per pixel. … Subtexel 2× cache is strikingly better at lower logical shade count than raw64 (excluding SAT/filter/memory), 4× better still.  
*Sources:* [rgl.epfl.ch/publications/Yan2014Rendering](https://rgl.epfl.ch/publications/Yan2014Rendering), [rgl.s3.eu-central-1.amazonaws.com/media/papers/Yan2014Render](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Yan2014Rendering.pdf), [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [xavierchermain.github.io/publications/glint-anti-aliasing](https://xavierchermain.github.io/publications/glint-anti-aliasing) and 1 more in the notes  
*Where:* [`mathdot/research/conditional-normalmap-microglints`](https://github.com/kasherdata/Mathdot/tree/d349077d2aa789dca0c45911dbae1e4a852b036c/mathdot/research/conditional-normalmap-microglints), branch `review/conditional-normalmap-microglints`, commit d349077d2a, 2026-12-30

<a id="decal-normal-overlay-semantics"></a>
**Decal normal overlay semantics — optional additive quality specialist (HOLD).** Let a decal add its bumps to the surface instead of replacing them.  
*From its notes:* Source and standalone illustrative analytical rendering only. … L1690–1702 decodes RG reconstructing positive Z, transforms into view space using projector basis and normalizes mix with current material normal. … Thus the ordinary operation is intended replacement under coverage. … sheet.svg is an exact pair of 640×360 illustrations stacked at 1:1 scale (each image is embedded PNG, no enlargement or cropping).  
*Sources:* [jcgt.org/published/0009/03/04/paper.pdf](https://jcgt.org/published/0009/03/04/paper.pdf), [blog.selfshadow.com/publications/blending-in-detail/](https://blog.selfshadow.com/publications/blending-in-detail/)  
*Related:* [decal-zero-weight-companion-samples](speed.md#decal-zero-weight-companion-samples)  
*Where:* [`mathdot/research/decal-normal-overlay-semantics`](https://github.com/kasherdata/Mathdot/tree/f09471c792a4853eb55815578c736623c92f2dd9/mathdot/research/decal-normal-overlay-semantics), branch `review/decal-normal-overlay-semantics`, commit f09471c792, 2026-12-31

<a id="dfg-coupled-log"></a>
**Coupled-log grazing DFG coordinates — research only / HOLD.** Better spacing for the reflection table near grazing views. Mixed results; held back.  
*From its notes:* This directory records an isolated numerical experiment, not an engine implementation. … Supplemental atlas 32×64 (8,192 bytes RG16F): v∈[.0001,.03125], log v normalized to x, blend to ordinary aligned sampling from v=.015625 to .03125 with 1-smoothstep. … Global atlas 128² (65,536 bytes): x=.5log(v/.0001)/log(10000)+.5(v-.0001)/.9999. … Worst remaining supplemental regression is v=1,r=1 outside patch, old error .#→.#, delta +.# (recorded exact in results).  
*Where:* [`mathdot/research/dfg-coupled-log`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/dfg-coupled-log), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="dynamic-direction-microglint-cache"></a>
**Dynamic-direction microglint source cache: sparse current-radiance rebuild.** Sparkle cache that rebuilds a few tiles when the light turns. Specialist.  
*From its notes:* Review / optional authored specialist; no native runtime integration yet. … CPU measured from actual encoded and interpolated 512² RG8 XY normal maps, real bilinear mapped GGX/Hammon specular shades, 192×144 moving UV footprints, independent moving directional light AND eye directions. … It is not a recommended dynamic algorithm. … B2 saves 58.7% actual shaded samples vs strong uniform4, with +0.74% mean tone error, similar temporal residual.  
*Related:* [dynamic-microglint-native-fixture](#dynamic-microglint-native-fixture)  
*Where:* [`mathdot/research/dynamic-direction-microglint-cache`](https://github.com/kasherdata/Mathdot/tree/85ce3f855929acfa49330a1edc5a414f9f7451a6/mathdot/research/dynamic-direction-microglint-cache), branch `review/dynamic-direction-microglint-cache`, commit 85ce3f8559, 2026-12-30

<a id="dynamic-microglint-native-fixture"></a>
**Native-ready dynamic microglint cache acceptance (review only).** Hardware test for the sparkle cache; never run.  
*From its notes:* Six stand-alone actual GLSL stages compiled with libshaderc on cloud; … Python preparation/scoring sources parsed and shader-shaped quantified CPU preflight executed (below). … Mode2: ordinary full4 actual 2048² field (separate high-quality storage baseline); mode3: finite 8× actual 4096² field, optional heavy native reference, not recommended on every run. … Source guard result rare fractions 84.4498%,79.0909%,65.3225%,43.2800%,20.9393%; broad forced ~1.13–3.74%, actual authorized0.  
*Sources:* [docs.godotengine.org/en/stable/classes/class_renderingdevice](https://docs.godotengine.org/en/stable/classes/class_renderingdevice.html)  
*Related:* [dynamic-direction-microglint-cache](#dynamic-direction-microglint-cache), [game-scale-normalmap-glint-gate](#game-scale-normalmap-glint-gate)  
*Where:* [`mathdot/research/dynamic-microglint-native-fixture`](https://github.com/kasherdata/Mathdot/tree/7a05f1b1fe8f037da8f3879701ea3fdf21e988e2/mathdot/research/dynamic-microglint-native-fixture), branch `review/dynamic-microglint-native-fixture`, commit 7a05f1b1fe, 2026-12-30

<a id="eon-bc7-positive-coefficients"></a>
**Native BC7 EON coefficient mips — actual compressed bytes, selective result.** Compressed coefficient maps for rough matte materials: .04 % instead of .33 % error far away, slightly worse up close.  
*From its notes:* Synthetic co-normal opaque diffuse-only materials; no specular or arbitrary normal map changes. … White LOD4.1 moving RMS .0388% versus ordinary BC7 r .330%, adjacent-time error .204% versus .717%. … Near LOD0 ordinary slightly better (.0844% vs .0941%), because compression noise dominates when little area averaging. … .85 gray LOD4.1 .0680% vs .3263%; dark .0247% vs .3680%; mixed tint .0830% vs .3178%; all same bandwidth/fetch count as ordinary scalar BC7.  
*Sources:* [jcgt.org/published/0014/01/06/](https://jcgt.org/published/0014/01/06/), [learn.microsoft.com/windows/win32/direct3d11/bc7-format](https://learn.microsoft.com/windows/win32/direct3d11/bc7-format), [learn.microsoft.com/windows/win32/direct3d11/bc7-format-mode](https://learn.microsoft.com/windows/win32/direct3d11/bc7-format-mode-reference)  
*Related:* [c/eon-bmap-native-fixture](#c-eon-bmap-native-fixture), [rough-diffuse-coefficient-mips](#rough-diffuse-coefficient-mips)  
*Where:* [`mathdot/research/eon-bc7-positive-coefficients`](https://github.com/kasherdata/Mathdot/tree/72d8531cb1098d20cebed0a297590e697cfb5082/mathdot/research/eon-bc7-positive-coefficients), branch `review/eon-bc7-positive-coefficients`, commit 72d8531cb1, 2026-12-30

<a id="finite-grating-fejer-footprint"></a>
**Guarded finite diffraction-grating footprint integral (HOLD).** Rainbow colors of a disc or engraved grating, averaged over the pixel in closed form.  
*From its notes:* MEMS Tunable Diffraction Grating for Spaceborne Imaging Spectroscopic Applications (2017), Eq. … Near peak when corrected bound is worse than delta bound, choose tighter delta enclosure (error =min(.5, cot/(pi N))). … Gate mean density error =.001, else refuse. … Gauss-Legendre mean-error bound C_m N [2pi(N-1+duty)(b-a)]^(2m), C_m=(m!)^4/[(2m+1)((2m)!)^3].  
*Sources:* [arXiv 1409.2844](https://arxiv.org/abs/1409.2844), [scielo.org.mx/scielo.php?pid=S0035-001X2011000100002&script=](https://www.scielo.org.mx/scielo.php?pid=S0035-001X2011000100002&script=sci_arttext), [pmc.ncbi.nlm.nih.gov/articles/PMC5677247/](https://pmc.ncbi.nlm.nih.gov/articles/PMC5677247/)  
*Related:* [virtual-phase-grating-color](#virtual-phase-grating-color)  
*Where:* [`mathdot/research/finite-grating-fejer-footprint`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/finite-grating-fejer-footprint), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="fluorescence-depth-spectral-factor"></a>
**Guarded spectral-depth factorization of one-generation fluorescence (HOLD).** Glowing dyes: light absorbed at one color and sent out at another, split into depth and color parts.  
*From its notes:* Distinct from ordinary thin-film interference, elastic layered BRDF, diffuse two-flux transport, pigment mixing and the dipole sampler. … Use 0.05% quadrature allowance if truncated, otherwise full 0.1%. … Hybrid solves 1,252 (186 extra, 65 truncated controls), 468 direct fallback; max L1 relative .04936%, max channel .08716%, zero violations. … Unguarded rank1 on even accepted-domain data up to 39.76% L1 error, ignoring emission attenuation up to 125.4% overestimate.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/23201789/](https://pubmed.ncbi.nlm.nih.gov/23201789/), [opg.optica.org/ao/abstract.cfm?uri=ao-14-7-1627/](https://opg.optica.org/ao/abstract.cfm?uri=ao-14-7-1627/), [pubmed.ncbi.nlm.nih.gov/34032610/](https://pubmed.ncbi.nlm.nih.gov/34032610/)  
*Where:* [`mathdot/research/fluorescence-depth-spectral-factor`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/fluorescence-depth-spectral-factor), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-beckmann-mixture"></a>
**Physically calibrated mixture closure and scalar roughness quadrature.** Combine several small slopes into one highlight with the right energy.  
*From its notes:* Original synthetic experiment on a common tangent-plane Beckmann Gaussian-slope mixture; not a GGX implementation or evidence of general material behavior. … First model uses density P(s) / h_z^4, Smith Lambda(w)=E[max(0,-w_z-w_xy·S)]/w_z, Gaussian component positive-part integral, correlated Smith G2=1/(1+LambdaL+LambdaV), Schlick Fresnel. … Hermite interpolation gives smooth scalar-function error ≤sup/f''''/ R/24 over validated support.  
*Sources:* [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [jcgt.org/published/0003/02/03/](https://jcgt.org/published/0003/02/03/)  
*Related:* [cross-lane-synthesis](math.md#cross-lane-synthesis)  
*Where:* [`mathdot/research/frontier-beckmann-mixture`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-beckmann-mixture), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-crossed-ridge-modes"></a>
**Four authored slope modes: compact joint moments (CPU fixture).** Crossed brush lines store four slopes and their shares, instead of one blurred average.  
*From its notes:* For a known material with Cartesian crossed ridge support (±A,±B), encode three linear probabilities x=P(sx=+A), y=P(sy=+B), j=P(sx=+A,sy=+B). … Joint occupancy in (--,-+,+-,++) order is (1-x-y+j,y-j,x-j,j). … 24 texels independently generated per material with random occupancies. … Four known-support families: correlated Cartesian, independent per source texel, binary source, cross-axis support; one out-of-model ±30% per-texel amplitude stress with incorrectly assumed fixed support.  
*Sources:* [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [perso.liris.cnrs.fr/ostrom/publications/pdf/SAsia2013-LEADR.](https://perso.liris.cnrs.fr/ostrom/publications/pdf/SAsia2013-LEADR.pdf)  
*Related:* [frontier-ridge-moment-packing](textures.md#frontier-ridge-moment-packing)  
*Where:* [`mathdot/research/frontier-crossed-ridge-modes`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-crossed-ridge-modes), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-layered-optics"></a>
**Order-aware translucent materials (CPU research prototype).** The order of see-through layers matters; a small correction term keeps front and back different.  
*From its notes:* A two-flux Kubelka–Munk optical layer is described by positive absorption and scattering. … Composition order matters: two materials with the same total absorption/scattering need not reflect the same amount from either face. … Hybrid 50.6% lower RMS and 50.0% lower temporal RMS versus equally sized two-half; not better than best 8-float baseline. … Worst per-component error .44592 vs .58122: not universally small.  
*Sources:* [doi 10.1364/josaa.21.001942](https://doi.org/10.1364/josaa.21.001942), [doi 10.1016/j.physrep.2008.11.001](https://doi.org/10.1016/j.physrep.2008.11.001), [opg.optica.org/josa/abstract.cfm?uri=josa-58-8-1023](https://opg.optica.org/josa/abstract.cfm?uri=josa-58-8-1023)  
*Where:* [`mathdot/research/frontier-layered-optics`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-layered-optics), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="frontier-positive-emitter-profile"></a>
**Positive polynomial radial emitter approximation (CPU follow-up).** Brightness across a lamp's disk as a curve that can't go negative.  
*From its notes:* For normalized disk radial squared radius t∈[0,1], a quadratic Bernstein polynomial with nonnegative coefficients is nonnegative everywhere. … Fit three coefficients by enumerating the seven nonempty active faces of a constrained least-squares fit (257 samples). … Classical degree-two Bernstein samples f(0),f(.5),f(1) provide a comparator. … Root summed per-profile median CPU times sampled256 80.86ms, L1 hybrid90.96ms, worker reported different costs; no speed or GPU claim.  
*Sources:* [doi 10.1007/s00025-022-01680-x](https://doi.org/10.1007/s00025-022-01680-x), [math.purdue.edu/~zhan1966/research/paper/positive_polynomial](https://www.math.purdue.edu/~zhan1966/research/paper/positive_polynomial_approximation.pdf)  
*Where:* [`mathdot/research/frontier-positive-emitter-profile`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-positive-emitter-profile), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="ggx-cap-mobius-guard"></a>
**Guarded no-fit spherical-pivot GGX cap visibility (white-environment specialist).** How much of a highlight stays visible inside a cone, by a sphere transform without a table. For polished, frontal views.  
*From its notes:* HOLD runtime integration; promising optional polished frontal material, not general indirect lighting. … No-fit pivot matches actual GGX close to normal view for glossy surfaces, broad roughness fails. … Multiplying these extrema yields lower and upper g=K/(D_radial f0) on each u bin, for every φ and parameter in the rectangle. … Integration by parts with CDF error in [−gap,0] yields absolute visibility error≤maximum gap (not 2×; upward/downward separately).  
*Sources:* [arXiv 1510.07679](https://arxiv.org/abs/1510.07679), [research.activision.com/publications/archives/atvi-tr-16-01p](https://research.activision.com/publications/archives/atvi-tr-16-01practical-realtime-strategies-for-accurate-indirect-occlusion), [activision.com/cdn/research/siggraph_2018_opt.pdf](https://www.activision.com/cdn/research/siggraph_2018_opt.pdf), [google.github.io/filament/Filament.html](https://google.github.io/filament/Filament.html) and 2 more in the notes  
*Where:* [`mathdot/research/ggx-cap-mobius-guard`](https://github.com/kasherdata/Mathdot/tree/0c4939d4616c6c3d1216ac5042b422279ac25d5c/mathdot/research/ggx-cap-mobius-guard), branch `review/ggx-cap-mobius-guard`, commit 0c4939d461, 2026-12-29

<a id="ggx-cone-roughness-moment"></a>
**One-map GGX finite cone moment (specialist, HOLD general runtime).** One stored value gives the average highlight over a small round lamp. Specialist.  
*From its notes:* At r1=.15,r2=.8 half each, anchor10° mean p=.47815 and uniform r=.30232 share same p; at .1×t, masses .30188 vs .08394, at10×t .57544 vs .90160. … For 5° binary Hammon .04 anchor median ordinary89.43%, decoded p .0044%, simple mass .0024%, conservative midpoint .047%; across 9 widths still 20–40% median error for binary no gate. … Off-normal view with source centered on mirror: observed at65° roughly64–70% error, at40°6–12%; no proof for even small tilt.  
*Sources:* [cs.cornell.edu/~srm/publications/EGSR07-btdf.html](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.html), [jcgt.org/published/0003/02/03/](https://jcgt.org/published/0003/02/03/), [eheitzresearch.wordpress.com/757-2/](https://eheitzresearch.wordpress.com/757-2/)  
*Where:* [`mathdot/research/ggx-cone-roughness-moment`](https://github.com/kasherdata/Mathdot/tree/db93f05d1242704f4f9c75fd5842b1e888440b0a/mathdot/research/ggx-cone-roughness-moment), branch `review/ggx-cone-roughness-moment`, commit db93f05d12, 2026-12-30

<a id="ggx-multiple-scatter-azimuth"></a>
**Positive angular multiple-scattering GGX correction: conditional research.** Repeated bounces on rough metal by direction, always positive. Better for uneven light, some cases worse.  
*From its notes:* 2016 Smith multiple scattering, paper, Filament technical notes with Kulla–Conty and Turquin compensation. … Original JavaScript independent reconstruction from math. … Kulla–Conty adds reciprocal lobe (1−E_i)(1−E_o)/(π(1−Eavg)) times q, q=Favg² Eavg/(1−Favg(1−Eavg)), Favg=(1+20F0)/21. … Correctly preserves white-furnace energy for F0=1.  
*Sources:* [eheitzresearch.wordpress.com/240-2/](https://eheitzresearch.wordpress.com/240-2/), [jo.dreggn.org/home/2016_microfacets.pdf](https://jo.dreggn.org/home/2016_microfacets.pdf), [google.github.io/filament/Filament.md.html](https://google.github.io/filament/Filament.md.html)  
*Related:* [brushed-metal-energy-appearance](#brushed-metal-energy-appearance)  
*Where:* [`mathdot/research/ggx-multiple-scatter-azimuth`](https://github.com/kasherdata/Mathdot/tree/55d8d2dca1ecafdd4ff46ede9e56be8b9a3d8840/mathdot/research/ggx-multiple-scatter-azimuth), branch `review/grumbus-ggx-multiple-scatter-azimuth`, commit 55d8d2dca1, 2026-12-30

<a id="ggx-table-format-interpolation"></a>
**GGX table format/interpolation audit — research only.** What table size, number format and blending each add to the error of the reflection table.  
*From its notes:* Schlick-Smith k=r²/2; channels (Fc weighted, total weight), not the workshop correlated Smith (non-Fresnel weighted, Fresnel weighted). … Consumer scene_forward_clustered.glsl#L2376-L2379 clamps NoV to [.0001,1]. scene_forward_clustered_inc.glsl#L523-L534 samples usual lookup at (NoV,1-r), linear clamp, LOD0, already includes optional warped DFG fourth-root view and sqrt roughness endpoint atlas, ascending y. … Smaller node error alone cannot establish full image quality.  
*Related:* [native-ggx-table-sampler](#native-ggx-table-sampler), [measured-material-tier-selector](textures.md#measured-material-tier-selector)  
*Where:* [`mathdot/research/ggx-table-format-interpolation`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ggx-table-format-interpolation), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="google-atomic-translucent-sheet"></a>
**Positive atomic micro-thickness filtering for translucent sheets.** Thin leaves or paper of varied thickness: replace the spread by a few thickness values with positive weights.  
*From its notes:* Leaves, petals, thin scattering dyed membranes and fabric-like sheets can show spatially varying transmitted light, especially under moving backlighting. … Squared monic orthogonal polynomial norm ρ_n=∏_{j=1}^n β_j² gives exact-real Gaussian error bound … Dense table compared to finer cluster C96,N64: 192 held-out normalized diffuse values RMSE .001018, max .002900; coarse subsampled (65×17×17) max .005651. … Symmetric reciprocal error ≤2.22e−16 after ideal interpolation.  
*Sources:* [arXiv 2606.21391](https://arxiv.org/abs/2606.21391), [cs233.stanford.edu/papers/subsurface/](https://cs233.stanford.edu/papers/subsurface/), [cg.tuwien.ac.at/research/publications/2007/Habel_2007_RTT/](https://www.cg.tuwien.ac.at/research/publications/2007/Habel_2007_RTT/), [cg.tuwien.ac.at/research/publications/2007/Habel_2007_RTT/Ha](https://www.cg.tuwien.ac.at/research/publications/2007/Habel_2007_RTT/Habel_2007_RTT-Preprint.pdf) and 2 more in the notes  
*Related:* [thin-sheet-positive-transport](nature.md#thin-sheet-positive-transport)  
*Where:* [`mathdot/research/google-atomic-translucent-sheet`](https://github.com/kasherdata/Mathdot/tree/0a3c94d78e712dccce0380f560f47de0ae4b508c/mathdot/research/google-atomic-translucent-sheet), branch `review/google-atomic-translucent-sheet`, commit 0a3c94d78e, 2026-12-29

<a id="google-quadratic-film-footprint"></a>
**Curvature-aware thin-film microtexture filtering — special-affine proof transfer.** Soap-film colors averaged over changing thickness in the pixel.  
*From its notes:* A small amount of exact curvature information can generate infinitely resolution-independent optical interference detail instead of pre-baked color texels. … Strong independent 3×3,5×5,7×7 Gauss-Hermite point quadrature against same direct point LUT; … 4,534,920 bytes (~4.32 MiB) per RGBA16F palette, 17×513×65, seven trilinear fetches (up to 56 texels before cache) plus local 7 conditional mean/variance evals. … Coarse subsampled 9×257×33 table 610,632 bytes (~.58MiB).  
*Sources:* [arXiv 2510.09612](https://arxiv.org/abs/2510.09612), [doi 10.1145/3072959.3073620](https://doi.org/10.1145/3072959.3073620), [doi 10.1103/PhysRevB.6.4370](https://doi.org/10.1103/PhysRevB.6.4370), [belcour.github.io/blog/research/publication/2017/05/01/brdf-](https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html) and 3 more in the notes  
*Related:* [thin-film-optical-path-filter](#thin-film-optical-path-filter)  
*Where:* [`mathdot/research/google-quadratic-film-footprint`](https://github.com/kasherdata/Mathdot/tree/bac64137e71c32db35cc3f7b5f9f3b5f4453a484/mathdot/research/google-quadratic-film-footprint), branch `review/google-quadratic-film-footprint`, commit bac64137e7, 2026-12-29

<a id="google-spectral-palette-projection"></a>
**Certified direct spectral color projection for authored light palettes.** Right colors of known pigments under colored lamps, from stored spectra; RGB alone can't know them.  
*From its notes:* Jakob & Hanika, A Low-Dimensional Function Space for Efficient Spectral Upsampling, 2019: compact smooth bounded spectral upsampling of RGB. … Vector XYZ error ≤ M sqrt(sum R_j²); light factors computable offline or on-the-fly for newly supplied full SPD. … CFI held33×105=3465: RGB .099194 XYZ RMSE (display .13338, mean ΔE76 18.46); nonnegative input RGB .112396; standard 8 PCA .014502 (display .01484, ΔE76 1.458), bounded least-squares knots .024440, clipped PCA .014502.  
*Sources:* [arXiv 2504.09139](https://arxiv.org/abs/2504.09139), [doi 10.25039/CIE.DS.wi5idbqu](https://doi.org/10.25039/CIE.DS.wi5idbqu), [doi 10.25039/CIE.DS.yzfhz3cm](https://doi.org/10.25039/CIE.DS.yzfhz3cm), [doi 10.25039/CIE.DS.xvudnb9b](https://doi.org/10.25039/CIE.DS.xvudnb9b) and 6 more in the notes  
*Related:* [virtual-phase-grating-color](#virtual-phase-grating-color)  
*Where:* [`mathdot/research/google-spectral-palette-projection`](https://github.com/kasherdata/Mathdot/tree/96de33682ab176c3851c76c9b5bcd47ffd6f0454/mathdot/research/google-spectral-palette-projection), branch `review/google-spectral-palette-projection`, commit 96de33682a, 2026-12-29

<a id="google-wet-porous-rational-moments"></a>
**Wet porous surfaces: bounded all-order reflectance in filtered textures.** Why wet stone and cloth look darker, with all inner bounces, in filterable maps.  
*From its notes:* Lekner & Dorf, Why some things are darker when wet, Applied Optics 1988, DOI 10.1364/AO.27.001278: diffuse returns and reduced relative IOR as mechanisms. … The bare porous part is (1−p)A/[π(1−pA)]. … New same-count preweighted midpoint .000425403 max .00984458, 72% lower RMSE vs strong fit, 10,367/10,500 interval width≤.01, no observed interval failures. … Positive half-packed 3 moments: RMSE .00071454, max .00471385, 14,412/15,000 full interval width≤.01, zero observed failures.  
*Sources:* [doi 10.1364/AO.45.008753](https://doi.org/10.1364/AO.45.008753), [arXiv 2203.11835](https://arxiv.org/abs/2203.11835), [doi 10.1007/s00371-020-01963-w](https://doi.org/10.1007/s00371-020-01963-w), [arXiv 2209.06574](https://arxiv.org/abs/2209.06574) and 3 more in the notes  
*Where:* [`mathdot/research/google-wet-porous-rational-moments`](https://github.com/kasherdata/Mathdot/tree/ee450c3a887ad0e8135e6f6121c5fe0a41f1f825/mathdot/research/google-wet-porous-rational-moments), branch `review/google-wet-porous-rational-moments`, commit ee450c3a88, 2026-12-29

<a id="granular-glint-range-index"></a>
**Authored granular glint range index and exact shutter exposure.** Exact glitter count per pixel and shutter time from an index over angle and place.  
*From its notes:* Standalone original synthetic research, source baseline #. … Current Mathdot normal map/roughness controls are doc/classes/BaseMaterial3D.xml:309–319,375. … Angular-bin-first groups by normal component bins, then sparse 8×8 spatial tiles, exact raw normal membership and fractional area at boundary. … Coherent 64-sample reference approx RMS .203/.323/.447/.449 by widths2/8/24/48, temporal error .268/.451/.499/.487.  
*Sources:* [doi 10.1145/2897824.2925915](https://doi.org/10.1145/2897824.2925915), [rgl.epfl.ch/publications/Yan2014Rendering](https://rgl.epfl.ch/publications/Yan2014Rendering), [cs.cornell.edu/projects/stochastic-sg14/](https://www.cs.cornell.edu/projects/stochastic-sg14/), [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/) and 1 more in the notes  
*Where:* [`mathdot/research/granular-glint-range-index`](https://github.com/kasherdata/Mathdot/tree/5201719d90783a7c60fe3d105ebf588a0af2d12d/mathdot/research/granular-glint-range-index), branch `review/grumbus-granular-glint-range-index`, commit 5201719d90, 2026-12-29

<a id="guarded-gaussian-slope-closure"></a>
**Guarded Gaussian closure for authored normal-map slope microgeometry (CPU research).** Highlight on fine bumps from the mean and spread of slopes, used only where the slopes are close to a bell curve: 89 to 95 % less error on accepted cases.  
*From its notes:* Marc Olano and Antoine North, Normal Distribution Mapping, . … LEAN already uses common tangent-space slope means and second moments to filter Gaussian specular lobes. … The bound is for K only, not actual RGB error or full BRDF, especially not near grazing. … 51,520 accepted queries: mean absolute error 0.00005949, mean-normal baseline 0.00117994, isotropic variance baseline 0.00053810 (95.0% and 88.9% lower respectively).  
*Sources:* [userpages.cs.umbc.edu/olano/papers/lean/lean.pdf](https://userpages.cs.umbc.edu/olano/papers/lean/lean.pdf), [userpages.cs.umbc.edu/olano/papers/ndm/ndm.pdf](https://userpages.cs.umbc.edu/olano/papers/ndm/ndm.pdf)  
*Related:* [proof-log-roughness-ggx](#proof-log-roughness-ggx)  
*Where:* [`mathdot/research/guarded-gaussian-slope-closure`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/guarded-gaussian-slope-closure), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="guarded-smith-visibility-means"></a>
**Height-correlated Smith visibility means — HOLD standalone renderer change.** Compares Godot's cheap highlight shadowing term with the full one: at most 5.7 % apart. No change advised.  
*From its notes:* Heitz 2014, Understanding Masking-Shadowing, actual Eq72 GGX Λ and Eq99 height-correlated G2 read. … This model neglects directional correlation and full multiple scattering; height-correlated is not universal exact real-world material. … Relative visibility error ≤1−sqrt(.5)/.75≈5.72% since δ/c²≤.5. min(N,R) likewise upper. … If desired, certified chord error =epsilon when both δ(t)≤(2epsilon−epsilon²)c(t)²; branch costs may exceed two sqrt.  
*Sources:* [jcgt.org/published/0003/02/03/paper.pdf](https://jcgt.org/published/0003/02/03/paper.pdf), [ubm-twvideo01.s3.amazonaws.com/o1/vault/gdc2017/Presentation](https://ubm-twvideo01.s3.amazonaws.com/o1/vault/gdc2017/Presentations/Hammon_Earl_PBR_Diffuse_Lighting.pdf#page=84), [eheitzresearch.wordpress.com/240-2/](https://eheitzresearch.wordpress.com/240-2/), [cs.cornell.edu/~srm/publications/EGSR07-btdf.html](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.html) and 6 more in the notes  
*Where:* [`mathdot/research/guarded-smith-visibility-means`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/guarded-smith-visibility-means), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="heterogeneous-marble-volume-veins"></a>
**Heterogeneous translucency in carved marble/calcite-like stone.** Light through veined marble, compared on a carved medallion: a direction-dependent average is better than a plain one, a fitted surface profile best of all.  
*From its notes:* Model: watertight 72mm medallion, 57,346 vertices, 57,600 faces, eight carved petals, edge chips and taper (roughly 1.1mm rim, 8–10mm core). … Strong vertical .2mm pitch, phase 0, .2mm pixel-footprint relative L2 errors: 16.24% arithmetic scalar, 1.60% tensor, 12.98% fitted isotropic surface, 0.347% fitted tensor+surface, 0.346% normalized physical correction. … Strong vertical .4mm pitch, phase 0: 28.54%, 23.85%, 14.18%, 4.74%, 4.71% respectively.  
*Sources:* [graphics.stanford.edu/~srm/publications/SG01-subsurf-abstrac](https://graphics.stanford.edu/~srm/publications/SG01-subsurf-abstract.html), [pubmed.ncbi.nlm.nih.gov/20855913/](https://pubmed.ncbi.nlm.nih.gov/20855913/), [graphics.cs.yale.edu/publications/modeling-and-rendering-wea](https://graphics.cs.yale.edu/publications/modeling-and-rendering-weathered-stone)  
*Where:* [`mathdot/research/heterogeneous-marble-volume-veins`](https://github.com/kasherdata/Mathdot/tree/3e76cd801e9db79bbcf47525eaa190003d2dc91e/mathdot/research/heterogeneous-marble-volume-veins), branch `review/heterogeneous-marble-volume-veins`, commit 3e76cd801e, 2026-12-30

<a id="isotropic-dust-layer-transport"></a>
**Isotropic dust over rough stone and metal — optional material research.** A thin dust layer over stone or metal: what it scatters plus what passes through both ways. Needs an authored test.  
*From its notes:* Decision: worth an authored-material test, not a universal dust renderer. … Ballistic total absolute error =.000631, rare-bin max-standard-error estimates unreliable (zero observations make denominator artificially tiny); sparse-bin relative L2 up to13.2% when ballistic nearly extinct. … Same underlying alpha .22, mean-thickness approximation 55.93% L2 error; ordinary mapped diffuse blend 57.18%; retain exact area-weighted ballistic and preblend positive 16x16 K table: .259%.  
*Sources:* [graphics.stanford.edu/papers/subsurface/](https://graphics.stanford.edu/papers/subsurface/), [cave.cs.columbia.edu/old/publications/pdfs/Sun_TVCG07.pdf](https://cave.cs.columbia.edu/old/publications/pdfs/Sun_TVCG07.pdf), [onlinelibrary.wiley.com/doi/full/10.1111/cgf.14348](https://onlinelibrary.wiley.com/doi/full/10.1111/cgf.14348), [agupubs.onlinelibrary.wiley.com/doi/10.1029/JB086iB04p03039](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/JB086iB04p03039)  
*Related:* [c/isotropic-dust-native-fixture](#c-isotropic-dust-native-fixture)  
*Where:* [`mathdot/research/isotropic-dust-layer-transport`](https://github.com/kasherdata/Mathdot/tree/d8946115189ce42d6677f0b7318acb02b1d70618/mathdot/research/isotropic-dust-layer-transport), branch `review/isotropic-dust-layer-transport`, commit d894611518, 2026-12-30

<a id="joint-material-latent-quadrature"></a>
**Joint normal/roughness/color mip filtering with separated GGX multiple-scatter compensation.** When normal, roughness and color vary together, average the light at two typical states instead of averaging the maps.  
*From its notes:* Continuation of root's existing rank1 latent shading quadrature, NOT a new quadrature theorem. … Related prior actual Smith reference: review/grumbus-ggx-multiple-scatter-azimuth (55d8d2d...). … For verified affine joint materials, the broader energy lobe itself benefits strongly from correlation-aware sampling (73×/138× smaller ideal fixture error); single averaged compensation is insufficient for high quality in these cases. … No native hardware or source implementation.  
*Sources:* [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [tandfonline.com/doi/abs/10.1080/2151237X.2005.10129203](https://www.tandfonline.com/doi/abs/10.1080/2151237X.2005.10129203), [jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecula](https://www.jp.square-enix.com/tech/library/pdf/ImprovedGeometricSpecularAA.pdf), [google.github.io/filament/Filament.md.html](https://google.github.io/filament/Filament.md.html)  
*Related:* [rank1-latent-shading-quadrature](textures.md#rank1-latent-shading-quadrature)  
*Where:* [`mathdot/research/joint-material-latent-quadrature`](https://github.com/kasherdata/Mathdot/tree/f0c825c81664953f19b7a8e4dd10ae95c2c908b5/mathdot/research/joint-material-latent-quadrature), branch `review/grumbus-joint-material-latent-quadrature`, commit f0c825c816, 2026-12-30

<a id="joint-material-mip-moments"></a>
**Joint material mip moments and authored binary material coverage — research / HOLD.** Metal next to paint in one pixel must not become half metal: keep both materials and their share.  
*From its notes:* This is an original numerical experiment using established nonlinear material-filtering ideas, not a claim of a novel BRDF. … Goal: fine painted metal inlay, chips, fabric decoration or contrasting material regions should not become a physically different fictitious material when minified. … Guard accepts 1,024 fixed-normal/roughness f90=1 footprints, rejects 1,024 variable roughness/normal/dark-f90 footprints; full precision accepted max normalized error 2.52e-15.  
*Sources:* [doi 10.1109/TVCG.2011.81](https://doi.org/10.1109/TVCG.2011.81), [doi 10.1109/TVCG.2013.102](https://doi.org/10.1109/TVCG.2013.102), [cim.mcgill.ca/~derek/files/heitz_tvcg.pdf](https://cim.mcgill.ca/~derek/files/heitz_tvcg.pdf)  
*Related:* [native-standard-binary-material-witness](#native-standard-binary-material-witness)  
*Where:* [`mathdot/research/joint-material-mip-moments`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/joint-material-mip-moments), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="layered-spectral-pigment-transport"></a>
**Authored layered dielectric pigment transport — research only.** Layers of pigment by wavelength; plain RGB multiplication is off by 9 % on average and up to 37 %.  
*From its notes:* RGB white-calibrated multiplication therefore cannot distinguish them; its general error averaged 9.12% and reached 36.61%. … Sixteen uniformly spaced spectral knots average ~1.12% XYZ relative error, max5.14%; adapting knots on only broad training lights made narrow heldout worse, so no adaptive default. … 4x4 mean L2 relative=.4597%, 6x6=.0838%, 8x8=.0306%, 12x12=.0247%. … Absorption lookup component only mean .0180%, max .1145%.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/23666068/](https://pubmed.ncbi.nlm.nih.gov/23666068/), [graphics.ucsd.edu/~henrik/papers/skin_bssrdf/](https://graphics.ucsd.edu/~henrik/papers/skin_bssrdf/), [cs.columbia.edu/cg/hskin/](https://www.cs.columbia.edu/cg/hskin/), [jcgt.org/published/0002/02/01/](https://www.jcgt.org/published/0002/02/01/)  
*Related:* [layered-skin-spectral-transmission](characters.md#layered-skin-spectral-transmission)  
*Where:* [`mathdot/research/layered-spectral-pigment-transport`](https://github.com/kasherdata/Mathdot/tree/661b996671eca7bb301bf07840158ae5f26ba12d/mathdot/research/layered-spectral-pigment-transport), branch `review/layered-spectral-pigment-transport`, commit 661b996671, 2026-12-30

<a id="native-droplet-coverage-fixture"></a>
**Renderer-only authored droplet silhouette/coverage fixture (SOURCE ONLY).** Prepared graphics card test for the pixel coverage of water drops. Not run.  
*From its notes:* This is a standalone Godot project validating the mathematical model in review/spherical-cap-droplet-coverage (#). … It deliberately depicts monochrome silhouettes of normalized ideal spherical-cap droplets on a planar periodic toy substrate; … Inspect application stdout for shader compile failures. … red unsupported pixels, failed readback or missing artifacts fail validation.  
*Related:* [spherical-cap-droplet-coverage](nature.md#spherical-cap-droplet-coverage), [thin-wire-coverage-native-fixture](antialiasing.md#thin-wire-coverage-native-fixture), [projective-ratio-gpu-fixture](speed.md#projective-ratio-gpu-fixture)  
*Where:* [`mathdot/research/native-droplet-coverage-fixture`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-droplet-coverage-fixture), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-ggx-lut"></a>
**Optional HIP offline math workshop: material reference LUT.** First example of that: a reflection table in AMD's compute language. Not timed.  
*From its notes:* A standalone pilot producing ordinary texture assets, not a renderer or a runtime dependency. … The fixed synthetic workload integrates the single-scatter isotropic GGX microfacet response for a uniform incident environment. … Fixed 64 x 64 grid, 8,192 Hammersley samples per texel (33,554,432 sample evaluations), FP64 and FP32 CPU paths with four threads. … It emits full-precision CSV and ordinary linear RGB16 PNG (A=red, B=green, blue=0).  
*Sources:* [cs.cornell.edu/~srm/publications/EGSR07-btdf.html](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.html), [jcgt.org/published/0003/02/03/](https://jcgt.org/published/0003/02/03/), [rocm.docs.amd.com/projects/install-on-windows/en/latest/refe](https://rocm.docs.amd.com/projects/install-on-windows/en/latest/reference/system-requirements.html), [rocm.docs.amd.com/projects/install-on-windows/en/develop/con](https://rocm.docs.amd.com/projects/install-on-windows/en/develop/conceptual/component-support.html) and 2 more in the notes  
*Related:* [offline-gpu-math-workshop/ggx-transformed-quadrature](#offline-gpu-math-workshop-ggx-transformed-quadrature)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/ggx-lut`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/ggx-lut), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-ggx-transformed-quadrature"></a>
**GGX offline baking: split and transformed quadrature.** Reflection table with a change of variables: far fewer samples at equal accuracy.  
*From its notes:* GPU integration and actual full LUT held out. … This is an offline scalar isotropic Smith height-correlated, Schlick-basis A/B integration, not an engine BRDF change. … Finite arithmetics and tested convergence, not a certified uniform error bound. … Warm 177-case JS CPU lane (optimized equivalent baseline hoisting view/roughness terms): H32768 4670/4766/4710 ms versus log4096 297/301/282 ms, H2048 247/275/264 ms, log2048 145/145/152 ms.  
*Sources:* [doi 10.1111/cgf.14867](https://doi.org/10.1111/cgf.14867), [jcgt.org/published/0007/04/01/](https://jcgt.org/published/0007/04/01/)  
*Related:* [offline-gpu-math-workshop/ggx-lut](#offline-gpu-math-workshop-ggx-lut)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/ggx-transformed-quadrature`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/ggx-transformed-quadrature), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="offline-gpu-math-workshop-vulkan-ggx-paired-64"></a>
**64² paired offline Vulkan GGX quadrature (UNRUN / HOLD).** A larger version of the same test. Not run.  
*From its notes:* Next fixed-purpose successor to existing actual 32²+141 expanded and compact workshop results. … Earlier physical GPU tests passed and are not being repeated or claimed as new. … Both 64-lane workgroups and one pair per case. … Preflight independently reproduced plan counts: 42,849 panels, 847,848 outer nodes, GL orders16–22 (133 shared records), compact inputs 825,424 bytes (135,584 header +685,584 panels +4,256 table), sampled inputs201,120 bytes (135,584 header +65,536 samples).  
*Sources:* [doi 10.1111/cgf.14867](https://doi.org/10.1111/cgf.14867), [jcgt.org/published/0007/04/01/](https://jcgt.org/published/0007/04/01/)  
*Where:* [`mathdot/research/offline-gpu-math-workshop/vulkan-ggx-paired-64`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/offline-gpu-math-workshop/vulkan-ggx-paired-64), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-log-roughness-ggx"></a>
**Log-scale roughness mixture: exact GGX normal-distribution average and guarded visibility.** Highlight averaged over a range of roughness, by formula. Accepted in a third of the cases.  
*From its notes:* Cloud-only research, no engine source or default change. … The source interprets the circle modulo multiplicative scale and unrolls via μ=p^u/h; it is not a radiometry theorem. … Sum weighted contributions, bisect largest-width interval geometrically, stop when interval midpoint certified relative error ≤0.002 in exact arithmetic (half-width ≤.002 lower bound), or refuse after 16 leaves. … A future production implementation needs outward error/float format and actual visual tests.  
*Sources:* [github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09a](https://github.com/lsernau/abc-lean/blob/6b1a33c1a32933e35fb9584b09ac00f74f4eea16/src/New/ModP/SpectralMeasure/Main.lean)  
*Related:* [guarded-gaussian-slope-closure](#guarded-gaussian-slope-closure), [guarded-implicit-mask-coverage](textures.md#guarded-implicit-mask-coverage)  
*Where:* [`mathdot/research/proof-log-roughness-ggx`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-log-roughness-ggx), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="proof-rect-solid-angle-stability"></a>
**Stable rectangular solid angle from original area-light basis.** Size of a rectangular lamp as seen from a point, stable for tiny and far lamps.  
*From its notes:* Cloud-only source research, no PC/GPU or engine changes. … Hyperbolic/Rigidity: Mostow–Prasad requires connected complete finite-volume constant −1 metric manifolds n≥3 and fundamental-group isomorphism; no local rendering geometry or finite precision stability implication. … Manifold3/GromovNorm: Gromov–Thurston complete connected oriented hyperbolic 3-manifold finite volume, boundary tori of compactification and relative fundamental class.  
*Sources:* [doi 10.1109/TBME.1983.325207](https://doi.org/10.1109/TBME.1983.325207), [doi 10.1111/cgf.12151](https://doi.org/10.1111/cgf.12151), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Hyperbolic/Rigidity/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Manifold3/GromovNorm/Statements.lean) and 2 more in the notes  
*Related:* [rectangular-fog-angular-integration](bounced-light.md#rectangular-fog-angular-integration)  
*Where:* [`mathdot/research/proof-rect-solid-angle-stability`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/proof-rect-solid-angle-stability), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="radial-pore-mass-hardware-fixture"></a>
**Authored radial pore mass: matched native visibility, weighted chord atlas, isolated GPU test.** Prepared graphics card test for the highlight of tiny round pores. Not run.  
*From its notes:* physically exact local isotropic source (original reference). … source-shaped native approximate V integrated over actual authored local normals, converted to G_native=4 cv cl V_native, with same projected area cancellation. … F32 chord good at evaluated resolutions, quantizing only H_z to half degrades sharp oily/deep, full F32 half-vector recommended. … Stronger fixed 512-node chord RG16F atlas total 2,048 bytes/material (256 nodes 1,024), no extra runtime fetch.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/skin-analysis/](https://graphics.ucsd.edu/~henrik/papers/skin-analysis/), [vgl.ict.usc.edu/Research/Microgeometry/](https://vgl.ict.usc.edu/Research/Microgeometry/), [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/), [research.nvidia.com/sites/default/files/pubs/2016-06_Filteri](https://research.nvidia.com/sites/default/files/pubs/2016-06_Filtering-Distributions-of/NDFFiltering.pdf)  
*Related:* [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture), [vrs-authored-hardware-fixture](speed.md#vrs-authored-hardware-fixture), [projective-ratio-gpu-fixture](speed.md#projective-ratio-gpu-fixture)  
*Where:* [`mathdot/research/radial-pore-mass-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/0f04deddd687984be17815a112d9cbd7e7ad4b0a/mathdot/research/radial-pore-mass-hardware-fixture), branch `review/radial-pore-mass-hardware-fixture`, commit 0f04deddd6, 2026-12-30

<a id="relief-glossy-ltc-residual"></a>
**Glossy local relief lighting: native LTC coordinate audit, exact clipping and residual sampling.** Area lights on bumpy glossy surfaces with exact cutting at the bumps. Also the audit behind the area light repair: at a grazing test the old table gave .713 where .0007 is right.  
*From its notes:* Real-Time Polygonal-Light Shading with Linearly Transformed Cosines, primary fit source (fitTab), Heitz 2018 GGX VNDF sampling. … Previous exact local relief horizon: review/grumbus-relief-horizon-envelope, #. … Concrete synthetic visible sharp-light failure: roughness .025, NdotV=.24369. … Legacy cosine-axis direction differs from actual mirror by .03758 rad (~2.15°), whereas alpha=r²=.000625.  
*Sources:* [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [github.com/selfshadow/ltc_code/blob/master/fit/fitLTC.cpp](https://github.com/selfshadow/ltc_code/blob/master/fit/fitLTC.cpp), [jcgt.org/published/0007/04/01/](https://jcgt.org/published/0007/04/01/)  
*Where:* [`mathdot/research/relief-glossy-ltc-residual`](https://github.com/kasherdata/Mathdot/tree/c4d50fdb0cfa395afed41dcecc29068a18642c78/mathdot/research/relief-glossy-ltc-residual), branch `review/grumbus-relief-glossy-ltc-residual`, commit c4d50fdb0c, 2026-12-29

<a id="rough-diffuse-coefficient-mips"></a>
**Exact filterable rough-diffuse EON coefficients (research only).** Rough matte surfaces (clay, plaster) by a modern formula, with coefficients that can be averaged in mipmaps.  
*From its notes:* This is an optional authoring/runtime hybrid for matte opaque material, not copying any external shader. … Two-vector effective approximation median 1.37%,1.95%,.40%,5.15% on first four; refuses all those under .001 absolute bound. … Angular shortcuts: published quartic remains strong; positive furnace-constrained Bernstein cubic reduced operation count but worst h error .000905 vs published .000602, projected radiance RMS .0663% vs .0285%; quadratic .723% loses.  
*Sources:* [jcgt.org/published/0014/01/06/](https://jcgt.org/published/0014/01/06/), [cave.cs.columbia.edu/Statics/publications/pdfs/Oren_SIGGRAPH](https://cave.cs.columbia.edu/Statics/publications/pdfs/Oren_SIGGRAPH94.pdf), [onlinelibrary.wiley.com/doi/10.1111/cgf.15149](https://onlinelibrary.wiley.com/doi/10.1111/cgf.15149)  
*Related:* [c/eon-bmap-native-fixture](#c-eon-bmap-native-fixture), [eon-bc7-positive-coefficients](#eon-bc7-positive-coefficients)  
*Where:* [`mathdot/research/rough-diffuse-coefficient-mips`](https://github.com/kasherdata/Mathdot/tree/3b2496629ee3dce9375c4bc61ddd10de0d147157/mathdot/research/rough-diffuse-coefficient-mips), branch `review/rough-diffuse-coefficient-mips`, commit 3b2496629e, 2026-12-30

<a id="same-normal-roughness-mixture"></a>
**Optional same-normal roughness mixture: preserve glossy islands in filtered material textures.** Shiny spots on a dull surface seen from afar: keep two roughness values and their share, so the sparkle stays.  
*From its notes:* At h=.015, worst log roughness difference about ±1.5%, exact mixing error certificate 0.485% for all nonsingular angular directions in this kernel. … At h=.03, global certificate 2.322%; actual test maximum point error 0.501%. … For h=.015, arithmetic mean r mean L2 80.01%, exact conditional means .04788%, packed .04969% (worst .09556%). … At h=.03, packed mean .19112%, worst .36139%.  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [google.github.io/filament/main/materials.html](https://google.github.io/filament/main/materials.html), [google.github.io/filament/dup/roughness_prefilter.html](https://google.github.io/filament/dup/roughness_prefilter.html), [research.nvidia.com/sites/default/files/pubs/2016-06_Filteri](https://research.nvidia.com/sites/default/files/pubs/2016-06_Filtering-Distributions-of/NDFFiltering.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/same-normal-roughness-mixture`](https://github.com/kasherdata/Mathdot/tree/b2be85a60558fa51b6a9eb4d9080bb6b410e186c/mathdot/research/same-normal-roughness-mixture), branch `review/same-normal-roughness-mixture`, commit b2be85a605, 2026-12-29

<a id="smooth-wet-film-separable-transport"></a>
**Smooth wet film over an authored diffuse substrate: separable transport (research-only).** Thin smooth water over a matte surface: light in, bounces, light out, from two small tables.  
*From its notes:* Jensen, Legakis, Dorsey, Rendering of Wet Materials, 1999: (surface liquid and liquid inside material are distinct). … 252 combinations n=1.29..1.65, tau=0..1.5, rho=.035..995; … 65RGBA16F=520 bytes per authored profile including padding, plus RGB g. … Substrate reciprocal energy-preserving rank-two fpi=rho(1+a p(mu_i)p(mu_o)), p=2mu^2-1, has same hemispherical albedo and positive BRDF for /a/=1, yet Lambert-only rank one incurs 10.62% mean-direction relative L2 at a=.9.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/egwr99/](https://graphics.ucsd.edu/~henrik/papers/egwr99/), [disneyanimation.com/publications/physically-based-shading-at](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/), [research.cs.cornell.edu/layered-sg14/](https://research.cs.cornell.edu/layered-sg14/), [pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/Scatter](https://pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/Scattering_from_Layered_Materials)  
*Where:* [`mathdot/research/smooth-wet-film-separable-transport`](https://github.com/kasherdata/Mathdot/tree/0417eb2f685c0eb049b959890757f181865a244b/mathdot/research/smooth-wet-film-separable-transport), branch `review/smooth-wet-film-separable-transport`, commit 0417eb2f68, 2026-12-29

<a id="spectral-stained-glass-pairs"></a>
**Spectral stained glass: real color mixing under changing source and overlapping panes.** Overlapping colored panes need wavelengths: 15 to 31 bands, or a small table for each pair.  
*From its notes:* Quality-first recommendation: authored spectral glass for color-critical transmitted sunlight, especially overlapping different glass layers. … Gauss9 row loses even RGB significantly (~27.97% relative); simple positive preintegrated bands stronger here. … 4,096 fresh queries against LUT33: valid domain relative XYZ L2 .0337%; intentionally changed solar absorption family (added narrow synthetic absorption bands) 12.34%, independent incidence angles rather than common q 18.95%.  
*Sources:* [doi 10.25039/CIE.DS.xvudnb9b](https://doi.org/10.25039/CIE.DS.xvudnb9b), [cie.co.at/datatable/cie-1931-colour-matching-functions-2-deg](https://www.cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer), [files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv_](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv_metadata.json), [pbr-book.org/4ed/Radiometry%2C_Spectra%2C_and_Color/Color](https://www.pbr-book.org/4ed/Radiometry%2C_Spectra%2C_and_Color/Color)  
*Related:* [stained-glass-transmission](shadows.md#stained-glass-transmission), [real-sun-stained-surface-fixture](#real-sun-stained-surface-fixture), [virtual-spectral-stained-shafts](bounced-light.md#virtual-spectral-stained-shafts)  
*Where:* [`mathdot/research/spectral-stained-glass-pairs`](https://github.com/kasherdata/Mathdot/tree/196ead3fcf0a0892c105ea11327cccac1b0a6aaf/mathdot/research/spectral-stained-glass-pairs), branch `review/grumbus-spectral-stained-glass-pairs`, commit 196ead3fcf, 2026-12-30

<a id="structured-layer-bounce-solve"></a>
**Exact two structured-layer bounce solve — research HOLD.** Light between two material layers with any number of bounces, solved exactly. For special materials.  
*From its notes:* See established Sherman–Morrison–Woodbury matrix identity for low-rank inverse. … This is a synthesis for a restricted authored discrete-direction operator, not a new general scattering theorem or a port of their renderer/code. … For input downward flux b, internal downward flux x=b+ABx and upward Bx. … Product AB has diagonal D_A D_B plus exactly rank two: U=[D_A u_B, u_A], V^T=[v_B^T; v_A^T D_B + (v_A^T u_B)v_B^T].  
*Sources:* [research.cs.cornell.edu/layered-sg14/](https://research.cs.cornell.edu/layered-sg14/), [cs.cornell.edu/projects/layered-sg14/layered.pdf](https://www.cs.cornell.edu/projects/layered-sg14/layered.pdf)  
*Related:* [positive-atmosphere-block-transport](bounced-light.md#positive-atmosphere-block-transport)  
*Where:* [`mathdot/research/structured-layer-bounce-solve`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/structured-layer-bounce-solve), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="textured-ltc-positive-tree"></a>
**Authored textured area emitters: positive LTC region mass and bounded color.** Area lights with a picture: true weights for each part of the picture and a limited color error.  
*From its notes:* Cloud claims refreshed incl TOGETHER-TEST. … The earlier actual table-coordinate discrepancy is assumed corrected here, not reimplemented: review/grumbus-relief-glossy-ltc-residual. … This simple authored segmentation beats the generic tree for suitable shapes and is recommended first. … Residual has extra work and can worsen approximate results by breaking accidental cancellation; no physical GGX error certificate, no VNDF/optimal emitter distribution comparator here.  
*Sources:* [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [cg.ivd.kit.edu/publications/2021/linear_lights/peters2021-br](https://cg.ivd.kit.edu/publications/2021/linear_lights/peters2021-brdf_importance_sampling_for_linear_lights-paper.pdf), [jcgt.org/published/0011/01/01/](https://www.jcgt.org/published/0011/01/01/)  
*Related:* [ltc-texture-mip-endpoint](speed.md#ltc-texture-mip-endpoint)  
*Where:* [`mathdot/research/textured-ltc-positive-tree`](https://github.com/kasherdata/Mathdot/tree/5385294489222c83dd191c31e9882f7416c17966/mathdot/research/textured-ltc-positive-tree), branch `review/grumbus-textured-ltc-positive-tree`, commit 5385294489, 2026-12-30

<a id="thin-film-optical-path-filter"></a>
**Thin-film interference coatings — optical-path tables, footprint filtering and shared dielectric transform.** Soap and oil colors from a table over film thickness, averaged over the pixel. Base of our thin_film shader piece.  
*From its notes:* Freezing measured substrate n,k at 550nm fails gold 37.81%, copper 28.43% (silver .599%). … At 33×257 ordinary thickness performs better on mean and worst; at 33×513 most measured metal palettes improved mean, but synthetic reflective complex metal has narrow peaks with .0127 maximum abs error; more phase-axis samples matter more than additional angle rows in high-reflectance case. … 33×1025 optical table (~264KiB RGBA16F) keeps worst tested error below .003;  
*Sources:* [doi 10.1145/3072959.3073620](https://doi.org/10.1145/3072959.3073620), [doi 10.1103/PhysRevB.6.4370](https://doi.org/10.1103/PhysRevB.6.4370), [belcour.github.io/blog/research/publication/2017/05/01/brdf-](https://belcour.github.io/blog/research/publication/2017/05/01/brdf-thin-film.html), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_iridescence/README.md) and 3 more in the notes  
*Related:* [google-quadratic-film-footprint](#google-quadratic-film-footprint)  
*Where:* [`mathdot/research/thin-film-optical-path-filter`](https://github.com/kasherdata/Mathdot/tree/4cf27cd32e0c833d1acbd6bfc24bfd53a24589a0/mathdot/research/thin-film-optical-path-filter), branch `review/thin-film-optical-path-filter`, commit 4cf27cd32e, 2026-12-29

<a id="thin-film-phase-footprint"></a>
**Bounded analytic thin-film phase-footprint average (research only).** The same average as a formula, with a safety test.  
*From its notes:* Also On-Line Thickness Measurement for Two-Layer Systems on Polymer Electronic Devices, "Fundamentals of Thin Film Reflection", Eq. … This is a transfer from biomedical/chemical optical metrology; not a proposed physical skin model, not a new theorem or existing engine defect. … 789 specialist cases (471 center,318 =2 terms), 711 closed form fallback. … Overall max error 7.16e-6; numerical bound excess =5.90e-15, within reference noise (not exact numerical certification).  
*Sources:* [pmc.ncbi.nlm.nih.gov/articles/PMC4948620/](https://pmc.ncbi.nlm.nih.gov/articles/PMC4948620/), [pmc.ncbi.nlm.nih.gov/articles/PMC3871123/](https://pmc.ncbi.nlm.nih.gov/articles/PMC3871123/)  
*Related:* [polarized-skylight-dielectric](reflections.md#polarized-skylight-dielectric), [proof-conformal-bilinear-footprint](textures.md#proof-conformal-bilinear-footprint)  
*Where:* [`mathdot/research/thin-film-phase-footprint`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/thin-film-phase-footprint), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="virtual-fiber-lantern-transport"></a>
**Virtual fiber lantern spatial transport.** Paper lantern with fibers: a blur along the fibers is the main gain.  
*From its notes:* Quality-first, narrow authored translucent panel; ordinary anisotropic blur is the major win. … Anisotropic ordinary one-lobe reduction is 67.1–80.9% RMS lower vs matched isotropic, 87.3–91.8% vs local. … Ordinary ballistic+diffuse improves anisotropic error another 11.2–39.9%, most pronounced homogeneous. … Mathdot read main #, ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, FAILED_RESULTS #, board8e893943355f27f1f5bf3eff9774ba147cc3e65f.  
*Sources:* [diglib.eg.org/server/api/core/bitstreams/c7d17289-9894-4571-](https://diglib.eg.org/server/api/core/bitstreams/c7d17289-9894-4571-b268-f7846bc3c08c/content), [diva-portal.org/smash/get/diva2%3A998871/FULLTEXT01.pdf#page](https://www.diva-portal.org/smash/get/diva2%3A998871/FULLTEXT01.pdf#page=125), [cs.cornell.edu/projects/diffusion-sg10/](https://www.cs.cornell.edu/projects/diffusion-sg10/), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/FormsAsCovers/MainTheorem/Boundary/Theta/GaussianDifferences.lean)  
*Related:* [fiber-orientation-coarea-transport](characters.md#fiber-orientation-coarea-transport)  
*Where:* [`mathdot/research/virtual-fiber-lantern-transport`](https://github.com/kasherdata/Mathdot/tree/e70d7e6c82a202d1dc72f58d18260f424ed7c2b2/mathdot/research/virtual-fiber-lantern-transport), branch `review/virtual-fiber-lantern-transport`, commit e70d7e6c82, 2026-12-30

<a id="virtual-phase-grating-color"></a>
**Authored virtual reflective phase grating: structural color with finite incoherent light.** Rainbow colors of finely grooved surfaces (discs, beetles) under wide lamps.  
*From its notes:* RESEARCH, optional visible material candidate; … HOLD device integration and general physical calibration. … Existing thin-film and deep relief pieces are distinct; ordinary POM, sky/HG and half GGX earlier failed meaningful general visible-gain gate. … Fixed-beta Gaussian model error RMS .000116 (source std .009, clip0), .001868 (std .065, clip up to1.04%), .002692 (std .18, clip up to19.83%).  
*Sources:* [3dgraphics.guru/pdf/WVJH17_SIGGRAPHASIA2017.pdf](https://3dgraphics.guru/pdf/WVJH17_SIGGRAPHASIA2017.pdf), [developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-8-simulating-diffraction), [jcgt.org/published/0013/01/01/](https://jcgt.org/published/0013/01/01/), [dlmf.nist.gov/10.12](https://dlmf.nist.gov/10.12) and 2 more in the notes  
*Related:* [finite-grating-fejer-footprint](#finite-grating-fejer-footprint), [google-spectral-palette-projection](#google-spectral-palette-projection)  
*Where:* [`mathdot/research/virtual-phase-grating-color`](https://github.com/kasherdata/Mathdot/tree/aef44c28b2ea3fcbf387540ebad3635272c2279a/mathdot/research/virtual-phase-grating-color), branch `review/virtual-phase-grating-color`, commit aef44c28b2, 2026-12-30

### Idea (3)

<a id="measured-stained-glass-spectral-intake"></a>
**Measured stained-glass spectral input — source verified, data access HOLD.** Published measurements of 11 colored window glasses; the data itself couldn't be fetched.  
*From its notes:* This is source triage only, no render, no spectrum fabricated/digitized, no engine/PC/GPU changes. … Existing real directional-light stained-surface fixture already handles a bounded authored thin RGB window receiver geometry; finite-area joint blocker×glass and volumetric fog remain explicitly HOLD. … No duplicated geometry/caustic/sky/fog work. … 2022, Spectroscopic and Microscopic Characterization of Flashed Glasses from Stained Glass Windows, DOI 10.3390/app12115760.  
*Sources:* [doi 10.20350/digitalCSIC/14767](https://doi.org/10.20350/digitalCSIC/14767), [mdpi.com/2076-3417/12/11/5760](https://www.mdpi.com/2076-3417/12/11/5760), [digital.csic.es/handle/10261/281119](https://digital.csic.es/handle/10261/281119), [buscador.recolecta.fecyt.es/buscador-recolecta-detalle?_inde](https://buscador.recolecta.fecyt.es/buscador-recolecta-detalle?_indexrecordidentifier=digitalcsic_%3A%3A30dfbc2601f9189f1e2287db5bcff81c&items_per_page=10&repositoryname=DIGITAL.CSIC.+Repositorio+Institucional+del+CSIC) and 6 more in the notes  
*Where:* [`mathdot/research/measured-stained-glass-spectral-intake`](https://github.com/kasherdata/Mathdot/tree/e48e46d40d2a5968f96b643ba8bd8e1a5f46d561/mathdot/research/measured-stained-glass-spectral-intake), branch `review/measured-stained-glass-spectral-intake`, commit e48e46d40d, 2026-12-30

<a id="ordinary-first-fabric-sheen-proposal"></a>
**Later visible quality study proposal: true fabric sheen, ordinary-first.** Proposal for real cloth sheen after a 2022 paper, only if ordinary materials aren't enough.  
*From its notes:* Source-only proposal; no implementation, test, GPU run or engine change. … One candidate rather than invent a second weak idea. … Current main bf6c9467, ledger184867db, failed c7d37281, SWARM166528b0, Cloud board143cf43f/72c831ab and ring failure01b0d18b read. … If established public sheen visibly wins, it may justify optional material shader before any new mathematical compression.  
*Sources:* [fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_sheen](https://fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_sheen.pdf), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md), [disneyanimation.com/publications/practical-volumetric-sheen/](https://www.disneyanimation.com/publications/practical-volumetric-sheen/), [github.com/tizian/ltc-sheen/blob/master/README.md](https://github.com/tizian/ltc-sheen/blob/master/README.md) and 3 more in the notes  
*Related:* [fabric-sheen-ordinary-gate](#fabric-sheen-ordinary-gate), [ordinary-first-mineral-translucence](#ordinary-first-mineral-translucence), [cloth-sheen-certified-basis](#cloth-sheen-certified-basis)  
*Where:* [`mathdot/research/ordinary-first-fabric-sheen-proposal`](https://github.com/kasherdata/Mathdot/tree/d6d49aaa7da6c4d96ddb1f3aa5aae8752789ad27/mathdot/research/ordinary-first-fabric-sheen-proposal), branch `review/ordinary-first-fabric-sheen-proposal`, commit d6d49aaa7d, 2026-12-30

<a id="ordinary-first-mineral-translucence"></a>
**Ordinary-first thick mineral translucence: source-only visual gate.** Proposal for glowing alabaster lamps with published stone values; compare ordinary materials first.  
*From its notes:* No new rendering algorithm or engine changes. … A closed translucent marble/alabaster lamp insert viewed at about 100–250 pixels is a distinct, potentially visible scene material: a moving lamp behind it can change both the brightness and hue across 0.8–12 mm thick regions. … Diffusion asymptotic decay scale κ_c=√(3σ_a,c(σ_s,c'+σ_a,c)) differs across channels. … If reference noise high, shading boundary/Fresnel incompatible, or ordinary adequate, stop or narrow the conclusion.  
*Sources:* [graphics.stanford.edu/papers/bssrdf/bssrdf.pdf](https://graphics.stanford.edu/papers/bssrdf/bssrdf.pdf), [blog.selfshadow.com/publications/s2015-shading-course/burley](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf), [iryoku.com/translucency/](https://www.iryoku.com/translucency/)  
*Related:* [ordinary-first-fabric-sheen-proposal](#ordinary-first-fabric-sheen-proposal)  
*Where:* [`mathdot/research/ordinary-first-mineral-translucence`](https://github.com/kasherdata/Mathdot/tree/10f00371e1c374a53c8f3d9d2f716070c5bb361c/mathdot/research/ordinary-first-mineral-translucence), branch `review/ordinary-first-mineral-translucence`, commit 10f00371e1, 2026-12-30

### Right but tiny (2)

<a id="f82-direct-band-certificate"></a>
**Certified direct-only F82 angular specialist — research-only HOLD.** Skip the F82 dip where it can't be seen, with a bound. Tiny saving.  
*From its notes:* At actual Radeon native Forward+ co-located calibration, both F82 direct and environment implementation parity passed: 450 channels each, max direct parity .000559731, env ABC .000489573; negative controls direct0/env .000122; ramp .000390625. … high F0 [.005371,.225159], 21.98% coverage; robust [.026245,.215088],18.88%. … mid F0 [.000122,.873962],87.38%; robust [.000916,.678406],67.75%. … mixed channels [.016235,.820435],80.42%; robust [.026001,.521484],49.55%.  
*Sources:* [doi 10.2312/mam.20191305](https://doi.org/10.2312/mam.20191305), [naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458](https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content)  
*Related:* [burley-diffuse-halfvector-free](#burley-diffuse-halfvector-free)  
*Where:* [`mathdot/research/f82-direct-band-certificate`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/f82-direct-band-certificate), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="tinted-clear-layer-angular-attenuation"></a>
**Cheap angular tint through clear layer: ordinary artist tint first.** Color under clear lacquer gets darker at flat angles. An ordinary tint comes close.  
*From its notes:* No source edits, native/GPU claims, measured materials, or duplicate full visual render. … Concrete ambiguity: η1.5, τ1.2, two equal entry-transmitted irradiances concentrated at μ=.2 and .9 yield entry factors .204986 and .285327, a 39.19% ratio increase. … All exact paired paths evaluated with same synthetic positive base = .45 × exact unpolarized flat-interface transmissions, same synthetic neutral coat=.12×mean Fresnel, weighted projected angular samples.  
*Sources:* [cg.tuwien.ac.at/research/publications/2007/weidlich_2007_alm](https://www.cg.tuwien.ac.at/research/publications/2007/weidlich_2007_almfs/weidlich_2007_almfs-paper.pdf)  
*Where:* [`mathdot/research/tinted-clear-layer-angular-attenuation`](https://github.com/kasherdata/Mathdot/tree/9180d36902635e3655353a32279ce2cfb8c76918/mathdot/research/tinted-clear-layer-angular-attenuation), branch `review/tinted-clear-layer-angular-attenuation`, commit 9180d36902, 2026-12-30

### Failed (10)

<a id="angular-btf-brushed-material"></a>
**Angular reflectance capture for original brushed bronze.** Captured angular tables for brushed bronze. A larger ordinary normal map looks better for less memory.  
*From its notes:* Source first #; pilot diagonal shared-edge issue (7 missing rays at one view) fixed by 1e-12 barycentric boundary allowance before rerun #. … All valid capture samples then hit the bounded mesh interior by assertion. … No claim of novel PCA/half-coordinate method. … Against strongest equal-budget PBR it is worse overall (~14.2% larger RMS and ~72.5% larger motion error), though glint subgroup improves ~14.9% RMS at higher storage; even then glint motion .0410 vs .03592 is worse.  
*Sources:* [dl.acm.org/doi/pdf/10.1145/3450626.3459795](https://dl.acm.org/doi/pdf/10.1145/3450626.3459795), [research.nvidia.com/publication/2023-05_real-time-neural-app](https://research.nvidia.com/publication/2023-05_real-time-neural-appearance-models), [research.nvidia.com/publication/2024-05_filtering-after-shad](https://research.nvidia.com/publication/2024-05_filtering-after-shading-stochastic-texture-filtering), [research.nvidia.com/labs/rtr/publication/zeltner2023neuralma](https://research.nvidia.com/labs/rtr/publication/zeltner2023neuralmaterials/)  
*Where:* [`mathdot/research/angular-btf-brushed-material`](https://github.com/kasherdata/Mathdot/tree/b3c8ca1cb0d55aa2b3cbd30accdaa9c11798d9fb/mathdot/research/angular-btf-brushed-material), branch `review/angular-btf-brushed-material`, commit b3c8ca1cb0, 2026-12-30

<a id="authored-sequin-embroidery-detail"></a>
**Authored sequin embroidery: gameplay gate — HOLD.** Real sequins against a bump map: at game size the bump map wins.  
*From its notes:* Decision: ordinary same-source PBR bump-map wins the practical gate. … At explicitly modeled gameplay scale the discrete sequin cups show different sparkle placement, but do not consistently look more beautiful or detailed. … No macro-only demonstration, mesh simplification, further motion renders or proposed new engine feature. … Geometry top maximum 1.355 mm above authored cloth, coverage 20.15% of map.  
*Sources:* [graphicsinterface.org/proceedings/gi2012/gi2012-17/](https://graphicsinterface.org/proceedings/gi2012/gi2012-17/), [xavierchermain.github.io/data/pdf/Chermain2020Procedural.pdf](https://xavierchermain.github.io/data/pdf/Chermain2020Procedural.pdf)  
*Related:* [authored-water-bead-optics](nature.md#authored-water-bead-optics)  
*Where:* [`mathdot/research/authored-sequin-embroidery-detail`](https://github.com/kasherdata/Mathdot/tree/32958e8e0e611d8e4fa68cb7c329604f441cbf8e/mathdot/research/authored-sequin-embroidery-detail), branch `review/authored-sequin-embroidery-detail`, commit 32958e8e0e, 2026-12-30

<a id="authored-tinted-clearcoat-visual-gate"></a>
**Authored tinted clearcoat at gameplay size – HOLD extra two-angle runtime.** Colored clearcoat with an extra angle term: can't be told from a baked tint at game size.  
*From its notes:* Three fixed camera/light setups: normal view24°/sun31°, held-out light grazing68°, held-out view grazing63°. … Real finite-size sun 2°, dim ambient and ordinary path lighting; exact central-direction approximation therefore not physically exact multi-light or environment transport. … No recommendation to change ordinary materials or ship another runtime pass. … Read fresh current ledger #, failed results #, Cloud #, SWARM #.  
*Sources:* [github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h#L224-L249)  
*Related:* [bc5-normal-gameplay-visibility-gate](textures.md#bc5-normal-gameplay-visibility-gate)  
*Where:* [`mathdot/research/authored-tinted-clearcoat-visual-gate`](https://github.com/kasherdata/Mathdot/tree/a02d0075908fb97283890f956f1b22cce037b2a7/mathdot/research/authored-tinted-clearcoat-visual-gate), branch `review/authored-tinted-clearcoat-visual-gate`, commit a02d007590, 2026-12-30

<a id="directional-material-symmetry-real-gate"></a>
**Directional material joint-azimuth quotient: measured literature gate — HOLD.** Using symmetry to shrink directional material tables breaks for real stretched highlights.  
*From its notes:* Independent source-based check of candidate 8b7fbad, 2026-12-31. … No renderer/production changes, PC, or actual new GPU/visual test. … Calculated source-shaped D example alpha_x=.4, alpha_y=.1 (roughness=sqrt(.2), anisotropy=5/6), half-vector elevation 45 degrees: D at azimuths 0,90,180 is .6055836122, .0031203792, .6055836122 (Float64 arithmetic, 194.07x 0/90 ratio, not hardware or full BRDF). … This does not certify energy, perceptual error or native sampler behavior.  
*Sources:* [doi 10.7298/X4WH2N04](https://doi.org/10.7298/X4WH2N04), [doi 10.25835/aq5cdmx7](https://doi.org/10.25835/aq5cdmx7), [rgl.epfl.ch/publications/Dupuy2018Adaptive](https://rgl.epfl.ch/publications/Dupuy2018Adaptive), [rgl.s3.eu-central-1.amazonaws.com/media/papers/Dupuy2018Adap](https://rgl.s3.eu-central-1.amazonaws.com/media/papers/Dupuy2018Adaptive.pdf) and 6 more in the notes  
*Where:* [`mathdot/research/directional-material-symmetry-real-gate`](https://github.com/kasherdata/Mathdot/tree/d492fabe9e665f434539d08e085d2d656ec432ba/mathdot/research/directional-material-symmetry-real-gate), branch `review/directional-material-symmetry-real-gate`, commit d492fabe9e, 2026-12-31

<a id="fabric-sheen-ordinary-gate"></a>
**Ordinary first: costume-sized velvet sheen — HOLD new shader.** Velvet costume at game size: a tuned ordinary material is as good as a new sheen shader.  
*From its notes:* An original 640×480 folded burgundy costume swatch (~190×250 px) was actually rendered in Cycles in 3 light/view poses with ordinary PBR, brighter artist-tuned ordinary rough/aniso, and established Principled multiple-scattering sheen. … The unzoomed ordinary was visually already very close. … Do not claim universal 98% or full-material energy theorem; existing documentation's restrained sheen color and actual overlay fit .102/.013/.022 is much lower.  
*Sources:* [fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_sheen](https://fpsunflower.github.io/ckulla/data/s2017_pbs_imageworks_sheen.pdf), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md), [disneyanimation.com/publications/practical-volumetric-sheen/](https://disneyanimation.com/publications/practical-volumetric-sheen/), [developer.blender.org/docs/release_notes/4.0/shading/](https://developer.blender.org/docs/release_notes/4.0/shading/)  
*Related:* [velvet-drape-source-reference](#velvet-drape-source-reference), [ordinary-first-fabric-sheen-proposal](#ordinary-first-fabric-sheen-proposal), [game-size-gem-baseline-acceptance](reflections.md#game-size-gem-baseline-acceptance)  
*Where:* [`mathdot/research/fabric-sheen-ordinary-gate`](https://github.com/kasherdata/Mathdot/tree/6297c8cf32e9d72d9f956ae9e2002380b150016c/mathdot/research/fabric-sheen-ordinary-gate), branch `review/fabric-sheen-ordinary-gate`, commit 6297c8cf32, 2026-12-30

<a id="game-scale-normalmap-glint-gate"></a>
**Game-scale ordinary-first microglint gate — HOLD whole-source cache.** Sparkle cache at game size: not worth it against ordinary materials.  
*From its notes:* CPU proxy only, no Godot or production game imagery. … No more engine/gpu fixture work carried out. … This study specifically addresses whether the expensive full-source lighting cache is worth further pursuit, not whether physical authored glint filtering has academic value. … Ordinary64 eligible-only ideal work149,760 /149,632 /149,504, approximately 4.35x/5.85x/9.71x fewer shade calls than full source cache.  
*Related:* [dynamic-microglint-native-fixture](#dynamic-microglint-native-fixture)  
*Where:* [`mathdot/research/game-scale-normalmap-glint-gate`](https://github.com/kasherdata/Mathdot/tree/b1689ce027df6e5726597675d64c8aca5046f0a4/mathdot/research/game-scale-normalmap-glint-gate), branch `review/game-scale-normalmap-glint-gate`, commit b1689ce027, 2026-12-30

<a id="ggx-cap-radiance-guard"></a>
**Radiance-contrast guard for authored cap visibility.** Error bound for that under uneven light: too weak for general use.  
*From its notes:* 5,184 finite model cases, combined guard admits3,251 at .01 probability, minmax only3,032; actual error≤.013,891, no observed bound violations. … Overall mean actual error .02450, mean bound .13682, maximum actual .87158 with dark/high-contrast. … Most accepts trivial near-empty/nearly-full caps: for 1,232 genuinely partial p∈(.05,.95), combined83 accepted vs range-only24 and 240 actual within .01. … Only 6.7% accepted nontrivial guard, likely poor practical general method.  
*Where:* [`mathdot/research/ggx-cap-radiance-guard`](https://github.com/kasherdata/Mathdot/tree/3a7bc8433387eeba41b31895607cfd837544e26f/mathdot/research/ggx-cap-radiance-guard), branch `review/grumbus-ggx-cap-radiance-guard`, commit 3a7bc84333, 2026-12-29

<a id="mineral-thickness-lamp-reference"></a>
**Measured-coefficient mineral pane visual gate — HOLD new runtime.** A thin mineral window at game size: no new shader justified after the first comparison.  
*From its notes:* Ordinary tuned SSS uses actual Blender Random Walk, base reflectance from source and conventional diffuse attenuation lengths 1/sqrt(3σa(σa+σs')) ≈ [8.509,5.566,3.951]mm as radius/scale proxy, not exact Cycles scattering parameter inversion; near-index matched IOR1.01, ordinary common gloss. … Current main ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures #, Cloud72c831ab643da6919679bbe01db3dde4cf391f62, SWARM166528b06d233a172ccf77c65566c048a87c9843 checked.  
*Sources:* [graphics.stanford.edu/papers/bssrdf/bssrdf.pdf](https://graphics.stanford.edu/papers/bssrdf/bssrdf.pdf), [github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h#L929-L947)  
*Related:* [gameplay-size-gem-native-baseline](reflections.md#gameplay-size-gem-native-baseline)  
*Where:* [`mathdot/research/mineral-thickness-lamp-reference`](https://github.com/kasherdata/Mathdot/tree/94f85b0311976098187d06b0ae4cc89afe158d5b/mathdot/research/mineral-thickness-lamp-reference), branch `review/mineral-thickness-lamp-reference`, commit 94f85b0311, 2026-12-30

<a id="tinted-clear-layer-native-physical"></a>
**Tinted clear layer: ordinary-first gameplay-size CPU comparison.** The same at game size: the ordinary material looks nearly equal.  
*From its notes:* At 48px gameplay-sized authored material balls, strong ordinary native base tint fitted per authored thickness with native clearcoat produces nearly the same appearance as normalized ideal tint; plain two-way Beer on otherwise unchanged native base is not a universal upgrade. … Independent physical reference and source-relative comparison distinguish actual physical model discrepancy from a tint-only claim. … Each cell 72×72, sphere exactly ~48 pixels diameter.  
*Related:* [game-size-gem-baseline-acceptance](reflections.md#game-size-gem-baseline-acceptance)  
*Where:* [`mathdot/research/tinted-clear-layer-native-physical`](https://github.com/kasherdata/Mathdot/tree/47f60fa5221cdc4d07129610a9658e1a1bbe736a/mathdot/research/tinted-clear-layer-native-physical), branch `review/grumbus-tinted-layer-native-physical`, commit 47f60fa522, 2026-12-30

<a id="velvet-drape-source-reference"></a>
**Original gameplay-scale folded velvet drape – reference / HOLD.** Folded velvet at game size: ordinary materials come close enough.  
*From its notes:* Front-left key (actual 1:1) · Opposite key · Grazing view/key. … Each image contains three actual 640×480 render previews without spatial magnification, raw generated PNGs converted to JPEG only. … Read latest ledger184867dbd58008d5f5c85144749bffd0cbe3bf1d, failures #, Cloud72c831ab643da6919679bbe01db3dde4cf391f62, SWARM166528b06d233a172ccf77c65566c048a87c9843. … RMS is pair difference (not true physical error), no repeated noise run.  
*Sources:* [disneyanimation.com/publications/practical-volumetric-sheen/](https://disneyanimation.com/publications/practical-volumetric-sheen/), [developer.blender.org/docs/release_notes/4.0/shading/](https://developer.blender.org/docs/release_notes/4.0/shading/), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_sheen/README.md), [3dgraphics.guru/pdf/VH16_author_version.pdf](https://3dgraphics.guru/pdf/VH16_author_version.pdf)  
*Related:* [fabric-sheen-ordinary-gate](#fabric-sheen-ordinary-gate), [game-size-gem-baseline-acceptance](reflections.md#game-size-gem-baseline-acceptance)  
*Where:* [`mathdot/research/velvet-drape-source-reference`](https://github.com/kasherdata/Mathdot/tree/68f7dd1c0811ea615306771ccf86589954bc4fd3/mathdot/research/velvet-drape-source-reference), branch `review/velvet-drape-source-reference`, commit 68f7dd1c08, 2026-12-30

## Only for Godot

### Built (3)

<a id="anisotropy-signed-flow-grazing-guard"></a>
**Anisotropic material: signed flowmap, zero flow and grazing direction (REVIEW).** Negative anisotropy and empty flow maps are mishandled. Built as a switch in batch 3.  
*From its notes:* Three separable findings and one optional representation; do not bundle fixes indiscriminately. … Godot spatial shader docs support ANISOTROPY and ANISOTROPY_FLOW. … Filament anisotropy describes bent reflection as an approximation; … KHR_materials_anisotropy includes a strong single-sample bent-normal model, suggests several side samples for greater accuracy.  
*Sources:* [docs.godotengine.org/en/latest/tutorials/shaders/shader_refe](https://docs.godotengine.org/en/latest/tutorials/shaders/shader_reference/spatial_shader.html), [google.github.io/filament/main/filament.html](https://google.github.io/filament/main/filament.html), [github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khrono](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_anisotropy/README.md)  
*Where:* [`mathdot/research/anisotropy-signed-flow-grazing-guard`](https://github.com/kasherdata/Mathdot/tree/bebc864aa8ab5c793c8b570de455cb7949858d26/mathdot/research/anisotropy-signed-flow-grazing-guard), branch `review/anisotropy-signed-flow-grazing-guard`, commit bebc864aa8, 2026-12-29

<a id="c-applied-research-2"></a>
**Applied research, batch 2.** Six switches (fog speed, cutout coverage, normals of primitives, bent normals, color tables, TAA at the screen edge) and shader pieces: random tiling, height blend, triplanar normals, bending grass, cloth sheen. Triplanar normal error falls strongly from the common way's 4.0 degrees.  
*From its notes:* The settings are under rendering/, off by default. … With all of them off, five scenes of batch 1 (sun, lamps, fog, soft sun, everything) give the same picture as a build without any of these changes (880e4780). … Mesh.create_outline() has no setting, because it only failed before: meshes that mix surfaces with and without indices, start with a line surface, or carry custom arrays gave no outline or wrong triangles. … Other meshes give the same outline as before.  
*Where:* [`mathdot/checks/applied-research-2`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/applied-research-2), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="c-applied-research-3"></a>
**Applied research, batch 3.** Always-on engine repairs (looping root motion, stale collision triangles, occluders from lines), switches for decal mipmaps, anisotropy flow and clearcoat in probes, and shader pieces: wet ground, thin film, backlit leaf, deep relief, eye iris.  
*From its notes:* Faults that the research found in the engine, and five more shader pieces. … These gave wrong results before, and nothing that worked changes. … Each has an engine test in modules/mathdot/tests/test_mathdot_fixes.h, and each test fails when its repair is taken out. … Under rendering/mathdot/, off by default.  
*Where:* [`mathdot/checks/applied-research-3`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/checks/applied-research-3), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### On a branch (4)

<a id="c-area-light-angles"></a>
**Reflections of area lights at the right angle.** The area light reflection table is spaced by sqrt(1 - cos angle) but read by the angle. Reading it right moves floor reflections from 36 % to 21 % off the exact answer, at no measurable cost on Direct3D 12 or Vulkan.  
*From its notes:* rendering/mathdot/correct_area_light_angles, off by default. … From Dots' study of the area light table. … The first version fitted one brightness for the whole picture instead, and reported 46 % and 25 %. … Direct3D 12 and Vulkan agree: at most 1 of 255 apart on the PC's graphics card, and the same distance from the reference (46 % and 25 %, measured with the first version of the check).  
*Where:* [`mathdot/checks/area-light-angles`](https://github.com/kasherdata/Mathdot/tree/e5b33a632447fd58ff513da345b4791d6c42874d/mathdot/checks/area-light-angles), branch `review/claude-area-light-reflections`, commit e5b33a6324, 2026-12-31

<a id="native-direct-binary-material-candidate"></a>
**Explicit native directional-only binary material candidate (review-only, native unrun).** Optional: two materials per pixel for the sun only. Written, not run.  
*From its notes:* Implements the narrow P0 design after actual native preflights confirmed the direct-only ordinary mismatch (equal-bright RMSE .025386/.025407). … The ordinary path should remain unchanged. … Directional active equal-bright/dark max =.003 against the independent native HDR endpoint mix; equal-bright activation must change half the pixels by .003 with =80% RMSE reduction. … Don't relax tests based on errors; investigate compile/guard/source failures.  
*Related:* [native-direct-binary-material-variants](#native-direct-binary-material-variants), [native-direct-binary-material-preflight](#native-direct-binary-material-preflight)  
*Where:* [`mathdot/research/native-direct-binary-material-candidate`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-direct-binary-material-candidate), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="prebaked-native-dfg"></a>
**Prebaked Forward+ Schlick DFG review — HOLD.** A more exact ready-made reflection table. The simpler repair (safe radial guard) is better in use.  
*From its notes:* Do not merge the renderer option at this stage. … The default-off original safe-radial correction remains the production candidate. … Matched camera/workload; phase median GPU ~6.68–7.38ms in high-load scene and ~3.32–3.39ms in town. … Most cases improve, but at NoV=.0001467793, roughness=.0275512, error increases .02918595→.11431100 (delta .08512505).  
*Where:* [`mathdot/research/prebaked-native-dfg`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/prebaked-native-dfg), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="real-sun-stained-surface-fixture"></a>
**Real DirectionalLight3D stained-glass surface acceptance fixture.** Test scene: the real sun colored by glass panes on a surface, with a solid blocker. Not run on a card by Dots.  
*From its notes:* Important refusal: joint finite shadow×glass. … Native ATTENUATION is a scalar, already-filtered shadow, not per-solar-ray occlusion. … Local Linux libshaderc, status 0, 9268 bytes SPIR-V. … An independent 3° finite joint counterexample has .0138615 absolute transmission error when multiplying scalar visibility and average tint; see receipt.  
*Sources:* [docs.godotengine.org/en/latest/tutorials/shaders/shader_refe](https://docs.godotengine.org/en/latest/tutorials/shaders/shader_reference/spatial_shader.html), [docs.godotengine.org/en/stable/classes/class_directionalligh](https://docs.godotengine.org/en/stable/classes/class_directionallight3d.html), [docs.godotengine.org/en/4.7/classes/class_light3d.html](https://docs.godotengine.org/en/4.7/classes/class_light3d.html)  
*Related:* [stained-glass-transmission](shadows.md#stained-glass-transmission), [spectral-stained-glass-pairs](#spectral-stained-glass-pairs)  
*Where:* [`mathdot/research/real-sun-stained-surface-fixture`](https://github.com/kasherdata/Mathdot/tree/4aaaaef0c9fb2a4de356a0c557173ea0052270e8/mathdot/research/real-sun-stained-surface-fixture), branch `review/grumbus-real-sun-stained-surface-fixture`, commit 4aaaaef0c9, 2026-12-30

### Ran on a graphics card (7)

<a id="f82-native-calibration"></a>
**F82 Forward+ native calibration — research-only, GPU pending.** The F82 metal term matched its formula on a Radeon in 450 color channels, direct light and environment.  
*From its notes:* Current source at #; existing BaseMaterial3D metallic_f82_enabled defaults false and must stay false. … Existing mathdot/checks/metal-fresnel/ measured spectral/llvmpipe checks, and warped-DFG F82 compatibility smoke, do not establish independent integrated native Fresnel truth. … If no negative control checks fail and all parity matches, implementation converges; physical superiority is distinct. … Report per-run medians and ABBA paired mean; hold if increase max(.05ms,5%).  
*Sources:* [doi 10.2312/mam.20191305](https://doi.org/10.2312/mam.20191305), [naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458](https://naos-be.zcu.cz/server/api/core/bitstreams/c2d8b0a7-9947-4458-98e3-d3f8df920153/content)  
*Where:* [`mathdot/research/f82-native-calibration`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/f82-native-calibration), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-binary-material-moments"></a>
**Native Radeon binary material coverage compute probe (HOLD full renderer).** Two materials in one pixel, tested on the graphics card as a small separate program. Not in the full renderer.  
*From its notes:* Native GPU math tested, not instrumented engine full surface shader, real scene appearance or texture importer. … The first GLSL draft used reserved common (compile failed); committed shader renames to moment_common, compiled correctly. … Fixed 4096 actual cases, repeat readback byte-exact, setup 150.119ms; two mode0 submission/sync measurements .372/.103ms (not benchmarks). … Reported error is max channel abs delta/(1+max abs truth), average over direct/env per case.  
*Where:* [`mathdot/research/native-binary-material-moments`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-binary-material-moments), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-dfg-audit"></a>
**Actual Forward+ DFG: smooth-surface loss and roughness coordinate audit.** Godot's reflection table loses light on very smooth surfaces because of how it is read. Read back from a real card; a safe guard fixes it.  
*From its notes:* Safe radial guard is a separate candidate with strong actual results; center-only review HOLD. … The actual engine 128² linear R16G16_SFLOAT DFG table is computed at startup (render_forward_clustered.cpp:5516–5551; binding17 at3569–3574), then sampled at (NoV,1−roughness) with linear clamp/LOD0 (scene_forward_clustered_inc.glsl:523–525). … No final NaN in table because rejected samples lower sum. … Reported actual shader compute warm ~.25ms dispatch + readback, original comparable.  
*Where:* [`mathdot/research/native-dfg-audit`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-dfg-audit), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-dfg-compact"></a>
**Compact actual native-kernel DFG bake with explicit binary16 round-to-even.** A more exact bake of that table, also run on the card, which rounds half floats down.  
*From its notes:* Native standalone offline tool, passed actual 16,512-case independent reference. … Not the earlier correlated-Smith GGX experiments. … Prepare158.56ms and write15.73ms on measured PC. … Actual warm dispatch+sync+both readbacks ~.71–.83ms, startup setup187–225ms + prep159ms; current normal native 1024 table compute much cheaper but far less accurate on grazing/smooth pixels; no engine startup speed claim.  
*Where:* [`mathdot/research/native-dfg-compact`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-dfg-compact), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-direct-binary-material-preflight"></a>
**Minimal direct-only native authored palette candidate — design + preflight (HOLD implementation).** Test before it: shows the mismatch of ordinary materials (error .025) that it should remove.  
*From its notes:* It follows the actual native standard binary-material witness and earlier common-roughness hook design. … The lab reported actual 144 captures PASS, repeat 0, constant 0, mask drift .0003082, additive max .000488. … If baseline error collapses near rendering precision in this narrower mode, HOLD P0. … If coherent meaningful direct error persists, build the candidate below.  
*Related:* [native-standard-binary-material-witness](#native-standard-binary-material-witness), [native-direct-binary-material-candidate](#native-direct-binary-material-candidate)  
*Where:* [`mathdot/research/native-direct-binary-material-preflight`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-direct-binary-material-preflight), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-standard-binary-material-witness"></a>
**Native Forward+ binary-material appearance witness (review, HOLD hook).** Shows that Godot's ordinary materials mix metal and paint wrongly in the distance.  
*From its notes:* Follow-up to custom rendered two-material surface and the source-level Forward+ hook design. … This fixture asks whether the actual built-in native Forward+ shader model exhibits significant error from filtering parameters before shading. … Actual 128x128 RGBH/RGBAH or fail; linear HDR calibration max=.001; exact mask chain bytes, hardware coverage CPU oracle max=.003; repeated ordinary max=.002; constant class native endpoint and baseline reference max=.002.  
*Related:* [joint-material-mip-moments](#joint-material-mip-moments), [native-direct-binary-material-preflight](#native-direct-binary-material-preflight)  
*Where:* [`mathdot/research/native-standard-binary-material-witness`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-standard-binary-material-witness), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="warped-native-dfg"></a>
**Endpoint-inclusive, nonuniform native Schlick DFG (research candidate).** Reflection table with finer steps at flat angles. Tested in the engine behind a switch.  
*From its notes:* This new original mathematical parameterization keeps the same texture footprint (65,536 bytes) and one texture sample. … With v=clamp(NoV,.0001,1), r=clamp(roughness,0,1), define x=((v-.0001)/.9999)^(1/4), y=sqrt(r). … Table nodes are endpoints x=i/127 and y=j/127; inverse v=.0001+.9999x^4, r=y². … Independent 1024 transition cases: mean coefficient error .0676283→.00032657 (99.5% decrease), worst .293738→.002380.  
*Where:* [`mathdot/research/warped-native-dfg`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/warped-native-dfg), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Works on paper (10)

<a id="area-light-relative-attenuation"></a>
**Surface area light attenuation: relative geometry, cancellation-free LTC factor, cutoff residual.** Compute area light corners relative to the lit point to avoid cancellation for small lamps far from the origin, and attenuate from the true shape.  
*From its notes:* Computes raw omni attenuation as half then saturates and multiplies by d² (source comment says cancel inverse-square solid angle already handled by LTC). … Half shader alias: with EXPLICIT_FP16, half is float16_t, saturateHalf casts and clamps positive overflow to 65504. … Ordinary (1−x) still loses true positive near-edge if x rounds1. … Among 2,492 e1/e2 cases, native strict half 1,404 errors1%, 546 false zero; combined corrected 81%, all matched final-half quantization baseline.  
*Where:* [`mathdot/research/area-light-relative-attenuation`](https://github.com/kasherdata/Mathdot/tree/5d8e4e2ed081256523151144efb41f7337b3ef4e/mathdot/research/area-light-relative-attenuation), branch `review/grumbus-area-light-relative-attenuation`, commit 5d8e4e2ed0, 2026-12-29

<a id="best-fit-normal-filtering"></a>
**Best-fit RGB8 normal filtering: point precision vs bilinear radius bias.** Normals stored with best-fit length lose accuracy when blended, because lengths differ. Correct per point, biased when filtered.  
*From its notes:* Actual Forward+ source shape, hosted CPU only. … Angular error atan(sqrt(2)/255)=.00554588rad, irrespective tie sign (ties can flip axis-side direction, actual storage rounding unknown). … motion.cpp: 48×512 moving UV samples per field, direction-vector error and temporal residual. … Native100k five-way CPU proxy raw14.41ms, independent decode29.62, shared with coherence19.32; better than naïve decode, slower than raw.  
*Sources:* [advances.realtimerendering.com/s2010/Kaplanyan-CryEngine3%28](https://advances.realtimerendering.com/s2010/Kaplanyan-CryEngine3%28SIGGRAPH%202010%20Advanced%20RealTime%20Rendering%20Course%29.pdf), [jcgt.org/published/0003/02/01/](https://jcgt.org/published/0003/02/01/)  
*Where:* [`mathdot/research/best-fit-normal-filtering`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/best-fit-normal-filtering), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="brushed-metal-direct-parity-fixture"></a>
**Deferred standalone direct-only brushed metal parity fixture.** Found on the way: the stored reflection table uses an approximate shadowing term, so it isn't the exact energy of the direct light.  
*From its notes:* Native uses bilinear DFG NoV,1−roughness; optional warped atlas disabled in isolated project. … CPU reconstructs exact source coordinate convention, sample sequence and approximate geometry, rounds each texel to half in model and interpolates relevant roughness rows. … Not actual GPU byte-equivalence: native hardware FMA/rounding and stock compiler differences unknown. … CPU stock B vs ideal E max .1473/.1380 for rough .72/.8 at NoV≥.2.  
*Where:* [`mathdot/research/brushed-metal-direct-parity-fixture`](https://github.com/kasherdata/Mathdot/tree/36b5d2ef3c865aa8a274417a4b2d499bc2b50cbd/mathdot/research/brushed-metal-direct-parity-fixture), branch `review/grumbus-brushed-metal-direct-parity-fixture`, commit 36b5d2ef3c, 2026-12-30

<a id="gln-ltc-stable-view-basis"></a>
**Area-light LTC near-normal view basis: source diagnosis and finite recovery.** Area light reflection seen exactly head-on has no defined side direction and can give invalid pixels; a safe fallback fixes it.  
*From its notes:* High priority native verification, research only. … This is not a new BRDF, no sky/sun-shadow changes, no production shader/engine changes. … At exact N=V=(0,0,1) or view antiparallel, zero vector normalization is undefined. … 3,920 small highlight-scale rects measured actual LUT row0 approximation vs stable near-normal: max scalar error at θ=1e−7 ~.0000294, 1e−6 ~.000346, 1e−5 ~.002915, 1e−4 ~.03255, .001 ~.2930.  
*Sources:* [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [jcgt.org/published/0006/01/01/](https://jcgt.org/published/0006/01/01/)  
*Where:* [`mathdot/research/gln-ltc-stable-view-basis`](https://github.com/kasherdata/Mathdot/tree/fb9f1a6d93643c79a729288e0cc9b74ba532c240/mathdot/research/gln-ltc-stable-view-basis), branch `review/gln-ltc-stable-view-basis`, commit fb9f1a6d93, 2026-12-29

<a id="gltf-normal-scale-backface-semantics"></a>
**Imported glTF normal strength and sided normal semantics (REVIEW).** glTF normal strength above 1 and back faces are treated differently than the standard says. Still worth a try.  
*From its notes:* Source base #, no engine change, PC/native/GPU tests pending. … Two independent issues: strong glTF normal strength mismatch; separate glTF-specific sided convention versus intentional historical Godot behavior. … For s=0 and z0, existing legacy depth can algebraically be remapped per pixel d=s/[z+s(1−z)], yielding same direction; this is proof only, direct XY mode simpler and safer (negative scale remap sign/denominator fails and precision cancellation).  
*Sources:* [registry.khronos.org/glTF/specs/2.0/glTF-2.0.html](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html), [github.com/KhronosGroup/glTF/blob/main/specification/2.0/sch](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.normalTextureInfo.schema.json), [github.com/KhronosGroup/glTF-Sample-Renderer/blob/main/sourc](https://github.com/KhronosGroup/glTF-Sample-Renderer/blob/main/source/Renderer/shaders/material_info.glsl), [github.com/KhronosGroup/glTF/issues/2284](https://github.com/KhronosGroup/glTF/issues/2284)  
*Where:* [`mathdot/research/gltf-normal-scale-backface-semantics`](https://github.com/kasherdata/Mathdot/tree/984247f06cbdd605db826826bf691f403d1bd538/mathdot/research/gltf-normal-scale-backface-semantics), branch `review/gltf-normal-scale-backface-semantics`, commit 984247f06c, 2026-12-29

<a id="ltc-coordinate-hardware-fixture"></a>
**LTC coordinate hardware acceptance fixture (PC Claude handoff).** Prepared graphics card test for the roughness coordinate of the area light table.  
*From its notes:* Isolated project and compute witness, NO production source changes, NO PC execution, NO F82 default, NO idea137. … Prior exact research review/grumbus-relief-glossy-ltc-residual, head #. … Fixture restores those RGB bytes, zeroes alpha/unused atlas; original F82 area alpha and lower environmental atlas deliberately not exercised. … Corrected y=sqrt(max(0,1-clamp(NdotV,0,1))).  
*Sources:* [github.com/selfshadow/ltc_code/blob/master/fit/fitLTC.cpp](https://github.com/selfshadow/ltc_code/blob/master/fit/fitLTC.cpp)  
*Related:* [native-ggx-table-sampler](#native-ggx-table-sampler), [leaf-btdf-hardware-fixture](nature.md#leaf-btdf-hardware-fixture), [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture)  
*Where:* [`mathdot/research/ltc-coordinate-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/dd8d0e811eb0eaadbaf375b6efc9313692f44c24/mathdot/research/ltc-coordinate-hardware-fixture), branch `review/grumbus-ltc-coordinate-hardware-fixture`, commit dd8d0e811e, 2026-12-30

<a id="ltc-raw-spherical-edge"></a>
**Robust raw-direction spherical edge for textured LTC area lights.** Textured area lights: an edge formula that stays exact for very small angles. A numeric hazard, no visible fault shown.  
*From its notes:* Direct current source numerical hazard in unclipped textured form factor, not actual rendered defect. … Cloud CPU FP32 reproduction, long-double represented-input reference. … Current raw Hill in ordinary max .00768 vector error, hybrid .0000384, strong raw atan2 .000000699; ordinary half-angle near positive retains source arithmetic. … CPU 30k four-edge sums paired old~5.8–6.9ms, hybrid~6.1–7.2, full raw exact~10–17ms noisy; no speed advantage and no GPU timing.  
*Sources:* [doi 10.1090/S0025-5718-2013-02679-8](https://doi.org/10.1090/S0025-5718-2013-02679-8), [eheitzresearch.wordpress.com/415-2/](https://eheitzresearch.wordpress.com/415-2/), [pharr.org/matt/blog/2019/11/03/difference-of-floats](https://pharr.org/matt/blog/2019/11/03/difference-of-floats)  
*Where:* [`mathdot/research/ltc-raw-spherical-edge`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/ltc-raw-spherical-edge), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-direct-binary-material-variants"></a>
**Additional directional binary material variant and timing gates (review-only, all native unrun).** Further test plan for the sun-only version of two materials per pixel. An earlier run on a card cut the error by 99.9 % when both materials are lit equally; this one wasn't run.  
*From its notes:* This isolated ordinary Godot project uses the exact candidate.gdshader and standard.gdshader from native direct candidate successor #. … The prior actual 122 HDR captures PASS and showed equal-bright ~99.90% RMSE reduction and exact unsupported/reference controls. … If output refuses or fails any control, retain evidence; do not silently relax tests. … The original native shadow failure remains unmodified.  
*Related:* [native-agent-playtest](tools.md#native-agent-playtest), [native-direct-binary-material-candidate](#native-direct-binary-material-candidate), [binary-direct-lighting-filmstrip](#binary-direct-lighting-filmstrip)  
*Where:* [`mathdot/research/native-direct-binary-material-variants`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-direct-binary-material-variants), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-ggx-table-sampler"></a>
**Fixed native RG16F GGX table sampler fixture — UNRUN/HOLD.** Prepared graphics card test for blending in the reflection table. Not run.  
*From its notes:* Copy the two exact generated reports and this fixture's project.godot, sampler.gd, sample_corr64.comp, sample_schlick128.comp into a new disposable folder. … CLI output strictly the machine JSON, not console logs. … Predeclared engineering gate max channel sampler error ≤.001 and no texel center mismatch; report full measured errors and worst index/values. … If a numerical gate fails, save report and exit1; don't silently relax threshold.  
*Related:* [ggx-table-format-interpolation](#ggx-table-format-interpolation), [ltc-coordinate-hardware-fixture](#ltc-coordinate-hardware-fixture), [leaf-btdf-hardware-fixture](nature.md#leaf-btdf-hardware-fixture)  
*Where:* [`mathdot/research/native-ggx-table-sampler`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-ggx-table-sampler), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

<a id="native-joint-material-surface"></a>
**Authored binary material surface appearance fixture (native unrun, HOLD).** Prepared picture test of a self-made two-material shader. Not run.  
*From its notes:* Follow-up to joint material mip moments and Forward+ hook design. … This is actual rendered spatial-surface validation of a self-contained custom material, not standard lit Godot shading or implementation of the proposed Forward+ hook. … It exercises real device mask filtering, independent endpoint color/reference renders and separate roughness-dependent reflection lookups. … Full-image RMSE and worst-case error per mode versus separately rendered endpoint reference.  
*Where:* [`mathdot/research/native-joint-material-surface`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/native-joint-material-surface), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Idea (1)

<a id="frontier-rendering-labs-procedural-veins"></a>
**Procedural veins.** Small demo project of procedural marble veins. No write-up.  
*Related:* [frontier-rendering-labs/reflection-cavity](reflections.md#frontier-rendering-labs-reflection-cavity)  
*Where:* [`mathdot/research/frontier-rendering-labs/procedural-veins`](https://github.com/kasherdata/Mathdot/tree/550a3376b12d4e7916a9717890997a295bb1a25c/mathdot/research/frontier-rendering-labs/procedural-veins), branch `mathdot-4.8`, commit 550a3376b1, 2026-12-31

### Right but tiny (1)

<a id="mobile-direct-light-accumulation"></a>
**Mobile explicit-half direct light accumulation precision.** Half precision sums of many lamps in the Mobile renderer lose accuracy; full precision is the simple cure. Not for Forward+.  
*From its notes:* Thus up to32 lights in this source scope (actual counts may be smaller). scene_forward_lights_inc.glsl:199–297 inout hvec3 sums each contribution; multiple contributions per light possible (rim/backlight/clearcoat etc). … Need widen each actual add, not accumulate separate per-light subtotal and change rounding/order. … Two half accumulators use same component storage bits as one float, yet more arithmetic/branches, so no reason claim half compensation faster.  
*Sources:* [leanprover-community.github.io/mathlib4_docs/Batteries/Data/](https://leanprover-community.github.io/mathlib4_docs/Batteries/Data/Float/ErrorFree.html)  
*Related:* [anisotropic-ggx-half-product](#anisotropic-ggx-half-product)  
*Where:* [`mathdot/research/mobile-direct-light-accumulation`](https://github.com/kasherdata/Mathdot/tree/f06f5b9e4209af76376c102402b6b6912cbd6563/mathdot/research/mobile-direct-light-accumulation), branch `review/grumbus-mobile-direct-light-accumulation`, commit f06f5b9e42, 2026-12-29
