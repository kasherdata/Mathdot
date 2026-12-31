# Ridge Courier — original miniature MCP challenge

**Stage A: blocked for original game authoring, successful genuine local stdio MCP fixed-component proof. Stage B: complete playable source fallback, native headless 16/16 checks, and actual own-game viewport menu/play visual proof.** No part of this original game was authored via MCP. This is a new isolated synthetic primitive game, not an old fixture renamed, not a primary game project, no assets/audio/saves/network, no editor interaction required.

## Play
Use a trusted compatible Mathdot executable:
```sh
mathdot --path <this-folder>/project
```
Start Delivery with button or Space/Enter/R. D/right moves forward along ridge; A/left moves back; W/up moves to far side; S/down moves to near side. Gate 1 is deliberately offset to far side, remaining gates centered. Collect gates 1–4 in order, then green finish within 30 seconds. Falling off or timeout loses. Space/Enter/R or end menu button restarts. Stable following orthographic camera, primitive capsule courier with backpack, numbered open gates and yellow deck edges, contrasting HUD and menus.

## Native test (actual input/physics)
```sh
mathdot --headless --path <this-folder>/project --audio-driver Dummy --fixed-fps 60 --script res://test.gd
```
Native baseline Mathdot v4.8.stable.custom_build.d58d0133b (2026-12-28 10:39:11 UTC), console SHA256 5C91B7F535B9339CC32194DBD25616A4FBB8089CFBD883DD7E84EB71012D1185. GUI companion SHA256 C52B44503F91614E48D52290ACC5FA615465021F127014B117A0A151BF552736. Win/loss paths use Input.action_press/release and actual physics frames, CharacterBody3D.move_and_slide, collision shapes, Area3D body signals, fixed 60-Hz timer, not direct hidden state mutation. The game was developed/run in a separate disposable project and isolated temporary APPDATA/LOCALAPPDATA/TEMP profile.

Final run2 and run3 are text-identical, exit0, 16/16 PASS. Start state x−1,y.70003,z0, 1788ticks after fixed 12 ticks, floor count8. Intentional invalid course route: bypass first gate, later gates ignored, finish locked, ramp ascent x8.752 y1.65 supported on floor, max y2.207, then move off deck y−3.165 -> lose. Retry resets fresh native state. Legitimate route: first gate1, reenter ignored_1, gates2/3/4, win x25.06, 1412ticks left. Both end states freeze input and time. Restart and no-input timeout -> lose at exactly0 ticks; restart again. First run also passed 16/16, but floor tick fingerprint differed after win restart (12 vs initial8); strengthened restart by replacing native CharacterBody3D instead of teleport-only, and final runs agree exactly. See logs under evidence/. Determinism claimed only these runs, same build/platform, not cross-platform.

## Visual evidence
Actual 1152×648 game viewport on AMD Radeon RX9060 XT OpenGL Compatibility 3.3. Menu and gameplay pictures:
![Actual title/menu](evidence/ridge-menu-verified.png)
![Actual play after first checkpoint](evidence/ridge-play-verified.png)
First visual attempt captured menu but 1-tick input did not start while window initialized/focused; labeled failure, no claim of play image. Retry used actual own-viewport button click event then native Input action movement, stage1/checkpoints1, exit0. No desktop capture/global input. Visual demonstration command in isolated disposable project (writes only own viewport PNGs):
```sh
mathdot --path <disposable-copy>/project --audio-driver Dummy --fixed-fps 60 --resolution 1152x648 --script res://visual.gd
```
No FPS/performance claim. Menu readability, numbered portals and yellow deck edges are clear; tiny scenery primitive blocks and highly simplified course are scope-limited, not production visuals. Play image visibly shows green OK1 and 1/4 gates, 28.9s. End states validated headless, no end screenshot.

## Stage A, actual MCP proof (2026-12-28)
Explicit legitimate fixed local stdio host via documented fixture launcher, protocol 2025-11-25 server mathdot-terrain-fixture v0.1.0. Experimental MCP console SHA256 06ED7C976FD01807AF9D14138F8DA2FCC60244ACB1D5FE14F3648A86D2A2404A, paired GUI SHA256 246CBC047FC9BF71BD7B6EAD9DF4B3C090BC674BD1CE9E5BA5D0C01B46C59CA8, host SHA256 9369D6DF81BF9CAFE4EAC0188FA36B5D6C7098E870F06402B2965A0A6B2150A7. Not an installed external agent client; direct known local stdio protocol interaction, no generic execution or adapter modification.
First blocker 19:39:56.812Z — CAPABILITY_ABSENT, requested project/scene creation not present in actual catalog (read_fixture_terrain, apply_fixture_terrain, undo_fixture_terrain only). No fabricated call. Initial legal bounded row proposal included unchanged x2=.5 and native guard refused entire batch "no change" without mutation. Retry fresh host under same allowed interface with only changed x0,x1,x3 (x2 left .5), desired row [−.5,0,.5,1] achieved at 19:40:20Z, actual PhysicsServer3D heights equal data, min−.5/max1, shared control unchanged, one unsaved transaction, stale proposal refused, native undo restored alias/height/control, close exit0 and exact original/copy file bytes unchanged. Fixture component proof only (no render mesh, collision character, original project save or game simulation). Logs retain exact semantic calls/results, local revision tokens redacted. First failed attempt's schema redaction was overly broad; full exact catalog schema retained in retry. Time from first launch to successful close ~26s (includes review of no-change failure). 
Stage B ordinary source fallback began after recorded blocker, wrote standalone project scene/script/test in isolated folder; first native test success and deterministic final repeat complete 19:43:37Z, ~3m17 from Stage A close including development/validation. Optional visual complete by ~19:45:52Z. Five source files incl optional visual harness, game scene/primitives/logic created locally from scratch; no user editor involvement. No game code authored by terrain fixture.

See [wishlist](WISHLIST.md), [source/hash manifest](MANIFEST.json), original game source project/, and actual evidence logs. Review-only public synthetic research artifact; no main push or changes to existing game/Mathdot defaults.
