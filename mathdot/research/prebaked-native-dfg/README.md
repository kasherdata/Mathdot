# Prebaked Forward+ Schlick DFG review — HOLD

Candidate engine source: [review/prebaked-native-dfg](https://github.com/kasherdata/Mathdot/tree/review/prebaked-native-dfg), commit 389e47aa3a765f63f259b2f3c430804d86ba12b6. **Do not merge the renderer option at this stage.** The default-off original safe-radial correction remains the production candidate. The new table is more accurate at its authored centers, but fixed linear-clamped coordinates leave a real near-grazing failure case. No broader engine change is included in this evidence commit.

## Source and native material validation

Independent reviewer checked the committed C++ array byte-for-byte against the first 65,536 bytes of the previous validated offline result. All 16,384 pairs finite, 0≤A≤B≤1; B min .31103515625, max 1. Source checks allocation, byte-vector resize and upload success, releases failed candidates, and falls back to original safe-radial option when applicable. Destructor guards valid RIDs; the uninitialized shader object owns no versions. Forced upload failure still untested. Candidate binary SHA256 B48360330DE1FA31B3AC513CCB325CB16095B87889EAB7078F160CA08B088E0F; Windows Radeon RX 9060 XT, Vulkan 1.4.367 Forward+.

14 actual 1280×720 calibrated material launches; 60 coordinate tiles each, 180 channels per metal/dielectric matrix. Same-screen white metal control sets effective linear sky radiance; comparison uses independently integrated native Schlick A/B at intended aligned coordinates. Both off modes match previously measured original images exactly; both enabled modes produce the same image. White metal, toon and unlit controls bit-identical. No validation warnings/errors in material logs.

| Material | Safe runtime mean error | Prebake mean error | Improved/equal/worse |
|---|---:|---:|---:|
| Metal | .001696819 | .000827706 | 46/134/0 |
| Dielectric | .001859562 | .000422281 | 66/114/0 |

Eight isolated real-game launches, four modes x two scenes, 360 measured frames/run = 2,880 frames. A previous promoted baseline default; B candidate default; C candidate legacy safe; D candidate prebaked+safe. All completed without errors; same pre-existing SSR deprecation warning. Matched camera/workload; phase median GPU ~6.68–7.38ms in high-load scene and ~3.32–3.39ms in town. No meaningful timing claim; non-deterministic gameplay pixels and small object-count differences prevent pixel equivalence inference. These are stability/performance smoke tests, **not** a truth reference. Only public anonymized aggregate statistics and image digests, never private game assets. Test-only configuration restored byte-exact.

## Independent arbitrary-coordinate gate — failed

Reproduce synthetic math gate with Node:
```sh
node arbitrary_coordinates.mjs . ../native-dfg-compact/dfg-rne-128x129.rg16f
```
`clamp_old.bin` is the 65,536-byte synthetic actual Radeon legacy-safe LUT, SHA256 b81ab739bf49f8821f73bd174e1291860afd3fa20538435767d808d5db962188. The candidate table is the first 128 rows of the existing offline artifact. Hardware-equivalent bilinear clamp emulation uses the production sampling coordinates; independent clipped-u reference uses q48→q96 with q192 fallback and exact r=0. All 736 queries converged. F0 examples use same multiscattering color formula, not actual GPU readback. This intentionally tests arbitrary coordinates rather than interpolation against the baked center values.

| Test group | AB max-channel mean safe→bake | Better/equal/worse |
|---|---:|---:|
| Uniform 256 | .005388→.00009177 | 256/0/0 |
| Cell midpoints 128 | .005792→.0001434 | 128/0/0 |
| Log grazing/smooth 256 | .030236→.019686 | 239/0/17 |
| Edges 96 | .023480→.014207 | 76/12/8 |

Most cases improve, but at NoV=.0001467793, roughness=.0275512, error increases .02918595→.11431100 (delta .08512505). Worst compensated dielectric regression near this point +.0813458. This is material, not merely binary16 rounding. Ordinary uniform accuracy gains and clean real-game smoke do **not** justify merging an option under the consistent-win requirement. Explore adaptive coordinate warp or separately validated edge supplemental table; require fresh off-grid and native interior/edge material controls. Runtime startup cost not measured; do not claim speed gain.

Files: exact synthetic LUT; standalone arbitrary-coordinate oracle; raw aggregate summaries; reusable calibrated material fixture and analysis. Material raw captures local, public results only. Re-run source branch separately from stable; no default change. F82 remains off; idea137 untouched.
