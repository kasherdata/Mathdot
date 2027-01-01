# Neutral contact interface: fine-grid refusal diagnosis

This is **evidence-only** from previously generated native results. No source or settings change; no new engine run. Exact original Stage1 artifact 18403367790, run53140205993, SHA256 f31a80c38b0465876312acca549fe24d1d277bf56aeaab973f3458eed30c07cd verified. Four neutral cases, 301 time samples each. `fine_band_observed.py` replays these bytes, applying only the Stage2A geometric half-cell band/disk criteria to displayed rest-space points. Checks finite values, manifest completion, archive hash, count and shape.

| Native case | Cell size | Total displayed | Observed nonzero prefix | Per disk geometrically eligible | Per disk any observed movement | Lowest moving z inside disk |
|---|---:|---:|---:|---:|---:|---:|
| Front ordinary |25.2mm|633|605|14|14|0mm|
| Side ordinary |25.2mm|633|605|14|14|0mm|
| Front fine |8.4mm|9495|6330|164|0|8.400008mm|
| Side fine |8.4mm|9495|6330|164|0|8.400008mm|

All 328 fine geometric band qualifiers have exactly zero recorded displacement over all 301 frames in either case. Their sorted point IDs lie from 6851 onward, beyond last nonzero observed point6329; every earlier point had nonzero movement sometime. Ordinary qualifiers agree in count with the 28 selected in the candidate. Fine geometry **does** contain points on the plane, so lack of geometric samples alone does not explain refusal. The earliest observed moving layer is one cell above plane, outside the current half-cell band.

## Source explanation, not yet native internal proof

- mathdot_flesh_body.cpp blob080244b24ede24568351d0236a05678242a9225f L772–773 distributes mass proportional to h^3 times full and structural hold proportional to h times held; L1045–1062 partitions firm/still before moving points, using hold ≥ mass times firmness threshold. L395–400 and L753 place the grid at integer cell multiples.
- mathdot_flesh_3d.cpp candidate blob593c0cac9ffa70d6d4efbe92374537955a06becf L745–760 sorts coarse and fine separately before setup; L444–460 calculates hold/mass at physical scale (with lean addition); L562–577 only visits moving prefix, excludes firm, then tests plane band; L628–632 require every support represented, L825–845 require both cages to match. L1806–1811 returns sorted finest point array.
- With unchanged dimensionless core fractions and equal physical scale, structural hold per mass ∝ h^-2: a 3x finer grid increases this normalization by 9x. Classification can therefore change even with the same physical material. Actual voxel fractions may differ, and observed zero movement does not alone prove point classification; no claim every point's hold is exactly 9x. The native candidate fine failure didn't record raw per-point hold, part weights or moving_points. This is a strong clue, not confirmed classification.

Next native diagnostic: record internal moving prefix count, geometric band count in that prefix versus sorted still suffix, hold/mass histogram before/after lean, weights/thickness, selected count and mask per recipe. Validate against actual current opt-in fine grid and compare both ordinary/fine for identical support. Do **not** just widen the band or lower FIRM globally; moving above the support can relax the wrong layer and break other constraints, and changing global firmness breaks zero behavior. Verify actual physical support provenance and hard joint constraint separately. No merge/default change.
