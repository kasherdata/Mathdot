# Contribution-budgeted PCF shadow taps: matched-work controls

**Research-only HOLD, GPU timing required.** Base 420006aded217e98c623aeca3a4629af444f57f2 (root exact-zero local-light gate). This extends it to **nonzero approximate** contributions, does not duplicate the source precision proof. User reports GPU-limited 160 FPS, so GPU tap and wave proxies are measured separately, not CPU speed. No PC, engine edits, main writes, or actual GPU timings. Run `node witness.mjs --filmstrip`. [Filmstrip](filmstrip.svg), upper panels skewed lighting, lower balanced; same tone curve throughout, small intended errors may be visually imperceptible.

## Exact-real bounded approximation

For a fixed K≥1 equal-weight PCF samples t_i∈[0,1], true average S_K. If only k≥1 samples used, estimate retained mean S_k; missing mean S_m, S_K=(k S_k+(K-k)S_m)/K, hence |S_K−S_k|≤(K-k)/K. Equality if known taps all0, missing all1, or reverse (24 explicit endpoint tests). More general estimated unknown midpoint .5 halves bound to (K-k)/(2K) even with k=0, but risks dark bias when actual shadows are mostly absent. Our experiments compare both and show retained mean is much better matched visual and temporal error. Prefix or stable subset can be used, proof independent of order. Source fixed actual tap order and kernel must be verified; changing quality setting may regenerate kernel rather than simply use a prefix, so also test distributed subsets and native quality settings later.

For one ordinary direct light with finite unshadowed RGB contribution L_i, shadow opacity o_i∈[0,1], final linear contribution (1−o_i+o_i S_K)L_i. Set U_i=o_i max_c |L_i[c]|. Charge omitted taps U_i(K−k)/K per light (half for midpoint). By triangle inequality, total pixel linear radiance error ≤ sum of charged U_i terms. For remaining absolute linear RGB budget ε, greedy omitted count min(K−1, floor(K ε_remaining/U_i)) then evaluate remaining k, update budget. **Budget is absolute linear pre-exposure/pre-tonemap**, not display/tone/perceptual, no guarantees through exposure, AgX, glow/bloom, temporal histories or later nonlinearities; fixed known exposure multiplies bound. Sorting ascending stable estimated light contribution/power helps avoid spending whole budget on one bright early light; actual cluster light index/range order and sorting costs need source audit. Do **not** sort per pixel; score from authored light intensity or conservative cluster-level contribution, static per frame/tile. Reordering light accumulation also changes floating order, potentially TAA/noise, record separately.

Exact U_i uses actual unshadowed BRDF terms before shadows, reuse for final accumulation (do not duplicate shading). This changes rounding and local branching. Cheap conservative alternative for isotropic GGX+Burley, no energy comp amplification in witness: with α=r²>0, nl=max(0,min(A+N·L,1)), nv=max(N·V,1e−4), D≤1/(π α²), nl*V_GGX≤.5/[2 nv(1−α)+α] since denominator ≥nl*(2nv(1−α)+α). Fresnel F≤1 for nonnegative ≤1 F0. Burley factors each ≤max(1,.5+2r), diffuse term ≤nl max(1,.5+2r)²/π × max albedo × (1-metallic). Multiply sum by max light color, attenuation and opacity (and actual nonnegative bounded energy compensation/spec amount on spec term). This upper bound is often loose for mirror/glancing rays and refuses major savings. Bound violation audit: zero in both sampled workloads. Candidate budgets can be material/cluster opt-in and refuse unsupported cases.

## Current source and critical caveats for Claude

Parent's underlying source: `servers/rendering/renderer_rd/shaders/scene_forward_lights_inc.glsl:370–414`: omni PCF samples K equal-weight textureProj values, computes per-sample flip/atlas mapping, rotates kernel by pixel+TAA hash, average returned as half. `461–506,630–736`: range atten and size before shadows, light direction/BRDF after. `177–302`: custom light, rim/backlight, transmission, clearcoat, toon/Lambert-wrap, GGX etc may modify terms. **Only** standard opaque Lambert/Burley plus bounded nonnegative isotropic GGX (or spec disabled), finite supported values, no custom light/projector/clearcoat/backlight/rim/transmittance/anisotropy/F82/shadow-to-opacity and no other feature changing shadow dependence. Projectors can be bounded separately but not here. Need exact half precision, energy compensation and spec amount in U_i, true native color/intensity and diffuse postmultiply (`forward_clustered/scene_forward_clustered.glsl:3193–3202` albedo, AO, metallic). No claim green-light for all materials. No approximation for PCSS soft shadow blocker/penumbra stage (different algorithm, dependent sampling), area/directional/spot variants not implemented here. Existing native attenuation threshold for shadow block and final light_compute threshold matter. Local light contribution is conditional on attenuation×shadow > HALF_FLT_MIN, so not globally linear at cutoff: either prove both approximations cannot cross (e.g. lower bounded att*(1−opacity) > threshold), or charge extra possible jump ≤unshadowed contribution bound×threshold/attenuation plus rounding, or refuse. Native alpha, half saturation, exposure, shadow masks, AO, DFG energy compensation, zero roughness, invalid H=L+V, negative lights and shader custom paths must each be separately audited. Never substitute approximated shadows into user shader, visibility/occlusion state or history. Ordinary material behavior unchanged at ε=0/native fallback. The model uses attenuation cutoff1e−5 and zero ideal horizon gate, not native precision.

## Workloads and strongest controls

48×36 pixels ×6 frames ×64 moving lights, 5 sphere blockers/material surfaces plus plane, fixed K=12 disk-jitter analytic shadow-ray visibility (not actual atlas/PCF); two deterministic independently generated scenes: 8 strong plus many dim lights, and more equally powerful with larger shadow spread. Total 1,327,104 candidate pairs. Existing range and ideal zero-contribution gate is strong baseline; K=12 reference uses all active taps, exact zero removes shadow calls only for fully behind normal (this witness ideal finite BRDF; root native exact gate is narrower and controls native precision). Both scenes include bright narrow roughness=.23 metallic surface, with HDR spec highlights; no hardware FP16 saturation, energy compensation set1, no indirect contribution except fixed ambient. Reference shadows computed by sphere ray intersections and disk offsets; **not** GPU texture lookup latency, identical input shadow response for all candidate estimators. Validate real scene, shadow atlas, actual kernel and PCF/PCSS mode first.

Lane count sums all actual requested shadow taps. Approximate 32-lane wave proxy (8×4 screen block) sums max k for each wave/light, a much stricter and still optimistic estimate than raw lane work (assumes synchronized light order, ignores cluster loop divergence and instruction schedule, different GPU wave widths, cache/texture utilization, branch overhead, BRDF reordering, divisions and metadata/sorting costs). Ratios are relative to ideal exact range+zero baseline, not total frame time. Exact sorted method's offline order uses light power, tree/lists unknown real engine. Fixed prefix, fixed spread across same reference kernel, and mixed 8/9 are strong simple controls; actual altered renderer quality setting may differ. Display RMSE uses shared simple sqrt(X/(1+X)) after linear metrics; display temporal RMSE is error difference frame-to-frame per pixel (not tracked motion reprojection/TAA). No visual perceptual bound. All 20+ methods zero observed charged-bound violations for budget methods, including bright HDR balanced control.

Skewed baseline range 267584, zero-active 239472, shadow taps 2873664. Balanced baseline range 310774, zero-active 272972, taps 3275664.

### skewed

| method | lane tap ratio | wave-max ratio | linear RMSE | display RMSE | display temporal RMSE | peak HDR error |
|---|---:|---:|---:|---:|---:|---:|
| fixed4 | 0.33333 | 0.33333 | 0.00091220 | 0.0015718 | 0.0022472 | 0.014657 |
| spread4 | 0.33333 | 0.33333 | 0.0013868 | 0.0024128 | 0.0040147 | 0.027877 |
| fixed6 | 0.50000 | 0.50000 | 0.00066507 | 0.0011449 | 0.0016551 | 0.014657 |
| spread6 | 0.50000 | 0.50000 | 0.00055497 | 0.00096018 | 0.0014839 | 0.014472 |
| fixed8 | 0.66667 | 0.66667 | 0.00048080 | 0.00083962 | 0.0012021 | 0.0097020 |
| spread8 | 0.66667 | 0.66667 | 0.00069339 | 0.0011974 | 0.0019865 | 0.013938 |
| fixed10 | 0.83333 | 0.83333 | 0.00031109 | 0.00053222 | 0.00078453 | 0.0058715 |
| spread10 | 0.83333 | 0.83333 | 0.00032608 | 0.00056612 | 0.00090053 | 0.0072455 |
| meanSorted.001 | 0.45607 | 0.55646 | 0.000022428 | 0.000042993 | 0.000059583 | 0.00050018 |
| meanSorted.003 | 0.24768 | 0.35393 | 0.000058395 | 0.00011397 | 0.00015911 | 0.0011383 |
| meanSorted.01 | 0.15360 | 0.20450 | 0.00034472 | 0.00065421 | 0.00096570 | 0.0045568 |
| meanSorted.03 | 0.10556 | 0.13848 | 0.00092615 | 0.0016881 | 0.0023682 | 0.017058 |
| meanNative.003 | 0.77001 | 0.91086 | 0.00017656 | 0.00032458 | 0.00047368 | 0.0029513 |
| meanSortedCheap.01 | 0.49380 | 0.65476 | 0.000023796 | 0.000048308 | 0.000067719 | 0.00043354 |
| partialSorted.01 | 0.046166 | 0.090711 | 0.0060120 | 0.011259 | 0.0023851 | 0.0099999 |

### balanced

| method | lane tap ratio | wave-max ratio | linear RMSE | display RMSE | display temporal RMSE | peak HDR error |
|---|---:|---:|---:|---:|---:|---:|
| fixed4 | 0.33333 | 0.33333 | 0.21254 | 0.0019312 | 0.0022383 | 19.138 |
| spread4 | 0.33333 | 0.33333 | 0.23933 | 0.0027217 | 0.0048028 | 19.928 |
| fixed6 | 0.50000 | 0.50000 | 0.16377 | 0.0015051 | 0.0018344 | 13.788 |
| spread6 | 0.50000 | 0.50000 | 0.11099 | 0.0011927 | 0.0018616 | 8.0127 |
| fixed8 | 0.66667 | 0.66667 | 0.14453 | 0.0010705 | 0.0014283 | 13.788 |
| spread8 | 0.66667 | 0.66667 | 0.11967 | 0.0013657 | 0.0024068 | 9.9638 |
| fixed10 | 0.83333 | 0.83333 | 0.10820 | 0.00072141 | 0.00096723 | 7.7214 |
| spread10 | 0.83333 | 0.83333 | 0.054317 | 0.00062428 | 0.0010159 | 5.5151 |
| meanSorted.001 | 0.90040 | 0.93672 | 0.000024097 | 0.000032299 | 0.000046831 | 0.00065848 |
| meanSorted.003 | 0.84654 | 0.89739 | 0.000058249 | 0.000078022 | 0.00010890 | 0.0013465 |
| meanSorted.01 | 0.70392 | 0.79772 | 0.00028763 | 0.00041357 | 0.00060180 | 0.0067848 |
| meanSorted.03 | 0.50360 | 0.63145 | 0.00077509 | 0.0011013 | 0.0015168 | 0.012874 |
| meanNative.003 | 0.88582 | 0.93607 | 0.00010052 | 0.00014656 | 0.00020133 | 0.0017217 |
| meanSortedCheap.01 | 0.91152 | 0.94620 | 0.000026081 | 0.000034605 | 0.000046914 | 0.00074675 |
| partialSorted.01 | 0.57196 | 0.69262 | 0.0068751 | 0.0084245 | 0.0013146 | 0.010000 |

**Interpretation:** in skewed scene sorted retained mean ε=.003 has similar wave-max work to fixed4 (0.354 vs0.333) with display error .000114 vs .001572 and temporal display .000159 vs fixed4; fixed spread4 is worse in this witness. In balanced scene sorted retained mean ε=.03 wave .631 vs fixed8 .667, display error .00110 vs .00107 (slightly worse), but lower raw HDR error and temporal display; ε=.01 wave .798 and .000414 display vs fixed10 wave .833, .000721. Cheap bound yields modest or small savings in balanced scene, high-quality specialization only. Exact sorted U needs BRDF before shadow, whose execution cost already exists but moved and may affect occupancy; no actual frame benchmark. Unsorted budget heavily underperforms sorted, so if stable ordering cannot be realized cheaply don't introduce sort just to chase proxy wins. Midpoint unknown estimator wastes visual quality (dark bias under prevalent visible taps); retain at least one sample and charge full missing fraction.

## Best next step

On actual Vulkan high GPU-bound scene, first instrument shadow tap stage and distribution of per-light contributions to establish relevance. Compare existing exact gate, native shadow quality settings and conservative per-cluster stable light-order variant, with paired alternating runs at **equal measured GPU frame time** and actual PCF masks. For equal quality requirement, choose absolute pre-tonemap tolerance with material/exposure scope, inspect HDR tails, render/timings and temporal shimmer. Include balanced bright scenes, dense shadows, moving camera, low roughness, clustered many lights, alpha/custom/PCSS refusal. If PCF is not significant or ordering/ALU overhead outweighs benefit, abandon. Exact zero first, bounded approximation opt-in only after independent native validation.
