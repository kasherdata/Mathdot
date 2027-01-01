# Native validation: default-off warped Schlick DFG

**Candidate source:** [review/warped-native-dfg](https://github.com/kasherdata/Mathdot/tree/review/warped-native-dfg), exact commit 2329a8fab9dea8bd2ddf0223784d89868b20b54d. The six source blobs match the review; five local compile inputs verified Git hash before build. Windows RX 9060 XT, Vulkan 1.4.367 Forward+; candidate executable SHA256 F5D2F042F05E5987458C6B05DD5AE659F9CD0F718C3871D144DCDD1136EED557. Build 32.54s, incremental, no driver changes. Default option false, safe radial fallback retained, F82 opt-in unchanged; no runtime invention of a general controller. Same 64 KiB table and one sampler lookup, three extra sqrt operations for enabled shaders. The actual upload is checked before shader compilation and new coordinates are selected only if the uploaded RID is valid. Legacy inverted Y sampling exact when disabled or fallback. Native shader read source grep: only Forward+ call scene_forward_clustered.glsl:2377 and binding17; no Mobile DFG sampler consumer.

## Native synthetic material grids

28 actual render launches. Two fixtures produce calibrated constant-white-sky tiles, authored NoV and roughness, no AA/roughness limiter. White F0=1 sets effective linear radiance near .25. Edge grid 150 tiles with real HDR format 14; half-ramp value .5 exact, read linear values. Center grid 60 tiles RGBA8 format4; inverse sRGB conversion. Independent q48/q96 native Schlick reference at each tile. Same screen F0 colors metal(.2,.5,.8), dielectric(.04,.04,.04), controls white/toon/unlit. Errors in linear RGB, not image fidelity claims for arbitrary lighting.

| Grid / material | mean safe runtime → warped | max safe → warped | improved/equal/worse |
|---|---:|---:|---:|
| 150 grazing tiles, metal | .00386213 → .00004727 | .055269 → .0003301 | 408/38/4 |
| 150 grazing tiles, dielectric | .00690922 → .00004249 | .066415 → .0003629 | 414/18/18 |
| 60 aligned center tiles, metal | .00169682 → .000827706 | .015793 → .002516 | 46/134/0 |
| 60 aligned center tiles, dielectric | .00185956 → .000422281 | .018590 → .002308 | 66/114/0 |

No channel regressions >.001 absolute linear output. Largest strict regression about .00024414 (under two HDR half steps in measured brightness), due accidental old cancellation at extreme grazing. Not a universal strict mathematical win; existing disabled path exact, tested practical tolerances and all material-group mean/max improve strongly. HDR white control changed 78/450 channels by at most .00012207, one half step near .25, ramp exact; LDR white/toon/unlit exact; HDR toon/unlit exact. Both raw/safe enabled modes render equal for each lit material; disabled raw/safe center results exact to previous promoted engine. No material diagnostics. `material_results.json` includes per-channel count and worst cases. Native actual HDR fixture tests specific previously bad coordinate and sampling endpoints.

## Real-game gate

Eight actual launches on isolated copy, 2 scenes × four modes, 360 measured frames each; 2,880 frames total. A previous promoted safe-radial engine default off, B review engine default off, C review with native safe radial, D review warped+safe. All pass, no errors, same existing SSR deprecation warning. Fixed camera conditions with independently varying scene objects; phase medians ~6.68–7.40ms high-load scene and ~3.31–3.40ms town. No meaningful slowdown established and no FPS improvement claim; first on process may compile different shader variants. Matched camera, approximate workload, no assertion of deterministic image equivalence. Only aggregate stats/digests, no private game assets. Test-only override restored byte-exact. User game checkout untouched.

## Forced failure and F82 controls

Two disposable **compile-time-only** source variants (not committed, no runtime testing control):
1. Replace `RID candidate = RD::get_singleton()->texture_create(format, RD::TextureView());` with default constructed `RID candidate;` to simulate allocation failure.
2. In the actual checked update condition, append `&& false` after update success and texture validity, so completed upload is rejected and owned RID released.

Build each variant, request warped option, check both legacy raw/safe settings with metal and dielectric center fixture. All eight images byte-identically match corresponding disabled render; expected one warning explicitly confirms fallback, no errors. Forced allocation test binary SHA346226E6DF198A9257144B792B3D9BA0409142B9A133D3507CFD23C705C88B2D; forced upload SHA664447A6462F85F282CA045193CA98BDEAF6963CD7A3DDE9FB98DE947A98C8A6. Restored exact source Git blob c81df527047daf392f6e786eddb7ea2c8e8ea76e and candidate executable SHA above. This tests explicit failure, not device loss.

F82 separately authored material control (four launches): full metallic F82 option exact on/off PNG; mixed metalness F82 has 33/180 changed channels, peak 2 display codes, finite pixels, no error. Mixed lobe intentionally retains some legacy A/B contribution; this is compatibility smoke, not an independent F82 truth claim. F82 remains opt-in and never enabled by this change.

Recommendation: merge **only** this distinct default-off warped option and evidence under the practical no-material-regression gate, not previous aligned-only held review. CPU mathematical tests and actual native fixtures retain strict sub-tolerance counterexamples. No startup time win measured, no hardware-wide guarantee, no default change. Re-test after changes to native Schlick model, shader sampling, texture format or device. #137 prohibited unchanged; #138/#141 held elsewhere.
