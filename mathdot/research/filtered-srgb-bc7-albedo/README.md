# Native sRGB BC7 albedo: linear-light quality and exact filter-phase integral

**Research / HOLD the extra phase optimization.** Same hardware-native BC7 16-byte 4×4 blocks and same mips; opaque albedo only, no custom shader/decompression or engine changes. Four real CC0 materials (wood_floor, fabric_leather_01, denim_fabric, rock_04), disjoint 32² development and 64² heldout crops, two original high contrast/dark ramp controls. Actual Godot 4.8 official CPU BPTC whole-mip encode (GPU compressor false), pinned MIT bc7enc_rdo uber4, max64 partitions, filterbank false, standard RGB and perceptual all-mode as well as forced 1/6. Stronger per-block **standard oracle** chooses actual block minimizing linear RGB SSE from Godot and all six standard alternatives. Proposed derivative weights choose each channel's mean squared derivative of sRGB decoding (normalized max64) to approximate linear-light SSE, among all/forced modes; **linear oracle** chooses actual best linear RGB point block from expanded pool. Actual compressed candidate bytes independently decoded by both bc7decomp and Pillow; **2,162,448 decoded RGBA components match exactly**, including selected routes. All ordinary formats identical native BC7, no added shader work. BC7 RGB source linear mip box means re-encoded to 8-bit sRGB; actual Godot native compression received identical explicit mip chain. Not Godot default mip or hardware importer equivalence. No alpha/cutout generalization.

## Exact continuous integrated phase and motion objective

Decoded sRGB texels transformed to linear RGB before hardware-shaped filtering. For error field e at integer texel centers, tent interpolation phase-integrated squared error on the periodic lattice is a finite quadratic: \(Q(e)=\\sum_i\\sum_d e_i\\cdot e_{i+d} K(d_x)K(d_y)\), where \(K(s) = \\int T(x)T(x+s) dx\), \(T(x)=\\max(0,1-|x|)\). Direct polynomial integration gives K=2/3−s²+|s|³/2 for |s|≤1, (2−|s|)³/6 for 1≤|s|≤2, else0. Fixed motion δ residual uses kernel 2R(0)−R(δ)−R(−δ), with separable shifted K. Coordinate descent replaces one 4×4 block with one actual decoded candidate; \(\\Delta Q=2d^T K e+d^T Kd\), including all periodic wrap neighbors and tiny mips. Objective .2 point +1 integrated bilinear, optionally +.5 fixed subpixel shift (.37,−.21 mip pixels). Three alternating sweeps, accepts only exact modeled reduction; not a global discrete optimum. Mathematical audit 40 periodic grid lattice cases n=1,2,3,4,7; 80 independent piecewise 4-point Gauss quadrature comparisons, 40 random local delta checks, max absolute discrepancies 3.55e−14 /4.26e−14. Distinct from stochastic sampling: the continuous phase and fixed motion integrals are exact for this represented linear bilinear model. Trilinear cross-mip and real anisotropic/BRDF/hardware precision heldout, not in theorem.

## Real crop results (arithmetic mean of eight per-crop RMS values, normalized linear RGB)

|mode|base point|random trilinear|heldout phase|8-tap elongated|heldout motion|high-contrast residual|
|---|---:|---:|---:|---:|---:|---:|
|Godot CPU BPTC|.005990|.002420|.002370|.001880|.000958|.003497|
|standard fixed RGB uber4|.004937|.001901|.001854|.001396|.000773|.002838|
|standard oracle|.004785|.001825|.001781|.001377|.000753|.002723|
|derivative fixed RGB|.004621|.001705|.001659|.001288|.000712|.002707|
|all linear oracle|.004556|.001672|.001628|.001281|.000706|.002617|
|phase optimum|.004585|.001646|.001604|.001251|.000708|.002650|
|phase+motion|.004577|.001647|.001606|.001257|.000710|.002629|

Expanded linear oracle improves strong standard oracle randomized trilinear −8.37%, all 8 real cases; heldout-only four −9.42%. Against actual Godot CPU baseline ~−30.9% error, but absolute error small. Extra exact phase objective only −1.55% vs all linear oracle, worsens base point in all8, high contrast in 6/8, motion in 4/8, and no case passes all seven strict RGB/perceptual/motion gates. Motion objective not a fix for heldout shift + LOD motion: 5/8 motion cases worsen vs all-linear point. HOLD phase/motion complexity. Strong linear oracle also improves linear RGB but Oklab distance/motion can regress. Of eight, only three (wood dev/heldout and rock heldout) improve all seven measures vs standard oracle; strict alpha only wood dev/heldout (2/8). Dark/edge controls favor actual Godot over several individual BC7 encoder modes, so never force derivative mode universally. No guarantee visible game improvement; this does not synthesize additional high-res detail.

**Opaque alpha adverse:** bc7enc mode6 can output alpha254 despite all255 input. Real cropped mips: fixed standard RGB 9,205 changed alpha points, derivative RGB 9,709; actual Godot 0, forced mode1 0. All opaque-only unrestricted RGB metrics explicitly ignore these alpha changes. Strict block selection masks any altered alpha, all strict routes zero changed alpha. Strict standard oracle→strict linear oracle trilinear .001911→.001793 (−6.15%, all8); strict phase .001769 adds only −1.36%, worsens high-contrast in all8 and motion in 6/8. Strict linear Oklab trilinear mean .001873→.001930 (worse), so HOLD universal replacement, optional import quality experiments only. Any alpha-tested/transparent assets remain out of scope; even strict alpha here is only all255, not varying-alpha cutout preservation.

Equal format: BC7 mip chains 1,392 B for 32²; 5,488 B for 64², same every candidate. RGBA8 source chains 5,460/21,844 B. No runtime shader instruction or sample additions; no GPU speed/timing or hardware visual claim. Offline search all ten candidate blocks/mip, exact alpha and phase variants, decoding both ways and block objective sweeps ~.98–2.92s per 32² and ~4.27–6.91s per 64² cloud case, excluding evaluation and Godot baseline. Very high import cost vs tiny phase improvement. Use strongest simple candidate evaluation, not default expensive search. Future visual-quality focus should spend effort on actual authored/material microdetail, not mere BC7 error optimization.

## Reproduce

```sh
python fetch.py
c++ -O3 -fPIC -shared -std=c++17 -Ithirdparty wrapper.cpp thirdparty/bc7enc.cpp thirdparty/bc7decomp.cpp -o wrapper.so
python prepare.py
godot --headless --path . -s native.gd
OPENBLAS_NUM_THREADS=1 python study.py  # optionally one case name
```

`archives/*.zip` are actual in-repo fixture bundles, 742,881 total bytes, each exact source RGBA, all18 BC7 candidate/selected chains and full result.json incl per-mip selections/timing and per-metric tail/maximum. archive-manifest.json verifies archive and every member SHA256; summary-rms.json gives compact results. Source generation and independent mathematical audit in study.py, manifest.json and math-audit.json. No external project files, no PC or rendering tests. CC0 texture provenance and MIT external dependency details in NOTICE. No copyrighted assets fetched outside public CC0, no third-party source redistributed. User's source preference GitHub respected.
