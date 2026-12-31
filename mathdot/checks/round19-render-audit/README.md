# Research update: renderer audit only (#138, #139, #141)

Audit of owner-supplied archive `mathdot-briefs(2).zip` (SHA-256 `9ae411b1cca509b7666f1aed892da3d6a02c8f17362f8d87265002765b73cbd2`) against Mathdot 4.8 `b9468885924495e68178aa0a6db6cafec8b53f2d`. The archive adds briefs 138–141, and revises brief 137. **No renderer implementation**: no core shader patch applied, no change to defaults or integrated F82; 137 explicitly stopped per owner feedback from actual GPU testing, untouched. 140 is independently reviewed as an optional application asset under `mathdot/tools/clear-sky/`.

## 138: SDFGI sample directions and normalization

A dry patch check passes. Independent numerical evaluation of 16,384 radial strata gives original hemisphere sampling `E[|y|] = 0.462670`, `E[y²] = 0.297358`; proposed equal-solid-angle sampling `y=1-u` gives 0.5 and 0.3333333330 (uniform hemispheric values 1/2 and 1/3). Correction from 16 to 4π in the relevant normalization is mathematically plausible (ratio 1.2732395), consistent with the proposal's overbrightness observation.

Remaining gates: the even temporal history alternates hemispheres, so full-history angular statistics alone do not establish transient lighting quality. The zero-slope fallback `-ray_dir` is a heuristic, not independently validated geometry. Grid anisotropy, transformed normals, thin occluders, leakage and temporal accumulation need real renderer scenes. The fog correction factor 4/π preserves a uniform average, not every anisotropic or dynamic light distribution. Changing globally perceived brightness can require retuning assets; no unqualified brightness/performance win. Defer integration pending paired native graphics tests and opt-in/compatibility decision.

## 139: split rough reflection lobe

The supplied patch does not dry-apply to the current `scene_forward_clustered.glsl`, where the integrated F82 implementation also changes reflection logic. Across the proposed coefficient grid, `t` spans 0–0.42276, `q` 0–0.871 and `w` 0–1. At roughness 0 the weight of the wide lobe is zero, but the extra lookup is still present in the proposal. At roughness 1 the wide weight is 1. Reuse of existing ambient texture lookup is not generally equivalent: bent normals and anisotropy can change `indirect_normal`, ambient LOD uses derivatives whereas the proposed wide lookup uses its own LOD, and lightmapped/ambient-disabled paths do not necessarily have a reusable ambient lookup. Extra texture reads and F82 energy interaction are unmeasured. The archive also reports small low-roughness losses, not a monotonic quality improvement. Defer; do not port this patch just because static fit metrics improve.

## 141: spot-light penumbra distance

A dry patch check passes. For positive near plane `n`, finite light range `R`, blocker `b` and receiver `r`, reverse-depth `d=n(R-b)/(b(R-n))` yields

`d * (r/R) * (R/n - 1) - (1 - r/R) = (r-b)/b`.

Independent example `r=3, b=2, n=.025`: for ranges 6, 12 and 30, the corrected expression is 0.5 each; old expression −0.496, −0.242, −0.089, respectively. Corrected range-relative radius scaling in that example is invariant (1/6). This is strong point-blocker algebra evidence, not proof of penumbra appearance. Averaging depth corresponds to a harmonic blocker distance; broad/mixed blockers, receiver bias, near/range degeneracy and atlas clipping remain practical gates. Actual card feedback on the previous shadow proposal is a strong reason not to integrate a new shadow shader without direct graphics review. Read-only audit, defer.
