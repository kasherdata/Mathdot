# Correlated finite-aperture lens visibility, disk/iris moments and targeted bokeh shading

**Disposition: optional research specialist; general live DOF integration HOLD.** Deterministic CPU F64 synthetic camera, no GPU, no engine changes or default edits. This is optical lens-area integration at a **fixed film/pixel center**, not full 4D film×lens AA, shutter-time motion blur, real skin/hair translucency, lens diffraction/aberration or a general new engine blur.

## Actual Mathdot path and prior art

Base 80acbce3de5f80060be41e9946275293a84d410a, verified identical source blobs:
- `servers/rendering/renderer_rd/effects/bokeh_dof.cpp`: b7b78701c810fd91cdba60b9e1cd0de64d359967
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof.glsl`: 48c1b0a3f6438393aecb55214937bce28da0362f
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof_raster.glsl`: 1bc5419b46a8c5e499fe020771eff6d2f3b081ee
- `servers/rendering/renderer_rd/shaders/effects/bokeh_dof_inc.glsl`: 4a2b0edc1824e7fd0d172d8e78f2bb1f495182ed
- `servers/rendering/renderer_rd/renderer_scene_render_rd.cpp`: 3fad0b7a1bf122460e142e69f09381dd95ea747c

Actual Forward+ DOF uses screen color and one source depth: bokeh_dof.glsl:32–65 depth/physical or artistic signed near/far CoC; :126–135 encodes blur size in color alpha; :72–111 box/hex weighted directional kernel; :180–209 circular golden-angle gather with cross-depth clamping/accumulation; :212–228 composites. bokeh_dof.cpp:249–288 selects circular compute path/quality/half size; renderer_scene_render_rd.cpp:496–513 postprocessing. Raster variant similar. These are existing fast approximations, not complete finite-aperture visibility information. No change to the prior far-only zero-tail DOF optimization or Cloud Claude final-picture paths. 

Primary public references: [Area ReSTIR, Zhang et al. 2024](https://research.nvidia.com/publication/2024-07_area-restir-resampling-real-time-defocus-and-antialiasing) (full 4D film and lens ray-space reservoir reuse, much broader than this), [Reservoir Splatting, 2025](https://research.nvidia.com/labs/rtr/publication/liu2025splatting/) (temporal path resampling and motion blur), [GPU Gems 3 Practical Post-Process Depth of Field](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-28-practical-post-process-depth-field), [Depth of Field: A Survey of Techniques](https://developer.nvidia.com/gpugems/gpugems/part-iv-image-processing/chapter-23-depth-field-survey-techniques) (distributed rays, convolution, multiple layers, occlusion), [Stanford focal stack compositing](https://graphics.stanford.edu/papers/focalstack/) and [Levoy camera optics](https://graphics.stanford.edu/courses/cs178/lectures/optics1-08apr14.pdf). Strong actual real-time stochastic/temporal lens algorithms exist; no claim to reproduce or outperform Area ReSTIR (not implemented). Independent candidate is a narrow mathematically exact aperture-plane visibility partition plus bounded material sampling, not copyrighted engine code.

## 1. Exact lens-plane inequalities (including slanted geometry)

For thin lens at z=0, normalized aperture point a=(a_x,a_y), physical aperture point A=(R a_x,R a_y,0), focus point Q=(q_x,q_y,z_f), positive ray parameter t:
P(t)=A+t(Q−A). Let an opaque planar convex polygon have affine signed plane distance d(X) and inward affine polygon edge functions b_i(X)≥0 (for a triangle, ordinary affine barycentrics also suffice). d_A(a) is affine, d_Q constant.

    N(a) = −d_A(a)
    D(a) = d_Q−d_A(a)=N(a)+d_Q
    t=N/D
    P=(d_Q A−d_A Q)/(d_Q−d_A).

At the intersection, affine edge function

    b_i(P) = [d_Q b_i(A)−d_A b_i(Q)] / D(a).

Numerator is affine in a, despite perspective projection. Split by denominator sign s=±1; retain sD>0, sN>0, and all s*(d_Q b_i(A)−d_A b_i(Q))≥0. Each branch is a convex intersection of lens-plane halfspaces. This avoids projecting vertices through a singularity at the focus plane; handles triangles with depths on both sides of z_f. If Q exactly lies on polygon plane, rays hit Q at t=1 (if inside polygon), except measure-zero coplanar rays; if outside no such intersection. Near-zero uncertain d_Q/D, degenerate vertices, nonplanar/nonconvex polygons require robust detection/triangulation or refuse; code uses F64 tolerances, not certified machine predicates. Do not accept an epsilon as proof of exact focus coincidence.

For two retained sign-normalized branches N_i',D_i'=N_i'+c_i (both positive denominators), compare depth:

    N_i'D_j'−N_j'D_i'=N_i'c_j−N_j'c_i.

Quadratic cancels; nearer depth comparison is **affine** in aperture coordinates. Overlay current convex visible lens cells with incoming hit polygon, split overlap by affine depth comparison, assign nearest; nonoverlap remains old. Exact ties require independently specified physically meaningful/material ordering, otherwise hold. Same coplanar material fan triangles may share boundary. This yields exact geometric visibility for **supplied complete opaque geometry** and uniform lens; does not infer hidden polygons from visible samples.

Coalescing: for explicitly authored convex coplanar polygon with same continuous material, use all inward edge functions directly instead of each triangulated fan. Verify coplanarity/convexity and material identity first; no inferred mesh simplification. Conservative candidate screen bbox expansion uses maximum F R |1/z−1/z_f| over vertices (positive z range); finite aperture point can only move projected point within that amount. Need actual scene culling completeness (e.g. conservative tile frustum/BVH), clipping, near/far/camera and viewport/offscreen data; no whole-screen all-triangle brute-force claim.

## 2. Disk and iris area, centroid and covariance

Regular n-blade convex aperture: clip base polygon, shoelace area/moments. Circular aperture: clip square first, then exact disk intersection moments via oriented edges. For edge split at circle intersections, inside segment contributes triangle (origin,p,q), outside contributes sector along unit circle. Signed sum yields area A and raw Mx,My,Mxx,Myy,Mxy of clipped polygon∩disk, including arcs. Unit sector sweep θ from normalized p to q:
A=θ/2, Mx=(q_y−p_y)/3, My=(p_x−q_x)/3,
Mxx=θ/8+(q_x q_y−p_x p_y)/8, Myy=θ/8−same, Mxy=(q_y²−p_y²)/8.
Triangle standard barycentric polynomial moments. Convex cell∩disk centroid is inside visible cell mathematically. If cell area tiny or numerical centroid fails actual independent ray identity, refuse or find actual valid samples; don't blindly shade a hidden point. Final code prechecks actual independent triangle ray material IDs. Finite precision remains unverified.

Clean reproducible geometry rerun 900 scenes (300 per disk/6/9-blade aperture), 90,000 independent Möller–Trumbore sample rays: zero ID mismatches, zero centroid IDs wrong, max area/first/second moment mass residual 1.34e−15; 1,740 triangles crossed focus plane. Full disk area π, second moments π/4; half disk area π/2, first moment 2/3, validated. Preliminary larger 1,650/264,000 random suite had also passed, but ephemeral runtime was replaced; only the smaller clean rerun is archived/reproducible here.

Near-tangent cap negative: for x≥h, 0≤h<1, s=sqrt((1−h)(1+h)), θ=atan2(s,h), area θ−h s. For small θ use series (2/3)θ³−(2/15)θ⁵+(4/315)θ⁷−(2/2835)θ⁹+… instead of subtracting nearly equal terms. First x moment 2s³/3. At h=1−2^-32, general edge-sector subtraction has ~1.9% relative area error (cap~6.7e−15), eventually loses cap entirely at ~1.3e−17. Stable cap formula tested as separate specialist, not general robust circle clipping proof. Real implementation needs robust predicates and *outward omitted area error × valid HDR radiance range* guard; tiny bright bokeh source cannot silently be dropped. Actual code drops extremely small cells; scene area mass residual recorded, no formal guarantee for arbitrary geometry or FP32.

## 3. Lens visibility and actual shade evaluations are distinct

Constant authored material inside known plane/region: each material class visible lens area V_i exactly from correlated partition. Query one actual visible lens ray per class at valid cell centroid; multiply its observed shade by V_i/A. If group count exceeds ray budget, estimate unknown remaining area with independent broad [0,5] radiance cap (synthetic), width=5*remaining area/A. Strict width<=.03 may admit midpoint (bounded uncertainty, not guessed exact missing shade), otherwise fallback to standard equal-budget lens sampling before any shade. All grouped geometry actually supplied; no reference color read by estimator.

Strong conceptual layer comparator: even if every hidden plane layer has exact aperture occupancy α_i and constant shade available, ordinary independent-alpha compositing uses product of independent transmittances. The events share the same aperture coordinate, thus correlated; foreground silhouettes/occluding bands and slanted depth order can be wrong. Exact partition computes union/nearest visibility joint, not independent products.

Actual synthetic image model 48×36 film, two translated frames per scene, total17,280 pixel-times. Opaque silhouette/material polygons, high-HDR far emitters (bright far highlights with small physical aperture image), focused face-like elliptical region and opaque narrow hair-like strips. No actual character art/texture/alpha strands. Test uniform disk, six and nine blade apertures. F=48 screen scale, z_f=4, radius modeled .62–.85 scene units; source CoC computed consistently. Pinhole nearest image, source circular blur *model* with 16/32 nominal golden-disk gathers of signed CoC/near/far clamping (not native exact dispatch/half-res), full source-pixel disk scatter as front-to-back layer-normalized compositing (actual 420–664 input samples/pixel, much more than equal lens rays), exact complete-layer independent alpha. Gather/scatter circular even for polygon iris controls, aperture shape difference noted, so strong equal-shape comparator is actual finite-lens quasi-MC with same disk/blade aperture. Quasi disk Vogel, polygon sector-stratified radial radical inverse, not actual Area ReSTIR or learned system. Tone mapped metric v/(1+v) and two-frame error variation also reported.

Clean tie-free constant HDR image results, linear RMS:
| scene | gather32 | full scatter | complete-layer independent alpha | actual lens MC16 | analytic16 / mean actual shade queries |
|---|---:|---:|---:|---:|---:|
| portrait | .07979 | .06764 | .00689 | .03181 | ~0 / 2.58 |
| hair-like | .09738 | .09175 | .00761 | .03388 | ~0 / 4.14 |
| slanted hex | .05453 | .04794 | .04644 | .02478 | ~0 / 2.91 |
| highlight 9-blade | .08072 | .08012 | .00877 | .03800 | ~0 / 3.50 |
| dense | .09163 | .09016 | .01240 | .03462 | ~0 / 5.25 |

Analytic16 all 3,456 per scene accepted, zero radiance-bound violations; constant class exact by area integration and actual observed shade. Dense analytic8 held251 pixels, fallback MC8, hybrid .02102 vs MC8 .05871; others accepted all. Motion-error variation for hair MC16 .04328 versus exact constant analytic ~0; highlight MC16 .03065 vs ~0. This is a geometry oracle + trivial authored constant shading; not comparable GPU cost. Whole area residual max8.7e−12 in hair (others ~1e−15); missing area due tiny-cell tolerance not certified, actual fixture radiance cap5 makes this observed residual negligible but outward machine guarantee needed.

Coalesced convex polygon versus triangle fan audit74 pixels/scene (370): zero centroid mismatches, area/first/second moment diff<=2.7e−15 and color<=5.6e−16. Mean clip count triangle -> polygon: portrait823->179, hair3477->777, slanted762->203, highlight978->200, dense6604->1626 (~4–5× fewer). Full coalesced mean clips/pixel in table scene over all pixels145/547/161/296/1109; candidates3.4–6.5; huge potential total cost in dense scene, despite fewer shade queries. Not actual GPU cycles. 

Preliminary discarded image/smooth suite had one bright far patch exactly coplanar with backing plane, different colors, producing inconsistent floating ray tie vs later polygon order. It was caught by actual ray check, not ignored; corrected background behind every emitter (z13) and distinct overlapping strip depths. Do not use preliminary lost image numbers as evidence; all table numbers are the archived tie-free rerun.

## 4. Information-theoretic hidden bright bokeh negative

Two supplied 48×36 scenes: identical opaque narrow near foreground, hidden bright far patch exists only in one scene. All1,728 pinhole color and depth pixels **identical**; finite disk lens integral differs at132 pixels, max .512 linear HDR, RMS .08321. Thus no pinhole screen-space color/depth-only postprocessor can recover all correct bokeh from this information. Full geometry/authorized layers or actual aperture rays required. If independently known missing candidate footprint exists, bound possible color change by (radiance range)*missing lens union area/A; broad cap5 held all test pixels, width .03 eligible1,612/1,728, refuses remaining116. No candidate completeness/bounds => HOLD, never invent hidden scene. Missing-layer test not a claim ordinary game passes contain these data. Layered source textures must preserve actual disocclusion/visibility and material; storing multiple depth/color layers costs bandwidth (per layer full 4K R32 depth ~33.2MB, RGBA16F color ~66.4MB before IDs etc). Complete geometry may be cheaper for authored sparse foreground; real measurement required.

## 5. Nonconstant smooth, actual material point shading and targeted quadrature

For each visible region union of one continuous co-planar material, compute weighted aperture moments, c=mean of lens a. If current independent ray at c proves same visible material, one shade at centroid; disconnected regions may hide centroid. Otherwise positive convex combination of actual visible cell centroids reproducing c, ≤3 nodes by planar Carathéodory (search pairs/triples, require nonnegative weights/mean residual). Precheck selected actual ray IDs, if no valid combination hold. No direct sampling of hidden centroid. Under independently bounded smooth scalar lens irradiance Hessian H, mean error of positive centroid rule:

    E <= H/2 [E_region ||a−c||² + Σ_j w_j||a_j−c||²].

Taylor around c, first moment cancels. For affine function in lens a, exact; actual affine world point on frontoparallel plane maps affinely, so exact physically consistent matte diagnostic. Slanted plane world point is rational in aperture; use same plane branch N,D above. For material phase u=k·P, numerator F=d_Q k·A+N k·Q (sign normalize consistently), denominator D affine. ∇u=(∇F D−F∇D)/D². Vector numerator affine; norm bounded by max of region hull vertices, denominator min over vertices positive. H_u≤2||∇D||G_u/D_min where G_u valid gradient bound. For f=L+A sin(u), H_f≤|A|(G_u²+H_u); for affine phase f=L+A u, H_f≤|A|H_u. Use actual synthetic world hit coordinates, no oracle shade function values in estimator except actual ray queries. Real material shader may depend on direction, microfacet reflections, shadows, volumetric transport, varying normal/opacity and high-frequency texture discontinuities; derivative assumptions generally fail. Hold, use stochastic real lens rays or normal renderer.

Prior to shading, split highest weighted uncertainty region along lens x/y through centroid, recompute clipped moments and valid positive nodes; choose largest error reduction per extra node, stop at budget. Plan geometry/ray visibility checks separately counted; all actual shades only at final valid visible nodes. If initial group costs exceed budget, uncertain material, no nodes, or final error>.03, fallback equal-ray-budget MC before shading. The F64 diagnostic evaluates q even on some bound-refused candidates before reporting the hybrid; reported 'live' is the prospective preflight shade count (accepted nodes or fallback N), not all extra diagnostic CPU evaluations. At 16 all smooth/affine cases accept, so actual final node counts match. Production must choose fallback from the plan before shading and count any later failed-ray fallback work. For arbitrary view-dependent material, adaptive/stratified true ray sampling using exact area class probabilities may still improve variance (e.g. minimum 1/group, allocate remaining ∝area×bounded σ), not evaluated in archived version, do not claim.

Separate 384 selected pixel tests (48 per four scenes × affine/smooth), actual positive material shade. Affine frontoparallel truth from exact region moments; slanted and smooth use high-budget128-node bound reference, requested .0005 and recorded reference error interval (max<=.0005, mean .00028–.00042 smooth). Independent8192-ray quasi reference on4 pixels per family sanity check (not a proof of full reference accuracy). Candidate error violation checked against sum of candidate+reference bound; zero accepted violations. 
| scene / smooth | lens MC16 RMS to reference midpoint | hybrid lens quadrature | mean actual shades (cap16) | accepts |
|---|---:|---:|---:|---:|
| portrait | .03930 | .000185 | 9.27 | 48/48 |
| hair-like opaque | .03614 | .000270 | 11.10 | 48/48 |
| slanted | .02309 | .000111 | 8.75 | 48/48 |
| dense | .03861 | .000189 | 10.92 | 48/48 |

Reported errors below reference interval size are **midpoint metrics**, not exact error claim. Independent reference differences under ~.00075 in shown smooth sanity tests. Improvement over stochastic ~.02–.04 much larger than reference uncertainty. Mean extra geometric ray checks32–77 and split attempts11–26 per pixel (budget16), plus partition cost. At budget8 dense smooth accepted33/48, hybrid .04774 vs MC8 .07206; affine dense35/48. Affine frontoparallel at16 exact ~1e−18 with mean3.35–6.88 actual shades; slanted affine reference midpoint .000024 with 4.06 shades (not exact). This is low-frequency authored radiance, not arbitrary final scene shading. Cost overhead is likely prohibitive except constrained high-quality offline/specialist scenes, even though shade evaluations drop.

## 6. Claude future acceptance

Prefer only an optional explicit convex planar opaque foreground/limited-layer specialist or actual ray pipeline with complete tile geometry; do not infer missing thickness/layers from a one-depth image. On real renderer compare native circular/hex/box bokeh, strong layered CoC scatter/gather, physical lens rays (reference many samples / Area ReSTIR-like supported path), fixed actual aperture/shutter/output sizes, same light/exposure/HDR, depth of field of character close-up with opaque hair proxies, true alpha strands (must fall back), occlusion/reveal, moving foreground/focus/iris, highlights and specular/lighting changes. Use actual depth/geometry IDs and bounded candidate completeness, unknown ties, clip, projection, finite precision, omitted contribution and material derivative guards. If ordinary fast postfilter already wins on quality/time, or exact visibility has high cost, HOLD. Count complete geometry/depth-layer storage and BVH/culling, per-pixel clip/depth/ray-test setup, actual shade/ray count, source reads, temporal reuse and memory, GPU ms and animation flicker. No claim consumer GPU speed. 

Reproduction: `node experiment.mjs > run.json`; archived results strip bulky preview arrays only. `node preview.mjs run.json > preview.svg` plots synthetic tone-mapped material image comparison, not photorealism evidence. All code original and research-only; no PC, native build or source changes.
