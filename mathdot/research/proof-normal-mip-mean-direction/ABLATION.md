# Normal mip directional ablation and texture-level finite guard — negative held-out result

Companion to guarded native mean-direction fixture, same source and scope in README. Official native Godot4.8 stable6b1d9928d cloud-only Image creation/generate_mipmaps/byte decoding/packed XY model. No GPU, no custom Mathdot build, no import flag or production change. Run `godot --headless --path . -s ablation.gd > ablation.log` for all per-texture records; `ablation-summary.json` and `ablation-selected-texture-records.json` store deterministic summarized outputs. 168 synthetic textures: 84 per RGB8/RGBF, 7 patterns,12 each, same prior 16²/32² authored power-of-two support. Actual source RGB(F) / packed Forward+ XY conventions and near-zero/format/invalid refusals preserved. Prior unguarded RGB-only and mixed interpreted native outputs archived separately for comparison: `test_rgb_unguarded.gd`/`rgb-unguarded-results.json`; `test_packed_unguarded.gd`/`packed-unguarded-results.json`.

## Independent attribution

All variants share original base and no extra texture channels. Native source = actual Image.generate_mipmaps(true). Raw sum = Float64 original decoded XY reconstructed positive-Z vector hierarchy, normalize only stored texel, ordinary component-rounding. Raw sum+XY search = evaluate nearest ±1 code neighborhood of packed x,y using reconstructed angular score, no source direction selection. Raw sum+XY search+gate = same plus preserve source bytes unless stored angle improves. Packing-only = same local ±1 candidate around *source* recursive packed XY bytes, uses raw target solely to choose local code, no replacing source recursive mean by raw-sum direction; RGBF unchanged. Native no-renormalization = existing generate_mipmaps(false), ordinary strong comparator, not a unit-normal chain candidate because shader reconstructs positive Z. All negative previous ordinary RGB analysis retained.

Nearest packed mean angular error across 15,336 eligible stored texels per format (zero/near-cancellation excluded):

| Method | RGB8 mean ° | RGBF mean ° |
|---|---:|---:|
| Native renorm | 2.364159 | 2.078642 |
| Native no renorm | 5.116415 | 5.019172 |
| Packing-only (original direction vicinity) | 2.199814 | 2.078642 |
| Raw sum, ordinary rounding | 0.188566 | 2.346367e-6 |
| Raw sum + local XY search | 0.187735 | 2.346367e-6 |
| Raw sum + local XY + texel guard | 0.187735 | 2.810996e-6 |

Most benefit is preserving original raw sums, not packing search. RGB8 local search slightly lowers aggregate nearest-direction error but not necessarily filtered error. Packing-only offers modest nearest-direction reduction. RGBF direct raw sum angle errors near float precision, per-texel guard avoids tiny individual regressions. These are independent model objectives, not average shading.

## Finite texture-level guard and heldout

One texture-level choice from native or four authored normal candidates; unnormalized native comparator retained but excluded because it violates unit-normal output objective. Train: 96 seeded uniform UV and LOD in [0,max], fractional bilinear/trilinear CPU model, positive-Z reconstruction, explicit clamp, independent direct base-texel footprint mean tables; no candidate reference. Heldout: 192 samples with disjoint seed construction, different five light directions, same known textures. No data-dependent retuning or choice after heldout. All counts use eligible raw mean >0.007. Each direction gate accepts only when no training directional regression >0.05° and total mean improvement at least max(2%,0.01° per sample). Among candidates passing test choose lowest training direction error. Strict additional lighting gate requires no train Lambert absolute-error regression >0.02 and total squared Lambert error no worse than native. Lambert uses actual weighted base diffuse response over corresponding mip footprints, not normal direction. Finite tests do not guarantee between samples or arbitrary lighting.

Direction-only gate accepts **6/84 RGB8** (six narrow normals) and **15/84 RGBF** (12 adversarial patterned,3 moderate). But independent heldout exceeds 0.05° regression threshold on **5/6 and3/15 accepted textures** respectively. Max observed selected regression .10480° RGB8 and .29691° RGBF. Of selected textures, heldout lighting criterion fails 2 RGB8 and12 RGBF. Aggregate heldout means across all textures: RGB8 native11.15637°→selected11.14625°; RGBF native11.84390°→selected6.91311°. These averages hide failures. Strict directional+lighting gate accepts **0 RGB8,1 RGBF**; sole RGBF accepted still fails heldout directional threshold (.12497° max), though heldout lighting screen passes. Therefore HOLD any automatic texture-level use; finite sample approval insufficient. No need to spend scarce hardware testing until explicitly requested authored mean-direction qualitative mode. Retain source behavior.

Ungated authored raw-sum packed candidates reduce average heldout directional errors but regress for individual samples (e.g. RGB8 ordinary-rounding mean6.43098° vs native11.15637° with 1,246 >0.05° regressions, max3.1944°; RGBF mean6.75134° vs11.84390°, 432 regressions, max1.5971°). Local search increases some filtered RGB8 errors despite better nearest target. This is expected: unit-normal averaging, nonlinear reconstruct, and interpolation do not commute. Preserve previous adverse mean Lambert controls too. No universal texture or material claim.

## Future conditional engineering

Only if user explicitly wants offline mean-direction QA, use explicit per-texture visual review or define stronger mathematically certified continuous domain bounds excluding ill-conditioned normals and interpolation footprints; neither current fixture nor finite guard proves these. Hardware tests of BC5/sRGB handling would be separate exact sampler and compressor validation; not queued based on this failed heldout screen. No engine settings change.
