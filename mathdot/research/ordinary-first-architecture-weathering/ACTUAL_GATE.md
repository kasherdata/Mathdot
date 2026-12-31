# Actual visual gate — HOLD new weathering algorithm

Actual independent original unchanged 6m×3.8m plaster façade (three open arches, explicit ledges; 1,812 vertices,453 faces) at 640×360, Cycles CPU 48 spp fixed seed278, common light/camera geometry. Actual verified CC0 Poly Haven aged plaster diffuse/normal/roughness provided by Rig. Three same-size 512² RGB/roughness maps, common normal, same material palette; aged stock, ordinary manually site-aware weather mask, candidate exact authored geometry drainage mask. No new runtime material or engine changes. Rig source images archived separately, exact hashes below.

Candidate source fixed before render, 9238484f356e288bd967fd9bf625c8d3dd9d38d7: actual analytic arch/front chart, declared coping/ledge, explicit rain angle sampling, positive directed runoff deposition, known void exits, optional 8% authored lip return (not unmeasured physical claim). Actual 512² mask conservation residual −2.22e−15 (incoming8.7093, deposit5.7999, exit2.9094); zero ideal-lip control residual −1.78e−15; 128–1024 grids max |residual|3.56e−15; 512→1024 averaged interior mask RMS .00556 (empirical, resolution affects fixed-neighbor spread, no general invariance theorem). Raw combined mask mean .27577, 167,674 solid texels. Local bound from Cross GLn source-body positive recurrence can bound future deposits with h≥d_B+Pᵀh; not used as full visibility proof or claimed novel weathering. Correct mass accounting is not evidence of aesthetic gain.

Rig matched each candidate mask component mean to independent manual authored mask within4.4e−14, actual runoff/damp/dust means .05164/.03637/.03351. Candidate max runoff .115 vs manual .604, dust .0827 vs manual .3494; thus broader dilute geometry effect, not stronger localized streaking. No post-holdout adjustment. 

Independent inspection of actual full-frame renders at literal 1:1: aged plaster alone already looks naturally mottled. Manual and site masks yield subtle mostly lower-wall/ledge variation, nearly indistinguishable. Manual local runoff streaks marginally more concentrated; candidate no obvious visual win. This is not an actual native Godot GPU render. Actual full RGB frame absolute display-code stats:

| Pair | RMS codes | Max code | Fraction any RGB >8 |
| --- | ---: | ---: | ---: |
| manual vs aged | .983828 | 14 | .00321615 |
| site vs aged | 1.086781 | 17 | .0078125 |
| site vs manual | .594728 | 9 | .0000043403 (one pixel of 230,400) |

Actual baked texture independent solid-texel RGB RMS manual−aged2.24698, site−aged2.43016, site−manual1.28206; .05725% site-vs-manual pixels max channel >8 codes, mean difference −.00112. Actual render hash receipt: `render_independent.txt`. Original shot comparison was actual plain Godot public placeholder, not a defect in Godot. Strong ordinary licensed plaster texture already removes most gap.

**HOLD** new algorithm/engine integration. Existing art methods suffice on this task. Optional deterministic mask as initial art-assist only for explicitly authored wet exposure geometry, no authoring-time experiment or savings measured; no claim physical weathering realism. No new shader, no mesh/relief changes, no user PC. Stop rather than retune/inflate dirt. Actual native Godot comparison not performed and no actual performance/VRAM measurement. 
