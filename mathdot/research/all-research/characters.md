# Skin, hair, eyes and cloth

39 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="c-groom-directions"></a>
**Sparse tangent grooming from strokes (brief 132).** Brush a few strokes on a mesh and get a smooth direction field for hair or brushed metal over the whole surface. Offline tool; reports unavoidable swirl points.  
*From its notes:* This review creates an optional offline tool, not a runtime rendering change. … MathdotGroom.solve(vertices, triangle_indices, stroke_vertices, stroke_vectors) returns a Dictionary with ok and either error or a PackedVector3Array directions and diagnostics. … No mesh, skeleton or shader is altered by the call. … Unwelded import seams, boundaries, disconnected components, duplicate strokes and invalid projections return an error; weld/remesh explicitly upstream if appropriate.  
*Sources:* [doi 10.1145/2461912.2462005](https://doi.org/10.1145/2461912.2462005), [cs.cmu.edu/~kmcrane/Projects/GloballyOptimalDirectionFields/](https://www.cs.cmu.edu/~kmcrane/Projects/GloballyOptimalDirectionFields/)  
*Where:* [`mathdot/checks/groom-directions`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/groom-directions), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### On a branch (8)

<a id="c-cloth"></a>
**Moving cloth.** Simulated capes and robes on characters (points and threads, kept off the body). Six figures cost 0.3 ms of the frame after moving the work to other cores, from 52 to 54 ms before.  
*From its notes:* MathdotCloth3D lets it fall, fold, swing and trail behind, and keeps it off the body. … A figure walking, running and turning, with bones alone and with cloth … Lower it when legs come through, raise it for a big cape. … Solver alone (mathdot/research/cloth/test_solver.cpp): a hanging sheet stretches 4 % at most and 1.5 % in length; a strip swings 2 % slower than theory; the angle in wind is 1.7 % off; no point gets into a bar.  
*Where:* [`mathdot/checks/cloth`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/checks/cloth), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

<a id="c-eyes"></a>
**Wet, deep eyes.** Eye material with a clear cornea: the iris lies deeper, light bends on the way in and lights the far edge. Compared with a path tracer. Off unless used.  
*From its notes:* Eyes in games are often a picture on a ball. … A real eye is clear in front: the iris lies deeper, light bends on its way in, and a lamp from the side lights the far edge of the iris, not the near one. … Scenes that don't use it stay as they are. … Between pupil and rim, the brightness of the iris is within 2 % of the path tracer, for the sun from the front, the sun from the side and the sky.  
*Related:* [eyes](#eyes)  
*Where:* [`mathdot/checks/eyes`](https://github.com/kasherdata/Mathdot/tree/fef05538ca28ead725f85a5c469916dfe0d7a185/mathdot/checks/eyes), branch `review/claude-cloud-eyes`, commit fef05538ca, 2026-12-30

<a id="c-hair"></a>
**Hair.** Hair material for ordinary cards: reflection, transmission and backlight of colored strands, soft shadowing inside the hair. Compared with a path tracer.  
*From its notes:* Godot can stretch a highlight along hair, but the hair stays a solid thing: sharp cutouts, hard shadows, and dark when the light is behind it. … Real hair is thousands of thin strands of colored glass. … Light reflects off them, shines through them and fades a little with each strand it meets. … To repeat the comparison: project with -- export=folder writes the strands, and reference.py renders them (about 30 seconds a picture).  
*Related:* [authored-layered-hair-lock-fidelity](#authored-layered-hair-lock-fidelity)  
*Where:* [`mathdot/checks/hair`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/checks/hair), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

<a id="c-skin"></a>
**Skin of real size.** Skin scattering with a real size in millimeters, so close-ups and far views agree, and ears glow against the sun.  
*From its notes:* Light goes a few millimeters into skin before it comes out again. … That makes shadows soft and red at their edge, and lets ears glow against the sun. … Godot blurs skin by the same part of the screen at any distance. … A model that was tuned with a lower strength against the wax can go back up to 1.0.  
*Where:* [`mathdot/checks/skin`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/checks/skin), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

<a id="cloth"></a>
**Cloth: how it works.** How the cloth works: points and threads, five small steps, each solved forward and backward, with bending links. Description complete enough to rebuild.  
*From its notes:* Each place on the cloth is a point with a speed. … Threads between them don't stretch; soft links across each fold resist bending. … A frame is cut into five small steps, and in each step every thread pulls its two ends back to its length once in order and once in reverse order. … With one pass per step, the sheet in test_solver.cpp slowly shook itself apart.  
*Where:* [`mathdot/research/cloth`](https://github.com/kasherdata/Mathdot/tree/d4d4605f85d24f904a5a56213818bf0886915bb8/mathdot/research/cloth), branch `review/claude-cloud-arches`, commit d4d4605f85, 2026-12-31

<a id="eyes"></a>
**Eyes: how it works.** How the eye works: cornea of 7.8 mm on a 12 mm ball, exact surface per pixel, refraction to the iris, light focused at its far edge.  
*From its notes:* The front of an eye is part of a smaller ball, the cornea, with a radius of about 7.8 mm on an eyeball of 12 mm. … The shader moves the points of any ball onto this shape, and finds the exact place and normal for each pixel, whatever the mesh is. … This gives the bright edge on the far side of the iris and the dark one on the near side. iris_light.py compares it with six million rays: the mean is right within 1 % up to 60 degrees and 7 % at 75.  
*Related:* [authored-eye-caustic-transport](#authored-eye-caustic-transport), [c/eyes](#c-eyes)  
*Where:* [`mathdot/research/eyes`](https://github.com/kasherdata/Mathdot/tree/fef05538ca28ead725f85a5c469916dfe0d7a185/mathdot/research/eyes), branch `review/claude-cloud-eyes`, commit fef05538ca, 2026-12-30

<a id="hair"></a>
**Hair: how it works.** Cloud Claude: strand hair light: white surface reflection, light through the strand, and a colored inner reflection, each a short formula fitted to the geometry of a thread.  
*From its notes:* One strand is a rough glass thread with color inside. … Three kinds of light leave it: a reflection off the surface (white), light that goes through (strongest with the light behind), and light that comes back after a bounce inside (colored, seen from the front). … Color goes in as what a whole head of such hair looks like. … How much one strand takes is worked out from it with the published fit of Chiang and others.  
*Related:* [hair-tt-farfield-lut](#hair-tt-farfield-lut)  
*Where:* [`mathdot/research/hair`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/research/hair), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

<a id="skin"></a>
**Skin of real size: how it works.** Cloud Claude: light spread in skin at real size (3.7 mm red, 1.4 green, 0.7 blue), skipped where it fits in one pixel, stopped at depth edges.  
*From its notes:* Measured skin lets red light travel about 3.7 mm, green 1.4 mm and blue 0.7 mm. … Burley's curve says how much comes out at which distance. kernel.py sums it up along lines, because the blur runs in two passes, across and down. … Each pixel turns millimeters into pixels with its own depth and the slope of the surface. … Where all of it fits into one pixel, the blur is skipped.  
*Related:* [google-math-corpus-inventory/variable-projection-rgb-profile](#google-math-corpus-inventory-variable-projection-rgb-profile)  
*Where:* [`mathdot/research/skin`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/research/skin), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

### Works on paper (27)

<a id="authored-eye-caustic-transport"></a>
**Authored eye incident caustics: angular atlas and local inverse optical transport.** Light focused by the cornea onto the iris, from a small angular table. Several nodes give .8 % error, against 1.7 % for one point.  
*From its notes:* Optional quality research, no engine changes or GPU. … Light75°, cap6°, az43°: single point1.74%, oracle spatial Gaussian blur1.70%, 4 nodes .873%,7 nodes .844%,12 .867%. … Light78°, cap10°, az120°: point4.36%, oracle blur4.26%, 7 nodes1.21%,12 1.17%. … Light60°, cap20°, az−45°: point5.69%, oracle blur5.03%,7 nodes1.27%,12 1.20%.  
*Sources:* [history.siggraph.org/wp-content/uploads/2022/09/2018-Talks-C](https://history.siggraph.org/wp-content/uploads/2022/09/2018-Talks-Chiang_Plausible-Iris-Caustics-and-Limbal-Arc-Rendering.pdf), [pubmed.ncbi.nlm.nih.gov/19590107/](https://pubmed.ncbi.nlm.nih.gov/19590107/), [studios.disneyresearch.com/2014/11/19/high-quality-capture-o](https://studios.disneyresearch.com/2014/11/19/high-quality-capture-of-eyes/)  
*Related:* [eyes](#eyes)  
*Where:* [`mathdot/research/authored-eye-caustic-transport`](https://github.com/kasherdata/Mathdot/tree/442039d65435b27a42835fffc50560fdf324962f/mathdot/research/authored-eye-caustic-transport), branch `review/authored-eye-caustic-transport`, commit 442039d654, 2026-12-29

<a id="authored-fiber-multipath-pigment-transport"></a>
**Authored fiber multipath pigment transport (research only; HOLD).** Color of light hair after many bounces with fewer stored path groups; error about .1 to .5 %. Not a full hair model.  
*From its notes:* This is a deliberately narrow geometric-optics test, not a general hair BSDF or a real-time renderer. … Average across 25 scenarios: four groups lower/mid L2 1.290%/.528%, equal 16-value log table .523%; … 16 derivative knots .01932% vs 32 direct split .10613%. … Worst scenarios up to 1.47% aggregate L2 for eight knots (elliptical grazing); max per-query relative error 17.34% when scale is max(F,0.001 peak).  
*Sources:* [cs.cornell.edu/~srm/research/hair.html](https://www.cs.cornell.edu/~srm/research/hair.html), [cg.informatik.uni-bonn.de/publications/zinke-2008-dual](https://cg.informatik.uni-bonn.de/publications/zinke-2008-dual), [cs.cornell.edu/~srm/publications/SG08-shhair.html](https://www.cs.cornell.edu/~srm/publications/SG08-shhair.html), [eugenedeon.com/pdfs/egsrhair.pdf](https://eugenedeon.com/pdfs/egsrhair.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/authored-fiber-multipath-pigment-transport`](https://github.com/kasherdata/Mathdot/tree/ae2c079db4e9ddd7e003c174193fcbb778eeba40/mathdot/research/authored-fiber-multipath-pigment-transport), branch `review/authored-fiber-multipath-pigment-transport`, commit ae2c079db4, 2026-12-29

<a id="authored-layered-hair-lock-fidelity"></a>
**Authored layered hair locks: actual native Blender curves, cards and molded geometry.** Curves, cards and solid locks compared in a path tracer; soft light and mixed strands matter as much as strand count.  
*From its notes:* Quality-first virtual author groom research. … Exact main #, ledger # and FAILED_RESULTS # read. … Actual atlas 2340×984 pixels, uncompressed RGBA8 byte proxy 9,210,240; … Native Curves point+radius payload proxy 16B/control point, ~5.97MB for 373,248 points before curve offsets/attributes/BVH, ~1.12MB for 69,984; card atlas proxy alone 9.21MB, no measured GPU architecture/format layout/compression.  
*Sources:* [github.com/blender/blender/blob/v4.3.2/source/blender/makesd](https://github.com/blender/blender/blob/v4.3.2/source/blender/makesdna/DNA_curves_types.h)  
*Related:* [c/hair](#c-hair)  
*Where:* [`mathdot/research/authored-layered-hair-lock-fidelity`](https://github.com/kasherdata/Mathdot/tree/814d6570e8f004fe80ee1cef33a192287ef1006d/mathdot/research/authored-layered-hair-lock-fidelity), branch `review/authored-layered-hair-lock-fidelity`, commit 814d6570e8, 2026-12-30

<a id="authored-radial-pore-transport"></a>
**Authored radial pore reflectance and footprint bounds.** Light in skin pores averaged over the pixel, .1 to .6 % off with eight rings. Compared with fitted highlights.  
*From its notes:* Public primary references: Weyrich et al. measurement-based skin reflectance, Graham et al. measured facial microgeometry, Nagano et al. dynamic directional microstructure, LEAN Mapping, frequency-domain normal filtering, Kaplanyan et al. filtering normal distributions. … These measured techniques are stronger/general and not reproduced here. … For both integer period widths exact cancellation regardless phase. … Near arbitrary oblique/perspective footprints unsupported.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/skin-analysis/](https://graphics.ucsd.edu/~henrik/papers/skin-analysis/), [vgl.ict.usc.edu/Research/Microgeometry/](https://vgl.ict.usc.edu/Research/Microgeometry/), [vgl.ict.usc.edu/Research/SkinStretch/](https://vgl.ict.usc.edu/Research/SkinStretch/), [userpages.cs.umbc.edu/olano/papers/lean/](https://userpages.cs.umbc.edu/olano/papers/lean/) and 2 more in the notes  
*Related:* [radial-pore-mass-hardware-fixture](materials.md#radial-pore-mass-hardware-fixture)  
*Where:* [`mathdot/research/authored-radial-pore-transport`](https://github.com/kasherdata/Mathdot/tree/8847924e97a66ab4a995943a8ec7c71216a9bd80/mathdot/research/authored-radial-pore-transport), branch `review/authored-radial-pore-transport`, commit 8847924e97, 2026-12-29

<a id="authored-vellus-skin-detail"></a>
**Authored vellus and micron-scale skin surface detail.** Fine peach fuzz and micro bumps make close-up skin look natural; about 4 hairs per square millimeter. Subtle version recommended.  
*From its notes:* Visible quality candidate, research only. … Display-linear after AgX, not physical scene radiance: rim full-image bare skin23.19%, best joint sheen21.82%, straight21.82% versus curved; front bare9.44%, sheen9.00%, straight9.16%. … Sequence display-linear reference errors skin22.4%, sheen21.4%, straight22.9%, adjacent differences noisy (94–119% relative). … normal observed mean3.489%, expected3.447%;  
*Sources:* [vgl.ict.usc.edu/Research/PeachFuzz/](https://vgl.ict.usc.edu/Research/PeachFuzz/), [pubmed.ncbi.nlm.nih.gov/1993141/](https://pubmed.ncbi.nlm.nih.gov/1993141/), [pmc.ncbi.nlm.nih.gov/articles/PMC11830429/](https://pmc.ncbi.nlm.nih.gov/articles/PMC11830429/), [cs.cornell.edu/~srm/research/hair.html](https://www.cs.cornell.edu/~srm/research/hair.html) and 1 more in the notes  
*Where:* [`mathdot/research/authored-vellus-skin-detail`](https://github.com/kasherdata/Mathdot/tree/6e6b220e23929df401f9c45bdb87aa716cb82fd4/mathdot/research/authored-vellus-skin-detail), branch `review/authored-vellus-skin-detail`, commit 6e6b220e23, 2026-12-30

<a id="authored-wrinkle-birth-phase-segments"></a>
**Authored phase-segmented wrinkle birth/erasure, contact and triangle-chord certificate.** Wrinkles that appear and vanish along a sleeve without folding over, with proven contact bounds. Offline authoring.  
*From its notes:* Previous source review/certified-authored-wrinkle-transport head #. … 2010 example-based wrinkles, Gillette et al. … handoff w0=1−S,w1=S, quintic smoothstep S=6u^5−15u^4+10u³. … local_interval.cpp uses outward IEEE64 nextafter arithmetic, exactly represented controls, brackets mathematical and represented π, degree49/48 rigorous sine/cos Taylor polynomial (/x/≤8, error 3e−19, padded2^-48), exact critical point enclosure, guarded adjacent spline-cell support when floor ambiguous.  
*Sources:* [wanghmin.github.io/publication/wang-2010-ebw/Wang-2010-EBW.p](https://wanghmin.github.io/publication/wang-2010-ebw/Wang-2010-EBW.pdf), [cs.ubc.ca/labs/imager/tr/2015/CoarseClothWrinkle/gillette_20](https://www.cs.ubc.ca/labs/imager/tr/2015/CoarseClothWrinkle/gillette_2015_CoarseClothWrinkle.pdf), [microsoft.github.io/DynamicWrinkles/](https://microsoft.github.io/DynamicWrinkles/)  
*Where:* [`mathdot/research/authored-wrinkle-birth-phase-segments`](https://github.com/kasherdata/Mathdot/tree/981df37e77439db730ad32d9c641cd591217ab03/mathdot/research/authored-wrinkle-birth-phase-segments), branch `review/authored-wrinkle-birth-phase-segments`, commit 981df37e77, 2026-12-30

<a id="c-fiber-coarea-native-fixture"></a>
**Authored fiber coarea — isolated RGBA16F hardware acceptance fixture.** Table for the light of many hair fibers with varied directions, packed for the graphics card. Modeled error .9 to 2 % against 4 million rays. Not run on hardware.  
*From its notes:* Conditional quality tier, not a native hair feature. … Negative tests in inherited research show mixed orientations and correlated pigments fail single averaged approximation up to68% and168%. … Prior exact independent 4×1,048,576 actual 3D cylindrical ray references validated same model angular raster L2 .92–2.06%, maximum projected RGB mass error .194% using corrected full chord integration. … Atlas 5×17×65×RGBA16F, separate R16F normalizer 129×1, max-bound five vec4 F32.  
*Sources:* [cs.cornell.edu/~srm/publications/SG03-hair-abstract.html](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html), [eugenedeon.com/pdfs/egsrhair.pdf](https://eugenedeon.com/pdfs/egsrhair.pdf), [disneyanimation.com/publications/a-practical-and-controllabl](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/)  
*Related:* [fiber-orientation-coarea-transport](#fiber-orientation-coarea-transport)  
*Where:* [`mathdot/checks/fiber-coarea-native-fixture`](https://github.com/kasherdata/Mathdot/tree/02e2d2e03b1957b4c932f54a98843094bca948c3/mathdot/checks/fiber-coarea-native-fixture), branch `review/fiber-coarea-native-fixture`, commit 02e2d2e03b, 2026-12-30

<a id="certified-authored-wrinkle-transport"></a>
**Authored phase-registered strain/wrinkle transport (research only).** Move authored wrinkles with the pose through a small table of phases (6 KB), so they slide instead of fading.  
*From its notes:* 2010 Example-Based Wrinkle Synthesis for Clothing Animation, Gillette et al. … 2015 Real-Time Dynamic Wrinkling of Coarse Animated Cloth, Microsoft DynamicWrinkles. … Independent C++ CPU perspective z-buffer raster at 384×384, 4 poses in each accepted family ×3 views ×8 methods=384 rows, same triangles. … Equal-byte POD2 median mask .30–.32%, smooth p95 7.48–7.64°, exact normal-only oracle mask .45–.51%, smooth p95 1.26–1.49°.  
*Sources:* [wanghmin.github.io/publication/wang-2010-ebw/Wang-2010-EBW.p](https://wanghmin.github.io/publication/wang-2010-ebw/Wang-2010-EBW.pdf), [cs.ubc.ca/labs/imager/tr/2015/CoarseClothWrinkle/gillette_20](https://www.cs.ubc.ca/labs/imager/tr/2015/CoarseClothWrinkle/gillette_2015_CoarseClothWrinkle.pdf), [microsoft.github.io/DynamicWrinkles/](https://microsoft.github.io/DynamicWrinkles/)  
*Where:* [`mathdot/research/certified-authored-wrinkle-transport`](https://github.com/kasherdata/Mathdot/tree/baa0ede881b29594bee5656178a4035901a165a6/mathdot/research/certified-authored-wrinkle-transport), branch `review/certified-authored-wrinkle-transport`, commit baa0ede881, 2026-12-30

<a id="curved-hair-opacity-cone"></a>
**Curved hair optical-depth cones and directional scattering moments.** Shadow inside curved hair locks as cones of density, without assuming parallel strands.  
*From its notes:* Packed depth+tau: per-ray F32 first/last depth and final optical depth metadata, monotone UNORM16 coordinates and depths (refuse equal quantized depths). … If the original compressed transmittance has Lipschitz constant L=max slopeexp(-left_tau), the same-z error is =delta_tau+Ldelta_z. … Nominal 89,312 bytes (16-byte header +4/knot) vs176,320 raw F32 depth+tau events, 49.3% less; native aligned buffers, directory, empty texels, compressed fixed-depth competitors not included.  
*Sources:* [graphics.stanford.edu/papers/deepshadows/gamma-fixed/](https://graphics.stanford.edu/papers/deepshadows/gamma-fixed/), [cemyuksel.com/research/deepopacity/](https://www.cemyuksel.com/research/deepopacity/), [jcgt.org/published/0002/02/09/](https://jcgt.org/published/0002/02/09/), [cs.cornell.edu/~srm/publications/SG03-hair-abstract.html](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html) and 1 more in the notes  
*Where:* [`mathdot/research/curved-hair-opacity-cone`](https://github.com/kasherdata/Mathdot/tree/214b528d27349eabd45eeebd69167b4bcfa04525/mathdot/research/curved-hair-opacity-cone), branch `review/grumbus-curved-hair-opacity-cone`, commit 214b528d27, 2026-12-29

<a id="curved-tissue-adaptive-diffusion"></a>
**Curved, multilayer subsurface diffusion: positive adaptive transport cache.** Light spreading in curved, layered tissue, solved on a graph and cached. 1 to 8 % off; the cache breaks when the pose changes.  
*From its notes:* This is a candidate for authored high-fidelity skin/wax/marble transport, especially curved/thin backlit geometry, not a replacement for current screen-space SSS or a demonstration of photoreal skin. … By positivity, face grouping error = K e. … Best original ear blur compared with full discrete actual source ~8.41% front, 9.29% back, 14.63% rim, 21.59% pattern. … Proposed oriented kernel ~.98%, .99%, 3.48%,7.61%, but more storage and dynamic processing.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/bssrdf/](https://graphics.ucsd.edu/~henrik/papers/bssrdf/), [graphics.ucsd.edu/~henrik/papers/layered/](https://graphics.ucsd.edu/~henrik/papers/layered/), [research.nvidia.com/publication/2007-06_efficient-rendering-](https://research.nvidia.com/publication/2007-06_efficient-rendering-human-skin), [developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/cha](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-14-advanced-techniques-realistic-real-time-skin) and 4 more in the notes  
*Where:* [`mathdot/research/curved-tissue-adaptive-diffusion`](https://github.com/kasherdata/Mathdot/tree/3449dd10b9819c4e8f4225fca951d2454adee130/mathdot/research/curved-tissue-adaptive-diffusion), branch `review/curved-tissue-adaptive-diffusion`, commit 3449dd10b9, 2026-12-29

<a id="dipole-competing-survival-sampling"></a>
**Exact competing-survival sampling for diffuse subsurface reflectance (HOLD).** Draw exact distances for light under skin from two competing exponentials. No rejected samples.  
*From its notes:* 19 (1992) derives the photon diffusion dipole and compares it with Monte Carlo, phantoms and tissue measurements. … Exact survival S(X)=exp(-a X)/(1+X), a=kappa z. … Tail fraction =.001 for 16/40, refused 24/40, worst omitted mass fraction 72.63%. … Near-field caveat: synthetic mixture mass within first 1 mm ranges 16.85%–73.84%; many samples fall in near-field region where a diffusion approximation cannot be assumed physically validated by cited study.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/1518476/](https://pubmed.ncbi.nlm.nih.gov/1518476/), [pubmed.ncbi.nlm.nih.gov/20725319/](https://pubmed.ncbi.nlm.nih.gov/20725319/)  
*Related:* [gln-skin-transmission-profile](#gln-skin-transmission-profile)  
*Where:* [`mathdot/research/dipole-competing-survival-sampling`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/dipole-competing-survival-sampling), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="enamel-diffuse-port-transport"></a>
**Enamel-like layered dielectric: reciprocal diffuse port, spatial transfer, curved-shell extension.** Teeth: light that enters, wanders and leaves the enamel, reduced to a small transfer; 1 to 6 % off.  
*From its notes:* Adding-doubling and convolution diagonalization themselves are established techniques; specific low-dimensional diffuse port factor, reciprocal shortcut, depth-coupled and lateral/spherical application are the investigated transfers, not claim of historical invention. … Published dental work shows strongly forward scattering enamel, much stronger scattering dentin, wavelength-dependent appearance and varying shell thickness. … No specific spherical shape claim of actual teeth.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/21037659/](https://pubmed.ncbi.nlm.nih.gov/21037659/), [orbit.dtu.dk/files/10393700/RealTimeRenderingOfTeeth.pdf](https://orbit.dtu.dk/files/10393700/RealTimeRenderingOfTeeth.pdf), [studios.disneyresearch.com/wp-content/uploads/2019/03/Appear](https://studios.disneyresearch.com/wp-content/uploads/2019/03/Appearnce-Capture-and-Modeling-of-Human-Teeth.pdf), [rgl.epfl.ch/publications/Jakob2014Comprehensive](https://rgl.epfl.ch/publications/Jakob2014Comprehensive) and 2 more in the notes  
*Where:* [`mathdot/research/enamel-diffuse-port-transport`](https://github.com/kasherdata/Mathdot/tree/15d74c64d3b281d1c31085330a219f6acef7ee57/mathdot/research/enamel-diffuse-port-transport), branch `review/enamel-diffuse-port-transport`, commit 15d74c64d3, 2026-12-29

<a id="eye-conic-optics"></a>
**Authored conic eye optics: independent ray-reference and close-up visual comparison.** Exact refraction through a cornea shaped as a conic, with safe refusal at the rim. Basis of the eye materials.  
*From its notes:* Research / Claude implementation handoff. … At angled close-up, real irises and pupils appear through a curved transparent cornea, not merely as painted flat eyes. … 5 authored eye shell geometries × 6 orthographic view angles (0°,15°,30°,45°,60°,70°) × 65×65 sample rays = 126,750 queried rays. … Don't use the fast one-interface path unconditionally: although shared-ray coordinate error is small, it predicts 2,475 extra iris rays whose posterior cap/domain would actually refuse.  
*Sources:* [doi 10.1109/TVCG.2009.24](https://doi.org/10.1109/TVCG.2009.24), [studios.disneyresearch.com/2014/11/19/high-quality-capture-o](https://studios.disneyresearch.com/2014/11/19/high-quality-capture-of-eyes/), [pubmed.ncbi.nlm.nih.gov/19590107/](https://pubmed.ncbi.nlm.nih.gov/19590107/), [history.siggraph.org/wp-content/uploads/2022/09/2018-Talks-C](https://history.siggraph.org/wp-content/uploads/2022/09/2018-Talks-Chiang_Plausible-Iris-Caustics-and-Limbal-Arc-Rendering.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/eye-conic-optics`](https://github.com/kasherdata/Mathdot/tree/3e0e1aa9d4f348ad70907a2641436e49895f389b/mathdot/research/eye-conic-optics), branch `review/eye-conic-optics`, commit 3e0e1aa9d4, 2026-12-29

<a id="fiber-orientation-coarea-transport"></a>
**Joint longitudinal/transverse optical response of authored fiber orientations — research only.** Light of many tilted hair fibers in one integral over their directions. Parent of the hardware fixture.  
*From its notes:* Normalizer cheap positive approximation: for K≥8 use I0e≈(1+1/(8K)+9/(128K²)+225/(3072K³))/sqrt(2piK); low K approximate by half LUT129 nodes [0,8]; max observed relative .07698% over 100000 positive K values .001–600, no formal asymptotic error claim. … All aggregate chord reference-vs-independent-MC relative L2 .920–2.058%; safe nonforward .979–2.348%; max per-palette relative projected mass difference ≤.19373%, convergence 3→5 quadrature worst .0695% full, .0957% safe.  
*Sources:* [cs.cornell.edu/~srm/publications/SG03-hair-abstract.html](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html), [eugenedeon.com/pdfs/egsrhair.pdf](https://eugenedeon.com/pdfs/egsrhair.pdf), [disneyanimation.com/publications/a-practical-and-controllabl](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/), [pubmed.ncbi.nlm.nih.gov/17218750/](https://pubmed.ncbi.nlm.nih.gov/17218750/)  
*Related:* [c/fiber-coarea-native-fixture](#c-fiber-coarea-native-fixture), [virtual-fiber-lantern-transport](materials.md#virtual-fiber-lantern-transport)  
*Where:* [`mathdot/research/fiber-orientation-coarea-transport`](https://github.com/kasherdata/Mathdot/tree/02e2d2e03b1957b4c932f54a98843094bca948c3/mathdot/research/fiber-orientation-coarea-transport), branch `review/fiber-coarea-native-fixture`, commit 02e2d2e03b, 2026-12-30

<a id="gln-skin-transmission-profile"></a>
**GLn-inspired bounded fractional power and polynomial options for the native skin transmission profile.** Cheaper formula for light through skin, close to the six exponentials.  
*From its notes:* Let q=exp(−t/S), S=7.412^m, each original exponential q^{n+f} with integer n=floor(S/width), f∈[0,1). … F32 near q≈1, repeated powering amplifies initial q rounding. … Compare F32 profile then half output. m2 stable max4.296e−5, half native differences8.71%; simple prefix2e−5 max1.977e−5, half difference4.14%; hybrid max1.973e−5, half difference4.40%; early wrong slow tail max.006427. … Data footprint RGBA32F 1025 points16.4KB, RGBA16F8.2KB, cache and sampler actual unknown.  
*Sources:* [eugenedeon.com/pdfs/efficientskin.pdf](https://eugenedeon.com/pdfs/efficientskin.pdf), [iryoku.com/translucency/](https://www.iryoku.com/translucency/), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergRankThree/Coordinates/Algebraic/UpperBound/PolynomialApproximation.lean)  
*Related:* [dipole-competing-survival-sampling](#dipole-competing-survival-sampling)  
*Where:* [`mathdot/research/gln-skin-transmission-profile`](https://github.com/kasherdata/Mathdot/tree/2b7214a78567efc1025040be7c0ebf633ac8e5a3/mathdot/research/gln-skin-transmission-profile), branch `review/grumbus-gln-skin-transmission-profile`, commit 2b7214a785, 2026-12-29

<a id="google-cloth-global-bounds-half-shift"></a>
**Cloth implicit spring solve: global lower energy bound and safe half-shift preconditioner.** Implicit cloth step with a proven energy limit and a safer starting matrix. General use held back.  
*From its notes:* Optional narrow pre-factored CPU solver/validation candidate; … Not a full continuum cloth or collision solver. … For symmetric B, any positive weights v give lower min_i(B_ii−Σ_{j≠i}/B_ij/v_j/v_i) via similarity/Gershgorin. … compact-solver.js: 12 snapshots from six 7×7 /10×10 grids, h=1/60 or1/120, stiffness40/250/1500, gentle/wind/moving pins, initially horizontal drape and compressed wavy start with imposed displacement, and plane-cut negative.  
*Sources:* [arXiv 2510.27302](https://arxiv.org/abs/2510.27302), [publications.ri.cmu.edu/large-steps-in-cloth-simulation](https://publications.ri.cmu.edu/large-steps-in-cloth-simulation), [users.cs.utah.edu/~ladislav/bouaziz14projective/bouaziz14pro](https://users.cs.utah.edu/~ladislav/bouaziz14projective/bouaziz14projective.html), [mmacklin.com/xpbd.pdf](https://mmacklin.com/xpbd.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/google-cloth-global-bounds-half-shift`](https://github.com/kasherdata/Mathdot/tree/31d6956f63f44da156df8acdf3fd4681143fc094/mathdot/research/google-cloth-global-bounds-half-shift), branch `review/google-cloth-global-bounds-half-shift`, commit 31d6956f63, 2026-12-29

<a id="google-math-corpus-inventory-variable-projection-rgb-profile"></a>
**Shared-width RGB diffusion-profile fitting (variable projection).** Fit the red, green and blue spread of skin light with shared widths.  
*From its notes:* MultipleRHS.lean:376 global minimizer equivalence for varying RHS/model matrices; :480 derivative column. … Errata.lean:106,148 QR complement projector identity and derivative counterexample. … Worst heldout error among 167 admitted profiles 3.170%; … No shared admission exceeded 5% NRMSE or independent+2 points in this finite suite.  
*Sources:* [arXiv 2401.02301](https://arxiv.org/abs/2401.02301), [doi 10.3390/math11132839](https://doi.org/10.3390/math11132839), [github.com/google-deepmind/formal-papers-2024/blob/386f845dc](https://github.com/google-deepmind/formal-papers-2024/blob/386f845dce130a8604f86e8df99303918c544a9f/arxiv/2401.02301/Papers/arxiv_2401_02301/MultipleRHS.lean#L376), [github.com/google-deepmind/formal-papers-2024/blob/386f845dc](https://github.com/google-deepmind/formal-papers-2024/blob/386f845dce130a8604f86e8df99303918c544a9f/arxiv/2401.02301/Papers/arxiv_2401_02301/Errata.lean#L106)  
*Related:* [skin](#skin)  
*Where:* [`mathdot/research/google-math-corpus-inventory/variable-projection-rgb-profile`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/google-math-corpus-inventory/variable-projection-rgb-profile), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="hair-correlated-strip-profiles"></a>
**Coherent hair/fur strand coverage: correlated exact strip profiles (research only).** Gaps and overlaps of parallel strands in one pixel by exact strips, instead of averaged coverage, for clean fur edges.  
*From its notes:* Fixed depth: sweep edges, maintain ordered compositing tree over active layers; activation/deactivation updates O(log N), root gives exact (T,C). … It acts identically on both stored moments. … For1024 strips, 16,400 exact segments across8 views vs10,464 random and10,175 paired at 8 bits (36.2%/38.0% merged), with exact endpoints. n1024 fixed sweep163,840 compositing merge nodes across8 views, queries ~150k binary search steps across4096 pixels per cohort.  
*Sources:* [arXiv 2607.04230](https://arxiv.org/abs/2607.04230), [graphics.stanford.edu/papers/deepshadows/gamma-fixed/](https://graphics.stanford.edu/papers/deepshadows/gamma-fixed/), [cemyuksel.com/research/deepopacity/](https://www.cemyuksel.com/research/deepopacity/), [research.nvidia.com/publication/2011-08_stochastic-transpare](https://research.nvidia.com/publication/2011-08_stochastic-transparency) and 1 more in the notes  
*Where:* [`mathdot/research/hair-correlated-strip-profiles`](https://github.com/kasherdata/Mathdot/tree/236de32b4fdfcf424a99ff99e7552299ed3649f6/mathdot/research/hair-correlated-strip-profiles), branch `review/grumbus-hair-correlated-strip-profiles`, commit 236de32b4f, 2026-12-29

<a id="hair-trt-caustic-aligned-cdf"></a>
**Circular-fiber R / TRT glints: caustic mass integration, aligned HDR table, and normalized CDF filtering.** The narrow bright glint inside a hair: store its energy per bin, so the table doesn't miss the peak.  
*From its notes:* Point-Jacobian bin-center evaluation in the same smooth model genuinely fails: TRT mean 6.349% L2, worst 40.104%, maximum integrated energy error 17.984%. … Max interpolated TRT energy error at65×513 .1542% across tested widths, zero negative outputs. … Even 0.98/1.02 axis ratios (only 2% difference) in independent 5 views/2 absorption/4 roughness groups: σ=.006 max85.46%/85.97% TRT shape error; at σ=.25 still11.01%/17.20%; ratio1.02 TIR up to6.80%.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/hair/](https://graphics.ucsd.edu/~henrik/papers/hair/), [cs.cornell.edu/~srm/publications/SG03-hair-abstract.html](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html), [disneyanimation.com/publications/a-practical-and-controllabl](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/), [docs.unity.cn/Packages/com.unity.render-pipelines.high-defin](https://docs.unity.cn/Packages/com.unity.render-pipelines.high-definition%4017.1/manual/hair-master-stack-reference.html)  
*Related:* [hair-tt-farfield-lut](#hair-tt-farfield-lut)  
*Where:* [`mathdot/research/hair-trt-caustic-aligned-cdf`](https://github.com/kasherdata/Mathdot/tree/d3de25cea4763ab0da9a9d02e60ddcf25d8b0d19/mathdot/research/hair-trt-caustic-aligned-cdf), branch `review/hair-trt-caustic-aligned-cdf`, commit d3de25cea4, 2026-12-29

<a id="hair-tt-farfield-lut"></a>
**Cheap authored strand TT transmission: analytic cylindrical reference + warped FP16 table.** Light through a colored strand from a small table fitted to its peak.  
*From its notes:* Current public Mathdot source baseline #. … Density for uniform h is 0.5×dh/dφ = e(e−c)(e c−1)/(4W³). … Actual 3D reference computes true refraction, chord and possible total internal reflection (TIR); our circular-model approximation fails up to 133.4% relative L2 at ratio .6 (TIR on up to 59.6% of rays), 49.5% at .8, 37.2% at 1.25 and 42.3% at 1.6; ratio 1 control .000451%. … Favor authored LUT 16×129 or 24×193, not runtime quadrature.  
*Sources:* [cs.cornell.edu/~srm/publications/SG03-hair-abstract.html](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html), [disneyanimation.com/publications/a-practical-and-controllabl](https://disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/), [docs.unity.cn/Packages/com.unity.render-pipelines.high-defin](https://docs.unity.cn/Packages/com.unity.render-pipelines.high-definition%4017.1/manual/hair-master-stack-reference.html)  
*Related:* [hair](#hair), [hair-trt-caustic-aligned-cdf](#hair-trt-caustic-aligned-cdf)  
*Where:* [`mathdot/research/hair-tt-farfield-lut`](https://github.com/kasherdata/Mathdot/tree/c392584eaffe2d82b7aa56c1d4e88360359dfe55/mathdot/research/hair-tt-farfield-lut), branch `review/hair-tt-farfield-lut`, commit c392584eaf, 2026-12-29

<a id="hierarchical-feather-vane-detail"></a>
**Hierarchical decorative feather vane detail.** Feathers with modeled barbs and small side fibers, compared in offline renders. A close-up specialist.  
*From its notes:* Actual repo sheets whole.svg (9 panels) and macro.svg (6 panels), both verified. … Full presentation can be generated as a single 15-panel image; separate sheets avoid output truncation. … Tubes use 6 sides for barbs, 4 for finely spaced barbules, artist-selected roughness and pigment. … Strong ordinary card: curved mesh and color/alpha/height textures at1536×3072 made by rasterizing the same projected authored fibrous curves, not a weaker generic texture.  
*Sources:* [juanraul8.github.io/feathers-rendering/](https://juanraul8.github.io/feathers-rendering/), [onlinelibrary.wiley.com/doi/10.1111/cgf.15235](https://onlinelibrary.wiley.com/doi/10.1111/cgf.15235), [sciencedirect.com/science/article/abs/pii/S0097849321002028](https://www.sciencedirect.com/science/article/abs/pii/S0097849321002028), [light.informatik.uni-bonn.de/light.informatik.uni-bonn.de/re](https://light.informatik.uni-bonn.de/light.informatik.uni-bonn.de/rendering-iridescent-rock-dove-neck-feathers/index.html) and 1 more in the notes  
*Where:* [`mathdot/research/hierarchical-feather-vane-detail`](https://github.com/kasherdata/Mathdot/tree/8c62f3fad091e7331c452b96c08124d71360112e/mathdot/research/hierarchical-feather-vane-detail), branch `review/hierarchical-feather-vane-detail`, commit 8c62f3fad0, 2026-12-30

<a id="layered-skin-spectral-transmission"></a>
**Layered spectral skin transmission — authored material palettes and angular lookup.** Skin lit from behind, from layers computed by wavelength and stored in a small table per skin type.  
*From its notes:* Independent of the earlier screen-space SSS surface-provenance guard. … Same homogeneous slab split into 37%+63% layers, recombined: max discrepancy 7.5e−13. … Using diffuse result irrespective of incidence fails max 65.29% L2; strong fitted effective thickness d/μ^k control max 38.86% (fit k on training angles; finite sampled depth outside 8mm clamps for this comparator, not proposed runtime). … The 33×17 table ~4.38 KiB, 65×25 ~12.7 KiB.  
*Sources:* [graphics.ucsd.edu/~henrik/papers/skin_bssrdf/](https://graphics.ucsd.edu/~henrik/papers/skin_bssrdf/), [gfx.cs.princeton.edu/pubs/Donner_2008_ALH/donner08hskin.pdf](https://gfx.cs.princeton.edu/pubs/Donner_2008_ALH/donner08hskin.pdf), [iryoku.com/translucency/](https://www.iryoku.com/translucency/), [blog.selfshadow.com/publications/s2015-shading-course/burley](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf) and 4 more in the notes  
*Related:* [layered-spectral-pigment-transport](materials.md#layered-spectral-pigment-transport)  
*Where:* [`mathdot/research/layered-skin-spectral-transmission`](https://github.com/kasherdata/Mathdot/tree/d01d3eb1226dc964352326ee608fe72d469a8f14/mathdot/research/layered-skin-spectral-transmission), branch `review/layered-skin-spectral-transmission`, commit d01d3eb122, 2026-12-29

<a id="perspective-hair-lock-support"></a>
**Perspective support for authored swept-ellipse hair locks (research only).** Exact outline of thick hair locks in perspective. A simple estimate is off by only .04 pixel at ordinary distance.  
*From its notes:* For projected ring coordinate along a unit screen direction n, including perspective, q(θ)=(a+b cosθ+c sinθ)/(D+e cosθ+f sinθ). … For Dsqrt(e²+f²), extrema occur at K cosθ+J sinθ+H=0 with K=cD−af, J=ae−bD, H=ce−bf. … Actual extrema selected by evaluating both. … At normal distance, orthographic approx max error .0578px; near single lock width up to46px, orthographic max1.297px; strong inexpensive perspective linearization atan2(c−af/D,b−ae/D) (two antipodal angles) max .03741px.  
*Sources:* [arXiv 2405.10565](https://arxiv.org/abs/2405.10565), [animationsinstitut.de/fileadmin/user_upload/files_forschung/](https://animationsinstitut.de/fileadmin/user_upload/files_forschung/pdf/Publications/CVMP14_GPUHairLOD.pdf), [cemyuksel.com/research/hairmesh_rendering/](https://cemyuksel.com/research/hairmesh_rendering/), [developer.nvidia.com/blog/render-path-traced-hair-in-real-ti](https://developer.nvidia.com/blog/render-path-traced-hair-in-real-time-with-nvidia-geforce-rtx-50-series-gpus)  
*Where:* [`mathdot/research/perspective-hair-lock-support`](https://github.com/kasherdata/Mathdot/tree/050e787b947df5ef1f66e608e8293d903b6fa5ad/mathdot/research/perspective-hair-lock-support), branch `review/perspective-hair-lock-support`, commit 050e787b94, 2026-12-30

<a id="proof-authored-braid-topology"></a>
**Braid topology certificates for authored strand assets.** Check offline that a braid or rope keeps its crossings between versions.  
*From its notes:* Cloud-only research, no native tests or engine edits. … Proposed offline asset QA for structured hair braids, ribbons, ropes, cables: detect unintended change of authored crossing topology between versions of a monotonically parameterized strand bundle. … Recommend cached pair signature for repeated asset validation, optional B3 difference disproof if tied; exact reduced word fallback or explicit UNKNOWN; not an engine hot-path optimization.  
*Sources:* [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Braid/Artin/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Braid/Artin/Proofs.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Garside/WordProblem/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Garside/LeftCanonicalForm/Statements.lean) and 1 more in the notes  
*Where:* [`mathdot/research/proof-authored-braid-topology`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-authored-braid-topology), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="scene-hair-conic-tile-culling"></a>
**Dense curve-lock conic tile culling: scene-scaled follow-up.** Hair locks: which screen tiles each touches, with tests along the diagonals too.  
*From its notes:* That ordinary engine path is not a native strand-span tile system; this is a proposal for authored curve geometry, not a claimed improvement to existing Godot culling without a corresponding renderer. … Candidate conic is .81% above ideal sampled projected rectangle and .77% above ideal sampled octagon without materializing 84 vertices/span in broad phase. … Cheap para ~23% faster than fast conic in that run; … 3.5% candidate reduction may not offset extra compute.  
*Sources:* [arXiv 2405.10565](https://arxiv.org/abs/2405.10565), [cemyuksel.com/research/hairmesh_rendering/](https://cemyuksel.com/research/hairmesh_rendering/)  
*Where:* [`mathdot/research/scene-hair-conic-tile-culling`](https://github.com/kasherdata/Mathdot/tree/e347c6c236d6281d563f9daa6e7eb830e7316dac/mathdot/research/scene-hair-conic-tile-culling), branch `review/scene-hair-conic-tile-culling`, commit e347c6c236, 2026-12-30

<a id="shared-variance-sss-profile"></a>
**Shared-variance Gaussian diffusion profile with projected surface metric (CPU research).** Light spread in skin as a mix of round blurs measured along the real surface.  
*From its notes:* Burley, Extending the Disney BRDF to a BSDF with Integrated Subsurface Scattering, ; … Jimenez et al., Separable Subsurface Scattering, ; d'Eon & Luebke, Advanced Techniques for Realistic Real-Time Skin Rendering, . … For any bounded [0,1] image on a homogeneous plane, convolution error is ≤ total variation (TV) between normalized blur kernels. … Values below are transfer error vs prescribed target, not measured perceived skin color or ground-truth radiative transport.  
*Sources:* [seanet.com/~myandper/abstract/memo1504.htm](https://www.seanet.com/~myandper/abstract/memo1504.htm), [blog.selfshadow.com/publications/s2015-shading-course/burley](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf), [cg.tuwien.ac.at/research/publications/2015/Jimenez_SSS_2015/](https://www.cg.tuwien.ac.at/research/publications/2015/Jimenez_SSS_2015/Jimenez_SSS_2015-paper.pdf), [research.nvidia.com/publication/2007-08_advanced-techniques-](https://research.nvidia.com/publication/2007-08_advanced-techniques-realistic-real-time-skin-rendering)  
*Where:* [`mathdot/research/shared-variance-sss-profile`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/shared-variance-sss-profile), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="weighted-hair-transmission"></a>
**A two-path energy approximation for refractive round fibers (HOLD).** Hair light with two paths of polarization instead of an average.  
*From its notes:* Weighted two-node: mean relative error 0.000434%, worst 0.01183%, zero observed guard tolerance violations. … Fresnel-weighted mean path: mean 0.19380%, worst 2.88770%. … Direct GL4: mean 0.04968%, worst 0.33949%. … Unguarded stress case eta=1.02, z=.75, tau=10 loses 58.53% of transmission even though exact T=.0002904; eta=1.5219, z=.363, tau≈95 loses 96.26% relatively but transmitted power is practically negligible (~7.84e-36).  
*Sources:* [pubmed.ncbi.nlm.nih.gov/20706415/](https://pubmed.ncbi.nlm.nih.gov/20706415/), [pubmed.ncbi.nlm.nih.gov/19859243/](https://pubmed.ncbi.nlm.nih.gov/19859243/), [pubmed.ncbi.nlm.nih.gov/14664225/](https://pubmed.ncbi.nlm.nih.gov/14664225/)  
*Related:* [periodic-prism-polarization](reflections.md#periodic-prism-polarization), [two-interface-polarization](reflections.md#two-interface-polarization)  
*Where:* [`mathdot/research/weighted-hair-transmission`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/weighted-hair-transmission), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Failed (2)

<a id="authored-eyelid-wetline-optics"></a>
**Authored eye wetline optical detail — HOLD production geometry.** Real geometry for the wet line at the eyelid: an ordinary glossy strip does nearly as well.  
*From its notes:* Actual presentation.svg 9 matched panels (front, oblique, low grazing light/views; dry, painted glossy, refractive bridge), crop.svg explicitly 2× nearest-pixel magnified crop of same source, NOT a new high-res image. … Matte marginal pigment on lower-lid-to-globe strip. … Front lower-rim ROI x36..283 y173..223: painted vs geometry RMS .04355, MAE .01291; dry vs geometry .04138/.01251. … Coarser grid80×6 would have1,134 vertices/~2,264 triangles, 40×4 410/~816.  
*Sources:* [studios.disneyresearch.com/2014/11/19/high-quality-capture-o](https://studios.disneyresearch.com/2014/11/19/high-quality-capture-of-eyes/), [media.disneyanimation.com/uploads/production/publication_ass](https://media.disneyanimation.com/uploads/production/publication_asset/66/asset/realisticEyeMotion.pdf), [sciencedirect.com/science/article/pii/S2405844019364382](https://www.sciencedirect.com/science/article/pii/S2405844019364382)  
*Where:* [`mathdot/research/authored-eyelid-wetline-optics`](https://github.com/kasherdata/Mathdot/tree/90e829eb6459de42b42729d2ffd785ce6f0bda89/mathdot/research/authored-eyelid-wetline-optics), branch `review/authored-eyelid-wetline-optics`, commit 90e829eb64, 2026-12-30

<a id="authored-layered-nail-plate"></a>
**Authored curved nail plate optics and local pigment parallax.** Full glass-like fingernails: painted glossy material looks cleaner.  
*From its notes:* presentation.svg 12 actual matched CPU stills: rows front, grazing side, free-edge/back lighting; columns opaque PBR, strong coat, actual curved dielectric with absorption and approximate surface edge scattering, full volumetric scatter/absorption. … Camera, light, finger, closed plate geometry, base pigment and cuticle identical across controls; camera/light change together between rows, no continuous motion validation. … Source color and refraction deliberately separated.  
*Sources:* [sciencedirect.com/science/article/pii/S0738081X13001351](https://www.sciencedirect.com/science/article/pii/S0738081X13001351), [graphics.stanford.edu/~henrik/papers/egwr99/](https://graphics.stanford.edu/~henrik/papers/egwr99/), [docs.blender.org/manual/en/4.3/render/cycles/object_settings](https://docs.blender.org/manual/en/4.3/render/cycles/object_settings/object_data.html)  
*Where:* [`mathdot/research/authored-layered-nail-plate`](https://github.com/kasherdata/Mathdot/tree/0ddc52e881c8fd173d65740f51bccb363dc57272/mathdot/research/authored-layered-nail-plate), branch `review/authored-layered-nail-plate`, commit 0ddc52e881, 2026-12-30

## Only for Godot

### Works on paper (1)

<a id="skin-sss-surface-provenance"></a>
**Skin diffuse-scattering boundary isolation — CPU research handoff.** Skin blur should not leak between different surfaces that touch on screen; filter test.  
*From its notes:* This is an original synthetic filter study, not a native GPU result or proof of photorealism. … Close-up skin should soften diffuse shadow boundaries while preserving surface identity and specular highlights. … The primary 90 conditions use two-pass 64×64 synthetic diffuse charts, 3 subpixel contour phases and 3 sample scales per scenario. … The oval worst-case error is 98.96% lower than existing filter; corresponding mean RMSE across nine cases drops .020067 → .00011687 (99.42%).  
*Sources:* [iryoku.com/separable-sss/](https://www.iryoku.com/separable-sss/), [blog.selfshadow.com/publications/s2015-shading-course/burley](https://blog.selfshadow.com/publications/s2015-shading-course/burley/s2015_pbs_disney_bsdf_notes.pdf)  
*Where:* [`mathdot/research/skin-sss-surface-provenance`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/skin-sss-surface-provenance), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31
