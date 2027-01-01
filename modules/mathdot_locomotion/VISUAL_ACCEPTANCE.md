# Actual visual acceptance and repairs

**No native Forward+ screenshot or linked Mathdot execution.** The reattached cloud has no display/Xvfb executable or Vulkan ICD directory, and earlier Xvfb listening socket was denied; no attempt to bypass, no owner PC. Instead we filmed the actual stock Godot 4.8 headless demo using the explicitly selected script oracle. These are real evaluated poses, not a separately animated model, simulated image, or generated illustration. The film is an independent CPU perspective z-buffer viewer (opaque flat material/shading); it is not Godot's renderer, does not represent lighting quality, and uses the exported full-detail surfaces rather than Godot's native LOD choice. Renderer acceptance remains open.

## What we actually saw

We recorded every 60 Hz evaluated actor pose (262 frames per path/matching demo and 193 transition frames) through a read-only final SkeletonModifier3D before Godot restores upstream bone transforms. Exact original skin bind matrices, bone transforms, mesh topology, per-vertex weights, materials and actor transforms were serialized. Film samples every third frame (20 fps), in order without interpolated poses; perspective field of view 40°, same tracking camera convention at ~14 m and close (~5.4 m); optional oblique closer profile aids gait inspection. The floor/grid is a diagnostic reference at the demo's actual floor top (−0.025 m) and camera is reconstructed from midpoint as in demo rather than a native screen capture. The before/after geometry is identical in the primary tests. Color rings mark locked ankle targets; red means unreachable, green means reported locked. The whole frames preserve game scale. Inspected ordered contact sheets and individual frames, and saved silent continuous films for review. No claim of interactive video playback on this cloud.

![Original vs repaired redirect, actual recorded mesh and poses](visual/images/match-close-redirect.jpg)

![At 14 metres, the original immediate snap and repaired gradual turn](visual/images/match-game-turn.jpg)

![Closer turn comparison](visual/images/match-close-turn.jpg)

![Stop-to-idle comparison](visual/images/match-close-stop.jpg)

[Matching before vs after, game distance film](visual/images/match-game.mp4) · [Close film](visual/images/match-close.mp4) · [Original Part 1 clip-switch film](visual/images/transition-close.mp4)

## What was wrong, and what changed

1. **Exact 1.464 cm miss reproduced**, from the old committed test with an added diagnostic, frame 66, time 1.100 s, left leg, mode START, clip start_r, clip time 0.9, contact mask 3. Captured world target (2.594028, 0.177239, −0.98); actual left ankle (2.604048, 0.18774, −0.981926); measured miss 0.0146408901m. The game had abruptly redirected sideways while the preceding support ankle was still planted. It was a path step, not a new motion-match acceptance or a silent target retarget. The separate original real demo film has a slightly different first-time origin and placement, so at t1.067/1.083/1.100 it reproduced **three** errors, 1.42/3.29/5.17cm, with independent hip-to-target distances 0.784/0.803/0.822m and 0.770m actual link reach. A rigid 0.770m leg cannot reach those targets. The old test log is retained.
   Repair: a bounded cosmetic pelvis support offset towards the retained stance target during a start/redirect, max 8cm in skeleton units, rate at most 1.6 units/s, 4cm reach margin. It is not a ground solver and cannot make arbitrary future trajectory physically feasible. Never adjust the authoritative game actor or move a retained contact to make a pass. Large impossible contacts still reported, as the original 3m teleport regression shows. Final stress path and matching demos report zero unreachable retained targets; both actual before/after cases retain exactly the same target while a lock persists. The revised original test has zero unreachable, 323 feasible consecutive retained samples (0.201mm max).
2. **Turn snap and cross-foot jump.** At t2.317 the game heading jumps immediately by 1.8 radians. That is legitimate gameplay, but it also abruptly rotated the visual pelvis/shoulders. Preserve prior visual world heading on a >0.25rad actor-yaw discontinuity, decay the offset at at most six rad/s, keep game yaw and input immediate. Pelvis yaw toward movement settles to zero when stopping so it doesn't remain twisted from an old sideways input. A new planned swing starts from that leg's own last displayed world ankle/rotation, not a shared previous swing point from another foot. Newly acquired support in a planned step starts from that foot's last actual displayed pose. Existing lock never rebases.
3. **Stop pop.** The original solver subtracted the authored 15cm visual-root offset *after* Part1 history sampling; leaving stop→idle restored the uncorrected historic position for one frame. The end cancellation now runs before history, and the corrected root persists across the next inertial join. Path release extends its existing blend from 80 to 140ms, reducing the foot snap after an abrupt redirect. Ordinary non-path gait retains 80ms.
4. **The original visible fixture is not a convincing human.** Detached center-of-joint blocks, straight T-pose arms, deep knee crouch, stiff ankles and exaggerated stress clips. Compare real consecutive photographs from [Eadweard Muybridge, Animal locomotion plate 44, Library of Congress](https://www.loc.gov/item/92502807/) (1887). We directly inspected the public photograph, not committed. The subject walks whilst handling a hat, so it is a useful leg/torso rather than arm-swing comparator: alternating extended support and swing, toe roll during push-off, near-upright body. The original fixture's permanently flexed knees and motionless horizontal arms are conspicuously artificial even at 14m. The optional `--human` demonstration uses a separate original clothed articulated cuboid mesh with connected limbs, actual foot silhouettes, more extended authored knees preserving original ankle goals, and opposite arm swing. It uses the same ordinary clip sampling, node, and actor path and keeps the original test fixture/films intact, so does not hide the repaired algorithm changes. It remains a block mannequin, not photoreal animation or production motion-capture validation. Locked ankles are not heel/toe roll; the real photo shows a gradual foot pivot which is absent here. Rigid shoe geometry and same-foot locked orientation remain limitations. Real character assets, toe bones and authored turn/start/stop motions are necessary for production visual acceptance.

![Optional human at close distance](visual/images/path-human2-close.jpg)

![Optional human in oblique profile](visual/images/path-human2-side.jpg)

![Optional human at gameplay distance](visual/images/path-human2-game.jpg)

[Human: game view](visual/images/human-game.mp4) · [close](visual/images/human-close.mp4) · [profile](visual/images/human-side.mp4)

## Independently measured from actual recorded transforms (stock oracle)

All distances metres, per 60Hz evaluated frame. The ordinary/hard baseline is unchanged. Max joint step covers pelvis and both hip/knee/ankle positions, not skin stretching; no arbitrary dynamic ground/heel model.

| Actual path | Max joint step before→after | Max pelvis step before→after | Max ankle step before→after | unreachable before→after |
|---|---:|---:|---:|---:|
| Part3 path | .48408 → .09192 | .15000 → .04099 | .40288 → .09192 | 0→0 |
| Part4 motion matching | .48408 → .09815 | .15000 → .04092 | .43242 → .09197 | 3→0 |
| Revised optional mannequin path | independent authored comparison only: .11943 | .04261 | .09118 | 0 |
| Part1 ordinary hard switches → inertial (unmodified) | 1.39106→.16631 | .08816→.01809 | 1.39106→.16631 | no lock |

Independent evaluated posed ankle vs retained-target maximum .207mm in final path and matching films. Target change across consecutive lock frames exactly zero. The optional mannequin is .268mm max and zero unreachable; matching chose one valid pose and seven fallbacks. Not a universally smooth walk: max ankle step ~9cm (still fast at 60Hz); the revised stress path and stylized mannequin remain visibly artificial in close profile. Actual lowest locked sole vertex stays 9.99mm above the flat floor on original stress mesh, 4.96mm on optional mannequin. Unlocked swing vertices can penetrate floor 3.84cm (stress) or 2.10cm (optional mannequin) despite perfect ankle locks. The engine's existing ground-foot planting must be integrated/tested to correct sole contact; we deliberately do not duplicate terrain/ground solver. Not accepted as real person, nor universal reach guarantee. The current locomotion authoring and contact-bake convention assumes a -Z-facing skeleton; a +Z asset needs explicit suitable reorientation before bake or an additional forward-axis adaptation and test. Don't imply +Z native support. No current GPU/runtime performance claim; prior standalone and headless CPU timing only.

Earlier 15,781 Part1, 86,745 Part2, 51,452 Part3 and revised Part4 2,170 headless checks pass, and all native module translation units compile. This reuses all previously published source tests. No new main changes.

## Reproduce

Build engine runtime to test native implementation; substitute actual console executable for GODOT. The existing renderer demo commands still work, and this opt-in additional visual fixture can be used with either Windows rendering driver:

    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver vulkan -- --match --human
    GODOT --path modules/mathdot_locomotion/demo --rendering-method forward_plus --rendering-driver d3d12 -- --path --human

For deterministic capture, actual stock Godot reference:

    godot --headless --path modules/mathdot_locomotion/demo --fixed-fps 60 --max-fps 60 -- --reference --match --once --record=/absolute/existing/output/match
    godot --headless --path modules/mathdot_locomotion/demo --fixed-fps 60 --max-fps 60 -- --reference --path --human --once --record=/absolute/existing/output/path
    python modules/mathdot_locomotion/visual/film.py /absolute/existing/output/match /absolute/existing/output/frames --stride 3 --size 640 --close
    python modules/mathdot_locomotion/visual/audit.py /absolute/existing/output/match

Recorder outputs per-actor JSONL; exact original captures are in [visual/records](visual/records/) as compressed pairs (each ZIP has prefix_0.jsonl and prefix_1.jsonl, unpack into separate directories). The only third-party visual reference remains linked above; all archived mesh, pose and film data are original synthetic project fixtures. Run at gameplay resolution and close with linked native on an actual rig before deciding whether to ship. Renderer screenshots, real character realism, +/-Z authoring, terrain and native timing remain outstanding.
