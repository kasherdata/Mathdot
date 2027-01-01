# Coin Corridor — original miniature game / measured MCP-first challenge

This original, synthetic 2D game is one independent agent lane of Mathdot's practical authoring challenge, base main c8596d04b1f8920fe8db332b4451672fe2bb6cbc. No private game, assets, music, user save, user editor operation, external network or main change.

## What was genuinely done through MCP

MCP-only phase: actual trusted fixed local stdio playtest host, MCP 2025-11-25 initialize and tools/list, console engine SHA06ED7C976FD01807AF9D14138F8DA2FCC60244ACB1D5FE14F3648A86D2A2404A; paired verified GUI SHA246CBC047FC9BF71BD7B6EAD9DF4B3C090BC674BD1CE9E5BA5D0C01B46C59CA8. Host SHA72A5BB916835922AD29042A21EF86E6DA5D01E066EF09BAA5F927E5646B28B6E. Catalog contains exactly eight fixture-specific tools. At 2026-12-28T19:39:34.162Z the first concrete requested authoring operation (create/select an isolated original project with menu, player, three coins/gate/hazard) was blocked: no such tool. No arbitrary path/script/method or execution bridge used.

Genuine native component proof, not new game: original disposable fixture baseline x50 pickup behind x40 wall gave score0 and 14 wall contacts at tick30 (x32.9974975585938), right30/left5/idle4. Typed pickup x50→20 committed and saved private copy. Fresh replay score1, same physical trajectory and contacts; second fresh green replay exactly equal observations. The fixed component proof finished by 19:39:38Z. Public `mcp-component-proof.json` includes actual catalog and native component outcomes, no local paths/tokens/sessions. Original new game operations attributed to MCP: **zero**. This was direct genuine original local stdio RPC client, not a claim of installed Codex/Claude interoperability or arbitrary project authoring. Local host retained its owned temp test artifacts for audit; all invoked processes ended.

Optional reproduction of the component proof only: from an explicitly trusted local terminal use the matching existing fixture host and engine (not a remote MCP endpoint), e.g. `node mcp_probe.cjs <absolute-trusted-existing-playtest-host> <absolute-matching-console-engine> <private-local-log>`. Use fresh isolated TEMP/APPDATA/LOCALAPPDATA. Do not publish raw local RPC traces; the public summary is the sanitized component result. This client invokes only the documented typed fixture calls and launches no arbitrary tool through RPC.

## Original game (ordinary source fallback, not MCP-authored)

Menu → 3 gold coins inside a small top-down corridor → open gate → victory. Red hazard or 20-second timeout loses. Arrow keys or WASD; Enter/Space starts, R/Enter restarts after win/loss; button is also present. Native CharacterBody2D, StaticBody2D rectangles, Area2D body-entered coins/hazard/exit, fixed 60Hz timer, programmatic original coloured primitives/labels. Coin collection is monotonic during round, exact gate count required, restart resets player, coins, gate, timer, loss reason/events/contact counters, no save. The gate prevents victory rather than physically blocking the exit tile. Deliberately generous time and readable single-wall layout are good for deterministic regression and replay, but not challenging enough for a finished game (winning route leaves 913/1200 ticks). Hazard is strategically avoidable; future taste improvement would add optional route pressure without breaking tests.

Four exact tested project source/test files under `game/`. Native current baseline console SHA5C91B7F535B9339CC32194DBD25616A4FBB8089CFBD883DD7E84EB71012D1185 (banner d58d0133b). Run existing native executable in a disposable copy with isolated user profiles:

```powershell
# Play normally (no editor required)
& $engine --path <disposable-copy-of-game> --audio-driver Dummy
# Native deterministic actual input/physics tests
& $engine --headless --path <disposable-copy-of-game> --fixed-fps 60 --audio-driver Dummy --script res://native_test.gd
```

Actual **3 fresh native test runs, each 48/48 checks, 144 checks total, all semantic observations byte-identical, no error/warning lines**. Separate actual normal project menu launch headless --quit-after 3 exit0/no diagnostics. Tests use actual native Input.parse_input_event for menu/restart, native Input actions and real CharacterBody2D movement/collisions/Area2D signals at fixed physics ticks. They never directly set game score or outcome. Observations: wall x275.93359375 at y222,36 contacts; hazard loss x221.925262451172,y297; locked exit at only 2 coins x560,y120; legitimate win x560,y147, 3 coins, 913 ticks left; timeout at player start and zero ticks; restart from hazard, win, timeout resets six categories; replay wins with exact event trace and no duplicate coins. Both end states freeze movement and timer. No cross-device determinism claim.

Visual validation: headless only; title/overlay/end labels and state checked, but no actual framebuffer capture. User never opens Godot. The current fixture visual capture was not used to show the original game. Actual rendered-window quality/timing remains unverified. Recorded source file hashes and three actual native outputs in `native-results.json`.

Measured wall-clock (including writing, thought, tools): component proof complete ~19:39:38Z; original project files written ~19:41:54Z; first native test passed 19:42:03Z; repeat and menu launch complete 19:42:31Z; about 2m53s after MCP component finish. Four explicit source files were the direct fallback. This is not an estimate of human effort or performance.

See `WISHLIST.md` for observed MCP frustrations and concrete scoped improvements. This research package does not change Mathdot native engine, MCP hosts, user game or defaults.
