# Water, plants, weather, particles and fire

49 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="foliage-elastica-wind-normals"></a>
**Foliage wind bending: inextensible distributed-load curves and coherent normals.** Grass and stems that bend in wind without stretching, with fitting normals. Became bending_grass.  
*From its notes:* Official shader docs describe VERTEX/NORMAL/TANGENT/BINORMAL in model space and custom/world coordinate transforms. … Crytek original technical description in GPU Gems 3, Vegetation Procedural Animation and Shading in Crysis (efficient procedural broad and detail wind, authored controls). … Order3/5 direct expansions include f3/f5 and higher sine/cos terms; order3 at .6 rad max .0003248 H, angle .03247°, at 1.5 fails (max .0741 H and 10.22°).  
*Sources:* [docs.godotengine.org/en/latest/tutorials/shaders/shader_refe](https://docs.godotengine.org/en/latest/tutorials/shaders/shader_reference/spatial_shader.html), [developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/cha](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-16-vegetation-procedural-animation-and-shading-crysis), [sciencedirect.com/science/article/pii/S009364132300054X](https://www.sciencedirect.com/science/article/pii/S009364132300054X), [sciencedirect.com/science/article/pii/S2352012420305087](https://www.sciencedirect.com/science/article/pii/S2352012420305087)  
*Where:* [`mathdot/research/foliage-elastica-wind-normals`](https://github.com/kasherdata/Mathdot/tree/2f0d076963380799c519d9776c4fbae77bb5da80/mathdot/research/foliage-elastica-wind-normals), branch `review/foliage-elastica-wind-normals`, commit 2f0d076963, 2026-12-29

### On a branch (8)

<a id="c-fire"></a>
**Fire check.** Fire, smoke and spells as a small real gas simulation in a box, with light inside and shadows outside, instead of flat cards. Clearly better pictures; no frame times recorded in the check.  
*From its notes:* A courtyard made by script, seen from a game camera (17 m away, 45 degrees down), to compare the node MathdotFire3D with the usual way of making fire, smoke and spells: flat pictures that face the camera. … "Flat cards" are Godot's own particles with a sheet of 64 flame pictures and a puff of smoke. … Each picture shows the middle of a 1920x1080 screen, dot for dot. … People push the gas aside when they walk through (fx=poison walk=1 set=share_gas:0).  
*Related:* [fire](#fire)  
*Where:* [`mathdot/checks/fire`](https://github.com/kasherdata/Mathdot/tree/a06303b53f755f357b45b16b2b2477d7133d12e6/mathdot/checks/fire), branch `review/claude-cloud-together-2`, commit a06303b53f, 2026-12-30

<a id="c-leaves"></a>
**Light through leaves.** Leaf material with real two-sided light: glows against the sun without turning sunny sides lime green. Compared with a path tracer.  
*From its notes:* A leaf against the sun glows yellow-green, and the leaves behind it get what is left of that light. … Plain Godot shows such leaves as dark cutouts. … Godot's backlight lights them, but also brightens the sunny side, so whole trees turn lime green. … Plain Godot with them is off by 17.9, 40 % in the first view.  
*Where:* [`mathdot/checks/leaves`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/checks/leaves), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

<a id="c-stained-glass"></a>
**Stained glass.** The sun throws a whole row of colored windows into a room with one light and one shadow map.  
*From its notes:* MathdotStainedGlass lets the sun throw the picture of a window into a room. … One node, one light and one shadow map serve a whole row of equal windows. … Exact, Mathdot, Godot's own projector, empty windows … While the sun moves, the shadow map is drawn again for each 0.03 degrees and the picture made again for each half degree, about 4 ms of processor time.  
*Where:* [`mathdot/checks/stained-glass`](https://github.com/kasherdata/Mathdot/tree/3206ca8cf55aee9d1cb86fda8f5883dd0949b7fc/mathdot/checks/stained-glass), branch `review/claude-stained-glass`, commit 3206ca8cf5, 2026-12-31

<a id="c-stained-glass-daylight"></a>
**Stained glass in the light of the sun and the sky.** Soft colored light from the sky through stained glass, also when the sun is elsewhere, from the measured view of sky and ground. One ray for the sun's patch is 21 to 41 % off; several rays fix it.  
*From its notes:* Real stained glass colors a room softly even when the sun is somewhere else, because it always sees the sky. … MathdotStainedGlass.follow_daylight (off by default) adds that. … room.py: one stained window (3 x 4 m), one clear skylight (3 x 3 m), a blue sky that is paler at the horizon. … Behind a person the floor should keep 48 % of it in the first half meter, 63 % up to one meter and 69 % up to two.  
*Related:* [stained-glass-transmission](shadows.md#stained-glass-transmission), [stained-glass-shafts](bounced-light.md#stained-glass-shafts)  
*Where:* [`mathdot/checks/stained-glass-daylight`](https://github.com/kasherdata/Mathdot/tree/0df23e6a85ca3ebadb33205b2f61082176dae4c3/mathdot/checks/stained-glass-daylight), branch `review/claude-stained-glass-2`, commit 0df23e6a85, 2026-12-31

<a id="c-water"></a>
**Water check.** Water surface with waves, depth color, foam and shores, against a plain water plane.  
*From its notes:* "Plain water plane" is what Godot offers by itself: a flat mesh with a see-through standard material and two layers of moving bumps. … Both columns were drawn by Mathdot, which draws such a scene the same way as official Godot 4.8. … water=none, plain or new, and look=0 (realistic) or 1 (painted). … set=wind_speed:15.0,surf_height:1.0 changes properties of the node.  
*Where:* [`mathdot/checks/water`](https://github.com/kasherdata/Mathdot/tree/9f7e588d1f3f58faea56461ca02f3a7e16792ab4/mathdot/checks/water), branch `review/claude-cloud-together`, commit 9f7e588d1f, 2026-12-30

<a id="fire"></a>
**Fire, smoke and spells: how the node works.** How the fire works: a small gas simulation in compute shaders on up to 115x32x115 cells; fuel becomes heat and smoke, drawn as a volume.  
*From its notes:* modules/mathdot_fire, node MathdotFire3D. … The pictures and checks are in checks/fire. … Flat cards that face the camera were made for a camera at eye level. … Fuel burns to heat and smoke; hot gas cools faster than warm gas.  
*Related:* [c/fire](#c-fire)  
*Where:* [`mathdot/research/fire`](https://github.com/kasherdata/Mathdot/tree/7b28587f0f76286f72122f5b21fc3939d607f527/mathdot/research/fire), branch `review/claude-cloud-fire-magic`, commit 7b28587f0f, 2026-12-30

<a id="leaves"></a>
**Light through leaves: how it works.** Cloud Claude: light through leaves with two real sides, and how far inside the crown the light has come from the sun's shadow map. Godot's backlight brightens both sides.  
*From its notes:* A thin leaf sends part of the light back, and lets part of it through to the other side, evenly in all directions. … So the side away from the light gets through × cos(angle), and the side facing it gets nothing extra. … The sun's shadow map knows where its light first hit something. … The distance from there to a leaf says how much foliage lies between.  
*Where:* [`mathdot/research/leaves`](https://github.com/kasherdata/Mathdot/tree/6da6b644e9effb8e02ae71255271a94bd30f9ab9/mathdot/research/leaves), branch `review/claude-cloud-cloth`, commit 6da6b644e9, 2026-12-30

<a id="water"></a>
**Water: design notes and sources.** Cloud Claude: ocean and lakes from wave tiles of 211, 47 and 11 m, with foam, reflections and light patterns below.  
*From its notes:* For modules/mathdot_water, the node MathdotWaterBody3D. … Links: Bruneton 2010, Horvath 2015, Atlas, GDC 2019, Portal 2. … Only the public pages about its water system were looked up, to know which features people expect: sea, lake and river bodies, shore waves, and water that is one opaque layer over the scene. … The papers were cited from what is generally known about them.  
*Sources:* [doi 10.1145/2791261.2791267](https://doi.org/10.1145/2791261.2791267), [hal.archives-ouvertes.fr/inria-00443630v3](https://hal.archives-ouvertes.fr/inria-00443630v3), [gpuopen.com/gdc-presentations/2019/gdc-2019-agtd6-interactiv](https://gpuopen.com/gdc-presentations/2019/gdc-2019-agtd6-interactive-water-simulation-in-atlas.pdf), [slideshare.net/slideshow/siggraph-2010-water-flow-in-portal-](https://www.slideshare.net/slideshow/siggraph-2010-water-flow-in-portal-2/4899875)  
*Related:* [google-whitecap-jacobian-cdf](#google-whitecap-jacobian-cdf)  
*Where:* [`mathdot/research/water`](https://github.com/kasherdata/Mathdot/tree/9f7e588d1f3f58faea56461ca02f3a7e16792ab4/mathdot/research/water), branch `review/claude-cloud-together`, commit 9f7e588d1f, 2026-12-30

### Works on paper (33)

<a id="authored-water-bead-optics"></a>
**Authored water bead optics on a leaf.** Water drops on a leaf as real caps against a clearcoat bump: better in close-ups only.  
*From its notes:* Actual CPU image: presentation.svg, 1536×1230, 12 panels each 384×384. … Rows change the camera and light together (separate matched-view stills rather than temporal motion test). … 52×32mm nominal leaf, curved midrib, 0.24mm solidification. … Whole opaque-leaf display RGB RMSE low vs high mesh 1.296%, 1.558%, 1.921%; fraction with max absolute channel gap .1: .501%, .884%, 1.302%.  
*Sources:* [graphics.stanford.edu/~henrik/papers/egwr99/](https://graphics.stanford.edu/~henrik/papers/egwr99/), [faculty.cc.gatech.edu/~turk/my_papers/droplet.pdf](https://faculty.cc.gatech.edu/~turk/my_papers/droplet.pdf)  
*Related:* [authored-sequin-embroidery-detail](materials.md#authored-sequin-embroidery-detail), [native-droplet-coverage-fixture](materials.md#native-droplet-coverage-fixture)  
*Where:* [`mathdot/research/authored-water-bead-optics`](https://github.com/kasherdata/Mathdot/tree/5bef1d4da3a5742d4df417d48a4e4b8c79731989/mathdot/research/authored-water-bead-optics), branch `review/authored-water-bead-optics`, commit 5bef1d4da3, 2026-12-30

<a id="circular-sun-pane-footprints"></a>
**Circular solar disk through colored glass: true penumbra geometry and moving sunlight.** Exact share of the round sun seen through each pane of colored glass, for crisp colored edges that widen correctly.  
*From its notes:* Quality-first result: realistic angular sun radius .25° (approximately .5° apparent diameter), unlike earlier rectangular slope footprint. … CPU median original→FAST same-run 49.31→16.86ms realistic sun (2.92×), 390.65→184.32ms larger source, 44.45→21.23ms blocker. … Actual original separate timing run one/4/16/64 sample realistic 5.18/13.59/38.01/135.29ms; broad 2.32/6.35/29.71/102.43ms; not same run as fast timing, no strict cross-run speed ratio.  
*Sources:* [pbr-book.org/4ed/Sampling_Algorithms/Sampling_Multidimension](https://www.pbr-book.org/4ed/Sampling_Algorithms/Sampling_Multidimensional_Functions), [research.nvidia.com/publication/2011-02_colored-stochastic-s](https://research.nvidia.com/publication/2011-02_colored-stochastic-shadow-maps)  
*Where:* [`mathdot/research/circular-sun-pane-footprints`](https://github.com/kasherdata/Mathdot/tree/241fa6fc41756055193af59784fdb70117e75dab/mathdot/research/circular-sun-pane-footprints), branch `review/grumbus-circular-sun-pane-footprints`, commit 241fa6fc41, 2026-12-30

<a id="directional-foliage-visibility"></a>
**Directional foliage visibility and conservative wind envelopes.** Precomputed visibility of leaf clusters by direction with a margin for wind: a fifth to a third of the checks.  
*From its notes:* Established directional/billboard/visibility techniques motivate this specific full-cell depth-order and conservative boundary formulation; no novelty claim about the broader literature. … View boundary primitive tests 19.46% of BVH; shadow tests 31.23%, plus depth search and tree traversal. … Zero wrong first-hit IDs, max depth error 2.31e-14, shadow error ≤2.8e-17. … View boundary checks 32.67% of geometric BVH, shadow checks 54.96%.  
*Sources:* [diglib.cgv.tugraz.at/items/114bac30-ab84-4b5e-9147-268808f6b](https://diglib.cgv.tugraz.at/items/114bac30-ab84-4b5e-9147-268808f6ba51), [gametools.org/projects_udg/gt_ibr/papers/multilayeredIndirec](https://www.gametools.org/projects_udg/gt_ibr/papers/multilayeredIndirectTexturing.pdf), [graphics.uni-konstanz.de/publikationen/Kratt2014AdaptiveBill](https://graphics.uni-konstanz.de/publikationen/Kratt2014AdaptiveBillboardClouds/index.html), [onlinelibrary.wiley.com/doi/full/10.1111/j.1467-8659.2012.03](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1467-8659.2012.03016.x)  
*Where:* [`mathdot/research/directional-foliage-visibility`](https://github.com/kasherdata/Mathdot/tree/50d7d5752ff3f2ceff79152a8e1dd5901af18b5d/mathdot/research/directional-foliage-visibility), branch `review/grumbus-directional-foliage-visibility`, commit 50d7d5752f, 2026-12-29

<a id="environment-spectral-field"></a>
**Guarded periodic temperature field (research only).** A soft temperature or fog field as a few waves carried by wind, 39 to 77 % less work.  
*From its notes:* This low-priority shared environment field is not a weather simulation. … In a horizontally periodic 256m authored domain, model a temperature anomaly T in degrees Celsius with prescribed spatially uniform wind W(t) [m/s] and scalar diffusivity D(t)=0 [m²/s]. … Smooth selected110/120 and modal work 384,000 -90,000 (-76.56%); dense60 selected, 384,000-234,400 (-38.96%); slow diffusion and invalid metadata selected0. … Full sum used when finite-bound policy fails for supported field.  
*Sources:* [math.mit.edu/classes/18.306/Notes/LectureTopics306.pdf](https://math.mit.edu/classes/18.306/Notes/LectureTopics306.pdf), [research.autodesk.com/app/uploads/2023/03/realtime-fluid-dyn](https://www.research.autodesk.com/app/uploads/2023/03/realtime-fluid-dynamics-for.pdf_recpiqfORriEwf7FN.pdf)  
*Related:* [gln-balanced-spectral-wind](#gln-balanced-spectral-wind)  
*Where:* [`mathdot/research/environment-spectral-field`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/environment-spectral-field), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="finite-source-droplet-reflection"></a>
**Finite-source external reflection from sparse spherical-cap droplets (HOLD).** Highlights of sparse round drops under a lamp with size.  
*From its notes:* Combines earlier guarded sessile-drop coverage (research/spherical-cap-droplet-coverage, review #) with finite-solid-angle source integration (research/finite-cone-hg) to derive a directional external reflection model. … This is geometrical optics, not HG, a shadow feature or a new theorem. … Accepted positive max relative error 0.001904%, mean 0.0003632% versus GL128x256, zero observed 1% guard violations; … First-moment alternative max 0.002387%, mean 0.0003787%, not an improvement.  
*Sources:* [pubmed.ncbi.nlm.nih.gov/20332982/](https://pubmed.ncbi.nlm.nih.gov/20332982/), [philiplaven.com/Publications/AO-50-28-F29.pdf](https://www.philiplaven.com/Publications/AO-50-28-F29.pdf), [pmc.ncbi.nlm.nih.gov/articles/PMC6930299/](https://pmc.ncbi.nlm.nih.gov/articles/PMC6930299/)  
*Where:* [`mathdot/research/finite-source-droplet-reflection`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/finite-source-droplet-reflection), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="foliage-coverage-bonferroni"></a>
**Correlated distant foliage coverage and depth moments (specialist,HOLD runtime).** Coverage of overlapping far leaves with an upper and lower limit from overlaps of two and three. Too costly at runtime.  
*From its notes:* LEAVES shading reserved, explicitly excludes denser plants/impostors/cutout edges. … Prior exact directional foliage hit index deals with point rays and exact first IDs, this extension deals with integrated subpixel coverage and correlated depth/color/normal, not repeated leaf shading. … Let S_j=sum integral over all j-fold intersections. … Color and normal error follow sum of known per-leaf coefficient magnitudes times area widths, background included.  
*Sources:* [doi 10.1145/800031.808585](https://doi.org/10.1145/800031.808585), [cg.iit.bme.hu/~szirmay/tree2.pdf](https://cg.iit.bme.hu/~szirmay/tree2.pdf), [diglib.eg.org/items/f2a225c9-0e08-4e84-a6e0-9512ca55ce35](https://diglib.eg.org/items/f2a225c9-0e08-4e84-a6e0-9512ca55ce35)  
*Where:* [`mathdot/research/foliage-coverage-bonferroni`](https://github.com/kasherdata/Mathdot/tree/22160bcd2546dfa7dcc2b4bdcd2bd86e112e042e/mathdot/research/foliage-coverage-bonferroni), branch `review/grumbus-foliage-coverage-bonferroni`, commit 22160bcd25, 2026-12-30

<a id="foliage-coverage-hardware-fixture"></a>
**Hardware-ready narrow foliage tile coverage acceptance (HOLD runtime).** Hardware test for it, not run; the shader is heavy.  
*From its notes:* Source-only continuation of foliage coverage Bonferroni head 22160bcd; … Prior exact general polygon study reduced CPU clip calls, not hardware cost. … More than three fallback to same 8×8 point-traced geometry as baseline. … 1: exact 8×8 per-pixel geometric sampling with bbox candidate list, actual current projected leaf geometry, depth test, coverage plus weighted depth/color/normal.  
*Where:* [`mathdot/research/foliage-coverage-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/1c6bc746cc315e243f05661b7f7c7399f96d3be3/mathdot/research/foliage-coverage-hardware-fixture), branch `review/grumbus-foliage-coverage-hardware-fixture`, commit 1c6bc746cc, 2026-12-30

<a id="gln-alpha-order-diameter"></a>
**GL_n layer-cake alpha order diameter and particle sorting guard (HOLD GPU).** Limit on how wrong a picture of unsorted transparent sprites can be; skip sorting when it is small.  
*From its notes:* Text source only, no Lean execution or verification. … Potential ordered depth-center groups: keep all bins in original sorted order, exact sort within any ambiguous bin, permit arbitrary within eligible bins whose ideal diameter sum≤requested error. … Low-alpha diverse 512 case skips 22.9% particles/comparison slots versus exact binned baseline, 82.9% vs whole bitonic; worst hybrid pixel .0000129, strong moment model .0000156, average blended .000141.  
*Sources:* [github.com/constantterm/gln](https://github.com/constantterm/gln), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/SortingNetworks/BatcherBitonic.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Division/Stage.lean), [jcgt.org/published/0002/02/09/](https://jcgt.org/published/0002/02/09/) and 1 more in the notes  
*Where:* [`mathdot/research/gln-alpha-order-diameter`](https://github.com/kasherdata/Mathdot/tree/09281eca4b95234586b9043c65888405f626e085/mathdot/research/gln-alpha-order-diameter), branch `review/gln-alpha-order-diameter`, commit 09281eca4b, 2026-12-29

<a id="gln-balanced-spectral-wind"></a>
**GL_n balanced spectral wind with bounded velocity, phase rebasing and fitted spatial coherence (HOLD GPU).** Wind or turbulence from a few waves with a speed limit, instead of 4D noise.  
*From its notes:* Text-only source review, no Lean execution or proof verification; independent mathematical transfer. … Actual source CPU model reproduces 4D gradient hashing coefficients, rotation, quintic fades and analytic derivative via independent generic sixteen-corner sums, offset ±1.7320508×2048.333333, normalization or raw, and strong finite difference c=.7. … No actual high-precision scene transport proven. … Source already procedural/no texture; no proof cost lower at same visual quality.  
*Sources:* [doi 10.1145/1276377.1276435](https://doi.org/10.1145/1276377.1276435), [doi 10.1063/1.1692799](https://doi.org/10.1063/1.1692799), [github.com/constantterm/gln](https://github.com/constantterm/gln), [cs.ubc.ca/~rbridson/](https://www.cs.ubc.ca/~rbridson/) and 2 more in the notes  
*Related:* [environment-spectral-field](#environment-spectral-field), [proof-spectral-shear-wind](#proof-spectral-shear-wind), [c/scent-tracker](physics.md#c-scent-tracker)  
*Where:* [`mathdot/research/gln-balanced-spectral-wind`](https://github.com/kasherdata/Mathdot/tree/091f8706b86fc6420f8c440bcdd9282c4ef25857/mathdot/research/gln-balanced-spectral-wind), branch `review/gln-balanced-spectral-wind`, commit 091f8706b8, 2026-12-29

<a id="gln-particle-drag-displacement"></a>
**GLn projective quadratic drag → integrated particle displacement and symmetric kick/drift.** Exact distance of a particle slowed by air drag, not only its speed.  
*From its notes:* With drag-only fixed direction U, speed w=/U/, k≥0, h≥0, x=k w h, s=1/(1+x), exact position delta = UhL(x), L=log1p(x)/x (L(0)=1), velocity Us. … This is an independent integral of known velocity flow. … Real GPU compiler should compare polynomial versus segmented log and Padé/midpoint/trapezoid alternatives at fixed visual error, no timing claim. … Naïve direct log at tiny x can lose all displacement (relative error 1); guarded polynomial path avoids it.  
*Sources:* [doi 10.3390/math11153262](https://doi.org/10.3390/math11153262), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/Nilpotent/MatrixExponential.lean)  
*Related:* [visual-particle-quadratic-drag](#visual-particle-quadratic-drag), [native-visual-particle-drag](#native-visual-particle-drag)  
*Where:* [`mathdot/research/gln-particle-drag-displacement`](https://github.com/kasherdata/Mathdot/tree/b5eebc3986d7ee73ec78d5793f86d82c8d3a4558/mathdot/research/gln-particle-drag-displacement), branch `review/grumbus-gln-particle-drag-displacement`, commit b5eebc3986, 2026-12-29

<a id="google-particle-volume-quantiles"></a>
**Google Bézier inverse-transform transfer: uniform tapered ring and stable circular particle spread.** Even filling of ring and cone emitters by exact formulas.  
*From its notes:* Optional new uniform-volume mode for 3D homothetic ring/conical emitters, separate stable flatness-zero circular spread specialization. … Existing distributions/defaults unchanged. … Ring currently uses one pow; new method one cube-root pow plus arithmetic, quality not assumed faster. … For cone a=1,b=0 ideal height mean1/4 and lower-half volume87.5%, while historical power skew .5 mean1/3 and lower-half mass75%.  
*Sources:* [arXiv 2606.23841](https://arxiv.org/abs/2606.23841)  
*Where:* [`mathdot/research/google-particle-volume-quantiles`](https://github.com/kasherdata/Mathdot/tree/a0fa60730d3cada965e3d567d30464ebbd8287d4/mathdot/research/google-particle-volume-quantiles), branch `review/google-particle-volume-quantiles`, commit a0fa60730d, 2026-12-29

<a id="google-whitecap-jacobian-cdf"></a>
**Analytic and fitted ocean whitecap coverage: Gaussian deformation, threshold CDF, soft ramp and history.** Share of ocean foam per pixel from wave statistics: 27 to 77 % less error than a threshold on averages.  
*From its notes:* Balanced exact covariance 64px box D-B RMSE .03299→.00772 (76.6% lower), dynamic soft gain1.8 .02959→.00461 (84.4% lower), temporal-difference RMSE .00685→.00514. … Across three isotropic families all box scales 1215 cases, determinant .03969→.02882 (27.4% lower), soft .03061→.01776 (42% lower). … External source control uses W=E[clamp(gain(ε−D),0,1)²]; generic layer cake W=∫₀¹2x F(ε−x/gain) dx. … R32F×2 (RG32F) recommended if conditioning matters; half not robust even shifted.  
*Sources:* [arXiv 2607.23887](https://arxiv.org/abs/2607.23887), [doi 10.1029/2020JC016943](https://doi.org/10.1029/2020JC016943), [liris.cnrs.fr/Documents/Liris-5812.pdf](https://liris.cnrs.fr/Documents/Liris-5812.pdf), [jtessen.people.clemson.edu/gilligan/html/whitecap_fraction.p](https://jtessen.people.clemson.edu/gilligan/html/whitecap_fraction.pdf)  
*Related:* [water](#water)  
*Where:* [`mathdot/research/google-whitecap-jacobian-cdf`](https://github.com/kasherdata/Mathdot/tree/1b9a07c448f1d5c6482b2796caa79f7e19831310/mathdot/research/google-whitecap-jacobian-cdf), branch `review/google-whitecap-jacobian-cdf`, commit 1b9a07c448, 2026-12-29

<a id="guarded-transmittance-footprint"></a>
**Guarded variable-density transmittance footprint metadata (HOLD).** Light through uneven fog or smoke within one pixel: average the light that gets through, not the thickness.  
*From its notes:* For a finite footprint distribution of optical thickness τ≥0, the physically relevant transmission through that mixture under density/path-scale multiplier s≥0 is the weighted arithmetic mean T(s)=E exp(-s τ), not exp(-s E τ). … Store a=min τ, b=max τ, μ=E τ, v=Var τ, or valid conservative lower/upper support in place of exact extrema. … 5,083 accepted (88.25%) and 677 refused at radius .0025; worst observed absolute error .002041376, accepted mean 4.64844e-5.  
*Sources:* [doi 10.1216/RMJ-1974-4-2-207](https://doi.org/10.1216/RMJ-1974-4-2-207), [doi 10.1016/j.laa.2010.03.035](https://doi.org/10.1016/j.laa.2010.03.035), [github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/An](https://github.com/lsernau/grh-lean/blob/main/grh/src/Lib/General/Analysis/MeanValueAndTaylor.lean)  
*Where:* [`mathdot/research/guarded-transmittance-footprint`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/guarded-transmittance-footprint), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="layered-leaf-angular-transport"></a>
**Layered foliage optical transport: certified ballistic angular cache + local backlight.** Light through layers of leaves by direction from a small cache; accurate where it applies, cost too high so far.  
*From its notes:* Prior directional foliage visibility assumes authored simple tint, exact convex projected leaf hit/order, not angular extinction. … Do not imply full native renderer output. … At .008 76–94% admit, max admitted throughput error 6.1e-7; at .06 sparse55%, ordinary32%, dense11%, grazing4% admit. … Dense 260 leaves, common-proportional and varying pigment, average 6.3–6.6 overlaps, 6480 more queries. ±.004 admits 69–73%, max admitted error 5e-8; ±.025 only10–17%, fallback dominates.  
*Sources:* [graphics.stanford.edu/papers/subsurface/](https://graphics.stanford.edu/papers/subsurface/), [ipgp.fr/~jacquemoud/publications/feret2008.pdf](https://www.ipgp.fr/~jacquemoud/publications/feret2008.pdf), [diglib.cgv.tugraz.at/items/114bac30-ab84-4b5e-9147-268808f6b](https://diglib.cgv.tugraz.at/items/114bac30-ab84-4b5e-9147-268808f6ba51)  
*Where:* [`mathdot/research/layered-leaf-angular-transport`](https://github.com/kasherdata/Mathdot/tree/30bab1a6d69560ead2847d7b45d54fe5158c4169/mathdot/research/layered-leaf-angular-transport), branch `review/grumbus-layered-leaf-angular-transport`, commit 30bab1a6d6, 2026-12-30

<a id="leaf-btdf-hardware-fixture"></a>
**PC acceptance fixture: positive thin-sheet leaf BTDF.** Prepared graphics card test for a leaf table of light sent back and let through. Not run.  
*From its notes:* NO production/PC/main/claimed paths, no GPU run, no global GI. … Follow-up to Tao thin-sheet positive transport and local layered leaf angular transport, HEAD 30baba1a. … Phase perturbation extension: if each sampler fraction differs from ideal by at most 1/32 with same valid neighbor pair, outgoing row integral perturbation ≤ Σ(b⁴−a⁴)/z_{j+1}−z_j//32 per row. … Separate bound for R and T permits independent phase errors;  
*Sources:* [graphics.stanford.edu/papers/subsurface/](https://graphics.stanford.edu/papers/subsurface/), [ipgp.fr/~jacquemoud/publications/feret2008.pdf](https://www.ipgp.fr/~jacquemoud/publications/feret2008.pdf)  
*Related:* [native-ggx-table-sampler](materials.md#native-ggx-table-sampler), [ltc-coordinate-hardware-fixture](materials.md#ltc-coordinate-hardware-fixture), [leather-bptc-hardware-fixture](textures.md#leather-bptc-hardware-fixture)  
*Where:* [`mathdot/research/leaf-btdf-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/0b03cb7430471e81b2c24723dcde709524f60b24/mathdot/research/leaf-btdf-hardware-fixture), branch `review/grumbus-leaf-btdf-hardware-fixture`, commit 0b03cb7430, 2026-12-30

<a id="local-wave-envelope-specialist"></a>
**Local plane-wave envelope specialist (HOLD; visual displacement only).** Sum many water waves through groups that move together: about 2 times faster when waves are clustered, little otherwise. Looks only.  
*From its notes:* Read Lean family scope and comparator definitions/statement. … The half-wave uses Fourier multiplication by a unit complex phase determined by wavevector norm; its local-smoothing theorem controls a continuous-space-time Lp norm of Schwartz data with a Sobolev cost and unknown constant. … Clustered median direct around481ms to227ms (~2.1x); mixed ~502ms to468ms modest/variable; wide candidate ~535ms slower than direct499ms; dispersed overhead also present.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/079.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/LocalSmoothing.lean#L20-L95), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/333.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/SurfaceImmersion.lean)  
*Where:* [`mathdot/research/local-wave-envelope-specialist`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/local-wave-envelope-specialist), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="obstacle-wind-projection"></a>
**Fixed-obstacle wind driver: preprojected modes and compact curl-preserving streamfunction.** Wind that flows around walls: solve once for a few basic winds, then mix them live; 48 % less data with one value per corner.  
*From its notes:* No production/PC/main/claimed paths, no atmospheric solver or GPU tests. … Actual packed tile7×7 vertex variants: per-tile F32 min/scale metadata, real uint8 or paired packed12 bytes, shared obstacle/outer top-bottom vertex group IDs and F32 constants. … 8-bit payload ~11.5KB incl metadata vs 17.3KB global16; … 12-bit ~15.8–15.9KB, RMS .00090–.00137, max .00621; saves only ~8%, worsens precision, HOLD.  
*Sources:* [doi 10.1145/1276377.1276435](https://doi.org/10.1145/1276377.1276435), [cs.ubc.ca/~rbridson/fluidsimulation/](https://www.cs.ubc.ca/~rbridson/fluidsimulation/), [developer.nvidia.com/gpugems/gpugems3/part-v-physics-simulat](https://developer.nvidia.com/gpugems/gpugems3/part-v-physics-simulation/chapter-30-real-time-simulation-and-rendering-3d-fluids)  
*Where:* [`mathdot/research/obstacle-wind-projection`](https://github.com/kasherdata/Mathdot/tree/fa305dbe42848033ee16f8dd83b1fc5dc733b29a/mathdot/research/obstacle-wind-projection), branch `review/grumbus-obstacle-wind-projection`, commit fa305dbe42, 2026-12-30

<a id="ordinary-first-architecture-weathering"></a>
**Ordinary-first architecture weathering (offline asset authoring, not renderer).** Dirt and wear on buildings where it would really gather, made offline into textures. No new rendering.  
*From its notes:* In these plain original test scenes, wall plaster looks similarly mottled over entire height, under arches and exterior; large stone tile regions and contact/edges largely clean. … This is a deliberate simple asset generator, not a limitation of Godot. … Actual maketex.py uses periodic fBm for plaster and normals and repeatable per-tile tint. … Ordinary and candidate same material maps/dirt colors/exposure/resolution/texture budget; actual unzoomed 640×360 or intended 1080.  
*Sources:* [graphics.cs.yale.edu/publications/flow-and-changes-appearanc](https://graphics.cs.yale.edu/publications/flow-and-changes-appearance), [graphics.cs.yale.edu/publications/modeling-and-rendering-wea](https://graphics.cs.yale.edu/publications/modeling-and-rendering-weathered-stone), [researchportal.hkust.edu.hk/en/publications/visual-simulatio](https://researchportal.hkust.edu.hk/en/publications/visual-simulation-of-weathering-by-%CE%B3-ton-tracing/), [polyhaven.com/a/white_plaster_rough_01](https://polyhaven.com/a/white_plaster_rough_01) and 2 more in the notes  
*Where:* [`mathdot/research/ordinary-first-architecture-weathering`](https://github.com/kasherdata/Mathdot/tree/00b4f4bc8004d23a56c3bca21061a2b46aaa0d84/mathdot/research/ordinary-first-architecture-weathering), branch `review/ordinary-first-architecture-weathering`, commit 00b4f4bc80, 2026-12-30

<a id="ordinary-first-exterior-window-interiors"></a>
**Ordinary-first exterior-only room windows (not mesh relief or geometry change).** Rooms behind windows of buildings that can't be entered. Real simple room geometry, about 10 triangles each, was judged better than a shader.  
*From its notes:* This is deliberate simple art, not a renderer defect. … Strong native engineered lighting claims not revisited. … For each axis with d_i nonzero, select one exit plane ("far" on that ray), t_i=(b_i−o_i)/d_i, choose smallest nonnegative valid exit, ties consistent. … Original independent CPU 640×360 street facade with 2–4 windows each ~30–100 actual pixels, same light/exposure/frame/wall geometry and actual authored room textures/static lighting.  
*Sources:* [proun-game.com/Oogst3D/CODING/InteriorMapping/InteriorMappin](https://www.proun-game.com/Oogst3D/CODING/InteriorMapping/InteriorMapping.pdf), [gamedeveloper.com/programming/interior-mapping-rendering-rea](https://www.gamedeveloper.com/programming/interior-mapping-rendering-real-rooms-without-geometry)  
*Related:* [window-interior-ordinary-visual-gate](#window-interior-ordinary-visual-gate)  
*Where:* [`mathdot/research/ordinary-first-exterior-window-interiors`](https://github.com/kasherdata/Mathdot/tree/a1228a652e4358a0d74706c80d8ee02040cfa56d/mathdot/research/ordinary-first-exterior-window-interiors), branch `review/ordinary-first-exterior-window-interiors`, commit a1228a652e, 2026-12-31

<a id="particle-emission-optical-variance"></a>
**Positive optical variance and analytic subpixel energy for luminous particles.** Glowing particles smaller than a pixel keep the right brightness through a formula for their spread.  
*From its notes:* Standalone research only, no engine sources modified. … Existing Mathdot conventional mix/add blending in doc/classes/BaseMaterial3D.xml:139,669–672. … Homogeneous approximation C0=Sbar(1-exp(-τ)); its error is τ Cov(S(z),exp(-U)). … Budget cap returns an explicit unresolved error interval, not a silently certified pixel.  
*Sources:* [arXiv 2412.03378](https://arxiv.org/abs/2412.03378), [graphics.stanford.edu/papers/fire-sg02/](https://graphics.stanford.edu/papers/fire-sg02/), [onlinelibrary.wiley.com/doi/10.1111/cgf.70032](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70032)  
*Where:* [`mathdot/research/particle-emission-optical-variance`](https://github.com/kasherdata/Mathdot/tree/b11d2761ff76d7e470a31bc913df0846be1e298f/mathdot/research/particle-emission-optical-variance), branch `review/grumbus-particle-emission-optical-variance`, commit b11d2761ff, 2026-12-29

<a id="proof-periodic-incompressible-shear"></a>
**Volume-preserving periodic shear advection (HOLD general; authored visual specialist).** Move particles with sliding layers, so that they never bunch up.  
*From its notes:* Source inspiration: OpenAI Math family 376, official selected Lean scope, selected BalancedBoxRouting.lean lines 65–92, challenge contains sorry. … This statement concerns smooth compactly supported divergence-free flow routing finite disjoint rational boxes by positive diagonal determinant-one affine maps, not the other finite-computation claims. … Yoshida fourth order composes such steps with coefficients w,1−2w,w, w=1/(2−∛2), including negative intermediate time.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/376.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/BalancedBoxRouting.lean#L65-L92)  
*Related:* [proof-spectral-shear-wind](#proof-spectral-shear-wind)  
*Where:* [`mathdot/research/proof-periodic-incompressible-shear`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-periodic-incompressible-shear), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-reversible-binding-flow"></a>
**Exact isolated reversible surface binding — source triage 149 / 363 / 364 / 351.** Stains or wetness that bind and let go, solved exactly for any time step.  
*From its notes:* Not stepwise positivity/accuracy of arbitrary integrators, arbitrary zero rates or time-varying systems. … Does not imply classical/small perturbation gas solver nonuniqueness. … 300 coupled cases, independent RK1024/2048 agreement 1.57e−12, no positivity failure, but worst state error .154/.0206/.00151 at 1/4/16 splits. … Changed rates within a step produce .558 scalar error in explicit counterexample.  
*Sources:* [github.com/openai/math/blob/main/preprints/Uniform-Permanenc](https://github.com/openai/math/blob/main/preprints/Uniform-Permanence-in-Weakly-Reversible-Mass-Action-Systems-October-5-2026/permanence.pdf), [github.com/openai/math/blob/main/preprints/Nonuniqueness-wit](https://github.com/openai/math/blob/main/preprints/Nonuniqueness-with-local-conservation-for-the-hard-sphere-Boltzmann-equation-October-5-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/The-Boltzmann-Gra](https://github.com/openai/math/blob/main/preprints/The-Boltzmann-Grad-limit-for-stable-radial-potentials-on-regular-kinetic-intervals-September-23-2026/paper.pdf), [github.com/openai/math/blob/main/preprints/Bounded-scalar-cu](https://github.com/openai/math/blob/main/preprints/Bounded-scalar-curvature-and-smooth-extension-of-four-dimensional-Ricci-flow-September-24-2026/paper.pdf)  
*Related:* [reversible-local-reaction-etd](#reversible-local-reaction-etd)  
*Where:* [`mathdot/research/proof-reversible-binding-flow`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-reversible-binding-flow), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="proof-spectral-shear-wind"></a>
**Volume-preserving spectral shear wind / particle advection — opt-in fidelity research, HOLD.** Turbulent wind from sliding waves that keeps volume; particles don't bunch up.  
*From its notes:* Native turbulence already has analytic noise slope for weak turbulence, and uses normalized finite-difference curl for strong turbulence. … Lines1203–1240 mix directions with existing velocities then explicit position update. … High-frequency gust at30Hz: Euler RMS endpoint error .02762 world units, mean absolute volume-deviation11.05%, worst52.33%; … RK2 RMS .000653, mean volume-deviation .1802%, worst1.083%;  
*Sources:* [doi 10.1145/1275808.1276435](https://doi.org/10.1145/1275808.1276435), [doi 10.1093/imanum/drt070](https://doi.org/10.1093/imanum/drt070), [doi 10.1137/0705041](https://doi.org/10.1137/0705041), [raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7](https://raw.githubusercontent.com/lsernau/grh-lean/72fead102f663d5c7a407964a13dc0cf9d977207/grh/lake-manifest.json) and 2 more in the notes  
*Related:* [proof-periodic-incompressible-shear](#proof-periodic-incompressible-shear), [gln-balanced-spectral-wind](#gln-balanced-spectral-wind)  
*Where:* [`mathdot/research/proof-spectral-shear-wind`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/proof-spectral-shear-wind), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="quadratic-caustic-pushforward"></a>
**Fold-aware quadratic caustic pushforward: higher-order ray maps, source-domain integration.** Light patterns under water from curved instead of flat light patches, also where light folds over itself.  
*From its notes:* True map sup error δ plus leaf affine approximation error: for any destination pixel, actual flux membership contained between preimages of the pixel shrunk/expanded by δ under affine leaf. … Add/subtract flux interpolation error times corresponding clipped source area. … Otherwise unknown, subdivide or actual first-hit ray tracing. … Total summed pixel uncertainty / true received flux 11.2% mild,52.7% fold,26.6% cross,31.6% grazing despite map error bounds ~.0085/.0514/.0417/.0355px.  
*Sources:* [onlinelibrary.wiley.com/doi/full/10.1111/j.1467-8659.2009.01](https://onlinelibrary.wiley.com/doi/full/10.1111/j.1467-8659.2009.01370.x), [onlinelibrary.wiley.com/doi/abs/10.1111/cgf.12347](https://onlinelibrary.wiley.com/doi/abs/10.1111/cgf.12347), [cg.ivd.kit.edu/publications/p2011/RVCWPLB_Liktor_2011/RVCWPL](https://cg.ivd.kit.edu/publications/p2011/RVCWPLB_Liktor_2011/RVCWPLB_Liktor_2011.pdf), [vvr.ece.upatras.gr/portfolio-items/large-scale-ray-traced-wa](https://vvr.ece.upatras.gr/portfolio-items/large-scale-ray-traced-water-caustics-in-real-time-using-cascaded-caustic-maps/) and 2 more in the notes  
*Related:* [shallow-water-conservative-caustics](#shallow-water-conservative-caustics)  
*Where:* [`mathdot/research/quadratic-caustic-pushforward`](https://github.com/kasherdata/Mathdot/tree/3f0270015b4cb4f73e0ba7de66caa6fe704ab92a/mathdot/research/quadratic-caustic-pushforward), branch `review/grumbus-quadratic-caustic-pushforward`, commit 3f0270015b, 2026-12-29

<a id="rain-shutter-interval"></a>
**Rain shutter intervals, all-order sphere optics and subpixel aperture coverage.** Rain streaks from the exact path of each drop during the shutter time, with a pixel's share and simple drop optics.  
*From its notes:* This is authored individual droplets, not atmosphere, cloud/fog, global reflections or fluid simulation. … Time Interval Ray Tracing for Motion Blur; … Sine warp hypothesis (t=mid+half sinθ to regularize tangent square root) LOSES at low work, likely because it emphasizes grazing optics and finite branches; ordinary midpoint is strongest simple result. … Exact support avoids stochastic coverage errors, global32 mean abs coverage error .01413 and global8 .04334.  
*Sources:* [cave.cs.columbia.edu/Statics/publications/pdfs/Garg_TOG06.pd](https://cave.cs.columbia.edu/Statics/publications/pdfs/Garg_TOG06.pdf), [www1.cs.columbia.edu/CAVE/publications/pdfs/Garg_IJCV07.pdf](https://www1.cs.columbia.edu/CAVE/publications/pdfs/Garg_IJCV07.pdf), [radiantflux.net/papers/tvcg17/](https://radiantflux.net/papers/tvcg17/), [link.springer.com/chapter/10.1007/978-1-4842-7185-8_12](https://link.springer.com/chapter/10.1007/978-1-4842-7185-8_12)  
*Where:* [`mathdot/research/rain-shutter-interval`](https://github.com/kasherdata/Mathdot/tree/33ca7cb96d2a1ccdf541578f04e4dc615d966cc2/mathdot/research/rain-shutter-interval), branch `review/grumbus-rain-shutter-interval`, commit 33ca7cb96d, 2026-12-29

<a id="reversible-local-reaction-etd"></a>
**Local reversible-reaction update with exact fast linear mode (HOLD, promising narrow prototype).** Two substances that turn into each other (wet and dry, warm and cold) for any time step.  
*From its notes:* Weakly reversible finite reaction graph, positive constant rates and positive initial amounts imply claimed global bounded long-time positive solution, with network/state-dependent epsilon. … No integrator, explicit numerical epsilon, atmospheric realism or speed theorem. … No working method failures; positive states, invariant drift =1e-13. … Hosted V8 coarse Date.now timings, 3 alternating passes per case, summed medians 26ms ETD2 vs143ms midpoint (~5.5x) on these 12 cases.  
*Sources:* [doi 10.1006/jcph.2002.6995](https://doi.org/10.1006/jcph.2002.6995), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/149.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/MassAction.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/LiebThirring.lean) and 2 more in the notes  
*Related:* [proof-reversible-binding-flow](#proof-reversible-binding-flow)  
*Where:* [`mathdot/research/reversible-local-reaction-etd`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/reversible-local-reaction-etd), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="shallow-water-conservative-caustics"></a>
**Bounded shallow-water caustic transport (research-only).** Light patterns under shallow water that keep the total light, with a limit against folding.  
*From its notes:* 512 vs1024 filtered reference mean difference 1.969% (worst3.884%); … One six-fold case verifies dense reference filtered .768% error, mesh16/32/64 13.326%/6.356%/1.173% vs this integration. … Motion trial 12 frames, moderate depth1.3, consecutive difference error relative to dense reference temporal difference: point CIC32 mean74.237% worst74.950%, triangles32 mean16.789% worst17.209%, oracle art mean97.816% worst201.550% (discrete optimal template shifts jump).  
*Sources:* [stars.library.ucf.edu/scopus2000/6886/](https://stars.library.ucf.edu/scopus2000/6886/), [gregnichols.org/pubs/adaptiveCaustics_small.pdf](https://gregnichols.org/pubs/adaptiveCaustics_small.pdf), [vvr.ece.upatras.gr/portfolio-items/large-scale-ray-traced-wa](https://vvr.ece.upatras.gr/portfolio-items/large-scale-ray-traced-water-caustics-in-real-time-using-cascaded-caustic-maps/), [developer.download.nvidia.com/ray-tracing-gems/rtg2-chapter3](https://developer.download.nvidia.com/ray-tracing-gems/rtg2-chapter30-preprint.pdf)  
*Related:* [quadratic-caustic-pushforward](#quadratic-caustic-pushforward)  
*Where:* [`mathdot/research/shallow-water-conservative-caustics`](https://github.com/kasherdata/Mathdot/tree/06aff2a7b9e904c9bfa0cface7800f9e1b5d9d1e/mathdot/research/shallow-water-conservative-caustics), branch `review/shallow-water-conservative-caustics`, commit 06aff2a7b9, 2026-12-29

<a id="spherical-cap-droplet-coverage"></a>
**Analytic projected wet-droplet coverage with a certified separation gate (HOLD).** Share of a pixel covered by drops as exact ellipses, when they don't overlap.  
*From its notes:* 3–4 specifies the spherical cap and its contact angle, radius and volume. … Evaporation-driven liquid flow in sessile droplets (2022) explains the small capillary/Bond number regime in which the shape can be approximated by a spherical cap. … If c=-s, front hemisphere is fully included: A=pi. … The ordinary contact-footprint area projected by mu can systematically underestimate: worst relative error 1 at exact side view (zero flat projection, nonzero cap).  
*Sources:* [pmc.ncbi.nlm.nih.gov/articles/PMC6930299/](https://pmc.ncbi.nlm.nih.gov/articles/PMC6930299/), [pmc.ncbi.nlm.nih.gov/articles/PMC9682619/](https://pmc.ncbi.nlm.nih.gov/articles/PMC9682619/)  
*Related:* [native-droplet-coverage-fixture](materials.md#native-droplet-coverage-fixture)  
*Where:* [`mathdot/research/spherical-cap-droplet-coverage`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/spherical-cap-droplet-coverage), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="terrain-puddle-volume-coverage"></a>
**Rain puddles: positive exact terrain volume, conservative compact stage curves, shared-edge shoreline mesh.** Rain fills hollows of a terrain by true volume, with small tables from water level to amount.  
*From its notes:* Barnes et al., Priority-Flood: An optimal depression-filling and watershed-labeling algorithm for digital elevation models (outlet-to-inland minimax elevation, depression topology). … Barnes et al., Computing water flow through complex landscapes – Part 3: Fill–Spill–Merge (general hierarchy of basins, spill and merge; relevant future extension, not implemented). … Aikman, GDC 2024 H2O in H3LL, (actual game wet/puddle and terrain vertex density limitations).  
*Sources:* [arXiv 1511.04463](https://arxiv.org/abs/1511.04463), [esurf.copernicus.org/articles/9/105/2021/](https://esurf.copernicus.org/articles/9/105/2021/), [media.gdcvault.com/gdc2024/Slides/GDC%2Bslide%2Bpresentation](https://media.gdcvault.com/gdc2024/Slides/GDC%2Bslide%2Bpresentations/Aikman_Aaron_H2O_in_H3LL.pdf), [docs.godotengine.org/en/stable/classes/class_arraymesh.html](https://docs.godotengine.org/en/stable/classes/class_arraymesh.html) and 1 more in the notes  
*Where:* [`mathdot/research/terrain-puddle-volume-coverage`](https://github.com/kasherdata/Mathdot/tree/3f5a4a43d2c0edf75b70026a7cf523a291f35f7d/mathdot/research/terrain-puddle-volume-coverage), branch `review/terrain-puddle-volume-coverage`, commit 3f5a4a43d2, 2026-12-29

<a id="thin-sheet-positive-transport"></a>
**Thin sheet positive transport: physically authored backlighting tier (research only).** Light through leaves and paper that changes with angle, from a small positive table.  
*From its notes:* A backlit leaf should not be an evenly glowing green sticker. … 256 vs 512-cell ordinary mean relative differences .002486% R, .006191% T; worst .012932% R/.052740% T. … Twelve independent 512 vs 1024 grazing cases worst .176467% R/.016024% T. … 512-cell reference energy error ≤7.59e-12.  
*Sources:* [graphics.stanford.edu/papers/subsurface/](https://graphics.stanford.edu/papers/subsurface/), [sciencedirect.com/science/article/pii/003442579090100Z](https://www.sciencedirect.com/science/article/pii/003442579090100Z), [ipgp.fr/~jacquemoud/publications/feret2008.pdf](https://www.ipgp.fr/~jacquemoud/publications/feret2008.pdf), [google.github.io/filament/main/materials.html](https://google.github.io/filament/main/materials.html) and 1 more in the notes  
*Related:* [google-atomic-translucent-sheet](materials.md#google-atomic-translucent-sheet)  
*Where:* [`mathdot/research/thin-sheet-positive-transport`](https://github.com/kasherdata/Mathdot/tree/0c94e61deab9c3916bc12600d2079ccdcb9f6c50/mathdot/research/thin-sheet-positive-transport), branch `review/thin-sheet-positive-transport`, commit 0c94e61dea, 2026-12-29

<a id="visual-particle-quadratic-drag"></a>
**Exact quadratic drag substep for opt-in visual particles.** The math for exact particle air drag.  
*From its notes:* Public non-graphics primary research: Laín, García and Gandini, "Analytical Solutions of the Riccati Differential Equation: Particle Deposition in a Viscous Stagnant Fluid," Mathematics 11(15), 3262 (2023), DOI 10.3390/math11153262. … With threshold epsilon=.001, define a new continuous piecewise model: speed at/below threshold unchanged; above threshold decays to no lower than epsilon (exact cutoff). … Heldout pure stiff: legacy final velocity RMS error 1.000498;  
*Sources:* [doi 10.3390/math11153262](https://doi.org/10.3390/math11153262)  
*Related:* [gln-particle-drag-displacement](#gln-particle-drag-displacement), [native-visual-particle-drag](#native-visual-particle-drag)  
*Where:* [`mathdot/research/visual-particle-quadratic-drag`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/visual-particle-quadratic-drag), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

<a id="wetness-enthalpy-relaxation"></a>
**Cheap local wetness/temperature cues with conservative phase relaxation.** Wetness and dew on surfaces from temperature and air, cheap and keeping water and heat.  
*From its notes:* This is an authored game-environment local bulk model for neutral stone, cloth surface, leaves; … NOT a full weather, meteorology, plant or human physiology, hair/cuticle, condensation film fluid, evaporation energy-balance, freezing or real material solver. … S''=S(A²+A'), lower bound on [-20,35] positive from extrema analytic terms (source checks). … All 839 admitted, no bound contradictions; max mass error .002005g, invariants near roundoff.  
*Sources:* [igf.fuw.edu.pl/en/courses/d/7ZLY5MFPN4LGKAWSLQXZEKDPIEFWTBIE](https://igf.fuw.edu.pl/en/courses/d/7ZLY5MFPN4LGKAWSLQXZEKDPIEFWTBIE2EJUUAM7HH56CAH32RXQ/bolton_1980.pdf), [handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.as](https://handbook.ashrae.org/Handbooks/F25/SI/F25_Ch01/F25_Ch01_si.aspx), [fao.org/4/x0490e/x0490e07.htm](https://www.fao.org/4/x0490e/x0490e07.htm)  
*Where:* [`mathdot/research/wetness-enthalpy-relaxation`](https://github.com/kasherdata/Mathdot/tree/8678f8f421e8fb6694ac82d83037315ab83226e4/mathdot/research/wetness-enthalpy-relaxation), branch `review/grumbus-wetness-enthalpy-relaxation`, commit 8678f8f421, 2026-12-30

<a id="window-interior-ordinary-visual-gate"></a>
**Exterior-only authored window room: ordinary-first visual reference.** Rooms behind windows: real simple geometry looks as good as a special shader, and better than a flat photo when you walk by.  
*From its notes:* Visible advantage over a static front-facing photo after lateral camera displacement, not a novel renderer, not a photorealism or performance claim. … A detailed room photo already improves a flat dark window. … Actual unscaled 640×360 panels: training, heldout +2.5m, heldout -3.6m. … This is calculated triangle count only, not draw calls or actual device cost; no automatic conclusion that interior mapping wins.  
*Related:* [ordinary-first-exterior-window-interiors](#ordinary-first-exterior-window-interiors)  
*Where:* [`mathdot/research/window-interior-ordinary-visual-gate`](https://github.com/kasherdata/Mathdot/tree/ee329278e794b284d9515f8bbe0185c1d02d61ee/mathdot/research/window-interior-ordinary-visual-gate), branch `review/window-interior-ordinary-visual-gate`, commit ee329278e7, 2026-12-31

### Failed (2)

<a id="site-specific-plaster-facade-visual-gate"></a>
**Site-specific offline plaster weathering — HOLD for visual improvement.** Weathered plaster made for one facade: no visible improvement at real size.  
*From its notes:* Actual original 640×360, 48 spp CPU Cycles render, identical camera/light/facade (1812 vertices, 453 faces), 512² PBR charts and ordinary materials in all three panels. … See literal 1:1 sheet, top to bottom: CC0 ordinary aged plaster, same ordinary with manually placed runoff/damp/dust, same material with independently calculated site-specific mask. … The ordinary source already looks appropriately weathered. … Strong ordinary CC0 PBR wins on effort-free visibility.  
*Sources:* [polyhaven.com/a/white_plaster_rough_01](https://polyhaven.com/a/white_plaster_rough_01), [polyhaven.com/license](https://polyhaven.com/license), [graphics.cs.yale.edu/publications/flow-and-changes-appearanc](https://graphics.cs.yale.edu/publications/flow-and-changes-appearance)  
*Where:* [`mathdot/research/site-specific-plaster-facade-visual-gate`](https://github.com/kasherdata/Mathdot/tree/c0ae792a3edfb08e2747e26edbe0a63a45241e8e/mathdot/research/site-specific-plaster-facade-visual-gate), branch `review/site-specific-plaster-facade-visual-gate`, commit c0ae792a3e, 2026-12-30

<a id="virtual-cloud-detail-mass-transport"></a>
**Virtual multiscale cloud detail and shadow transport (quality/HOLD).** Fine cloud detail that keeps the mass of each block: not better against the light than simple fill.  
*From its notes:* Local correction: for each block choose scalar λ such that mean_j clamp(v_j+λ,0,1)=target. … Smooth backlit, same seed/camera/illumination: ordinary .11929 → smooth .03594 (69.9% lower); transmittance RMS .12563 → .03660 (70.9% lower). … Smooth side/closer, different seed29, camera θ1.0, axis x opposite direction, closer: radiance RMS .02594 → .00819 (68.4% lower), transmittance .14392→.03840 (73.3% lower). … Empirical ambient error .09673; visually darker cloud body.  
*Sources:* [advances.realtimerendering.com/s2023/Nubis%20Cubed%20%28Adva](https://advances.realtimerendering.com/s2023/Nubis%20Cubed%20%28Advances%202023%29.pdf), [la.disneyresearch.com/publication/deep-scattering/](https://la.disneyresearch.com/publication/deep-scattering/)  
*Related:* [grh-adjoint-cage-mass](physics.md#grh-adjoint-cage-mass)  
*Where:* [`mathdot/research/virtual-cloud-detail-mass-transport`](https://github.com/kasherdata/Mathdot/tree/521697ffdb5de124118e568513929b61da5b179a/mathdot/research/virtual-cloud-detail-mass-transport), branch `review/virtual-cloud-detail-mass-transport`, commit 521697ffdb, 2026-12-30

## Only for Godot

### Built (1)

<a id="c-particles"></a>
**Particles.** Test for particle changes. Scripts only, no write-up.  
*Related:* [c/skinning](animation.md#c-skinning), [c/render](tools.md#c-render), [c/bosun-lifting](math.md#c-bosun-lifting)  
*Where:* [`mathdot/checks/particles`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/checks/particles), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### On a branch (2)

<a id="c-living-clothing"></a>
**Living plant clothing.** Plants that grow, wither and heal on a character's clothes and follow the bones, sun and wind.  
*From its notes:* MathdotLivingClothing3D lets plants live on what a character wears. … It does nothing unless a scene has the node. … The resting pose of modeled leaves against the same garment without the node: under 0.1 % of the pixels differ, along edges. … On an RTX card at 1080p, 2026-12-31, one run each of 8 seconds while other programs shared the PC, so less than 0.05 ms means nothing.  
*Where:* [`mathdot/checks/living-clothing`](https://github.com/kasherdata/Mathdot/tree/420d0afafd040bf1e952829e6f5c8032d3e74468/mathdot/checks/living-clothing), branch `review/claude-living-plant-clothing`, commit 420d0afafd, 2026-12-31

<a id="native-visual-particle-drag"></a>
**Review-native opt-in pure quadratic drag visual particle fixture.** Optional particles with air drag that grows with the square of speed, exact for any step.  
*From its notes:* Parent c0c02008 contains CPU/emulated numerical research. … This successor adds unbuilt native shader generation and an actual particle buffer observable fixture. … Per-step guard requires zero force and controlled displacement, damping =100, 0=DELTA=.25, finite bounded velocity components via component comparison. … Fixture must fail rather than adapt if scheduling, particle initialization, no-mesh AABB, exact active count, or other assumptions do not hold.  
*Related:* [gln-particle-drag-displacement](#gln-particle-drag-displacement), [visual-particle-quadratic-drag](#visual-particle-quadratic-drag)  
*Where:* [`mathdot/research/native-visual-particle-drag`](https://github.com/kasherdata/Mathdot/tree/f6dff9adf60c166de90031d4b39b08d1daa41fdc/mathdot/research/native-visual-particle-drag), branch `mathdot-4.8`, commit f6dff9adf6, 2026-12-31

### Works on paper (2)

<a id="gln-sdf-physical-gradient"></a>
**GLn finite averaging → physically scaled particle SDF normals and exact-cell secants.** Particle collision with a distance field: take slopes in real units and across the cell, so stretched boxes work.  
*From its notes:* For interior cells, choose far endpoint e_i=0 if f_i.5 else1, so /e_i−f_i/≥.5; sample F with that coordinate changed to texel center (j_i+e_i+.5)/N_i, other UV unchanged. … Pre-admission alternative: for all cells whose corner min/max intersects explicit SDF narrow-band [-b,b], bound each component by min/max of four axial slopes (convex conditional mean), lower norm m = sqrt(sum distance of component interval to 0 squared). … Approx 76% overall near/interior post-guard acceptance.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/SteinbergForms/Canonical/Atoms/Tubes/IntegratedBernstein.lean), [docs.vulkan.org/spec/latest/chapters/textures.html](https://docs.vulkan.org/spec/latest/chapters/textures.html)  
*Where:* [`mathdot/research/gln-sdf-physical-gradient`](https://github.com/kasherdata/Mathdot/tree/c2e11c147da07c1b58d7084bb7bdc09183d542a0/mathdot/research/gln-sdf-physical-gradient), branch `review/grumbus-gln-sdf-physical-gradient`, commit c2e11c147d, 2026-12-29

<a id="particle-capture-geometry-bounds"></a>
**GPU particle visibility capture: actual mesh geometry versus origin-only heuristic.** The visibility box generated for particles counts only their centers, so large or shifted meshes can vanish too early.  
*From its notes:* Native official Godot 4.8.stable.official.6b1d9928d synthetic Mesh/Transform3D geometry receipt, source-exact logical capture model in CPU double. … Error = largest coordinate by which any native transformed vertex lies outside model capture box. … Exact per-pass boxes equal reference; pre-union average volume ratio 1.239× only multipass, 1× elsewhere. … Radial Frobenius envelope average ratio 2.17× centered units, 79.08× offset units, 248.18× offset scaled, 12.52× multi-pass.  
*Where:* [`mathdot/research/particle-capture-geometry-bounds`](https://github.com/kasherdata/Mathdot/tree/1413f8cda781192f469dd387f1e5ccf95cbaca2b/mathdot/research/particle-capture-geometry-bounds), branch `review/particle-capture-geometry-bounds`, commit 1413f8cda7, 2026-12-29
