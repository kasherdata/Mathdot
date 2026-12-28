# Native selected-scene snapshot service (experimental)

This standalone editor-only class is a first native component of the proposed local agent interface. It has no MCP transport, external connection, editing operations, or game process management. It reads structural metadata from the current edited scene, never arbitrary script properties. It does not read project files.

Instantiate one service per cooperating editor session. Call capture explicitly on the editor main thread; read last captured state with an epoch,revision pair. Full state is returned for an unknown epoch or unavailable previous revision. A previous-revision delta is chosen only when its serialized JSON payload is smaller than the full snapshot. Capture scans the tree each time. Object IDs are strings, valid only in the session. Native scene switches invalidate the snapshot even when no new capture has been requested.

Hard caps: 4096 noninternal nodes, 128 edges of depth, 256 UTF-8 bytes per name/class, 1 MiB serialized full-response bytes. Invalid/oversized capture discards cached records; there is no partial result. Records do not contain script values, transforms, resources, or source code.

Run the disposable fixture from a copy (do not enable the test plugin in a real project):
```
godot --headless --editor --path mathdot/research/native-editor-snapshot/fixture
```
The fixture intentionally modifies and restores synthetic in-memory nodes to test revision behavior, and quits with its assertion status. It must not save fixture scene files. Stock Godot is expected to fail the native class-presence assertion. This is a native API test, not a transport, performance or graphical benchmark.

Native verification against Mathdot 4.8 commit 88b09e18: Linux editor built with tests=yes, optimize=none, debug_symbols=no, accesskit=no, x11=no, wayland=no, vulkan=yes, opengl3=yes, scu_build=yes. Final candidate executable SHA-256 8d7cd19a9109976610fb59c5bf273fb3a82ca6c011e610cf422414f3096a5c6c. Disposable editor fixture passed 36 checks across three scene switches, including identity/reorder/insert/remove, stale revision resync, independent session nonce, response copy isolation, depth/node/field/serialized-byte caps and recovery. Both original scene file SHA-256 hashes remained identical.

A tools-enabled Godot executable registers editor API classes even when launching a game, but ClassDB refuses to instantiate editor API classes when editor hint is false. The separate runtime fixture verifies this; the class also has explicit editor-hint checks in both methods. The implementation compiles to an empty object without TOOLS_ENABLED; the entire export template has not been built. Run from a copy:
```
godot --headless --path mathdot/research/native-editor-snapshot/runtime-fixture -s check.gd
```

This is an editor-only structural snapshot primitive, not a finished MCP. The production engine branch is unchanged.

Regression control: final candidate and stable Mathdot89525fc each passed all 89 `[Mathdot]` selected C++ tests with exactly 1,015,307 assertions and zero failures. Both printed the same test-cleanup and PagedAllocator diagnostics after a successful doctest summary/exit 0. No new regression was observed in this selected suite; other native tests were not executed.
