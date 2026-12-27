# Picture improvements for Mathdot: instructions

Read `mathdot/HANDOVER.md` first and follow its rules for building, testing, options and documentation. The ideas are in [briefs-135-to-141.md](briefs-135-to-141.md). Patches, test scenes and scripts are in [checks](checks).

**Task:** add these improvements in this order, one commit each, on a new branch from `mathdot-4.8`. Read each brief in full before you start it.

1. **Brief 136, sharper anti-aliasing in motion:** `checks/round18/taa.patch`
2. **Brief 138, live bounced light (SDFGI) repair:** `checks/round19/bounced.patch`
3. **Brief 141, spot lamp shadow softness:** `checks/round19/spot.patch`
4. **Brief 137, cleaner soft sun shadows:** `checks/round18/shadow.patch`. Sharing must fade out from a sun width of 1.5 degrees to none at 2.5.
5. **Brief 139, rough reflections:** `checks/round19/reflect.patch`. A finished version should reuse the ambient read instead of making a second one. Do that if you can; it may lower the cost.
6. **Brief 140, clear sky:** `checks/round19/sky-ready`. It needs no engine change, so ship it as a ready-made sky with a small example. Clear skies only.
7. **Optional, brief 135, fitted textures:** an import tool, no engine change. Keep the better of the fitted and usual version for each texture.

## Rules

- The patches were made for official Godot 4.8, and Mathdot may have changed the same shaders. Try them with `git apply --check`. If one doesn't fit, port it by hand and keep Mathdot's own changes. Items 3 and 4 edit the same shader file, and so do 4 and 5.
- 136 to 139 and 141 change how existing games look. Make each one a project setting, off by default, unless HANDOVER.md says otherwise. With a setting off, the picture must match the one from before your change.
- Add documentation, and tests where the project has them. Use each brief's "Accept when" as the test.
- Do only these items in this task.
- This repository is public. Add no private code, names or notes. Don't offer the code to the Godot project, which doesn't accept AI-written code.
- Only claim what you ran. If you can't build or use a graphics card, say so and list what still needs checking.

## Measured on a real card

RX 9060 XT at 4K, in ms. These numbers are newer than the briefs, which say nothing was timed.

| Change | Today | Changed |
| --- | --- | --- |
| 136, TAA step | 1.398 | 1.402 |
| 138, bounced light passes | 0.653 | 0.646 |
| 141, surface drawing, one large lamp | 1.011 | 1.140 |
| 137, surface drawing, 1 degree sun | 0.927 | 0.939 |
| 139, full screen of rough metal | 0.623 | 0.667 |
| 140, sky step, against PhysicalSkyMaterial | 0.186 | 0.164 |

All five patches were on together for 139 and 141, so those two may not show each patch's own cost.

## Known limits to document

- 136 shows slightly more shadow grain while moving.
- 138 makes scenes brighter or darker, so lights may need adjusting.
- 141 makes lamp shadows softer, but only for lamps with a size.

## When done

Report the branch name, what you built and tested, what you couldn't test, and anything you changed from the patches.
