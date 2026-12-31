# Geometry, relief and detail levels

88 studies. Back to [all research](../ALL_RESEARCH.md), which explains the words used here.

## For any engine

### Built (1)

<a id="bilinear-pom-first-root"></a>
**Exact first-root parallax from a fixed bilinear height texture.** Parallax mapping that solves the exact first hit in each texel's curved surface. The idea inside deep_relief, where error and holes at steep views vanish.  
*From its notes:* Strong conditional pseudo-geometry quality technique, cloud CPU only. … Fixed single mip periodic authored height representation, not arbitrary screen surface or implicit POM sampler replacement. … Optionally store immutable minimum effective depth over 4×4 cells (all 5×5 corner samples, wrap-aware). … For R8 depth a min image at 1/16 texel count is ~6.25% uncompressed byte overhead if stored same format, shared once per fixed mip; conservative lower encoding needed.  
*Sources:* [realtimerendering.com/advances/s2006/Tatarchuk-POM.pdf](https://www.realtimerendering.com/advances/s2006/Tatarchuk-POM.pdf), [pbr-book.org/4ed/Shapes/Bilinear_Patches](https://www.pbr-book.org/4ed/Shapes/Bilinear_Patches), [docs.vulkan.org/glsl/latest/chapters/builtinfunctions.html](https://docs.vulkan.org/glsl/latest/chapters/builtinfunctions.html)  
*Related:* [guarded-bilinear-parallax-root](#guarded-bilinear-parallax-root)  
*Where:* [`mathdot/research/bilinear-pom-first-root`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/bilinear-pom-first-root), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

### On a branch (2)

<a id="c-relief"></a>
**Stone with real depth.** Stone with real depth on floors and walls, also with world-projected (triplanar) textures; things sink into the joints and shadows fit.  
*From its notes:* A normal map only changes how light falls on a flat wall. … With Height Relief, stones cover the joints behind them, and things sink into the joints where they touch the ground. … It works on floors and walls whose texture is laid from the world (triplanar), where Godot's parallax doesn't, and it's off by default. … On two known waves, it's right to 1 % (heights.gd).  
*Where:* [`mathdot/checks/relief`](https://github.com/kasherdata/Mathdot/tree/9886d282272316afbb71686ac88adcc284543d4c/mathdot/checks/relief), branch `review/claude-cloud-near-look`, commit 9886d28227, 2026-12-30

<a id="relief"></a>
**Stone with real depth: how it works.** Cloud Claude: stone with real depth. Finds the view direction on the texture from neighboring pixels, so any mapping works, then darkens gaps and shadows them.  
*From its notes:* From one pixel to the next, both the place on the surface and the place on the texture change. … Comparing the two gives the direction in which the view moves over the texture, and how fast. … That works for any mapping, so no tangents are needed. … A place that is lower than the blurred heights around it gets a little less light.  
*Where:* [`mathdot/research/relief`](https://github.com/kasherdata/Mathdot/tree/9886d282272316afbb71686ac88adcc284543d4c/mathdot/research/relief), branch `review/claude-cloud-near-look`, commit 9886d28227, 2026-12-30

### Works on paper (53)

<a id="arbitrary-meshlet-convex-witness"></a>
**Arbitrary topology convex-witness meshlet hierarchy (research-only HOLD).** Level-of-detail hierarchy for any mesh with proven bounds from convex hulls. Not better than current cluster systems so far.  
*From its notes:* Goal: practical virtualized authored geometry and camera-dependent quality, beyond regular grid and skinned-strip specialists. … Both are exact upper constructions in real arithmetic. … On all80 nonleaf nodes, median convex bound10.5–11.1mm vs initial loose vertex-cover96–103mm; do not use that 9× figure as strongest comparator. … Raw delta carved160,830 vs174,476 direct; torus103,740 vs110,604; lobes150,674 vs162,864 (~6–8% saving); zlib modest3–4%.  
*Sources:* [github.com/zeux/meshoptimizer/blob/master/demo/clusterlod.h](https://github.com/zeux/meshoptimizer/blob/master/demo/clusterlod.h), [github.com/zeux/meshoptimizer/blob/master/demo/main.cpp](https://github.com/zeux/meshoptimizer/blob/master/demo/main.cpp), [hhoppe.com/proj/pm/](https://www.hhoppe.com/proj/pm/)  
*Where:* [`mathdot/research/arbitrary-meshlet-convex-witness`](https://github.com/kasherdata/Mathdot/tree/04c24dd517f195175a630ea9ef728763565369c7/mathdot/research/arbitrary-meshlet-convex-witness), branch `review/arbitrary-meshlet-convex-witness`, commit 04c24dd517, 2026-12-29

<a id="authored-curved-carving-detail-tiers"></a>
**Authored curved carving: actual geometric detail tiers.** How many triangles a carved column needs, 4,096 to a million. Measures shadow, outline and shading separately.  
*From its notes:* No PC, engine, Cloud relief source or main changes. … Mesh tiers 64×32,128×64,256×128,512×256,1024×512 parameter subdivisions produce 4,096 /16,384 /65,536 /262,144 /1,048,576 actual triangles; source reference is full high-resolution triangulated author surface, not an exact continuous ray solution. … Increasing actual geometry 4k→262k reduced common depth error ~70.7%, sampled normal angle ~80.4%, full RGB RMS ~48.6%, silhouette error ~89.0%.  
*Where:* [`mathdot/research/authored-curved-carving-detail-tiers`](https://github.com/kasherdata/Mathdot/tree/c94c62be618921a99db5c54bd4cfeb859b6c70e4/mathdot/research/authored-curved-carving-detail-tiers), branch `review/authored-curved-carving-detail-tiers`, commit c94c62be61, 2026-12-30

<a id="authored-leather-welt-stitch-detail"></a>
**Authored leather welt and saddle-stitch detail.** Modeled stitches and seam edges beat strong bump maps in close-ups. An asset technique, not an engine feature.  
*From its notes:* Actual presentation.svg (1152×1640) and orbit.svg (1280×560). … All authored source geometry, texture generator, matched rendering and QA scripts are independent. … No source assets, no physical stitching/garment solver. … Baked control: 2048×1024 mask and 16-bit height textures from actual authored stitch/welt paths, local physical Jacobian metric rather than constant UV scale; bump on same leather grain normals, no baked lighting or texture hallucination.  
*Sources:* [gabrielcirio.gitlab.io/projects/trueseams/trueseams.html](https://gabrielcirio.gitlab.io/projects/trueseams/trueseams.html), [research.pixar.com/docs/2018.SiggraphTalks.BGKMX.pdf](https://research.pixar.com/docs/2018.SiggraphTalks.BGKMX.pdf), [research.polyu.edu.hk/en/publications/generating-seams-and-w](https://research.polyu.edu.hk/en/publications/generating-seams-and-wrinkles-for-virtual-clothing-2/)  
*Where:* [`mathdot/research/authored-leather-welt-stitch-detail`](https://github.com/kasherdata/Mathdot/tree/717ac71ec1a96b5505bd8a9d246338a4194a73e2/mathdot/research/authored-leather-welt-stitch-detail), branch `review/authored-leather-welt-stitch-detail`, commit 717ac71ec1, 2026-12-30

<a id="authored-woven-yarn-microgeometry"></a>
**Visible authored woven-yarn microgeometry.** Real twisted yarn geometry against cards and relief maps for a hero textile. Shows what close-ups gain.  
*From its notes:* Quality-first art experiment, not engine integration. … Every actual panel 256px, 2×2 supersampling, matched camera/light/material. … High-res actual heightfield cuts macro RGB error ~88.8% vs flat, and beats coarse geometry in color because it bakes the true fine twist detail. … True geometry improves grazing coverage: heightfield .1215→smooth .0371 (−69.5%) or3-lobe .0280 (−77.0%); heightfield solid columns 1157 false-front pixels vs38/82.  
*Sources:* [rgl.epfl.ch/publications/Zhao2012Structure](https://rgl.epfl.ch/publications/Zhao2012Structure), [people.csail.mit.edu/kuiwu/rtfr.html](https://people.csail.mit.edu/kuiwu/rtfr.html), [research.cs.cornell.edu/ctcloth/](https://research.cs.cornell.edu/ctcloth/)  
*Related:* [authored-reentrant-ruin-fidelity](#authored-reentrant-ruin-fidelity)  
*Where:* [`mathdot/research/authored-woven-yarn-microgeometry`](https://github.com/kasherdata/Mathdot/tree/49bca49e89abd50d1c9139f1e7cca514e10191f0/mathdot/research/authored-woven-yarn-microgeometry), branch `review/authored-woven-yarn-microgeometry`, commit 49bca49e89, 2026-12-30

<a id="c-height-affine-hardware-fixture"></a>
**Affine R8 authored height native hardware acceptance fixture.** Hardware test for skipping height-map reads where a tile is flat or a plane. Prepared, never run.  
*From its notes:* Hardware-ready test preparation, not a hardware result. … Source-first #; compiler #; actual real payloads #; synthetic clamp negative source #; … All64 base 16×16 blocks have packed clamp flag true, so all base-level bilinear requests should use point fallback. … This is key: compare affine native interior/boundary path to identical decoded data in real native sampler, separate representation error from sampler/ALU difference.  
*Sources:* [polyhaven.com](https://polyhaven.com), [polyhaven.com/license](https://polyhaven.com/license)  
*Related:* [c/heightfield-hardware-fixture](#c-heightfield-hardware-fixture)  
*Where:* [`mathdot/checks/height-affine-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/444c87f645c84587e9022b68fb9259fa0bd0715b/mathdot/checks/height-affine-hardware-fixture), branch `review/height-affine-hardware-fixture`, commit 444c87f645, 2026-12-30

<a id="c-heightfield-hardware-fixture"></a>
**Authored relief hardware acceptance fixture (PC Claude handoff, not yet executed on GPU).** Hardware test for adaptive real relief geometry against a full grid. Prepared, never run.  
*From its notes:* This is an isolated runnable Godot project. … No PC, real GPU, production code or engine build was run or modified by this research lane. … 16 compressed binary Godot 4.8 resources in assets/: 14 ArrayMesh, two 33×33 RF float height Images. … 3% and 0.1 ms in dense workload), no new visible cracks/holes or unacceptable shadow detail, no meaningful degradation versus native under same tolerance.  
*Related:* [c/height-affine-hardware-fixture](#c-height-affine-hardware-fixture)  
*Where:* [`mathdot/checks/heightfield-hardware-fixture`](https://github.com/kasherdata/Mathdot/tree/248e353991f3cf8420431becb4bed10aeb729be1/mathdot/checks/heightfield-hardware-fixture), branch `review/heightfield-hardware-fixture`, commit 248e353991, 2026-12-30

<a id="c-uv-aware-lods"></a>
**Explicit UV-weighted ImporterMesh LOD generation — review / HOLD.** Let the simplifier also protect texture coordinates. Works on synthetic meshes; held back.  
*From its notes:* New method only; default importer, old generate_lods API and render path not changed. … generate_lods_with_uv_weights(normal_merge_angle, bone_transform_array, uv_weight, uv2_weight=0.0) returns Error. … Not texel units and not a maximum-error bound. … Existing step error and LOD distance now reflect changed attribute metric on opt-in path, so actual selected counts and switching distances can differ (may generate fewer/no levels).  
*Where:* [`mathdot/checks/uv-aware-lods`](https://github.com/kasherdata/Mathdot/tree/7cfda0893e43793ee4565c91e23ddafbd77cc1fc/mathdot/checks/uv-aware-lods), branch `review/uv-weighted-lods-hardened`, commit 7cfda0893e, 2026-12-28

<a id="certified-bilinear-displacement-tessellation"></a>
**Certified bilinear height-map displacement: crack-free adaptive offline mesh.** Crack-free adaptive mesh from a height map with a proven error everywhere, not only at samples. The bound is the useful part.  
*From its notes:* Watertight layout: 2:1 balanced square quadtree; each leaf center fan, shared boundary corners, include a midpoint only where neighbor has smaller leaves. … Recheck final fans after every neighbor split because changing a fan changes triangle residual. … Divide until all triangles pass tolerance or refuse at depth cap. … Busy .004 exact/coarse11,676, uniform32,768; sampling only11,100 fails284 triangles.  
*Sources:* [graphicsinterface.org/proceedings/gi2002/gi2002-20/](https://graphicsinterface.org/proceedings/gi2002/gi2002-20/), [docs.godotengine.org/en/latest/tutorials/3d/standard_materia](https://docs.godotengine.org/en/latest/tutorials/3d/standard_material_3d.html)  
*Where:* [`mathdot/research/certified-bilinear-displacement-tessellation`](https://github.com/kasherdata/Mathdot/tree/e58f3a942ba88deacdf3c1eba3bf6867768e8d88/mathdot/research/certified-bilinear-displacement-tessellation), branch `review/displacement-rtin-independent-challenge`, commit e58f3a942b, 2026-12-29

<a id="certified-collapse-geomorph"></a>
**Certified native-collapse wave geomorph (research-only, conditional).** Smooth change between two detail levels of the same simplified mesh, without flips or cracks. For static opaque things.  
*From its notes:* Result: retain exact native collapse correspondence, dependency-wave schedule and finite-precision endpoint guard as an optional authored opaque static mesh transition candidate. … Direct composed exact topology endpoint but unsafe transition. … Standard coarse extra index 10–24KB, same vertex source. … Direct target ID16-bit per source vertex5.17–8.16KB; wave sparse from/to IDs16bit each 4B per changed active vertex + wave delimiter, plus8B per wave cutoff/timing =5.3–11.2KB.  
*Sources:* [hhoppe.com/proj/pm/](https://hhoppe.com/proj/pm/), [hhoppe.com/proj/vdrpm/](https://hhoppe.com/proj/vdrpm/), [hhoppe.com/proj/svdlod/](https://www.hhoppe.com/proj/svdlod/), [github.com/zeux/meshoptimizer/blob/master/README.md](https://github.com/zeux/meshoptimizer/blob/master/README.md) and 1 more in the notes  
*Related:* [nested-curve-lod-geomorph](#nested-curve-lod-geomorph)  
*Where:* [`mathdot/research/certified-collapse-geomorph`](https://github.com/kasherdata/Mathdot/tree/6fbeff193721d2839e7e6b34186b395ea283ef72/mathdot/research/certified-collapse-geomorph), branch `review/certified-collapse-geomorph`, commit 6fbeff1937, 2026-12-29

<a id="certified-directional-relief-micromesh"></a>
**Certified directional relief / compact actual microgeometry (research only).** Grooves and flutes as real thin triangles along their direction: 128 triangles replace 8,192 with 8 micrometers of error on a 1 m panel. A strong ordinary directional grid ties in quality.  
*From its notes:* Goal: real high-resolution-looking relief without submitting the full dense reference mesh. … Along panel x/y edge-on, upper/lower support envelopes differ ≤e (direct max/min inequality). … Still median 2.71% sampled hard-shadow mismatch and only ~62% stable; … Storage figures are isolated height and knot stream only: 1 byte each knot index (0..64) plus 2 bytes half profile = 3(kx+ky), direct 2kxky + kx+ky.  
*Sources:* [arXiv 1101.1452](https://arxiv.org/abs/1101.1452), [cs.ubc.ca/~will/papers/rtin.pdf](https://www.cs.ubc.ca/~will/papers/rtin.pdf), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction)  
*Where:* [`mathdot/research/certified-directional-relief-micromesh`](https://github.com/kasherdata/Mathdot/tree/62251171cc17e4080ee7c29b83ff8e4385a0191e/mathdot/research/certified-directional-relief-micromesh), branch `review/certified-directional-relief-micromesh`, commit 62251171cc, 2026-12-29

<a id="certified-heightfield-relief-import"></a>
**Authored heightfield → actual relief mesh: conditional importer, not automatic displacement reconstruction.** Turn a height map into a real mesh with a proven error; up to 45 % fewer triangles than the usual simplifier on waves, no gain on noise.  
*From its notes:* Six original 33×33 uint16 authored height maps (32² bilinear cells), one-metre square, authored range 0–0.125m. … Native LOD output emitted, not a fabricated meshoptimizer proxy. … Best specialist gains wave −32.0% at 1mm and −45.3% at 4mm triangles; pit −12.5% at 2mm; neighboring thresholds favor native, and flat ties exactly. … Storage proxy 32 bytes compact vertex (XYZ+normal+UV) +12 bytes triangle indices, excludes tangents, headers, normal textures and native LOD coexistence.  
*Sources:* [docs.godotengine.org/en/stable/classes/class_importermesh.ht](https://docs.godotengine.org/en/stable/classes/class_importermesh.html)  
*Where:* [`mathdot/research/certified-heightfield-relief-import`](https://github.com/kasherdata/Mathdot/tree/6e7f8ba316e93608ecd6f7848ad75d9c81ed8400/mathdot/research/certified-heightfield-relief-import), branch `review/certified-heightfield-relief-import`, commit 6e7f8ba316, 2026-12-30

<a id="certified-hermite-quadric-tessellation"></a>
**Author-certified Hermite quadric reconstruction and shared-edge tessellation.** Curved surface from corner normals with shared edges and a bound 4 to 7 times tighter than the usual. Not for general meshes.  
*From its notes:* Source base #; public primary Vlachos et al. … Exact-real direct calculation median bound 4.18× tighter sphere and7.45× ellipsoid than Hessian,383,712 projected sampled tests across dyadic allocations zero violations. … Worst bound .560 vs .573sphere (2.2% smaller), .743 vs .830 ellipse (10.5% smaller). … Actual sphere raster somewhat worse, ellipsoid median mask.222% vs .228%, depth .840mm vs .701mm, normals .426 vs .449°, mixed.  
*Sources:* [cise.ufl.edu/research/SurfLab/pubs.shtml](https://www.cise.ufl.edu/research/SurfLab/pubs.shtml), [perso.telecom-paristech.fr/boubek/papers/PhongTessellation/](https://perso.telecom-paristech.fr/boubek/papers/PhongTessellation/), [cs.engr.uky.edu/~cheng/PUBL/Paper_Nagata.pdf](https://cs.engr.uky.edu/~cheng/PUBL/Paper_Nagata.pdf)  
*Where:* [`mathdot/research/certified-hermite-quadric-tessellation`](https://github.com/kasherdata/Mathdot/tree/86b0f2227c12981bf1346f0e1742da859938712f/mathdot/research/certified-hermite-quadric-tessellation), branch `review/certified-hermite-quadric-tessellation`, commit 86b0f2227c, 2026-12-30

<a id="certified-oblique-vector-displacement"></a>
**Certified oblique vector displacement (research only).** Overhangs in a displacement map stay free of self-crossings if one matrix test holds.  
*From its notes:* HOLD native integration and any performance claim. … The source and selected decoded representations also pass exact squared Euclidean vertex error ≤0.08 mm, and exact positive triangle-normal dot, cross/dot-squared cosine criterion (rational 998783/1000000 cos²2°), no degenerate triangles. … Global director savings vs strongest ordinary vector ~66.6% raw/63.0% zlib, and ~41.1%/47.9% for ornate_chip; it retains full real triangle topology, position and geometric-normal guards.  
*Sources:* [cescg.org/wp-content/uploads/2017/03/Stuchl%C3%ADk-Extractio](https://cescg.org/wp-content/uploads/2017/03/Stuchl%C3%ADk-Extraction-of-Displacements-between-Mesh-and-Basemesh.pdf), [pure.korea.ac.kr/en/publications/feature-preserving-displace](https://pure.korea.ac.kr/en/publications/feature-preserving-displacement-mapping-with-graphics-processing-/), [graphics.stanford.edu/~niessner/niessner2013analytic.html](https://www.graphics.stanford.edu/~niessner/niessner2013analytic.html), [docs.marmoset.co/docs/vector-mode-displacement-module/](https://docs.marmoset.co/docs/vector-mode-displacement-module/)  
*Related:* [oblique-displacement-native-fixture](#oblique-displacement-native-fixture)  
*Where:* [`mathdot/research/certified-oblique-vector-displacement`](https://github.com/kasherdata/Mathdot/tree/3db4299611f2bb3ba0bb899276cbf3d4c4d073db/mathdot/research/certified-oblique-vector-displacement), branch `review/certified-oblique-vector-displacement`, commit 3db4299611, 2026-12-30

<a id="certified-repeated-relief-dictionary"></a>
**Certified repeated relief dictionary (actual real microgeometry, research only).** Repeat a few real relief motifs with variation and a bound for the change of detail level.  
*From its notes:* Goal: display many differently detailed authored surface motifs with less stored geometry while keeping their true relief/silhouette, not invent detail absent from the source. … Follow-up to review/certified-directional-relief-micromesh. … 42.1% fewer real triangles than full reference but 19% more than independent RTIN. … Selected low-rank near sampled hard-shadow mismatch ≤0.474%, far ≤1.048%; corner chip near ≤.071%; moving dent near ≤.142%.  
*Sources:* [cs.ubc.ca/~will/papers/rtin.pdf](https://www.cs.ubc.ca/~will/papers/rtin.pdf), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction)  
*Where:* [`mathdot/research/certified-repeated-relief-dictionary`](https://github.com/kasherdata/Mathdot/tree/8641d1e34974ef0c8e607a145b15f5685533748b/mathdot/research/certified-repeated-relief-dictionary), branch `review/certified-repeated-relief-dictionary`, commit 8641d1e349, 2026-12-29

<a id="certified-skinned-residual-micromesh"></a>
**Pose-certified skinned residual micromesh (real authored detail, research only).** Fine sculpted detail as small offsets on a skinned coarse mesh, with bounds for position and normal in every pose.  
*From its notes:* Goal: preserve actual high-frequency geometry and morph/skin shading on moving articulated surfaces with compact source streams; not replace the skinning solution, recover hidden geometry, or claim GPU speed. … All source positions/morphs synthetic; no game assets. … Wrinkle0/1 cover99.9878% and99.9529% of continuous parameter volume (not pose probability), unresolved36/139 cells, encoded exact dyadic u16 bounds as 448/1,684B fallback table inclusive header.  
*Sources:* [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction)  
*Related:* [closed-patch-integer-micromesh](#closed-patch-integer-micromesh)  
*Where:* [`mathdot/research/certified-skinned-residual-micromesh`](https://github.com/kasherdata/Mathdot/tree/f9471d51754869b3e2e8d4e64bc7a641565aebc2/mathdot/research/certified-skinned-residual-micromesh), branch `review/certified-skinned-residual-micromesh`, commit f9471d5175, 2026-12-29

<a id="certified-swept-prop-micromesh"></a>
**Certified curved swept-prop micromesh (real curved geometry, research only).** Columns, hilts and ropes as swept profiles. Good silhouettes, but shading errors stay large close up.  
*From its notes:* Nonfactorable dent and irregular relief fail up to 51.59° and 43.19°; reject. … Bent bar: at 2048 budget both variations pass .345mm and 1.65° facet normal, close packed reconstructed mask ≤.20%, nearby-view mismatch ≤.372%, visible smooth p95 ≤2.07°. … At 128 candidate median close mask 3.91% vs native ~138 triangles 18.39%, but both smooth shading error large, reject close. … At 512 candidate median .687% vs native 2.796% mask but normal/shading fails;  
*Sources:* [arXiv 1101.1452](https://arxiv.org/abs/1101.1452), [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction)  
*Where:* [`mathdot/research/certified-swept-prop-micromesh`](https://github.com/kasherdata/Mathdot/tree/d0a2cb64f7cd322ba5157a8792805ec830ae1d66/mathdot/research/certified-swept-prop-micromesh), branch `review/certified-swept-prop-micromesh`, commit d0a2cb64f7, 2026-12-29

<a id="closed-patch-integer-micromesh"></a>
**Closed complex patch lifting micromesh (real source geometry, quality/storage option).** Closed sculpted meshes as small patches with whole-number offsets: 33 to 49 % smaller positions.  
*From its notes:* Goal: retain substantially more actual authored curved geometry per position/normal-stream memory, while not pretending that storage savings are GPU speed or inventing missing detail. … Even with q16 and quadratic, absolute weight-sum product ≤1.5625×4096, so signed total magnitude 420 million, safe int32. … Armour 65,880/65,932B (~49% smaller); quadratic wins, actual meshopt canonical vertex codec ~83KB with padded8 stride. … Sculpt 70,748/70,752B (~45% smaller); quadratic wins.  
*Sources:* [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction)  
*Related:* [certified-skinned-residual-micromesh](#certified-skinned-residual-micromesh)  
*Where:* [`mathdot/research/closed-patch-integer-micromesh`](https://github.com/kasherdata/Mathdot/tree/896e3e63e01da5db925dcea8ee600a816d3fb6a4/mathdot/research/closed-patch-integer-micromesh), branch `review/closed-patch-integer-micromesh`, commit 896e3e63e0, 2026-12-29

<a id="contact-envelope-relief"></a>
**Contact-envelope ground: allocate real mesh where depth matters.** Use real mesh only where feet and props touch the ground, relief mapping elsewhere.  
*From its notes:* Motivation: parent reports actual quay relief DEPTH costs 2–3 ms. … This is not a measurement of that scene and cannot predict savings. … Require authored depth budget Hmax≤tol in height units, or convert from acceptable eye/ray-distance error. … At a GPU-bound 1080p quay, 20×.3×covered pixel height lookups may outweigh savings on 6,120 triangles.  
*Sources:* [advances.realtimerendering.com/s2006/Course_26_SIGGRAPH_2006](https://advances.realtimerendering.com/s2006/Course_26_SIGGRAPH_2006.pdf#page=88), [docs.godotengine.org/en/latest/tutorials/3d/mesh_lod.html](https://docs.godotengine.org/en/latest/tutorials/3d/mesh_lod.html), [docs.godotengine.org/en/stable/classes/class_basematerial3d.](https://docs.godotengine.org/en/stable/classes/class_basematerial3d.html)  
*Where:* [`mathdot/research/contact-envelope-relief`](https://github.com/kasherdata/Mathdot/tree/21ca13c0ca1858d3aa678ac2a7ffd6ae98273776/mathdot/research/contact-envelope-relief), branch `review/grumbus-contact-envelope-relief`, commit 21ca13c0ca, 2026-12-30

<a id="cross-lab-heightfield-exact-error"></a>
**Exact aligned heightfield LOD error, cross-lab screening follow-up.** Exact largest error of a coarse terrain patch against the smooth height texture.  
*From its notes:* This is an elementary new adaptation, not a claim that PaperLib proves this exact algorithm or that Lean was independently run. … The screen-space/normal error and collision fidelity are separate concerns. … The n=1 saddle a=0 b=0 c=0 e=1 has zero vertex error but 1/4 continuous deviation for either diagonal. … Saddle family mean patch-max error reduced ~20%; exactly planar all zero.  
*Sources:* [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/Interpolation/TensorHat.lean#L737-L751)  
*Related:* [proof-bilinear-terrain-fan](#proof-bilinear-terrain-fan)  
*Where:* [`mathdot/research/cross-lab-heightfield-exact-error`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/cross-lab-heightfield-exact-error), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="curvature-bounded-height-ray"></a>
**Curvature-bounded analytic height-field ray stepping (HOLD).** Step along a height map as far as its largest curvature allows. Fewer steps on smooth heights.  
*From its notes:* The statement controls a distributional second derivative of a bounded Lipschitz function along every constant-speed minimizing geodesic of an RCD space under a weak Hessian upper bound. … We independently derive an elementary smooth Euclidean lower bound using -F and analytic derivatives, not the RCD theorem's proof. … Hybrid trig costs roughly 42.7%, 41.1%, 34.2% below first-order for smooth, ripple and planted respectively; nontrivial phase-miss 42.9% higher.  
*Sources:* [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/docs/356.md), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/WeakHessian.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/HotSpots.lean), [github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae](https://github.com/openai/math/blob/0364b3e06d1c3b91010358658966a9ae79491f15/lean/ComparatorChallenges/ElasticityUniqueness.lean) and 1 more in the notes  
*Where:* [`mathdot/research/curvature-bounded-height-ray`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/curvature-bounded-height-ray), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="curved-microgeometry-ray-prisms"></a>
**Curved/folded microgeometry: guarded triangular-chart BVH refinement (research only).** Trace rays against curved, folded fine detail in shared triangular prisms. A fallback where simple relief can't be used.  
*From its notes:* RMIP: displacement ray-tracing via inversion and oblong bounding already uses displacement bounds and prisms; this witness is a particular nested triangle-chart bound for explicit microtriangle geometry, not a novelty claim for prism tracing. … No actual benchmark against those implementations. … Packed mode versus AABB: ~34.6% fewer node checks, ~24.2% fewer slab checks, ~50.5% fewer leaf triangle tests. … Relative to true local OBB: ~25.5%/8.1%/20.8% fewer, respectively.  
*Sources:* [perso.telecom-paristech.fr/boubek/papers/RMIP/RMIP.pdf](https://perso.telecom-paristech.fr/boubek/papers/RMIP/RMIP.pdf), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction), [diglib.eg.org/items/1583f5f9-401d-4d3c-b2c2-ef9117980856](https://diglib.eg.org/items/1583f5f9-401d-4d3c-b2c2-ef9117980856), [momentsingraphics.de/Media/HPG2023/benthin2023-real_time_ray](https://momentsingraphics.de/Media/HPG2023/benthin2023-real_time_ray_tracing_of_micro_poly_geometry_with_hlod-paper.pdf) and 1 more in the notes  
*Where:* [`mathdot/research/curved-microgeometry-ray-prisms`](https://github.com/kasherdata/Mathdot/tree/7180550f81bb05aaa88d5d10039f01cb417aeba7/mathdot/research/curved-microgeometry-ray-prisms), branch `review/grumbus-curved-microgeometry-ray-prisms`, commit 7180550f81, 2026-12-29

<a id="cylindrical-chart-degree-challenge"></a>
**Independent nonlinear cylindrical chart degree / seam coverage challenge.** Proof that a simplified ring still goes exactly once around, under stated conditions.  
*From its notes:* Verdict: peer's conditional chart topology argument is sound under explicitly stated exact represented-mesh conditions. … This is not a proof of general geometric simplification, arbitrary 3D or collision correctness, normal-error limits, or native post-compression geometry. … Represent actual triangle as affine q=(t,z,e), where e0, t tangential coordinate and e axial radial-sector coordinate. … Conditioning can be weak even if exact sign positive; no arbitrary geometry error claim.  
*Where:* [`mathdot/research/cylindrical-chart-degree-challenge`](https://github.com/kasherdata/Mathdot/tree/4fd684b34399a6dab083d06284592d032d15f5e6/mathdot/research/cylindrical-chart-degree-challenge), branch `review/cylindrical-chart-degree-challenge`, commit 4fd684b343, 2026-12-30

<a id="exact-planar-uv-lod-selector"></a>
**Exact planar UV hybrid LOD selector — offline, research-only HOLD.** Choose per level between simplification with and without texture-coordinate weight by the exact stretch. UV weight helps at first and hurts at very low counts.  
*From its notes:* The native weighted importer is not a universal win. … On actual synthetic native geometry, at matched triangle counts, weight 1+ improved localized first three levels (1024 triangles max UV 1.939→0.415 texel), smooth first three and diagonal almost to numerical zero. … Require both metrics for every active channel non-worse, and at least one metric 1% better in magnitude and =1e-6 texel² improved in squared metric. … A budget or time failure refuses entire mixed sequence.  
*Where:* [`mathdot/research/exact-planar-uv-lod-selector`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/exact-planar-uv-lod-selector), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="frontier-exact-lod-budget"></a>
**Exact guarded hybrid LOD budget allocator (offline research).** Spend a triangle budget over many objects with the exact smallest total error. Offline.  
*From its notes:* Source and boundary: OpenAI, The extended Riemann hypothesis for Dedekind zeta functions, Dec 11 2026, Remark 7.5, printed p48, primary TeX, lines 3565–3596. … Infimal convolution of PL profiles motivates combining budget value functions. … Subtract each mesh's mandatory coarsest LOD from the total budget. … At 90% generated concave curves, counted DP+merge transitions fall 22,567,635 to 357,316 (~63x excluding sorting), 75% ~12.5x, 50% ~3.4x, 25% ~1.49x, 0% identical.  
*Sources:* [raw.githubusercontent.com/openai/math/main/preprints/The-ext](https://raw.githubusercontent.com/openai/math/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex)  
*Related:* [directional-detail-budget-sampling](antialiasing.md#directional-detail-budget-sampling)  
*Where:* [`mathdot/research/frontier-exact-lod-budget`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-exact-lod-budget), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="frontier-volume-lod"></a>
**Volume-preserving constrained quadrics (CPU mesh LOD research; HOLD default).** Simplify closed meshes so their volume stays the same. Known quadrics with one added constraint; not better everywhere.  
*From its notes:* Classical quadric-error edge-collapse uses plane-error quadrics and a regularized 3x3 minimizer, with endpoints/midpoint fallback; all modes use the same link and normal-flip rules. … Full mode refuses unavailable or locally inadmissible constrained candidates; hybrid allows constrained placement if its plane error is ≤1.5× ordinary plus tiny edge-scale tolerance. … Root rerun conventional volume relative error 4.32–45.83%; full constrained mode 1.14e-16–9.31e-16.  
*Sources:* [publications.ri.cmu.edu/surface-simplification-using-quadric](https://publications.ri.cmu.edu/surface-simplification-using-quadric-error-metrics), [hhoppe.com/proj/newqem/](https://www.hhoppe.com/proj/newqem/)  
*Where:* [`mathdot/research/frontier-volume-lod`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-volume-lod), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="gln-solid-sdf-prefix-parity"></a>
**GL_n prefix parity for an authored solid particle SDF (HOLD runtime).** Inside or outside for a whole row of a distance field with one count per row. Refuses open meshes.  
*From its notes:* No Lean execution/verification, no copied proof code, independent finite geometry experiment. … Reductions vs per-cell sign predicates 91.28% /94.89%. … Overall magnitude+sign triangle-work proxy from sampled magnitude query counts indicates standard raster ~19.28% fewer total predicates aggregate vs per-cell robust solid sign bake, per fixture 3.83–48.47%; actual primitive magnitudes vs crossing predicates have different costs and this is not wall-clock.  
*Sources:* [github.com/constantterm/gln](https://github.com/constantterm/gln), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Surface/Main.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/PlaneGraphs.lean), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Surface/FillingIncidence.lean) and 2 more in the notes  
*Where:* [`mathdot/research/gln-solid-sdf-prefix-parity`](https://github.com/kasherdata/Mathdot/tree/668058e58d230a87ea986aea3dbac4995cd7d22b/mathdot/research/gln-solid-sdf-prefix-parity), branch `review/gln-solid-sdf-prefix-parity`, commit 668058e58d, 2026-12-29

<a id="gln-voxel-ray-residue-certificate"></a>
**Exact modular clearance of regular voxel rays from quantized mesh edges.** Prove by remainders that rays through voxel centers never hit a mesh edge exactly.  
*From its notes:* Potential application: closed-mesh solid signed-distance bake where inside parity and robust boundary handling are explicit asset policy. … This is NOT a replacement for native GPU particle SDF shell/thickness semantics. … If n≠0, crossing edge line requires n·(p−a)=0. … Axis symbolic had 1604 candidate triangle numerator ties vs selected joint random 44 (~97.3% lower on these deliberately aligned fixtures), but robust baseline handles all without failure.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/Subspace/Avoidance.lean#L11-L44)  
*Where:* [`mathdot/research/gln-voxel-ray-residue-certificate`](https://github.com/kasherdata/Mathdot/tree/f12ad6a6661f1d4aa1e2b3dbd1b2b29d043de95b/mathdot/research/gln-voxel-ray-residue-certificate), branch `review/gln-voxel-ray-residue-certificate`, commit f12ad6a666, 2026-12-30

<a id="golden-mutation-mesh-qa"></a>
**Golden library: signed adjacency mutation as an offline topology cross-check.** Independent cross-check of edge flips on a mesh through signed neighbor counts.  
*From its notes:* The theorem's explicit setting is a bordered oriented surface with marked points, finite injectively indexed ideal arcs, and non-folded realization of an eligible flipped arc. … Its proof uses universal-cover cusp orbits/ideal flips and signed count. … 4735 rejected; zero row failures; all 3265 missed-row controls detected. … No improvement claim over strong baseline, no implementation recommendation, no engine or PC changes.  
*Sources:* [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/MarkedSurface/TaggedArc/Statements.lean#L34), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/MarkedSurface/TaggedArc/Proofs/FlipTheorems.lean)  
*Related:* [frontier-mip-spectral-lod](textures.md#frontier-mip-spectral-lod)  
*Where:* [`mathdot/research/golden-mutation-mesh-qa`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/golden-mutation-mesh-qa), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="google-math-corpus-inventory-anisotropic-triangle-error"></a>
**Anisotropic triangle interpolation bound, with ill-conditioning counterexample.** Error of a flat triangle under a curved field, with a counterexample for thin ones.  
*From its notes:* Transfer below is elementary Taylor variance identity and bounding ball, not new theorem. … Six synthetic families, 7,200 triangles, 325 barycentric samples per triangle. … Invalid empty/nonfinite controls 3/3 refused; omitted high-frequency component changes actual midpoint error to 1.00006 while falsely declared majorant claims .000125, demonstrating need for trusted complete analytic authored metadata.  
*Sources:* [arXiv 2502.09754](https://arxiv.org/abs/2502.09754), [github.com/google-deepmind/formal-papers-2025/blob/2b76adaae](https://github.com/google-deepmind/formal-papers-2025/blob/2b76adaaed316373e74e4d8467083fc1f8d8b6c7/arxiv/2502.09754/Papers/arxiv_2502_09754/SimplexInterp.lean#L557)  
*Where:* [`mathdot/research/google-math-corpus-inventory/anisotropic-triangle-error`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/google-math-corpus-inventory/anisotropic-triangle-error), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="google-math-corpus-inventory-squared-distance-variance-guard"></a>
**Conservative squared-distance texture filter for optional broad rejection.** Safe lower limit when filtering squared distances; plain filtering overshoots in 90 % of cells.  
*From its notes:* Offline research; not a replacement for the engine's signed-distance contact solver, no PC/GPU changes. … Geometry/Metric/HadamardBarycenter.lean:356 Sturm variance inequality for quadratic Fréchet barycenters in CAT(0) spaces. … Defer arbitrary normal projection/offset. … The simple squared method increases true-clear recall from 42.07% to55.93% vs same filtered Lipschitz baseline, but near contact all-corner Lipschitz significantly stronger than squared alone;  
*Sources:* [github.com/google-deepmind/formal-papers/tree/829bf655c57354](https://github.com/google-deepmind/formal-papers/tree/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Geometry/Metric/HadamardBarycenter.lean#L356), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Geometry/Euclidean/FedererReach.lean#L511), [docs.vulkan.org/spec/latest/chapters/textures.html](https://docs.vulkan.org/spec/latest/chapters/textures.html)  
*Where:* [`mathdot/research/google-math-corpus-inventory/squared-distance-variance-guard`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/google-math-corpus-inventory/squared-distance-variance-guard), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="google-pl-height-topology-preflight"></a>
**PL heightfield topology preflight (not a height codec).** Check that compressing a height map creates no new peaks or pits.  
*From its notes:* Optional offline authored-feature QA; no runtime/codec integration. … Modeled sparse correction records each 6 bytes (u16 address +f32 value), no actual format/lookup/storage overhead; fixed 32 overrides per 1024 vertices means +192 bytes to BC4 512. … 38.8% fewer residual changed labels than ordinary largest-error patch; mean squared height error 8.56% higher than that strong ordinary patch, RMSE 0.008814 vs 0.008459 normalized heights (original BC4 .009229).  
*Sources:* [arXiv 2610.12371](https://arxiv.org/abs/2610.12371), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2610.12371/Papers/arxiv_2610_12371/StarCorrection.lean#L984-L1003), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2610.12371/Papers/arxiv_2610_12371/SimulationOfSimplicity.lean#L54-L60), [github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914](https://github.com/google-deepmind/formal-papers-2026/blob/f9d1bd914e884d4f49573abc7aa3f2ba82fec413/arxiv/2610.12371/Papers/arxiv_2610_12371/Features.lean#L206-L263) and 2 more in the notes  
*Where:* [`mathdot/research/google-pl-height-topology-preflight`](https://github.com/kasherdata/Mathdot/tree/90aba5ec16c78948d8e99d19467ceb988c22491a/mathdot/research/google-pl-height-topology-preflight), branch `review/google-pl-height-topology-preflight`, commit 90aba5ec16, 2026-12-30

<a id="grh-quadric-fiber-volume"></a>
**Direct GRH source review: quadric fiber slicing and sphere-cell volume.** Volume that a sphere shares with a box cell, by slices with proven lower and upper limits.  
*From its notes:* The project reports the original 495 Lib and 306 New modules and a compact variant with 573 Lib and 219 New modules; the same five statements, with some proof strategies differing. … We inspected the original README, Guide, contents and seven previously unread module statements and surrounding definitions/arguments, not all 306 proof modules, not all dependency proofs, and did not independently run Lean. … For any interval, trapezoid is a lower bound; midpoint is an upper bound.  
*Sources:* [github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13](https://github.com/lsernau/grh-lean/tree/72fead102f663d5c7a407964a13dc0cf9d977207/)  
*Where:* [`mathdot/research/grh-quadric-fiber-volume`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/grh-quadric-fiber-volume), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="guarded-bilinear-parallax-root"></a>
**Guarded local bilinear parallax first-root reconstruction (CPU research).** Exact first hit inside a height map cell after the ordinary parallax search: 75 % smaller error than the default. Not run on a graphics card.  
*From its notes:* William Donnelly, Per-Pixel Displacement Mapping with Distance Functions, GPU Gems 2, . … Use midpoint of root enclosure, error ≤ full width/2. … Quantized accepted mean root error .0000588125 vs default POM .0002336567 (74.8% smaller); max .000251901. … Accepted candidate uses avg 4.645 filtered samples vs legacy 11.179; all rays incl failed attempts and fallback 8.439 vs 11.288 (25.2% fewer filtered accesses).  
*Sources:* [inf.ufrgs.br/~comba/papers/2005/tog-2005.pdf](https://www.inf.ufrgs.br/~comba/papers/2005/tog-2005.pdf), [http.download.nvidia.com/developer/GPU_Gems_2/GPU_Gems2_ch08](https://http.download.nvidia.com/developer/GPU_Gems_2/GPU_Gems2_ch08.pdf)  
*Related:* [bilinear-pom-first-root](#bilinear-pom-first-root)  
*Where:* [`mathdot/research/guarded-bilinear-parallax-root`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/guarded-bilinear-parallax-root), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="guarded-polynomial-normal-recovery"></a>
**Guarded polynomial normal recovery for authored height charts.** Normals of height charts from a small fitted curve instead of averaged faces, with an error limit.  
*From its notes:* Cloud native C++ CPU research, not a generic mesh or engine modification. … This is oriented face normal times cross magnitude divided by product of squared adjacent edge lengths; equivalent to cross/product in real arithmetic, exact sphere behavior. … Use this, not weaker equal-face average, as strong baseline. … Actual official Godot 4.8 headless baseline check (probe.gd) FAILED against current Mathdot weighted formula: 71/84 regular samples disagree, max3.4336°.  
*Sources:* [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/GradientRecovery/LeastSquares.lean#L345-L349), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/GradientRecovery/LeastSquares.lean#L765-L778), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/GradientRecovery/LeastSquares.lean#L926-L938), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/GradientRecovery/CartesianPPR.lean#L612-L619)  
*Where:* [`mathdot/research/guarded-polynomial-normal-recovery`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/guarded-polynomial-normal-recovery), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="material-directional-lod-certificate"></a>
**Directional material-aware mesh LOD and planar UV overlay witness (review only).** Simplify flat painted surfaces along the direction in which the paint changes least: 28 to 61 % less picture error at equal count.  
*From its notes:* Initial target: static exactly planar, single-chart, opaque painted surfaces with strongly directional albedo (e.g. directional cloth print or painted linear trim on flat geometry), not deformable characters, arbitrary PBR or all mesh assets. … Mean texture RMSE .04197482→.01885343, mean screen RMSE .01967284→.00863208 (56.12% lower). … Best isotropic UV1 mean screen .01158739 (25.50% improvement); candidate 162/162 lower screen error than baseline, UV1 and UV4;  
*Sources:* [publications.ri.cmu.edu/simplifying-surfaces-with-color-and-](https://publications.ri.cmu.edu/simplifying-surfaces-with-color-and-texture-using-quadric-error-metrics), [faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf](https://faculty.cc.gatech.edu/~turk/my_papers/image_simp_tog2000.pdf), [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_A](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf#page=55)  
*Where:* [`mathdot/research/material-directional-lod-certificate`](https://github.com/kasherdata/Mathdot/tree/617753494b16da5c931b54330823bf31aa9190df/mathdot/research/material-directional-lod-certificate), branch `review/material-directional-lod-certificate`, commit 617753494b, 2026-12-29

<a id="multichart-column-relief-repair"></a>
**Authored curved multi-chart engraved column: exact cylindrical repair.** Engraved column at an eighth of the triangles after a repair along its chart. That line was stopped: ordinary simplification does as well.  
*From its notes:* Decision: promising narrow content-authoring result beyond flat plate. … Ordinary world-space native meshoptimizer with every chart/seam border locked, followed only by exact cylindrical chart repair, preserves close/grazing quality at two adjustable budgets. … 65,536 vs524,288 true triangles (87.5% lower) passes all6 close and15/16 ordered motion strict gates; one heldout frame fails. … 98,304 (81.25% lower) passes all6 close +16 motion in the larger tested tier.  
*Related:* [native-multichart-column-fixture](#native-multichart-column-fixture)  
*Where:* [`mathdot/research/multichart-column-relief-repair`](https://github.com/kasherdata/Mathdot/tree/d9bf95df85421a2d635674949190f7e6890bde34/mathdot/research/multichart-column-relief-repair), branch `review/multichart-column-relief-repair`, commit d9bf95df85, 2026-12-30

<a id="novel-math-2026-12-31"></a>
**Ideas of our own, 2026-12-31.** Claude's own ideas of that night. Good: worn ground from all routes people might take; relief that follows a bent surface (wrong outline pixels on a pillar from about 90 % to 2 %); relief with sloped tiles (12 to 53 % fewer reads); a small sharp sun shadow box around the main character. Failed: relief by one sweep, two displaced triangles per pixel, pixels that remember ray directions.  
*From its notes:* Nothing here has run in the engine or on a graphics card. "Found nothing like it" means a handful of web searches, not a proof that it is new. … In this repository, Dots' environment-refraction-layered-trace already used tiles of 4 x 4 pixels with a plane each for rays through the depth buffer, with about 40 to 65 % fewer reads. … Reusing half of it, minus roughly 0.13 ms for finding out what can be reused (the price of the adaptive shading rates), leaves about 0.35 ms or 10 %.  
*Sources:* [arXiv 2301.11376](https://arxiv.org/abs/2301.11376), [inf.ufrgs.br/~oliveira/pubs_files/Oliveira_Policarpo_RP-351_](https://www.inf.ufrgs.br/~oliveira/pubs_files/Oliveira_Policarpo_RP-351_Jan_2005.pdf), [discussions.unity.com/t/screen-space-displacement-mapping-no](https://discussions.unity.com/t/screen-space-displacement-mapping-no-tesselation-progress/728248?page=2), [github.com/mfagerlund/parallax-mapping-demo](https://github.com/mfagerlund/parallax-mapping-demo) and 13 more in the notes  
*Where:* [`mathdot/research/novel-math-2026-12-31`](https://github.com/kasherdata/Mathdot/tree/26b4af02fbc5004b398ebdd20b4817963fc4aed8/mathdot/research/novel-math-2026-12-31), branch `review/claude-novel-math`, commit 26b4af02fb, 2026-12-31

<a id="oblique-vector-vertex-reconstruction"></a>
**Shared compressed template + live vertex displacement (research fixture).** One shared grid mesh, moved in the vertex shader by a small texture per ornament, saves memory for many pieces. Not run on a card.  
*From its notes:* Graphics pipeline, depth/shadows, timing and actual resident bytes HOLD for hardware. … This is original author geometry for the two ornate vector panels from prior native fixture and exact geometric research. … All packed-position F32 represented coordinates pass exact ≤.08mm point error and 2° triangle normal error, source and decoded topology projection pass. … Template theoretical position/index data: 8×16,641 + 6×32,768 =329,736 B; full 12×16,641+6×32,768=396,300B.  
*Related:* [vector-one-fetch-normal-encoding](#vector-one-fetch-normal-encoding)  
*Where:* [`mathdot/research/oblique-vector-vertex-reconstruction`](https://github.com/kasherdata/Mathdot/tree/e4c67da2895a962e91ae4cd8556f9b8a76b02710/mathdot/research/oblique-vector-vertex-reconstruction), branch `review/oblique-vector-vertex-reconstruction`, commit e4c67da289, 2026-12-30

<a id="octahedral-frame-rounding"></a>
**Native normal/tangent octahedral rounding: precision gain, integration HOLD.** Try all neighbors when packing normals and tangents: 43 % smaller error, no larger data.  
*From its notes:* No GPU, real mesh, shading, compressed tangent-axis representation or production performance claims. … CPU native Godot 4.8.stable.official.6b1d9928d (headless); the normal/tangent uncompressed-attribute encode/decode sections of current Mathdot and official source match exactly at lines 610–710, 1500–1542 (rendering_server.cpp Mathdot #; official #). … RMS 0.00280812 degrees-equivalent (43.3% smaller), 276 frames have lower operator norm than independent nearest.  
*Sources:* [jcgt.org/published/0003/02/01/](https://jcgt.org/published/0003/02/01/)  
*Related:* [static-frame-conditioning-and-quantization](#static-frame-conditioning-and-quantization)  
*Where:* [`mathdot/research/octahedral-frame-rounding`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/octahedral-frame-rounding), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="planar-quantization-orientation-guard"></a>
**Local shape-preserving planar position quantization.** Round flat mesh parts so that no triangle flips, and no more error than needed: about 51 % less than plain rounding where accepted.  
*From its notes:* Native CPU compression/readback on explicit synthetic planar triangle meshes, not rendered scenes. … For accepted-only cases actual position RMS vs native floor improves approximately50.6% first tier /56.4% stronger tier. … Source-based theoretical position byte savings 4/vertex (including3 anchors) max47920: first floor15644, nearest24932, guarded37200 (77.63% possible); stronger floor14992, nearest23056, guarded27448 (57.28% possible).  
*Sources:* [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/PlanarTriangle.lean#L94-L101), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/NumericalAnalysis/FiniteElement/PlanarTriangle.lean#L164-L178)  
*Related:* [skin-weight-envelope-quantization](animation.md#skin-weight-envelope-quantization)  
*Where:* [`mathdot/research/planar-quantization-orientation-guard`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/planar-quantization-orientation-guard), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="planar-uv-lod-certificate"></a>
**Planar-chart UV deviation audit for mesh LODs — research / HOLD.** Measure how far textures slide on flat parts in detail levels.  
*From its notes:* The synthetic experiment is independently implemented, not a run or reproduction of Meshoptimizer. … Native ImporterMesh dump generator and analyzer are provided for separate actual validation. … Garland & Heckbert, Simplifying Surfaces with Color and Texture using Quadric Error Metrics, 1998, DOI 10.1109/VISUAL.1998.745312, author paper. … Separate 1-texel guard refines all blocks failing certificate instead of promising a fixed budget.  
*Sources:* [doi 10.1109/VISUAL.1998.745312](https://doi.org/10.1109/VISUAL.1998.745312), [doi 10.1145/280814.280832](https://doi.org/10.1145/280814.280832), [doi 10.1145/237170.237220](https://doi.org/10.1145/237170.237220), [publications.ri.cmu.edu/storage/publications/pub_files/pub2/](https://publications.ri.cmu.edu/storage/publications/pub_files/pub2/garland_michael_1998_1/garland_michael_1998_1.pdf) and 2 more in the notes  
*Where:* [`mathdot/research/planar-uv-lod-certificate`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/planar-uv-lod-certificate), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="position-quantization-risk-certificate"></a>
**Exact position-quantization triangle risk certificate — research-only HOLD.** Exact test which triangles might flip when positions are rounded.  
*From its notes:* Shewchuk, Adaptive Precision Floating-Point Arithmetic and Fast Robust Geometric Predicates (1997), and ; … End-to-End Compressed Meshlet Rendering (2024), (nonuniform geometry precision context). … Assumes actual hardware normalized conversion within ±1 binary32 ULP, correct binary32 rounding in stated forms, no lower precision, no additional transforms; not a Vulkan/device-wide guarantee. … Exact integer interval arithmetic first; if positive lower bound, accept orientation.  
*Sources:* [doi 10.1007/PL00009321](https://doi.org/10.1007/PL00009321), [doi 10.1111/cgf.15002](https://doi.org/10.1111/cgf.15002), [cs.cmu.edu/~quake/robust.html](https://www.cs.cmu.edu/~quake/robust.html)  
*Where:* [`mathdot/research/position-quantization-risk-certificate`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/position-quantization-risk-certificate), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="positive-affine-chart-reconstruction"></a>
**Positive affine noisy chart reconstruction — HOLD general adoption.** Smooth noisy height charts with positive weights. No general gain.  
*From its notes:* Conti, López-Ureña, Yáñez arXiv:2507.18976v3, §3 Eq3: local weighted first-degree polynomial coefficients for bivariate triangular data; no blanket nonlinear or arbitrary 3D mesh result. … Five geometry types × six fields ×180, 5,400 cases. … Aggregate expected MSE (exact noise-averaged, no Monte Carlo) positive-QP .00089820 vs positive triangle .00106597 (~15.7% lower), signed inverse variance .00075526 (~18.9% lower than positive-QP), distance WLS .00096627.  
*Sources:* [arXiv 2507.18976](https://arxiv.org/abs/2507.18976), [arXiv 2412.02551](https://arxiv.org/abs/2412.02551), [arXiv 2603.27579](https://arxiv.org/abs/2603.27579), [github.com/openai/math/blob/main/preprints/A-dimension-free-](https://github.com/openai/math/blob/main/preprints/A-dimension-free-logarithmic-Sobolev-inequality-for-subgaussian-log-concave-measures-September-23-2026/paper.pdf) and 4 more in the notes  
*Where:* [`mathdot/research/positive-affine-chart-reconstruction`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/positive-affine-chart-reconstruction), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="projected-boundary-chart-bake"></a>
**Projected-boundary chart baking (research-only HOLD).** Bake fine relief only where a test shows that the outline stays right in moving views.  
*From its notes:* Actual strong matched-count whole-object native LOD: … carved 80% 13,244 triangles, normal p95 .759°, median depth RMS .270mm, 245,046 bytes vs guarded 13,136, 1.123°, .186mm, 586,374 bytes. … torus 85% 8,920 triangles, p95 1.455°, depth .499mm, 165,052 bytes; … 90% 9,446 triangles, p95 .633°, depth .265mm, 174,783 bytes.  
*Sources:* [github.com/zeux/meshoptimizer/blob/master/README.md](https://github.com/zeux/meshoptimizer/blob/master/README.md), [advances.realtimerendering.com/s2006/Course_26_SIGGRAPH_2006](https://advances.realtimerendering.com/s2006/Course_26_SIGGRAPH_2006.pdf#page=96), [developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/cha](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-18-relaxed-cone-stepping-relief-mapping)  
*Where:* [`mathdot/research/projected-boundary-chart-bake`](https://github.com/kasherdata/Mathdot/tree/43a5dfec6dd81ccac41af7f7c3f6bbb9c497d50a/mathdot/research/projected-boundary-chart-bake), branch `review/projected-boundary-chart-bake`, commit 43a5dfec6d, 2026-12-29

<a id="projective-limit-tessellation-certificate"></a>
**Projective exact-limit tessellation certificate (research-only, conditional/HOLD).** Prove how fine a smooth surface must be split to look exact on screen. Strong ordinary detail levels stay the default.  
*From its notes:* Organic (8×6,48 patches), ribbed ring (12×6,72), thin twisted blade (8×6,48) with separately authored vector offset lattice max15mm; nonnegative B-spline basis partition of unity gives full continuous offset norm≤max control offset. … Use strict fallback on degenerate/singular/inverted facets. … Ribbed high diagonal vs native same3,445tris p95 smooth1.167° vs1.160° (tie), mask .436% vs.347% (native wins), depth RMS12.15 vs21.23mm (diagonal wins); depth layer changes matter.  
*Sources:* [dgp.toronto.edu/~stam/reality/Research/SubdivEval/](https://www.dgp.toronto.edu/~stam/reality/Research/SubdivEval/), [opensubdiv.org/docs/subdivision_surfaces.html](https://opensubdiv.org/docs/subdivision_surfaces.html), [opensubdiv.org/docs/osd_shader_interface.html](https://opensubdiv.org/docs/osd_shader_interface.html), [vmv2021.inf.tu-dresden.de/paper-real-time-curvature-aware-re](https://vmv2021.inf.tu-dresden.de/paper-real-time-curvature-aware-re-parametrization-and-tessellation-of-bezier-surfaces/) and 1 more in the notes  
*Where:* [`mathdot/research/projective-limit-tessellation-certificate`](https://github.com/kasherdata/Mathdot/tree/fdbe67cbd9a71b5ca8a51a4997e9dd7bd79192c1/mathdot/research/projective-limit-tessellation-certificate), branch `review/projective-limit-tessellation-certificate`, commit fdbe67cbd9, 2026-12-29

<a id="proof-bilinear-terrain-fan"></a>
**Certified stitched center-fan approximation of authored bilinear terrain.** Terrain mesh with a proven height error, against an ordinary quadtree with the same seams.  
*From its notes:* A conventional coarse heightmap collider is piecewise affine, not the same surface; we do not correct its existing semantics, infer new terrain detail, or change any engine default. … On a normalized cell (u,v)∈[0,1]², H=a+bu+cv+Duv, D=h11−h10−h01+h00. … For bottom triangle, interpolation of uv is v/2; error v(u−1/2), and 0≤v≤min(u,1−u). … Hybrid uses 50.49% fewer triangles vs stronger adaptive ordinary comparator and 68.94% fewer vs uniform comparator at same height tolerance.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/paper.pdf), [4unitmaths.com/erh-openai.pdf#page=39](https://4unitmaths.com/erh-openai.pdf#page=39), [4unitmaths.com/erh-openai.pdf#page=100](https://4unitmaths.com/erh-openai.pdf#page=100), [people.eecs.berkeley.edu/~jrs/papers/elem.pdf](https://people.eecs.berkeley.edu/~jrs/papers/elem.pdf) and 1 more in the notes  
*Related:* [cross-lab-heightfield-exact-error](#cross-lab-heightfield-exact-error)  
*Where:* [`mathdot/research/proof-bilinear-terrain-fan`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/proof-bilinear-terrain-fan), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="proof-closed-mesh-link-guard"></a>
**Closed orientable mesh topology guard for LOD contractions.** Test that removing an edge keeps a closed mesh closed.  
*From its notes:* Moise statements: exists_triangulation requires an already topological 3-manifold, countable locally finite complex; hauptvermutung requires homeomorphic boundaryless 3-manifolds and given triangulations, common compatible subdivisions; smoothability assumes topological 3-manifold, compatibility part requires local PL balls. … None implies good mesh geometry or triangulates arbitrary scanned surfaces. … Not generic 2D polygon simplification or efficient tetrahedral remeshing.  
*Sources:* [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Topology/ThreeManifold/Moise/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Topology/PiecewiseLinear/Spine/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Topology/ThreeManifold/CollapsedIdealTriangulation/Statements.lean), [github.com/formal-math-library/quantum-topology/blob/4934c65](https://github.com/formal-math-library/quantum-topology/blob/4934c65b02a1a91fbdcd7ddc4a69bfd1e335ccbf/library/Canon/Topology/ThreeManifold/SmoothUniqueness/Statements.lean) and 1 more in the notes  
*Related:* [proof-directed-projection-area](#proof-directed-projection-area), [c/surface-flow](physics.md#c-surface-flow)  
*Where:* [`mathdot/research/proof-closed-mesh-link-guard`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/proof-closed-mesh-link-guard), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="proof-directed-projection-area"></a>
**Orthographic convex projection area by certified directional normal aggregation.** Screen area of a closed convex mesh from its face normals, exactly.  
*From its notes:* The theorem is not a 3D per-direction projected area algorithm or LOD threshold. … Dense level5 8192 facets, ~6100 exact-bit-matching sign-folded normal groups: tree uses 10.15%,7.37%,8.45% of grouped direct dot counts; directional worst ratio 11.38%,28.83%,19.18%. … Level4 ~1420 groups averages15–21%, directional worst 59%. … Lower meshes can lose by up to35%; explicit hybrid gate use ordinary grouped direct path for 1024 distinct groups.  
*Sources:* [github.com/openai/math/blob/main/preprints/Pettys-projection](https://github.com/openai/math/blob/main/preprints/Pettys-projection-volume-conjecture-in-dimensions-at-least-four-September-24-2026/paper.pdf), [github.com/openai/math/blob/main/lean/docs/088.md](https://github.com/openai/math/blob/main/lean/docs/088.md), [github.com/openai/math/blob/main/preprints/Finite-angular-cy](https://github.com/openai/math/blob/main/preprints/Finite-angular-cylinder-covers-below-the-half-area-bound-September-27-2026/main.pdf), [github.com/openai/math/blob/main/preprints/Sharp-integral-fi](https://github.com/openai/math/blob/main/preprints/Sharp-integral-fillings-in-CAT(0) and 1 more in the notes  
*Related:* [proof-closed-mesh-link-guard](#proof-closed-mesh-link-guard)  
*Where:* [`mathdot/research/proof-directed-projection-area`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/proof-directed-projection-area), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="relief-footprint-certificate"></a>
**Guarded first-hit relief footprint and Taylor bound.** When a relief hit may be averaged over a pixel, with an error limit.  
*From its notes:* Source inspected at # (material.cpp unchanged at publication base #). … HOLD default; optional specialist quality diagnostic; no native result or throughput claim. … F64 tolerance1e−10, max numerical bound excess1.42e−14. … Shader F32, actual sampler phase, compressed/half formats, root error and perspective curvature need separate outward bounds and margins.  
*Related:* [gln-radial-ornament-footprint](textures.md#gln-radial-ornament-footprint)  
*Where:* [`mathdot/research/relief-footprint-certificate`](https://github.com/kasherdata/Mathdot/tree/e45460df2872b229bdfdfe77f33b71b1ddd4841c/mathdot/research/relief-footprint-certificate), branch `review/grumbus-relief-footprint-certificate`, commit e45460df28, 2026-12-29

<a id="relief-horizon-envelope"></a>
**Authored relief horizon envelopes, compact edge IDs and exact disk-light vector integration.** Store which edges block light in small relief and compute soft lamp shadows from them exactly.  
*From its notes:* Standalone original synthetic material-scale research. … At raw 12 bytes/segment storage matched to R16 sample count 6×segments, uniform remains good but not exact, direct shaded errors on hard near-boundary probes .021–.062 RMS. … Actual per-receiver edge payload 61–75 bytes nonflat, vs 366–449 bytes for three Float32 values per segment, sixfold reduction on payload alone; shared geometry, receiver coordinates/offsets, GPU layout extra.  
*Sources:* [ppsloan.org/publications/bs.pdf](https://www.ppsloan.org/publications/bs.pdf), [research.ibm.com/publications/horizon-map-capture](https://research.ibm.com/publications/horizon-map-capture), [microsoft.com/en-us/research/publication/precomputed-radianc](https://www.microsoft.com/en-us/research/publication/precomputed-radiance-transfer-real-time-rendering-dynamic-low-frequency-lighting-environments/), [pbr-book.org/4ed/Textures_and_Materials/Further_Reading](https://www.pbr-book.org/4ed/Textures_and_Materials/Further_Reading)  
*Where:* [`mathdot/research/relief-horizon-envelope`](https://github.com/kasherdata/Mathdot/tree/f7e4bdf3a72f561c6d4b8570ed4d0fd3ea387215/mathdot/research/relief-horizon-envelope), branch `review/grumbus-relief-horizon-envelope`, commit f7e4bdf3a7, 2026-12-29

<a id="spherical-hermite-radial-impostor"></a>
**Radial impostor fidelity: equal storage Hermite versus scalar prefiltered cubic.** Star-shaped objects stored per direction: a finer map with smooth reading beats storing slopes.  
*From its notes:* The conventional higher-resolution prefiltered cubic B-spline is a strong optional quality alternative for authored star-shaped radial assets. … Four-component Hermite is still interesting if fewer texture instructions dominate measured hardware cost. … The continuous parallelogram-tiling density bound is only about 3.2% better than optimal interpolation; global continuous optimum conjectural. … Motion error difference rough .001651 vs .006011.  
*Sources:* [arXiv 2602.20063](https://arxiv.org/abs/2602.20063), [arXiv 2604.04026](https://arxiv.org/abs/2604.04026)  
*Related:* [radial-impostor-highres-visual](#radial-impostor-highres-visual)  
*Where:* [`mathdot/research/spherical-hermite-radial-impostor`](https://github.com/kasherdata/Mathdot/tree/55e7d3927dee7e468b5acec21694aab14c7316af/mathdot/research/spherical-hermite-radial-impostor), branch `review/spherical-hermite-radial-impostor`, commit 55e7d3927d, 2026-12-30

<a id="vector-one-fetch-normal-encoding"></a>
**One-fetch fused vertex position / normal code (research only).** Position and normal of moved ornament in one texture read. Prepared for the card, not run.  
*From its notes:* Real Forward+ hardware timing, rendered quality and actual GPU resident bytes HOLD. … Follows live shared-template vertex reconstruction, native displacement fixture, original exact vector geometry. … Chipped naive global Lambert six/six nearest-coordinate quantization max2.17° and 36 failed; even best 4×4 bounded tile initially failed once and costs too much. … No claims that gather would be faster or portable across all rendering backends.  
*Related:* [oblique-vector-vertex-reconstruction](#oblique-vector-vertex-reconstruction)  
*Where:* [`mathdot/research/vector-one-fetch-normal-encoding`](https://github.com/kasherdata/Mathdot/tree/4c9144bd22b09b16e35d25dcaa6d27b788218aff/mathdot/research/vector-one-fetch-normal-encoding), branch `review/vector-one-fetch-normal-encoding`, commit 4c9144bd22, 2026-12-30

<a id="virtual-microgeometry-directional-visibility"></a>
**Virtual microgeometry: directional hierarchy, conforming adaptive patches, exact local microtriangle visibility.** Fine relief from coarse patches refined where the view needs it, with an exact shape check. Marked by Dots as worth a real test.  
*From its notes:* This proposal independently applies directional residual support and local microtriangle reconstruction; does not copy implementation or claim feature equivalence. … meshoptimizer official, cluster LOD example: strong practical conventional meshlet simplification, border locks, cluster grouping, BVH and error, compression. … Dense512-grid scalar12bit ~197,762 bytes + base/scale/padding (vs raw 3×F32 positions1,582,092 bytes, explicit32-bit indices3,145,728 bytes; omit UV/normals).  
*Sources:* [advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_A](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf), [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [github.com/zeux/meshoptimizer/blob/master/demo/clusterlod.h](https://github.com/zeux/meshoptimizer/blob/master/demo/clusterlod.h), [research.nvidia.com/publication/2023-08_micro-mesh-construct](https://research.nvidia.com/publication/2023-08_micro-mesh-construction) and 2 more in the notes  
*Where:* [`mathdot/research/virtual-microgeometry-directional-visibility`](https://github.com/kasherdata/Mathdot/tree/115fcb9f12e68fa09c7ac8b2b9ea0a7f975eb097/mathdot/research/virtual-microgeometry-directional-visibility), branch `review/grumbus-virtual-microgeometry-directional-visibility`, commit 115fcb9f12, 2026-12-29

### Record (4)

<a id="authored-layered-scale-armor-fidelity"></a>
**Authored layered scale armor fidelity (research-only).** Scale armor: normal maps plus real outlines are enough in play; full scales only for hero shots.  
*From its notes:* This is a visible authoring tier, not a novel renderer, simulation, or universal recommendation. … Evidence: actual Blender 4.3.2 CPU Cycles, 10 native 320×320 renders, 48 samples, unfiltered finite-sample noise. … Original source fixture; no outside asset. … Dense geometry reduces the measured full image RMS vs baked bump 75.1% front and 79.4% grazing in these specific views.  
*Related:* [authored-layered-patina-flakes](materials.md#authored-layered-patina-flakes)  
*Where:* [`mathdot/research/authored-layered-scale-armor-fidelity`](https://github.com/kasherdata/Mathdot/tree/6990645b19d2ec94832f6ff2e4fccc111b7e49cb/mathdot/research/authored-layered-scale-armor-fidelity), branch `review/authored-layered-scale-armor-fidelity`, commit 6990645b19, 2026-12-30

<a id="authored-reentrant-ruin-fidelity"></a>
**Authored reentrant ruined masonry: visible microcut fidelity.** Ruined masonry with undercuts: real geometry shows what relief maps can't; how many triangles are enough.  
*From its notes:* No PC, engine, production/main or Cloud source changes. … This study is actual solid author geometry, not an exact-POM feature. … Dense real geometry reduces exact visible microcut pixel error 51–57% versus macro Boolean and also wins POM on the actual micro-cut pixels, while POM often wins on surrounding halo. … Actual guarded same-count 448k improves silhouette ~57.7%, depth ~19.2%, normal p95 ~65.4%, and full RGB ~14.7%, approaching 1.799M linear mesh on same source.  
*Related:* [authored-woven-yarn-microgeometry](#authored-woven-yarn-microgeometry)  
*Where:* [`mathdot/research/authored-reentrant-ruin-fidelity`](https://github.com/kasherdata/Mathdot/tree/c425af82290d3a676759c5c41987b3c5afb31fcc/mathdot/research/authored-reentrant-ruin-fidelity), branch `review/authored-reentrant-ruin-fidelity`, commit c425af8229, 2026-12-30

<a id="radial-impostor-highres-visual"></a>
**Re-rendered radial appearance detail at 128×128 per panel.** Bigger comparison pictures for star-shaped objects stored as one distance per direction.  
*From its notes:* Four real original CPU ray render sheets (not enlargements of prior 48² witness) of the same synthetic analytically authored shapes, centered radius residual encoding. … Each sheet 542×316 RGB PNG, entire panels 128² shading and matching camera-space normal visualization. … Matched texture payload: centered scalar R16 bilinear32 with one gutter = 13,872B; … Hermite RGBA16 16² with one gutter = 15,552B; prefiltered scalar R16 B-spline32 with two gutters = 15,552B.  
*Sources:* [arXiv 2602.20063](https://arxiv.org/abs/2602.20063)  
*Related:* [spherical-hermite-radial-impostor](#spherical-hermite-radial-impostor)  
*Where:* [`mathdot/research/radial-impostor-highres-visual`](https://github.com/kasherdata/Mathdot/tree/cbd95013a4d6f04c14449c09c087c1c608e0adb5/mathdot/research/radial-impostor-highres-visual), branch `review/radial-impostor-highres-visual`, commit cbd95013a4, 2026-12-30

<a id="rounded-edge-geometry"></a>
**Real rounded architecture and armor edges: quality-first geometry study.** Rounded edges on buildings and armor: really model small bevels and use ordinary detail levels. No renderer feature needed.  
*From its notes:* Recommendation: actual authored bevels, then ordinary native mesh LOD. … No runtime renderer feature needed for this visual win. … Read current ledger # and failed-results #; no repeat of flat relief exact POM or failed brushed metal switch. … Actual Blender8 reduces RGB RMS 96.3% versus hard geometry in this CPU model, while normal-only about 7.2%.  
*Sources:* [docs.blender.org/manual/en/4.5/modeling/modifiers/generate/b](https://docs.blender.org/manual/en/4.5/modeling/modifiers/generate/bevel.html), [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer)  
*Where:* [`mathdot/research/rounded-edge-geometry`](https://github.com/kasherdata/Mathdot/tree/c0db0d788d6b19e1ff2352f63ec11990e8dc8895/mathdot/research/rounded-edge-geometry), branch `review/grumbus-rounded-edge-geometry`, commit c0db0d788d, 2026-12-30

### Failed (9)

<a id="c-ring-simplification"></a>
**Simplifying round shapes: three ways at the same triangle count.** A curve-based method for simplifying columns and rings is about even with the quadric simplifier. Letting points move (meshopt_simplifyWithUpdate) is 10 to 50 % closer at the same count, but each level needs its own vertices.  
*From its notes:* Pictures traced on the processor; nothing timed on a graphics card. … Dots' way (review/nested-curve-lod-geomorph): keep every ring, drop every second or fourth sample along and around it. … Difference from the full model (RMS of the tone-mapped picture, lower is better; mean of four views, close / middle / distant): … With moved points, texture coordinates at triangle centers are off by at most 0.1 texel of a 2K texture for 95% of the triangles, at 39,320 triangles and more.  
*Where:* [`mathdot/checks/ring-simplification`](https://github.com/kasherdata/Mathdot/tree/01b0d18b8b97cf384297f989ec9958da71b41f24/mathdot/checks/ring-simplification), branch `review/claude-ring-simplification`, commit 01b0d18b8b, 2026-12-31

<a id="conforming-vector-chart-adaptive-lod"></a>
**Conforming adaptive vector-overhang triangulation (research only).** Adaptive triangles for overhanging displacement: saves nothing on ornate shapes, only on flat regions.  
*From its notes:* Broad triangle reduction HOLD; conditional exact planar-region allocation passes original localized synthetic author fixtures. … Original authored 129×129 chart from certified oblique vector displacement. … Original geometry consists of 16,641 parameter-grid vertices, 32,768 triangles, 0.44×0.38 m physical parameter rectangle, actual 3D vector overhangs. … Compare exact squared error to rational eps².  
*Sources:* [arXiv 2604.04026](https://arxiv.org/abs/2604.04026)  
*Where:* [`mathdot/research/conforming-vector-chart-adaptive-lod`](https://github.com/kasherdata/Mathdot/tree/1067c073c864b26255dd586d2cd944bf384cd2ad/mathdot/research/conforming-vector-chart-adaptive-lod), branch `review/conforming-vector-chart-adaptive-lod`, commit 1067c073c8, 2026-12-30

<a id="displacement-rtin-independent-challenge"></a>
**Independent challenge: certified bilinear displacement versus established right-triangulated adaptive terrain.** The new adaptive layout for height maps is no better than the known right-triangle terrain method; keep only the error bound.  
*From its notes:* Recommendation: HOLD the new quadtree center-fan layout; retain the independently confirmed continuous heightfield error certificate as an optional offline postcondition on existing adaptive mesh generation. … Parent residual theorem is correct: h minus the affine face is bilinear minus affine on a clipped cell. … Comparison.svg is 2× downsampled 32-gray visualization of equal-tolerance case; metrics use full 220×156 samples (not quantized image).  
*Sources:* [cognigraph.com/ROAM_homepage/](https://www.cognigraph.com/ROAM_homepage/), [github.com/mapbox/martini](https://github.com/mapbox/martini), [github.com/mapbox/delatin](https://github.com/mapbox/delatin)  
*Where:* [`mathdot/research/displacement-rtin-independent-challenge`](https://github.com/kasherdata/Mathdot/tree/e58f3a942ba88deacdf3c1eba3bf6867768e8d88/mathdot/research/displacement-rtin-independent-challenge), branch `review/displacement-rtin-independent-challenge`, commit e58f3a942b, 2026-12-29

<a id="engraved-inlay-projected-lod"></a>
**Original gold-inlaid steel: result.** Choosing detail for fine gold inlay by projected size alone fails exactly on the inlay.  
*From its notes:* Derivative/shading details modeled by original CPU ray tracer from own prior flaking research; same ordinary GGX and studio environment for all modes. … Strong heightfield marches 384 steps and bisects along the rays; no claim about native POM or exact GPU shading. … The actual normal map reduces front display error ~60%; geometry and microshadow contribute primarily depth/position and glint fidelity. … Both lower tiers compared with actual fine reference.  
*Sources:* [research.nvidia.com/labs/rtr/publication/hasselgren2021diffm](https://research.nvidia.com/labs/rtr/publication/hasselgren2021diffmodeling/), [research.nvidia.com/publication/2016-06_filtering-distributi](https://research.nvidia.com/publication/2016-06_filtering-distributions-normals-shading-antialiasing), [research.nvidia.com/publication/2024-05_filtering-after-shad](https://research.nvidia.com/publication/2024-05_filtering-after-shading-stochastic-texture-filtering)  
*Where:* [`mathdot/research/engraved-inlay-projected-lod`](https://github.com/kasherdata/Mathdot/tree/f5d45bbf8ce188b0870d365c34aa4b7eb0617bc1/mathdot/research/engraved-inlay-projected-lod), branch `review/engraved-inlay-projected-lod`, commit f5d45bbf8c, 2026-12-30

<a id="feature-aligned-inlay-triangulation"></a>
**Authored engraved inlay: feature-adaptive triangulation vs strong native simplifier.** Triangles along the edges of an inlay: the ordinary attribute-aware simplifier is much better at the same count.  
*From its notes:* Decision: HOLD the proposed curve/profile point-guided adaptive mesh. … Ordinary normal/UV/material-aware meshoptimizer is much stronger at the same actual triangle count. … Optional authoring tool candidate, not native renderer/GPU speed or universal LOD recommendation. … Geometry count reduction from519,396→65,138 and62,412 =87.46%/87.98% true authored triangle count (does not imply GPU FPS).  
*Where:* [`mathdot/research/feature-aligned-inlay-triangulation`](https://github.com/kasherdata/Mathdot/tree/ef89c88400b0ade046a673713895eac0d4675f88/mathdot/research/feature-aligned-inlay-triangulation), branch `review/feature-aligned-inlay-triangulation`, commit ef89c88400, 2026-12-30

<a id="fluted-panel-check"></a>
**Dot's 128-triangle fluted panel, checked.** Check of the 128-triangle fluted panel: true but trivial. The original had slices along the groove that nothing needed, and turning the grooves by half a degree breaks it. Leave it.  
*From its notes:* This looks at review/certified-directional-relief-micromesh (8,192 triangles rebuilt with 128). … The result is true, but Godot already does the same thing, on more shapes. … How special it is: turn the grooves by 0.5 degrees and the error is 2.7 mm and 10 degrees, whatever the budget. … certified-repeated-relief-dictionary: 38% less data, 19% more triangles than separate meshes.  
*Where:* [`mathdot/research/fluted-panel-check`](https://github.com/kasherdata/Mathdot/tree/e1e272cd28e01a0b89a6819003795d2c5d1659cd/mathdot/research/fluted-panel-check), branch `review/claude-cloud-fluted-panel`, commit e1e272cd28, 2026-12-30

<a id="frontier-exact-mesh-index"></a>
**Adaptive position-first exact mesh indexing (HOLD).** Finding equal vertices by position first: slower in bad cases.  
*From its notes:* No native engine implementation or speedup claim. … This standalone synthetic study compares two mathematically equivalent finite integer-tuple deduplicators, attempting to avoid hashing all attributes for vertices whose positions are unique. … The simple six-representative cap performs 2.69x the baseline proxy in late6; comparison-budget promotion reduces this to 1.18x but still loses. … Therefore the adaptive bound controls pathology without making the candidate universally faster.  
*Sources:* [github.com/openai/math/blob/main/preprints/The-extended-Riem](https://github.com/openai/math/blob/main/preprints/The-extended-Riemann-hypothesis-for-Dedekind-zeta-functions-December-11-2026/build/main.tex#L663-L723)  
*Related:* [ordered-skin-transform-cache](speed.md#ordered-skin-transform-cache), [csg-autosmooth-incidence](#csg-autosmooth-incidence)  
*Where:* [`mathdot/research/frontier-exact-mesh-index`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/frontier-exact-mesh-index), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="nested-curve-lod-geomorph"></a>
**Nested authored curve LOD transitions — result.** Smooth change between detail levels of ornament: a plain later switch at equal triangles looks better.  
*From its notes:* Actual matched 256px CPU transition observations … No claim of inventing progressive meshes. … It reduces entire-cycle error ~34.5% and peak transition motion ~48.5% vs morph in this test. … Work modeled per draw: geomorph needs only fine mesh while active, but extra parent position12 + parent raw normal12 per fine vertex =3,651,072 bytes uncompressed or explicit parent barycentric/index metadata (not implemented), plus six scalar lerps per vertex/dynamic state and normal at fragment.  
*Sources:* [hhoppe.com/proj/pm/](https://hhoppe.com/proj/pm/), [hhoppe.com/proj/vdrpm/](https://hhoppe.com/proj/vdrpm/), [docs.godotengine.org/en/stable/tutorials/3d/visibility_range](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html), [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer)  
*Related:* [certified-collapse-geomorph](#certified-collapse-geomorph)  
*Where:* [`mathdot/research/nested-curve-lod-geomorph`](https://github.com/kasherdata/Mathdot/tree/14165c76878121865c376124df4e3f4ae29f9fd8/mathdot/research/nested-curve-lod-geomorph), branch `review/nested-curve-lod-geomorph`, commit 14165c7687, 2026-12-30

<a id="openwork-layered-impostor"></a>
**Original openwork ornament: layered depth impostors vs authored curve mesh LOD.** Flat layered pictures of an openwork ornament: an ordinary mesh with 91 % fewer triangles keeps more.  
*From its notes:* HOLD the layered impostor as a general quality-at-scale strategy; retain the strong ordinary curve-aware mesh LOD. … The actual 56-component virtual bronze lattice ornament is attractive and its low mesh preserves visible fine openwork at a fraction of actual triangles. … 48² layers [20,467;20,467;13,880;13,880]. … Independent ordinary 44²×1 580,800 bytes, 3.04% smaller than low mesh model; independent 96/192² bilinear-after-shading and 44/192 depth-search ordinary controls.  
*Sources:* [advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_A](https://advances.realtimerendering.com/s2021/Karis_Nanite_SIGGRAPH_Advances_2021_final.pdf), [research.nvidia.com/publication/2022-12_quadstream-quad-base](https://research.nvidia.com/publication/2022-12_quadstream-quad-based-scene-streaming-architecture-novel-viewpoint-reconstruction), [research.nvidia.com/sites/default/files/pubs/2017-02_Real-Ti](https://research.nvidia.com/sites/default/files/pubs/2017-02_Real-Time-Global-Illumination/light-field-probes-final.pdf)  
*Related:* [openwork-curve-native-fixture](#openwork-curve-native-fixture)  
*Where:* [`mathdot/research/openwork-layered-impostor`](https://github.com/kasherdata/Mathdot/tree/295a66fa749bfff7218b93fe3d310ba1fcbbf251/mathdot/research/openwork-layered-impostor), branch `review/openwork-layered-impostor`, commit 295a66fa74, 2026-12-30

## Only for Godot

### Built (4)

<a id="gln-gram-shear-lod-normals"></a>
**GLₙ self-adjoint Gram transfer: sheared transform LOD and normal quality.** Sheared or unevenly scaled objects get wrong detail levels and normals. Built as correct_sheared_objects.  
*From its notes:* Strong source-based candidate, HOLD until native visible/precision tests. … This is likely correctness/fidelity under shear, not universal FPS win (some legitimately finer LODs and inverse normals cost more). … Gershgorin U_G=max_i(G_ii+Σ_{j≠i}/G_ij/), lower L_G=min_i(G_ii−Σoff). … Better 3×3 variance upper U_V=μ+sqrt((2/3)[Σ(G_ii−μ)²+2Σ_{ij} G_ij²]), μ=tr(G)/3.  
*Sources:* [github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/tree/9924a353b78b2920c20fdf585ae0e302d6206451), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/AutomorphicForms/GeneralLinear/NumberFields/HarmonicAnalysis/KunzeStein/SelfAdjointOperatorNorm.lean)  
*Where:* [`mathdot/research/gln-gram-shear-lod-normals`](https://github.com/kasherdata/Mathdot/tree/430016e07d2dce49a3a0d4332e9b0dc48468c5a6/mathdot/research/gln-gram-shear-lod-normals), branch `review/grumbus-gln-gram-shear-lod-normals`, commit 430016e07d, 2026-12-29

<a id="mesh-outline-index-assembly"></a>
**Mesh.create_outline mixed surface and index assembly (native evidence, review only).** Mesh.create_outline fails when a mesh mixes triangle and other surfaces. Repaired in Mathdot (always on).  
*From its notes:* Public create_outline creates an extruded reversed-winding mesh for inverted hull outlines; this review covers topology assembly, not its approximate normal displacement rule. … Finding A lines 605–617 skip every primitive except triangle lists, but initialize the accumulation only when original surface index i==0 (not first supported surface). … Normalization creates an intermediate temporary mesh only in this fixture, not a recommendation for the engine.  
*Where:* [`mathdot/research/mesh-outline-index-assembly`](https://github.com/kasherdata/Mathdot/tree/f8f426870a34ead79f572a7fa7f1737e41c953c5/mathdot/research/mesh-outline-index-assembly), branch `review/mesh-outline-index-assembly`, commit f8f426870a, 2026-12-29

<a id="occluder-primitive-topology"></a>
**Automatic occluder primitive topology mismatch (native reproduction; review only).** Automatic occluders read lines or strips as triangles. Repaired in Mathdot (always on).  
*From its notes:* Native synthetic fixture executed with official upstream Godot 4.8.stable.official.6b1d9928d, not a matched Mathdot binary. … Correctness of the generated geometry witnessed; no rendered false-cull frame measured. … Existing docs recommend excluding dynamic objects and other unsuitable occluders by layer. … This narrow source correction is ready for a later matched native implementation lane, not a merge or default recommendation from research alone.  
*Where:* [`mathdot/research/occluder-primitive-topology`](https://github.com/kasherdata/Mathdot/tree/808151c542605e5ba0f4c7933e3d05fa0a7bf017/mathdot/research/occluder-primitive-topology), branch `review/occluder-primitive-topology`, commit 808151c542, 2026-12-29

<a id="tube-trail-taper-normals"></a>
**TubeTrailMesh tapered rest normals and discrete profile alternatives.** Trail tubes that get thinner had normals as if they were straight. Built with the primitive normals switch.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d native procedural TubeTrailMesh/CylinderMesh arrays and native ArrayMesh candidate normal roundtrips. … No matched Mathdot executable, actual GPU trail rendering, animation/deformation, skinning result, lit image, PC, or production edits. … This largely rules out intentional approximation or native packing as explanation for the large taper error. … This metric excludes azimuthal triangulation error, focuses longitudinal slope.  
*Where:* [`mathdot/research/tube-trail-taper-normals`](https://github.com/kasherdata/Mathdot/tree/d08b9f0faf229d8e7129bea3f66a42a350d84602/mathdot/research/tube-trail-taper-normals), branch `review/tube-trail-taper-normals`, commit d08b9f0faf, 2026-12-29

### On a branch (1)

<a id="native-inlay-local-repair-fixture"></a>
**Native author/import acceptance fixture: repaired engraved inlay.** The repaired engraved inlay survives saving and loading in Godot without compression; compression changes some values.  
*From its notes:* Decision: actual standalone Godot authoring/resource acceptance PASS for exact uncompressed repaired meshes (both original and heldout motif). … Compressed attributes retain valid projected disk and shared fine/repaired border in the two cases but change authored positions, so strict source-exact chart contract REFUSES compression. … Uncompressed repaired triangle count −87.46%/−87.98%, actual native mesh .res disk bytes −90.34%/−90.74% (index packing contributes).  
*Where:* [`mathdot/research/native-inlay-local-repair-fixture`](https://github.com/kasherdata/Mathdot/tree/d547f224d4c3bab0b899b9e85c7ba8551b776b1d/mathdot/research/native-inlay-local-repair-fixture), branch `review/native-inlay-local-repair-fixture`, commit d547f224d4, 2026-12-30

### Works on paper (12)

<a id="csg-autosmooth-incidence"></a>
**Exact-position incidence for CSG autosmooth (review only).** Smooth CSG normals by finding equal corners first: 99.8 % fewer comparisons, 27 to 129 ms down to about 1 ms.  
*From its notes:* 647–700 initialize face normals then compare every corner against every later face at angle 0.1 degrees; angle test before vertex equality (strict cosine), exact position equality; normalize each corner after all contributions. … This is an editor/CSG mesh rebuild authoring CPU candidate only. … Do not use this for non-autosmooth path; =0.1 threshold stays untouched. … No default merge recommendation before this.  
*Related:* [frontier-exact-mesh-index](#frontier-exact-mesh-index)  
*Where:* [`mathdot/research/csg-autosmooth-incidence`](https://github.com/kasherdata/Mathdot/tree/065970f90abc4573e7e2be58a185bf15761b5f0e/mathdot/research/csg-autosmooth-incidence), branch `review/csg-autosmooth-incidence`, commit 065970f90a, 2026-12-29

<a id="gln-bilinear-relief-crossing"></a>
**Bilinear relief first intersection, self-shadow and texture-footprint gradients.** Exact relief hit and shadow, and a fault: parallax shifts the second UV set even at height zero.  
*From its notes:* Review-only two independent changes: (A) narrow UV2 no-effect invariant bug should be verified and corrected independently; … (B) exact fixed-mip bilinear relief intersection/visibility optional quality candidate, with substantial synthetic gains and explicit additional cost. … E=2e−6 heuristic not certified all shader operations, no real bound on global F32 DDA/seam/format or FMA; real implementation needs outward interval/error budget and fallback.  
*Sources:* [developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/cha](https://developer.nvidia.com/gpugems/gpugems3/part-iii-rendering/chapter-18-relaxed-cone-stepping-relief-mapping), [pure.mpg.de/rest/items/item_1325622_5/component/file_3590464](https://pure.mpg.de/rest/items/item_1325622_5/component/file_3590464/content)  
*Where:* [`mathdot/research/gln-bilinear-relief-crossing`](https://github.com/kasherdata/Mathdot/tree/f5cc5a439b580bc40fad38c2a4004cce6a9665e3/mathdot/research/gln-bilinear-relief-crossing), branch `review/gln-bilinear-relief-crossing`, commit f5cc5a439b, 2026-12-29

<a id="hemisphere-hard-rim-normal-split"></a>
**SphereMesh hemisphere hard-rim normal split.** Godot's half sphere shares normals between dome and flat cap, so the rim is shaded wrongly; split them.  
*From its notes:* Actual official Godot 4.8.stable.official.6b1d9928d native procedural mesh arrays plus native ArrayMesh roundtrip of a narrow candidate on synthetic geometry. … The hemispherical part curves down to a planar closure disc. … 72 hemispheres (rings1,2,3,4,5,6,7,8,15,16,31,32 × radial8,24 × heights .25,1,3 at radius1), 18 full-ellipsoid controls and 2 tapered-cylinder controls. … 24 native base/candidate pairs (rings1,2,15,16 × radial8,24 × heights .25,1,3), UV2 enabled in both.  
*Where:* [`mathdot/research/hemisphere-hard-rim-normal-split`](https://github.com/kasherdata/Mathdot/tree/ba59bab0fbceaaf7d36887cd49b689729c7850fd/mathdot/research/hemisphere-hard-rim-normal-split), branch `review/hemisphere-hard-rim-normal-split`, commit ba59bab0fb, 2026-12-29

<a id="native-lod-deform-seam-qa"></a>
**Native LOD seam aliasing across distinct skin and morph correspondence.** Detail levels can join parts that touch at rest but move apart with bones or blend shapes, and stretch bridges between them.  
*From its notes:* Actual official Godot4.8.stable.6b1d9928d native ImporterMesh.generate_lods on cloud CPU headless. … Matched actual Mathdot native binary still required. … Original mesh triangles all remain flat within each intentionally distinct patch. … Chosen collision pose:245 bridges across2268 LOD triangles, max independent posed z bridge .2m, max area stretch13.37×; original rest-area error up to .00765m² (13.28% of .0576m²), because representative originally has different rest position.  
*Where:* [`mathdot/research/native-lod-deform-seam-qa`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/native-lod-deform-seam-qa), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="oblique-displacement-native-fixture"></a>
**Oblique vector displacement native fixture (review only).** Test project for ornament with overhangs stored as height plus sideways shift.  
*From its notes:* Companion to certified oblique vector displacement. … This is an isolated synthetic asset comparison, not an engine patch and not GPU-runtime decoding. … Two deterministic original 0.44×0.38m raised ornament panels, 16,641 vertices / 32,768 triangles, generated with known vector displacement and genuine overhangs. … The global director has 12-bit height with 0/4-bit tangential residual, and 9×2 binary32 polynomial coefficients.  
*Related:* [certified-oblique-vector-displacement](#certified-oblique-vector-displacement)  
*Where:* [`mathdot/research/oblique-displacement-native-fixture`](https://github.com/kasherdata/Mathdot/tree/bbc380c5510e4ad9b1e063a07dce19ad22f4563d/mathdot/research/oblique-displacement-native-fixture), branch `review/oblique-displacement-native-fixture`, commit bbc380c551, 2026-12-30

<a id="prism-lightmap-metric-atlas"></a>
**PrismMesh UV2 intrinsic metric / equal-budget fixed-layout atlas.** Godot's prism gets uneven lightmap space when its tip is shifted; a layout with equal density.  
*From its notes:* Exact layout reaches requested metric but only ≤ xatlas hint area in12/60, median1.387× xatlas area, worst4.138×. … Example w4,h.25,d1,L=.5, subdiv0 native hint29×13 (377 texels), worst .59305px/m, front anisotropy68.45, slant ~.5972px/m; exact29×32 (928), 5 px/m; same budget18×20 (360), 2.78267px/m isotropic, xatlas30×26 (780), ~5–20 px/m. … For extreme allowed L=2 same original29×13, worst .1503 vs max160.15, exact49×72 and same-budget16×23 with1.3065 px/m.  
*Where:* [`mathdot/research/prism-lightmap-metric-atlas`](https://github.com/kasherdata/Mathdot/tree/999d8ac804d13acdfac3ddbeea984a273654d93f/mathdot/research/prism-lightmap-metric-atlas), branch `review/prism-lightmap-metric-atlas`, commit 999d8ac804, 2026-12-29

<a id="signed-seam-compression-selector"></a>
**Signed-graph selection of seam-safe mesh compression.** Choose which mesh parts may be compressed without gaps opening at shared borders.  
*From its notes:* Cloud actual native CPU packing witness and finite exact optimization. … Scope explicitly authored shared position correspondences, independent per-surface compression choices, and per-vertex distortion cap. … At .00006 retained 91.62% of maximum possible vertex-byte savings (29.14% more savings than greedy; ~30.54% raw position bytes), versus all-compressed unsafe in15/32; no compression possible at ≤.00002 under actual selected constraints.  
*Sources:* [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Combinatorics/SignedGraph/Switching.lean#L945-L947), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Combinatorics/SignedGraph/Switching.lean#L971-L975), [github.com/google-deepmind/formal-papers/blob/829bf655c57354](https://github.com/google-deepmind/formal-papers/blob/829bf655c57354b315b04986a4be2a6d4e7388a4/PaperLib/Optimization/IntegerProgramming/BipartiteMatchingLP.lean#L867)  
*Related:* [static-position-seam-lattice](#static-position-seam-lattice)  
*Where:* [`mathdot/research/signed-seam-compression-selector`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/signed-seam-compression-selector), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="smooth-normal-sector-invariance"></a>
**Smooth-normal tessellation invariance and strictly planar sector-aware Max.** Smooth normals should not depend on how a flat side is cut into triangles; Godot's do.  
*From its notes:* Actual official upstream Godot 4.8.stable.official.6b1d9928d SurfaceTool.generate_normals() array receipt; official upstream is equal face-weighted, not current Mathdot Max. … No matched Mathdot binary or lit frames, GPU, PC, asset changes, production source edits, or general default recommendation. … O=0,A=(s,0,0),B=(0,s,0),C=(0,s cosφ,s sinφ), φ=60/90/120°. … Native 216 wedge cases (3 angles×3 scales .1,1,10×6 t including original0×indexed/unindexed×common/separate smooth groups).  
*Sources:* [doi 10.1080/10867651.1998.10487487](https://doi.org/10.1080/10867651.1998.10487487), [escholarship.org/uc/item/7657d8h3](https://escholarship.org/uc/item/7657d8h3)  
*Related:* [proof-endpoint-projector-purification](math.md#proof-endpoint-projector-purification)  
*Where:* [`mathdot/research/smooth-normal-sector-invariance`](https://github.com/kasherdata/Mathdot/tree/85b3e56bd689185e8cdcaa91e2b63fd564071638/mathdot/research/smooth-normal-sector-invariance), branch `review/smooth-normal-sector-invariance`, commit 85b3e56bd6, 2026-12-29

<a id="static-frame-conditioning-and-quantization"></a>
**Static ArrayMesh frame conditioning and recent quaternion quantization review (HOLD production).** Packing of normals and tangents loses accuracy for some directions; compares formats.  
*From its notes:* Actual native upstream mesh packing reproduction; current Mathdot source modeled separately. … Distinct from earlier Mathdot OBJ-specific importer research, which identified the same permutation eigenline and standard least-aligned fallback. … 503–526 axis oct16×2 and signed angle UNORM16 with positions; … Conditional .02° receipt model repaired156/1944 targeted including high-error half-turn inputs and 1/24,000 uniform; all post-model errors normal/tangent≤.02°.  
*Sources:* [arXiv 2610.22052](https://arxiv.org/abs/2610.22052), [github.com/constantterm/gln](https://github.com/constantterm/gln), [jcgt.org/published/0006/01/01/](https://jcgt.org/published/0006/01/01/), [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/ForMathlib/LinearAlgebra/UnitaryFactors/Gram.lean) and 1 more in the notes  
*Related:* [octahedral-frame-rounding](#octahedral-frame-rounding)  
*Where:* [`mathdot/research/static-frame-conditioning-and-quantization`](https://github.com/kasherdata/Mathdot/tree/f5b38605a401a3e8aa6ab1a8731ccad791a92567/mathdot/research/static-frame-conditioning-and-quantization), branch `review/static-frame-conditioning-and-quantization`, commit f5b38605a4, 2026-12-29

<a id="static-position-seam-lattice"></a>
**Static compressed-position seam receipt and integer-lattice alternatives (HOLD production).** Compressed meshes can open tiny gaps where two parts meet; a shared grid closes them.  
*From its notes:* Actual cloud upstream Godot 4.8 packed-position reproduction plus current Mathdot source and public raw glTF numerical model. … Distinct from UV quantization, tangent frames, LOD deformation seams and triangle raycast cracks. … Require all seam vertices align and full triangles remain proper: no collapse/source-relative cross reversal, max relative area distortion≤5%, max displacement≤sqrt(3)×budget. … Isolated small component may be worth cost; actual GPU/VRAM unmeasured.  
*Sources:* [github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae](https://github.com/constantterm/gln/blob/9924a353b78b2920c20fdf585ae0e302d6206451/GaussianModel/Foundations/PlanarCrossing/Surface/FillingIncidence.lean), [github.com/KhronosGroup/glTF-Sample-Assets/blob/main/LICENSE](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/LICENSES/LicenseRef-3DRT-Testing.txt)  
*Related:* [signed-seam-compression-selector](#signed-seam-compression-selector)  
*Where:* [`mathdot/research/static-position-seam-lattice`](https://github.com/kasherdata/Mathdot/tree/678a0c0ab81256d52d10957a8c055192213c7cdb/mathdot/research/static-position-seam-lattice), branch `review/static-position-seam-lattice`, commit 678a0c0ab8, 2026-12-29

<a id="surfacetool-max-normal-scale-qa"></a>
**SurfaceTool Max-normal scale invariance, actual native baseline and selective widened QA.** SurfaceTool makes wrong or empty normals for extremely small or large meshes.  
*From its notes:* Read-only offline QA is available; the C++ guard is isolated experimental arithmetic, not a merge-ready engine patch. … scene/resources/surface_tool.cpp #, 1161–1219, deindex, clockwise Plane normal, per-corner Max weighted contribution, per-group normalization/reindex; … 152–164 exact position+smooth group hashing and equality; … Median-run ratios ordinary .87–1.06×, sparse fallback1.06–1.25×, all extreme1.71–1.88×, opposed-control1.09–1.30×, high-valence1.23–1.60×.  
*Sources:* [doi 10.1080/10867651.1999.10487501](https://doi.org/10.1080/10867651.1999.10487501), [escholarship.org/content/qt7657d8h3/qt7657d8h3_noSplash_1f8e](https://escholarship.org/content/qt7657d8h3/qt7657d8h3_noSplash_1f8e5eed00bb81a8c89ec419fdc75355.pdf)  
*Related:* [obj-normal-dummy-tangent-qa](tools.md#obj-normal-dummy-tangent-qa)  
*Where:* [`mathdot/research/surfacetool-max-normal-scale-qa`](https://github.com/kasherdata/Mathdot/tree/4c31b20833b62d44bf4229f33135c1d2d6ee414a/mathdot/research/surfacetool-max-normal-scale-qa), branch `mathdot-4.8`, commit 4c31b20833, 2026-12-31

<a id="textmesh-fallback-uv-bounds"></a>
**TextMesh missing-glyph fallback UV bounds.** TextMesh: missing characters get texture coordinates outside their strip.  
*From its notes:* Actual official headless Godot 4.8.stable.official.6b1d9928d default engine fallback font explicitly assigned, actual TextServer glyph receipt, native TextMesh arrays, and native ArrayMesh UV-normalization candidate. … No actual rendered text/material frame, GPU, matched Mathdot executable, PC, font asset redistribution or production edits. … Mixed nondegenerate all20 fail while known font controls pass. … Aggregate separates 32 nondegenerate failing cases.  
*Where:* [`mathdot/research/textmesh-fallback-uv-bounds`](https://github.com/kasherdata/Mathdot/tree/3d63362913bb45476347e16d085f2f52fbe9d28f/mathdot/research/textmesh-fallback-uv-bounds), branch `review/textmesh-fallback-uv-bounds`, commit 3d63362913, 2026-12-29

### Record (2)

<a id="native-multichart-column-fixture"></a>
**Native multichart column fixture.** Files of the engraved column test; no write-up. That line was stopped.  
*Related:* [multichart-column-relief-repair](#multichart-column-relief-repair)  
*Where:* [`mathdot/research/native-multichart-column-fixture`](https://github.com/kasherdata/Mathdot/tree/a0bd543991b9c9a5c29f4603b6a6888fdbc1f9e7/mathdot/research/native-multichart-column-fixture), branch `review/native-multichart-column-fixture`, commit a0bd543991, 2026-12-30

<a id="openwork-curve-native-fixture"></a>
**Openwork curve native fixture.** Files of the openwork ornament test; only a license note.  
*From its notes:* Meshoptimizer dependency version header 1.3, Arseny Kapoulkine and contributors, MIT (see meshopt/LICENSE.md). … Exact reused public source files from prior independently downloaded Mathdot research dependency; … Dependency is only isolated conventional simplifier baseline, not engine modification.  
*Sources:* [github.com/zeux/meshoptimizer](https://github.com/zeux/meshoptimizer), [docs.godotengine.org/en/stable/classes/class_arraymesh.html](https://docs.godotengine.org/en/stable/classes/class_arraymesh.html), [docs.godotengine.org/en/stable/classes/class_importermesh.ht](https://docs.godotengine.org/en/stable/classes/class_importermesh.html), [docs.godotengine.org/en/stable/classes/class_renderingserver](https://docs.godotengine.org/en/stable/classes/class_renderingserver.html) and 1 more in the notes  
*Related:* [openwork-layered-impostor](#openwork-layered-impostor)  
*Where:* [`mathdot/research/openwork-curve-native-fixture`](https://github.com/kasherdata/Mathdot/tree/17a9d5bb6180902e3fa015c3736674d39d06890c/mathdot/research/openwork-curve-native-fixture), branch `review/openwork-curve-native-fixture`, commit 17a9d5bb61, 2026-12-30
