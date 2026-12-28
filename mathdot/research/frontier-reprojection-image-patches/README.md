# Gram conditioning and multiple-path synthetic image registration

Original benign frame-history reliability experiment extending frontier-multipath-reprojection's abstract tuples to actual analytic synthetic image patches. The conceptual prompt is consistency of alternate transformation paths and Gram information highlighted in the Riemann proof research note, not a use of the proof or a new optical-flow theorem. Lucas–Kanade translation fitting, structure-tensor conditioning and forward/back checks are established numerical ideas.

Run `node benchmark.js > results.json`. Six image families, each 180 training and 360 independent heldout patches (1080 /2160), continuous synthetic 2D images at t=0,1,2 with known translational motion and analytically generated image samples. 7×7 patch and eight bounded iterations, finite difference image gradients. Families: rich multi-direction texture, one-dimensional oriented stripes (aperture), ambiguous highly periodic texture, occluding foreground in third frame, brightness changes and low contrast with temporal high-frequency pseudo-noise. Ground truth labels direct displacement within .35 units and target center visible. Visibility is center-only, not a full occlusion mask; genuine good centers can sit in patches straddling a discontinuity. Estimate direct 0→2, reverse 2→0 at predicted point, and path 0→1→2 with second estimate from the transported center. Rank measure is smaller eigenvalue divided by trace of final 2×2 gradient Gram matrix, plus absolute min eigenvalue candidate. All measured errors refer to synthetic direct correspondence, not output image quality. Reject/fallback only, not motion correction.

## What 95% retention means

The reference accepted 253 correct training matches. We require the filter to retain at least 241 **of those same matches**. An equal or higher count can hide lost matches if the new filter also admits different correct ones. The minimum follows from integer arithmetic, `20 * retainedGood >= 19 * baselineGood`. The requirement applies on training data only.

We still minimize false accepts on the original grid, breaking ties in favor of more accepted good matches and then the first grid entry. The training split is generated and tuned before scoring the unchanged held-out split. Both use the original seeds. These are 2,160 previously reported held-out patches, including 637 good and 1,523 wrong matches.

| Method | Train good | Train retained | Train wrong | Held-out good | Held-out retained | Held-out wrong |
|---|---:|---:|---:|---:|---:|---:|
| Basic | 253 | 253 | 487 | 520 | 520 | 989 |
| Tuned basic | 250 | 250 | 451 | 511 | 511 | 917 |
| Rank | 241 | 241 | 262 | 487 | 487 | 553 |
| Cycle | 241 | 241 | 225 | 496 | 496 | 456 |
| Both | 241 | 241 | 215 | 487 | 487 | 447 |
| Both, count constraint only | 243 | 235 | 55 | 508 | 481 | 127 |

The combined filter accepts 470 fewer wrong matches (51.25%) and 24 fewer good matches (4.70%) than the tuned basic filter. It preserves 487 of 520 formerly accepted good matches on held-out data (93.65%). In the stripe family it rejects all 13 valid matches. It accepts 82 wrong periodic matches and 345 wrong low-contrast noisy matches. It keeps all 15 good low-contrast matches. The per-family results matter for any choice of fallback.

### Why the earlier result differed

The previous floor rounded the minimum down to 240. The former combined setting accepted 240 good training matches, of which 232 overlapped the baseline. It accepted 499 good and 119 wrong held-out matches. That result did not meet the stated training constraint.

For comparison, `bothCount` requires at least 241 good training matches in total and allows substitutions. It loses 18 baseline matches and gains 8 others in training, so it fails the identity requirement. On held-out data it accepts 39 brightness-related false matches versus 20 for tuned basic. Both accept zero occlusion-related false matches. For tuned basic, rank and cycle the two criteria selected the same parameters.

Run `node verify.js` to check the saved study, quota boundaries, a substitution counterexample and exact sample membership. The default verifier permits bounded platform variation only in explicitly listed nonnegative finite `ss` and `rms` fields (absolute `1e-13` plus relative `1e-12` times the larger magnitude); all other values, types, keys, counts and parameter selections remain exact. `identity_masks.json` stores good-label and accepted-row bit masks for each split/method in original deterministic sample order, four rows per hex digit with the earliest row in the low bit. Exact masks prevent substitution of different samples even when aggregate counts and overlap counts match. Negative controls reject changed counts, changed parameters, a same-count membership swap, excessive floating error, and negative squared sums. `node verify.js --strict` additionally requires byte-identical serialized `results.json` (for reproducing a pinned toolchain). The historical `initial.js` and `initial-results.json` remain unchanged. They used the earlier residual and noise model and the earlier floor rule. Treat them as exploratory.

These are synthetic correspondence counts. They leave rendered image quality, motion estimation cost and hardware behavior open. A useful follow-up is to measure fallback quality and cost on rendered frames with known motion.

Independent audit: reran both old base and corrected PR sources in a separate V8 environment; generated sample arrays were identical to each other and all saved discrete results matched. Independent enumeration of 8,300 grid candidates reproduced every selected parameter tuple and the 10,001 quota boundaries. Compared corrected output to checked-in JSON: 62 numeric differences, exclusively `ss`/`rms`, maximum absolute difference 8.185452315956354e-12; old output had 53 such differences. Exact synthetic identity masks are from this independent rerun. The tolerant comparison and negative controls were exercised against those regenerated rows; local Node wrapper should also be run in actual target toolchains. No change to benchmark, saved results, tuning, or research conclusion.
