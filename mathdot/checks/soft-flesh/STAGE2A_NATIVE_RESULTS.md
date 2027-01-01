# Soft body fixes: first planar glide candidate, failed quality gate

Actual linked engine testing was performed on exact candidate 9a5bc14240980d55ff335ace45574e4b13cb77d7, paired with the exact three legacy solver files at 74044731154752b9cc6398ccb217f29f31a4e033. [Run 53150126371](https://github.com/kasherdata/Mathdot/actions/runs/53150126371), job 164587204492. Build, native tests, import, geometry, candidate and legacy execution succeeded. Final report failed because two opt-in fine-grid cases refused. Archive 18407089307, 71,737,257 bytes, SHA256 79f48b95855d53ac0cd734e0afce6b4e7a80c11358472bcd5cb90011f913a243 was downloaded and verified. Actual Vulkan 1.4.318 Forward+ software llvmpipe, not a hardware timing. Only neutral mechanical test shapes are discussed here. Ten neutral motion videos and their actual time-ordered image frames inspected; no player assets.

## What changed / what did not

| Scene | Actual observed result | Judgment |
|---|---|---|
| Standing / teleport | 28 selected, 0 selected displacement, 0 pad centroid shift | Pass these narrow neutral cases |
| Lean 75° | Peak centroid 8.20/8.56 mm; peak selected tangent 0.146 mm (zero same cage 0.109 mm) | Very little sliding |
| Inverted | peak hanging extent ratio 1.372, centroid 20.73 mm, selected tangent 0.279 vs zero 0.207 mm | No reference acceptance, small interface change |
| Front plate | Volume ratio .9108/.9114 minimum; selected tangent .218 vs .165 mm | Fail 3% target; remains small patch |
| Side plates | Peak selected tangent 34.68 vs 32.31 mm; pad volume .9208/.9198; top 5% edge stretch 1.609/1.617 | Fail volume/stretch and visible crease |
| Release | Similar initial compression; top 5% 1.617, min volume .9198 | Still fold; no reference acceptance |
| Slanted supports | Selected normal displacement up to 21.03 mm inward, tangent 15.44 mm; min volume .9369/.9411 | Fail; selected-plane gap is a proxy, but this is not a certified interface constraint |
| Backward tilt | Peak selected tangent .067 mm; centroid ~3.99 mm | Small movement, not accepted |
| Large downward | peak ratio 1.133 (previous native 1.126), volume exceeds +4.6% | Far below requested form and outside volume gate |
| Fine front/side | Both refused; no selected/actual dispatched glide steps; 404 usual cells and 7856 fine cells | Fail positive preflight. The branch does not yet establish the cause of refusal |
| Rates | Stops max-volume ratios 1.0148 / 1.0346 / 1.0419 / 1.0566 at 20/30/60/120 | Fail stable volume except 20 |

The large normal excursion on tilted supports is not a proof of actual continuum intersection: measured selected cage points relative to the initial rest plane. It does prove the spring-only method cannot claim a hard normal bound. No selected point in measured completed cases leaves the initial soft pad disk, but that disk is **not** a physical support-domain certificate. The original ordinary sequential wall projection and radial clamp do not enforce a joint support constraint.

Actual coarse-cell activation and negative controls behaved: malformed/missing recipe, per-part off and nonrigid owner mismatch refused, per-part on submitted. The mismatch control itself had substantial deformation; refusal is not a volume guarantee. No general automatic recipe or actual curved interface support.

## Legacy parity: still open, not waived

All nine legacy shader variants are byte-identical under system shaderc. Native zero comparisons: standing, inverted, front and side full observed traces exact (4/6); lean and sudden stop differed. Exact rest arrays for all. Old numeric fixture traces 2/5 exact (stomp and ball); shake and squeeze peak scalars close, lean fast gesture peak RMS differed 1.269 vs 1.201 mm. Neither source shader equivalence nor timing ambiguity can waive number-for-number runtime parity. The asynchronous readback has no source frame tag. Same-binary candidate repeat lean also differs (max component .0473 mm). Nearest ±6 observed frames is only diagnostic: exact frames remain 20/301 for lean and sudden stop; lean remaining best-local RMS max .527 mm, stop .138 mm, candidate repeat .00173 mm. That means a simple frame shift does not account for all mismatches. At candidate/legacy lean frame 88 rest point 496 (-.126,-.0252,.0504)m, y displacements .0152281 vs .0001024m, repeat candidate .0152280m; 28 points exceed 1 mm maximum component difference. This merits a real reproducibility investigation rather than assuming readback jitter.

Next before another candidate: tag each existing async save request with originating simulation input sequence and cage generation, return the tag atomically with the captured bytes; run identical repeated old/new controls with same actual sequence and inputs. Report absent/duplicate/out-of-order results explicitly. Capture build-time per-cage admissions and refusal counters (support masks, plane band, each rigidity/weight condition); do not relax the selection guard just to force the fine case. Compare independent generic constraint projection with current normal and collision behavior before tuning material constants. Preserve exact original zero solver. No additional build just to repeat this failing experiment.

Raw native summary, selected-point footprint trace and observed lag diagnostic next to this note. The workflow conclusion is a genuine failed gate; no merge or default change. Stage2A is not complete, and no final three-way film or hardware claim.
