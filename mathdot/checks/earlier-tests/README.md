# Were the earlier tests done correctly?

Checked on 2026-12-30 by Claude in the cloud, for the research from before the applied-research batches. Engine: `mathdot-4.8` at 880e4780c3, built on Linux. Control: official Godot 4.8. Pictures came from a software renderer, so they say whether a result is right, never how fast it is.

## Result

The tests were mostly done properly, and what they say about correctness holds. What they say about speed is weak. Three ideas failed on the graphics card because of faults in the tests or in small helper formulas, not because the ideas are wrong.

- **What ran where:** about 60 research folders record real runs on the Radeon RX 9060 XT. They tested correctness, crashes and pictures. Most speed ideas were only calculated on a processor.
- **Records:** all 85 commits and files that the write-ups name exist. Averages that were recomputed from saved data match.
- **Calculations run again:** 398 attempts. 246 gave the same numbers, 36 differ only in timings, rounding, equal choices, or because a script was paired with the wrong file. 70 had no saved result to compare, and 46 needed inputs or ran out of time, so those 116 are not verified.
- **Engine tests:** 1,680 cases run, one failure, `resolve_hostname`, which needs IPv6.

## Merged features, run again

| Feature | Official Godot | Mathdot |
| --- | --- | --- |
| Capsule contacts, wrong cases | 12 | 0 |
| Small sphere entry, wrong cases | 9 | 0 |
| Mirrored bones with normal maps, brightness error (of 255) | up to 119 | at most 1, with the option |
| SDFGI from a plain background color, mean error | 0.0443 | 0.0003, with the option |
| Metal at grazing angles, mean error | 0.00387 | 0.000045, with the option |
| Dielectric at grazing angles, mean error | not run (option off: 0.00693) | 0.000043, with the option |

The last three rows match the numbers that were recorded on the Radeon. The raw data for mirrored bones had never been saved, so this run is its first confirmation. One control in that test differs from official Godot with the option off: a bone squashed to 2^-24 of its size. No real character has one.

## Weak points

- **Static bone bounds:** the isolated step takes 0.75 to 0.82 of the time, but whole frames show no steady gain (0.87 to 1.18). Two equal settings differed by up to 40% in one block, which the write-up doesn't say.
- **"No slowdown in the game" on 2026-12-29:** single pairs of runs, so a loss below about 25% would go unnoticed. The runs on 2026-12-28 repeat within about 1%, but the features were off or may not have been used by the scene.
- **Cutout textures, "88.9% less error":** that compares with plain mipmaps. Against Godot's own Preserve Alpha Coverage it is about 56% less.

## The three failed graphics card tests

`make_fixed.py` copies each test twice, untouched and repaired. Rows, expected values and limits are the same in both.

| Test | Failures, untouched | Cause | Failures, repaired |
| --- | --- | --- | --- |
| `bilinear-pom-first-root` (exact parallax depth) | 111 | The upload cut heights off where the reference rounded them. Three more rows on the Radeon fit a division that comes out one step below 1: forcing that here gives the same rows and counts | 0, also with the division forced |
| `stable-hg-sky-phase` (sun glow) | 134 | `atan()` is too coarse for a result that is divided by about 6e-8, and `fma()` rounded twice | 0 |
| `anisotropic-ggx-half-product` (half precision highlights) | 0 here, 98 on the Radeon | Multiplying in another order overflows. Forcing that order here gives the Radeon's 49 rows and its count of 305 exactly | not proven, needs the Radeon |

The [earlier diagnosis](../../research/bilinear-pom-first-root/gpu-diagnosis/README.md) of the first and third had already pointed at the rounding and the order. It was right, but never run in an engine.

These tests cover formulas, not a finished feature or its speed. The next step is to run the repaired tests on the Radeon, about a minute in all:

```
python mathdot/checks/earlier-tests/make_fixed.py NEW_FOLDER
godot --path NEW_FOLDER/<name> --rendering-method mobile --rendering-driver vulkan --script res://run.gd
```

Expected: the three `-original` copies fail as before (118, 124 and 98 checks), and the three `-fixed` copies pass.

## Not checked again

The ideas on hold for spotlight softness, particle drag in 2D and binary materials, and every timing on the Radeon.

## Run on the Radeon

2026-12-30, Radeon RX 9060 XT, Vulkan, Windows. Outputs: [radeon-9060xt](radeon-9060xt).

| Test | Failures, untouched | Failures, repaired |
| --- | --- | --- |
| `bilinear-pom-first-root` | 118 | 0 |
| `stable-hg-sky-phase` | 124 | 50 with the first repair, 0 with the second |
| `anisotropic-ggx-half-product` | 98 | 0 |

The first repair of `stable-hg-sky-phase` gave infinity where the sun and the view were almost parallel at `1 - g = 6e-8`. Rows failed where `w = d*d + a*term` was below about 2e-13, and passed above it. `w * w * w` drops below the smallest normal 32-bit number there, so the driver most likely computes `1 / (w * sqrt(w))` as one over the root of `w * w * w`. The driver's machine code wasn't read. Multiplying by `inversesqrt(w)` three times, each marked `precise`, gives no failure and a largest error of 8.6e-7.

**For other engines too:** write `x / (w * sqrt(w))` as three `precise` multiplications by `inversesqrt(w)` when `w` can be smaller than 1e-12.
