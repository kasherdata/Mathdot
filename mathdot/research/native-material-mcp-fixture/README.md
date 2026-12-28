# Native material fixture MCP (local, disposable, experimental)

Base native class: Mathdot review/native-material-edit commit 28302a3978fa8cc47cd5f305e89adfdd7678fd82. This is a separate fixture integration, not a general project editing API. Run:

```
node test.cjs /absolute/trusted/path/to/mathdot-editor
```

The host launches a new headless editor on a privately created temporary copy of exactly five fixed synthetic fixture files, with isolated editor profile. It accepts JSON-RPC over stdio, MCP 2025-11-25 initialization, tools/list, and only three fixture-specific calls: read, one four-field native material/light edit, and undo that one edit. A fixed internal mailbox exchanges bounded serial messages with the fixture plugin. Clients cannot supply a project or file path, generic operation/property/method name, target ID, script, command, or network destination. The explicit engine executable is trusted launch configuration, never supplied by RPC. No production files, editor save, or arbitrary user projects are involved. Native calls and snapshot token from MathdotEditorMaterialEdit validate the projected state; host serializes requests, admits one successful action and its undo, and closes on EOF. Temporary copy is cleaned up. This is not protocol hardening against hostile local filesystem actors, nor native plugin integration into production projects.

The stdio regression requests two cached native snapshots on the same MCP transport, sends two overlapping proposals with the same native revision and validates actual serialized native rejection of the second after the first succeeds. It is **not** two independent client connections; it models two simultaneous stale proposals over a single transport. Native copy-on-write detaches the target material, leaves the shared Control unchanged, applies exact four-field values as one stock undo action, rejects stale native apply without change, rejects a second fresh edit, then exercises stock editor undo. Host rejects unknown tool, arbitrary path field, and invalid range. Both original and copied fixture files must remain byte-identical; editor must exit 0, with no ERROR lines.

Actual native engine SHA256 97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881: two fresh runs 21/21 checks passed each. No GPU, Windows, arbitrary-scene, production or installed-client claims. MCP wire tested by original local test client only; no third-party MCP SDK used.

Independent root run on exact same restored native engine: third fresh run 21/21, exit0. Two earlier worker runs both passed. One transport, no independent client claim.
