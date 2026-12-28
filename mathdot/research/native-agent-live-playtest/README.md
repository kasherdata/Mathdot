# Native agent playtest / edit / replay proof

This is a separate, explicitly launched local MCP **disposable fixture-only** testing transport. It is not an extension of the read-only editor observer's permissions and does not yet control actual user games or edit arbitrary scenes. The launcher supplies a trusted absolute local Mathdot executable, never an RPC argument. It creates its own private temporary copy of the known synthetic game fixture, uses fixed engine arguments without a shell, and creates fresh per-test process profiles. No RPC accepts a file/path, arbitrary command/script/method, global input, external network, or arbitrary engine invocation.

## Actual game

The authored fixture uses native CharacterBody2D movement and StaticBody2D wall collision plus Area2D pickup, not simulated arithmetic alone. A script-free anchor scene initially has a coin behind a wall. The runtime test driver consumes only the explicit bounded enum idle/left/right with 1..120 physics ticks per action, 1..8 action records, total ≤240; it validates input before issuing game-specific Input actions and returns numeric observations at action boundaries (position, score, wall contacts, tick, local session ID). A plan optionally asserts pickup reachability. Fixed-step pacing and a content SHA-256 manifest tie replay to the fixture revision. Native numeric replay equivalence was observed on the same Linux build; do not imply cross-device physics determinism.

The only edit tool is an explicit typed pickup x-coordinate (integer 0..60) in the disposable fixture. It requires the exact current revision and expected old value, invokes the previously tested native editor position transaction in a separate windowless editor, verifies the unsaved state, explicitly saves the disposable anchor scene and verifies it is loadable from disk independently of cache. It refuses stale revisions or values and seals the disposable session if an edit unexpectedly fails after possible persistence. No mutation of user project files. It does not change an already-running game in place; after a finite action plan finishes, the agent can make the edit and restart/replay from the new revision. Persistent typed per-action sessions are now tested below; production checkpoint/reload remains future work.

## MCP tools and tests

Build the matching native Mathdot review branch and run:
```
node test_playtest_adapter.cjs /absolute/path/to/Mathdot
```

The adapter implements legacy MCP 2025-11-25 handshake and modern 2026-07-28 discover, like the separate read-only adapter. Tools: get_fixture_state, run_fixture_plan (revision, typed steps, assert_pickup, optional visual), and edit_fixture_pickup (revision, expected_x, new_x). Start the isolated local stdio server via:
```
node mathdot_playtest_adapter.cjs /absolute/path/to/Mathdot
```
The fixed fixture copy and logs are created under a new temporary directory; client cannot specify paths. The trusted launcher may explicitly append `--allow-gpu-visual` to permit a separate normal-renderer test game process. Without that flag, a visual request runs headless semantic observations and returns explicit visual unavailability.

Actual red/green results on Linux native editor build SHA-256 b83b104c148667cb9df27886fab8c984e27608767ede4b19e9658a6de054ea2d:
- Fixed baseline actual game: 13/14 passed, only pickup unreachable. Movement x≈32.9975 at tick30, x≈22.9252 at ticks35/39, 14 wall contacts, score0. Dynamic typed test plan baseline 7/8, same intended failure.
- Native editor fixture explicit edit/save: 7/7, exit0. Pickup anchor changed x50→20; wall unchanged x40. Actual fresh runtime fixed plan 14/14 and dynamic plan 8/8, score1 at all observations, identical motion/collision/ticks. Distinct native session IDs.
- The stock headless editor previously attempted thumbnail readback while saving and emitted a dummy texture failure. The candidate skips thumbnail generation only in command-line editor mode while preserving the native save path. Actual red/green fixture save succeeds with no thumbnail error; graphical path unchanged.
- Actual two stdio clients with private separate fixture copies passed first 16 end-to-end play/edit/revision/isolated replay checks, then 19 with integrated explicit headless visual refusal. Agent-selected alternate action plan also ran in the actual native game. A second user's fixture copy remains unchanged and baseline fails as expected. This validates actual local play/observe/edit/save/restart, not arbitrary production gameplay or real client integrations.

## Optional visual mode and capture

The same actual game runs inside a dedicated 640x360 SubViewport with synthetic shapes for player, wall and pickup, then pauses at the end of the test. Hardware visual mode requires a real normal display/rendering context with RenderingDevice and discrete/integrated adapter; draw only the game viewport, never an OS desktop screenshot or unrelated editor UI. Some platforms still need a display/window context even for a texture target; no editor window is required. A fixed render-time measurement is optional; GPU timing reports null if unavailable, never CPU time as GPU. One screenshot captured at test end; no per-frame readback. PNG <=1 MiB, strict hash/dimensions/run identity and freshness validation before MCP image content; fixed per-copy path, prior image removed before new run. No actual GPU in cloud. Headless visual request verified explicitly returns unavailable_headless, gpu_ms=null and no image file or MCP image while same actual physics/numeric results hold. Real GPU/Windows and visual result review remain mandatory. This is not a full performance benchmark.

## Deterministic orchestration model

`node local_playtest_model.js` is a separate JS-only synthetic replay/checkpoint model. All 8 groups passed, including 200 independent schedules, isolated save profile refusal, rollback from in-memory checkpoint, canonical state and trace verification, revision mismatch before mutation, edit then restart. Model kill ticks A7→B4 and potion use 2→1 are not native game results; no disk-backed crash recovery in that model. Future native suite requires fixed game-authored action schemas, real editor/game revision manifest and isolated worker profiles, bounded per-run checkpoint/event journals, same-build/platform physics tolerance and first-divergence reporting. Do not expose arbitrary scripts, paths or execution to implement testing.


## Persistent live game sessions
The new tools start_fixture_live, get_fixture_live_state, step_fixture_live, capture_fixture_live and stop_fixture_live operate on one owned disposable game instance at a time. Independent local clients each own a separate copy and isolated game profile. The native game pauses actual movement at fixed physics-tick boundaries; actions use only the bounded idle/left/right enum, exact session/revision/sequence, at most 120 ticks per action, 600 total ticks and 32 command sequences, with a wall-clock deadline. A per-session canonical numeric state hash is independently verified by the adapter. Capture runs only while idle, at most four times per session and with a rate limit, and requires the launcher to explicitly opt into real GPU rendering; dummy headless returns no pixels. The agent can inspect actual game observations, stop its own instance, change the supported fixture property, validate the saved revision and restart/replay; other independently owned test games can continue. This is not arbitrary hot-reload into a running game or a production editor API.

Run the native and two-client end-to-end tests:
```
node test_native_live_port.cjs /absolute/path/to/Mathdot
node test_live_playtest_adapter.cjs /absolute/path/to/Mathdot
```

Actual same native Linux build: raw native live port 10/10; two-client live MCP 21/21 including explicit headless capture refusal with no image and identical tick/state hash. Two game copies started at the same revision: first collided with wall and failed to collect pickup, then stopped; native editor changed pickup from x50 to 20 while second game advanced unchanged. Restarted first game collected the pickup with identical recorded movement/wall contacts. Both owned processes stopped independently. Real GPU visual capture remains unverified.
