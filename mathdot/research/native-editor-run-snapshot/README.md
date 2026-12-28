# Native editor run observer (experimental)

This editor API is a bounded, read-only observation of the editor's own existing launch records and debugger peer reports. It does not launch, stop, kill, probe, or communicate with game processes. It does not expose raw process identifiers, command lines, file contents, remote properties, or generic engine calls. Existing editor multi-instance play behavior is unchanged. It adds monotonically increasing launch serials to the existing editor run tracking; serials are labeled with a random per-observer session epoch. A stale tracked record can remain after a game exits, so the field is explicitly named editor_launch_record. The optional debugger status is an advisory match of the existing debugger's reported identity, not authentication or proof of process liveness. Duplicate IDs or multiple peer matches fail closed. Limits: 20 tracked children and 32 debugger tabs, no partial response. It provides no independent save profiles or MCP transport.

Native API: instantiate MathdotEditorRunSnapshot within an editor session and call capture() on the main thread; it returns ok, epoch, editor_playing, native_device_run, tracked_launch_count, and fixed-shape instances (opaque id, tracking, debugger_status, optional debugger_breaked). Unknown/ambiguous data refuses the snapshot. Both new native API classes are not instantiable in an ordinary running game (tools binary registers editor classes but ClassDB refuses runtime instantiation); the observer source compiles to an empty object without TOOLS_ENABLED, not a full exported build.

## Disposable actual editor test

The fixture is synthetic and intentionally uses existing EditorInterface.play_main_scene and stop_playing_scene to launch and stop two known local game instances from one editor. Only this disposable test starts processes; the observer itself never does. Do not enable the test plugin in a real project. Run from a fresh copy with a fresh XDG data/config/cache profile (or equivalent isolated editor/user data on your PC). Copy fixture-metadata.cfg to the copied fixture's .godot/editor/project_metadata.cfg before startup. The two game instances have fixed short and long fixture marker names, not real save data.

Example on a Linux test machine, with Mathdot editor built from the matching review branch:
```
mkdir -p /tmp/mathdot-run-fixture
cp -r mathdot/research/native-editor-run-snapshot/fixture/. /tmp/mathdot-run-fixture/
mkdir -p /tmp/mathdot-run-fixture/.godot/editor /tmp/mathdot-run-profile/{config,data,cache}
cp /tmp/mathdot-run-fixture/fixture-metadata.cfg /tmp/mathdot-run-fixture/.godot/editor/project_metadata.cfg
XDG_CONFIG_HOME=/tmp/mathdot-run-profile/config XDG_DATA_HOME=/tmp/mathdot-run-profile/data XDG_CACHE_HOME=/tmp/mathdot-run-profile/cache godot --headless --editor --path /tmp/mathdot-run-fixture
```

Use a new temporary path/profile for every test. The fixture checks two actual separate local game processes start in one editor, distinct IDs, both debugger reports matched, short game completes before long game, long ID remains unchanged, the short record remains tracked with no peer match, stock stop clears records, and same-editor relaunch yields two distinct new serials while the observer epoch stays stable. It deliberately changes only its own test markers and stops only its own test games. The runtime refusal fixture uses `godot --headless --path mathdot/research/native-editor-run-snapshot/runtime-fixture -s check.gd`.

## Verified

Linux native editor incremental build completed with executable SHA-256 62a40fcc51222432201af6251a3f27e31f36cfe7d73e8cc5351f058f8d1f8b19, same build flags as native scene snapshot. Actual first native run: 15/15 checks. Strengthened final fixture: 22/22 checks, actual two games running at once, short terminates independently and debugger disconnects while longer stays connected under identical identity, same editor second two-game launch and stock stop. Runtime refusal for both native editor observer classes passed. No GUI frame rendering, real game save isolation, MCP client, or remote control tested.

Structural control: previous native snapshot build and combined candidate each ran three fresh separate editor projects/profiles, all 36/36 structural assertions per run and exit 0, 216 total assertions. One earlier reused-profile combined run passed all 36 assertions but aborted after exit request with a null EditorNode singleton in is_cmdline_mode. Cause unconfirmed; this is an outstanding shutdown/reuse stability gate, not a clean general editor-regression claim. Keep the combined candidate on review only.

Matched regression evidence: 3 fresh runs each prior and combined passed all 36 structural checks/exit 0. On a shared warm project/profile, switching either direction between the prior and combined API versions reproduced the shutdown abort after all checks; repeating the same binary passed. Verbose transition test shows identical CORE API HASH 2773156685, EDITOR API HASH 268265113 versus 4047345387, and regenerated editor help cache only on transitions. This strongly implicates a pre-existing deferred documentation-cache lifecycle path, not use of the run observer; no stack trace beyond the null singleton error is available. Prior and combined selected native Mathdot tests run from the actual source repository root both passed 89/89 with 1,015,307 assertions, exit 0 and no cleanup errors. Remain review-only pending separate lifecycle fix and full normal-editor validation.
