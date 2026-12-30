# Glossy local relief lighting: native LTC coordinate audit, exact clipping and residual sampling

Research-only source baseline 80acbce3de5f80060be41e9946275293a84d410a; no renderer, main, user PC, F82 default, Cloud Claude claims or shared files modified. Public primary context: [Heitz et al. Real-Time Polygonal-Light Shading with Linearly Transformed Cosines](https://eheitzresearch.wordpress.com/415-2/), [primary fit source](https://github.com/selfshadow/ltc_code/blob/master/fit/fitLTC.cpp) (fitTab), [Heitz 2018 GGX VNDF sampling](https://jcgt.org/published/0007/04/01/). Independent math/research code. Previous exact local relief horizon: review/grumbus-relief-horizon-envelope, f7e4bdf3a72f561c6d4b8570ed4d0fd3ea387215. No global GI, unknown scene occlusion or actual GPU timing claim.

## A. High-priority source discrepancy: actual LTC fit coordinate

Actual Mathdot source at pinned baseline:
* servers/rendering/renderer_rd/shaders/area_lights_inc.glsl:325–339: theta=acos_approx(NdotV), LUT y=theta/(π/2), roughness x=max(roughness,.02); bilinear 64² sampling into existing matrix/Fresnel tables.
* drivers/gles3/shaders/area_lights_inc.glsl:226–230 and modules/lightmapper_rd/lm_area_lights_inc.glsl:326–330 use same linear-angle y.
* servers/rendering/storage/SCsub and make_ltc_lut.py: reads original RGBA32F DDS payload after 148-byte header, preserves original LTC2 RGB in enlarged F82 atlas. Original DDS blob SHA1s ltc_lut1.dds 104ce03cfb5952ff57adc6d675be5aaa726d4caa, ltc_lut2.dds 9b0ac57ea57689aface0077d3fb42de0aea37699 (65,684 bytes each). Witness loads those files directly from repository, no copied table assets.
* scene_forward_lights_inc.glsl:1148–1155 uses these specular results and Fresnel amplitude; F82 optional remains untouched.

Primary original fitter explicitly parameterizes table row j as sqrt(1−cosθ), hence θ=acos(1−(j/63)^2) (last grazing row limited). This is independently confirmed directly from actual shipped DDS values, not assumed. In native matrix convention, the inverse-transformed cosine axis in (normal, opposing-view tangent) plane is proportional to (e,−d), from original LTC2 red e and LTC1 alpha d; at very smooth roughness it follows mirror angle. Row audit for column2, rows0..62: fitted-axis RMS vs linear θ .04751 rad (max .06625), vs fitted sqrt-parameter angle 7.37e-6 rad (max2.67e-5). Column1 sqrt RMS 1.72e-6; col0 5.07e-6. Row32 axis .734743 rad, sqrt prediction .734747 vs linear .797865. Row40 .931196, sqrt .931195 vs linear .997331. Rough lobes' axes intentionally differ from mirror, so not a coordinate test there.

Research candidate coordinate: y = sqrt(max(0,1-clamp(NdotV,0,1))) instead of current acos approximation / (π/2); retain existing roughness clamp, texel-center scaling, atlas mapping, source matrix, Fresnel amplitude and default switches for comparison. This is a demonstrated source-table parameter mismatch, not yet a native GPU patch. All consumers and optional F82 integrated C area moment generation/atlas consistency must be independently checked before integration; no F82 changes made here.

Concrete synthetic visible sharp-light failure: roughness .025, NdotV=.24369. Legacy cosine-axis direction differs from actual mirror by .03758 rad (~2.15°), whereas alpha=r²=.000625. The distant rectangle contains the fitted axis but misses physical mirror. Legacy integrated red ≈.713, independent physical GGX ≈.000714 in this case. LTC actual cosine-distribution probability .9927 matches analytic .9927: this is not integrating the wrong polygon or missing the narrow LTC peak. Primary mapping and table row diagnostic explain it.

Targeted authored horizon-crossing rectangles/carved relief: 96 cases over six roughness values; high mixture reference qualified 81, exact per-cohort counts below, qualification by independent shifts/gap. Legacy vs corrected sqrt coordinate (all use same exact local visibility):
|Roughness|Qualified|Legacy RGB L2 RMS|Corrected RMS|Corrected wins|Axis error native→corrected rad (mean)|
|---|---:|---:|---:|---:|---:|
|.025|13|.70043|.01044|13|.03225→.0000218|
|.05|10|.44263|.00831|10|.03238→.0000545|
|.08|15|.22189|.01608|14|.03504→.0000986|
|.12|14|.13087|.04227|11|.03621→.000694|
|.22|14|.07835|.03719|12|.04277→.00599|
|.55|15|.02560|.02360|13|.24497→.22407|
Expert controls: exact acos but still linearly indexing theta actually worsens many cohorts; rotating native fitted axis toward mirror improves sharp cases but less than corrected coordinate, broad lobe should not forcibly align to mirror. This is not a universal GGX exactness claim: LTC fit shape and Fresnel amplitude approximate. Existing min roughness .02 also remains; subclamp .005/.01 tests improve some but still exhibit significant relative errors, explicitly HOLD. Corrected case may slightly regress broad workloads; measure real same-scenes.

## B. Exact authored horizon clipping of fitted LTC polygon

For each original angular horizon segment, visible directions satisfy the two azimuth wedge halfspaces (split spans>π) and z−gx x−gy y>=0. These are planes through origin. Clip emitter rectangle vertices in original relative light plane using linear halfspace intersections, forming disjoint convex sub-polygons. Then apply native inverse transform A and clip transformed hemisphere y>=0, normalize and integrate spherical cosine via sum edge angles × cross unit direction / (2π). Linear spherical map preserves great circles and halfspaces, so integral of that *fitted LTC distribution* over exact visible region is analytic (not exact GGX). Matrix and LUT2 Schlick amplitude reproduced from existing source; source's approximate Hill edge integral used unoccluded native control, exact atan2/cross for research. For physical source below local normal the actual heightfield horizon already includes local tangent.
Strong cheap baseline: unoccluded native LTC multiplied by exact *diffuse* visible form-factor ratio; also physically clipped unoccluded LTC × same ratio. This is scalar local visibility control, not claim of replacing existing native PCSS shadow implementation. It cannot generally weight a narrow specular lobe according to which light region is occluded.

Distant rectangles used at distance1000 vs authored local patch24 units, known all blockers before emitter. No external/global occlusion inferred; finite-source distance is essential. Negative control 23 directions with actual blocking triangle beyond a nearer finite emitter: single horizon would falsely occlude every such direction though actual finite segment is clear. Arbitrary overhang/moving geometry/unknown occlusion similarly refuse.

## C. Physical GGX reference and analytic control variate

Target standard isotropic GGX D(n,h,α=r²), height-correlated Smith visibility and per-channel Schlick F0/F90, integrated finite constant-radiance rectangle, no extra multiple-scattering energy compensation, no F82. Separately evaluate the source point-light-style simplified V_GGX (Earl Hammon) without energy compensation, not equate it to area LTC fit. 
Early deterministic Duffy quadrature on transformed unnormalized polygons is algebraically same sample locations after inverse map, not actual importance transform. Normalized spherical triangle fans do change sample location but badly miss convergence for some narrow fitted polygons. Both exploratory scripts/logs retained as explicit HOLD; their large preliminary LTC-vs-numerical gaps are insufficient evidence of wrong integration. 
Strong reference instead uses three-proposal multiple importance sampling (uniform rectangle plane, proper GGX visible-normal sampler, actual native/sqrt LTC transformed cosine). Physical direction densities:
* area proposal p=distance²/(area*abs(n_light·l)) when rectangle hit;
* isotropic VNDF reflected direction p=D(h)G1(v)/(4 n·v);
* LTC p=detabs(A)*max((A l)_y,0)/(π ||A l||^4).
Equal-component balanced mixture p=(p1+p2+p3)/3, deterministic low-discrepancy shifted samples. Visibility from actual rectangle membership and authored horizon. Direct unbiased estimate of GGX integral; control variate uses analytic clipped LTC value B plus mean (GGX−LTC)/p. LTC fitted discrepancy can be large; residual method not automatically better, may have signed/negative finite estimate. No silent clamp; logs retain negatives. Whole analytic LTC integral separately verified via high-sample independent actual transformed-cosine probability; source-fit geometry correct independently of fit quality. Corrected y map greatly improves residual usefulness.

64 general authored cases, four surface families, varied roughness/view/light; all qualify by direct-vs-residual and independent sample-shift convergence thresholds. 6,144 and 12,288 mixture samples for reference; reference not exact interval. Corrected-map max shift gap1.61e-5 and direct-vs-residual reference gap3.08e-5. Separate 16×32,768 actual LTC probability sample tests, max absolute probability discrepancy .000291. 
|Terrain|Legacy clipped LTC RMS|Corrected clipped LTC RMS|Corrected scalar diffuse visibility RMS|Corrected direct MIS192 RMS|Corrected residual MIS192 RMS|
|---|---:|---:|---:|---:|---:|
|Cracks|.000804|.000821|.000822|.000821|.000089|
|Pores|.211980|.001170|.015574|.000890|.000119|
|Grooves|.003385|.000279|.024256|.000522|.000014|
|Cavities|.003373|.001864|.004652|.000693|.000166|
Same sample count for direct/residual, extra analytic polygon integral and residual evaluation real cost. One negative residual at lower48 sample tier on grooves; none at192 corrected cases. Original legacy-map residual often worse than direct, another HOLD. No universal performance or accuracy guarantee. Exact LTC remains cheap and useful when fit good; use higher-quality residual/other sample estimator for selected pixels, not blanket replacement.

## D. Colored source and failure tests

24 additional targeted horizon-crossing cases, split distant rectangular light into two constant-color warm/cool emitter halves (known authored subregions, not a fake texture), physical reference independent mixtures per half. 22/24 qualified; corrected exact clipped LTC RGB RMS .01753 vs corrected per-half scalar diffuse-weighted LTC .06989, shared scalar .07338, unoccluded .17165. Residual MIS192 per half .00130. This preserves correlation of specular lobe, color and actual local relief visibility, not a projector atlas texture-filtering algorithm. Arbitrary source texture requires authored region integration or proper sampled light radiance.

## Recommendation
Priority independent candidate: **fix LTC y-coordinate to actual sqrt(1−NdotV) fit convention**, with native GPU A/B and existing F82 optional audit before any integration. Research only: no source changes. Secondary optional quality: exact horizon clipped LTC plus selected residual sampling for known authored microrelief, uniform/piecewise uniform distant finite rectangle; roughness extremes, arbitrary BRDF/projector texture, near source, perspective receiver movement and unknown occlusion use proper fallback. Strong source mismatch independent of this new local-relief feature. Actual native Hill approximation, Float32/half, atlas, light attenuation/PCSS, multiple scattering and visual hardware performance have not been tested. No generic FPS claim.

Run .mjs via Node20+ from repository: scripts load the original pinned DDS files by relative path, no external deps. results.json preserves initial quadrature failures and later corrected coordinate/MIS experiments; use the latter qualified figures for decisions.
