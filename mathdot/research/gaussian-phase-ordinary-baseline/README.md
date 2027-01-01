# Exact Gaussian-phase procedural grain versus ordinary prefiltered material

**HOLD.** Independent calculated CPU proxy, not native Godot, no hardware timing or visual acceptance. Strong ordinary filtering substantially reduces the apparent scalar advantage. The analytic method requires both a truly quadratic authored phase and a Gaussian integration footprint; it is not an exact box/rectangular pixel filter. No engine implementation proposed.

Prior study at research commit 1425aac67d1474e60a03c710bcb92063af17c8bb: [openai-dec31-gaussian-phase-moments](../openai-dec31-gaussian-phase-moments/README.md), README blob 8126c0fa7f2b8532f603c31fc75beac2959fc346, gate blob 3749524145ef29cd0f5728100c6bdb4b63c00e59. Related round27 GLn covariance and Google phase cancellation screens support the same requirement: kernel, oriented footprint and post-filter nonlinear operation must all be specified.

## Calculated experiment

Three original scalar phases t=2π(fx X+fy Y+.5(qxx X²+2qxy XY+qyy Y²))+.7, X=x−.5,Y=y−.5. Tuples (fx,fy,qxx,qxy,qyy): (28,6,120,90,−70), (8,11,35,−20,55), (180,80,700,−520,260). LCG seed91735: state=(1664525 state+1013904223) mod2^32, r=state/2^32. x=.36+.28r1,y=.36+.28r2,angle=2πr3; 96 centers and orientations per pattern×4 footprints (1,1)/(64√12), (4,1)/(64√12), (4,1)/(16√12), (1,1)/(128√12). Display proxy linear .5+.35cos; error in 255 code values =89.25|Δcos|. No claim of perceptual visibility or tone-mapped result.

Baked float32 1024² texel centers, ordinary 2×2 box mip average. Gaussian EWA cutoff4.5σ, normalized weights, select largest level with minorσ*N≥1.5; subtract prefilter variance (N⁻²−1024⁻²)/12 from both axes. Exact analytic Gaussian uses rotated L=R(angle)diag(σ), 2π LᵀQL eigendecomposition and p=Lᵀ∇t, as in prior study. Offline ordinary separable Gaussian prefilter to N=4×nominal minor-axis pixels (256/64/512), minor-axis σ truncated4.5σ, bilinear sampling then 16 normalized midpoint major-axis Gaussian taps over z∈[−4,4] with residual variance σ1²−σ2², single isotropic sample. This is a conventional prefilter approximation, not native hardware filtering. For box footprint target, evaluate procedural phase by 192² midpoint quadrature over rotated rectangle ±√3σ. Compare ordinary 32² bilinear samples of the original baked 1024² texture. 96² independent target crosscheck extreme grazing16 max1.263 codes; other max.0441.

## Results (agent's independent calculated receipts, not coordinator rerun)

- Matched Gaussian EWA, 12 combinations, RMS≤.01969 codes, maximum .15504, no >4. Approximately335–1349 texel samples, not a cheap native baseline or timing.
- Cheap 16-tap ordinary trilinear box mip proxy against Gaussian target: fine grain RMS5.50/1.50/2.24/1.57; wide1.02/.416/3.17/.264; extreme3.06/.576/.114/8.70. Not native anisotropy.
- Offline Gaussian prefilter + 16 taps: fine2.097/.674/.429/.991; wide .665/.486/.743/.202; extreme .000361/.000156/.000004/.759. Only fine frontal8/96 >4 codes; other11 groups none. Example256² float level256KiB; BC4 not tested.
- Against physically rectangular pixel integration, exact Gaussian produces fine grazing64 RMS6.983/max19.04, wide grazing64 RMS6.330/max22.46, extreme close RMS8.366/max22.682. Ordinary rectangular 32² bilinear comparator across all12: RMS≤.761, max2.821; 0/1152 >4, respective RMS .0308/.0209/.761. This is expensive1024 reads, not a game implementation.

## Decision / limits

Analytic method may be a specialist texture-free authoring alternative where the Gaussian kernel is deliberately requested, actual quadratic metadata is known and texture-memory/computation tradeoff is tested. Not a blanket increase in texture detail or replacement for mips. Accurate filtering of a scalar is not BRDF averaging, and threshold/demodulation after averaging may change the expected coverage. A future study would need same-footprint native hardware anisotropic or ordinary prefiltered material, actual moving image and timing at in-game scale, and an application where cheaper conventional method loses visibly. Stop present work; no evidence to promote.
