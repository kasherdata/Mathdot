# Two independent local MCP stdio clients, one disposable native editor

Original synthetic material fixture and native class: review/native-material-edit 28302a3978fa8cc47cd5f305e89adfdd7678fd82. This is a local test multiplexer, not a remote or general project-editing server. Run:

```
node test.cjs /absolute/trusted/path/to/mathdot-editor
```

A trusted harness owns one fresh temporary copy of the fixed fixture and one native headless Godot editor process, with isolated user/config/cache directories. It starts two separate local Node adapter subprocesses, each with independent stdin/stdout JSON-RPC, independent MCP 2025-11-25 initialization and its own PID. The test harness speaks MCP independently to each child. Adapter-to-harness IPC is only the trusted fork channel; it carries fixed narrow read/apply/undo operations, with independently revalidated exact fields and sequence, at most one outstanding operation per adapter and a shared native serialization queue. No listener, network, port, user paths, generic editor commands, scripts, arbitrary targets or saves. The only trusted launch parameter is an explicit engine executable path, never provided through MCP. The original fixture's private fixed mailbox and native optimistic revision are the authority. Both clients cannot mutate concurrently; the first successful typed transaction consumes the fixture's one-action limit. Undo is a fixed stock native action on that one transaction and requires the current revision.

Test verifies A initializes while B is still not initialized; both discover the same exact three tools and read the same native revision. Each independently submits a different four-field proposal from that revision with both apply messages objectively in-flight at the shared broker. Requests are serialized: one commit succeeds, one stale attempt is natively rejected without further action. Both clients observe identical new native state. Copy-on-write isolates the original shared Control material, all four values exact, one undo action. A closes independently and B still accesses the same editor, refuses stale undo then performs valid native undo, restores exact original material and light/alias state. Both close cleanly, native source and temporary fixture bytes are unchanged, editor exits 0 with no ERROR in native log. Host rejects out-of-range, arbitrary path and unlisted tool.

Only original local test harness and two adapter processes are tested; no installed third-party MCP clients, no GPU, Windows, arbitrary project, production or multi-writer engine claims. There is no attempt to support disconnected independent external hosts or persistent user editor sessions.

Native binary SHA256: 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881. Two actual native runs: 27/27 checks passed both; exact final gate reported max_overlapping_apply=2.

Independent root run on exact restored binary: 27/27, max_overlapping_apply=2, clean exit. This validates two independently initialized local stdio client processes sharing the fixture editor, not a production persistent editor or remote service.
