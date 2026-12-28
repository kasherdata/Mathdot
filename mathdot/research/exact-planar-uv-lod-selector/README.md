# Exact planar UV hybrid LOD selector — offline, research-only HOLD

The native weighted importer is not a universal win. On actual synthetic native geometry, at matched triangle counts, weight 1+ improved localized first three levels (1024 triangles max UV 1.939→0.415 texel), smooth first three and diagonal almost to numerical zero. High-frequency 128 triangles instead worsened RMS 6.987→7.77/7.75 for weights 1/4 and slightly worsened maximum. Native GPU generated-texture comparisons to full mesh independently confirmed localized512 weight1 checker RMS11.927→2.592, smooth texture1.754→0.334; smooth256 weight4 checker57.775→15.044, smooth12.213→1.832; diagonal128 weight1 checker54.941→0.230, smooth11.514→0.111. High-frequency128 weight1 checker94.216→97.179 and smooth32.284→35.487. These parent-reported native synthetic results are not measured by this selector; no private asset or game content is in this research. Keep weighted engine changes unmerged.

## Algorithm / exact scope

Explicit author-only static single chart, constant non-UV attributes, identical plane/material. Axis-aligned rectangular chart, bounded integer lattice coordinates, distinct projected vertices, exact rational clipping. JSON-parsed finite UV numbers are converted exactly from binary64 bits (the guarantee is relative to those values, not unexported higher-precision data). Explicit active UV channels and integer texel scales required. No seam, curved geometry, skin/morph, varying normal/tangent/color, displacement, material mixing, hidden UV channels or automatic import. Scope string is an author attestation, NOT a proof those unexported attributes are constant.

Both original and candidate index sets must tile the same rectangle, with exact positive orientation, exact area and no positive-area triangle overlap. Candidate rows must match source positions, base index list and all enabled UVs exactly. At each original level, consider only equal index/triangle count; candidate distance ignored. Original index arrays and monotone distances are kept unless replacement passes. For each active channel, compare exact squared max and RMS displacement against the full base mesh. On a clipped triangle-overlap polygon UV error is affine, so max squared norm occurs at its vertices. RMS integral on each fan triangle is exact area times (sum of three squared norms + sum of three pair dot products)/6. Compare rational values directly: no floating margin or quantization accident. Require both metrics for every active channel non-worse, and at least one metric 1% better in magnitude and >=1e-6 texel² improved in squared metric. Also require adjacent-LOD transition max and RMS no worse than that original transition, including full base to first LOD. If a selected previous level makes a later fallback transition worse, refuse entire mixed sequence and return untouched baseline. Greedy selection is conservative and not a global optimum; candidate order matters.

Standalone bounded CPU operation: 20k vertices, 120k indices per partition, 100m pair comparisons, 120s wall-clock limit, 16384-bit rational intermediates. A budget or time failure refuses entire mixed sequence. This is exact rational arithmetic within bounded integer-chart scope, not a general polygon-robustness theorem. A non-worse UV-coordinate error does NOT prove non-worse filtered color, derivatives, shading, anisotropy, GPU time or temporal appearance. Render verification on intended material remains necessary. Preserved distances are original planar geometry's thresholds, not a proof of general 3D switching behavior.

## Run

```sh
node test.mjs
node select.mjs /disposable/input.json
node select.mjs /disposable/native-weighted-dump.json localized 1.0
```

When given array-form native synthetic dump, CLI selects family prefix baseline and exact weight family suffix if supplied; omit weight to consider all. This convenience mode assumes only UV0 active at 1024² and the synthetic authored scope; do not use on arbitrary assets. Use object-form otherwise:
```json
{"scope":"authored-static-single-planar-chart-constant-other-attributes","channels":[{"key":"uvs","texels":[1024,1024]}],"baseline":{"positions":[],"uvs":[],"base_indices":[],"lods":[]},"candidates":[]}
```
Each candidate row same original positions/source index arrays and channels, with its own lod list. Add {"key":"uv2s","texels":[W,H]} if active; candidate must carry the same UV2 arrays. Output includes original distance and chosen indices for each level, exact fractions of squared errors (displayed decimal max/RMS approximate only), source candidate index or baseline, reasons. On refusal all original LOD entries are returned unchanged. Nothing is written to engine or asset. The included ten self-tests run in V8 (no PC): exact diagonal 128→0 texel, reverse regression, duplicate/area hole, unmatched count, source UV mismatch, wrong scope, nonplanar chart, second UV channel regression, duplicate positions, nonmonotonic baseline. Actual 33² native dump remains pending this independent exact selector run.

Primary background: Garland/Heckbert DOI 10.1109/VISUAL.1998.745312; Cohen/Olano/Manocha DOI 10.1145/280814.280832; earlier `review/planar-uv-lod-certificate` numerical overlay. Exact implementation original, no novelty claim.
