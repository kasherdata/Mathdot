# Local owned-project collaboration room (review-only MVP)

User request: let game-development agents exchange messages and let the owner inspect the persistent conversation. Blender remains a separate headless asset tool. This is **a prototype room service model, not a native editor class or MCP endpoint**. The trusted local fixture supplies fixed project/session IDs and member names; each member receives a separate in-process capability with its own bound identity. There is no network listener, remote bridge, shell/eval, caller filesystem paths, public user data, or automatic action. All text, including decisions, is inert: the owner and agents may read it, but no message authorizes edits or causes any operation. A claim is advisory coordination, not a file lock or security boundary.

- Fixed enabled flag (disabled unless trusted host chooses true), bounded 512 records, 64 per read, 16 members, 32 resource names, 1,000 UTF-16 code units per message. Inert single-line text, rejects control/bidi characters and lone surrogates (valid supplementary Unicode pairs allowed by Unicode regular expression). Owner transcript is plain text only, not HTML/Markdown. No real user messages in this research.
- Six fixed message kinds (text, status, question, answer, decision, progress), sequence 1..512; read-after cursor. Request IDs are per member and deduplicated; conflicting reuse refused. Scope from host-bound identity, not client fields. No arbitrary property access. Read returns detached copy. 
- Optional advisory claim/release CAS on exact predeclared resource ID and expected resource revision, owner-specific release, no lease expiry. Claim events persisted in the same log for replay. Explicitly not a replacement for native resource transactions/revision checks.
- Single writer only: synchronous persistence before ack; exception seals service as uncertain. Trusted host serializes access, no cross-process concurrent writers. Restart replays fixed scope, ordered sequence, exact request schema, member and revision invariants, duplicate row refused. Test runner creates its own ephemeral synthetic directory, append+fsync and writes plain-text transcript. Torn record/oversize/wrong header fail closed. Not a guarantee of power-loss recovery, not authenticated or tamperproof storage; trusted directory ownership required. Mode 0600 best effort on supporting OS, owner should keep private logs outside public source/artifacts. No telemetry/upload. Need explicit retention policy and authenticated per-member channels for future integration.

## Run

```sh
node test.cjs
node durable-test.cjs
```

Model test 541 checks passed in hosted isolated V8 (no filesystem). Durable-test uses Node built-ins only; native/local execution **unrun here**. Three distinct in-process fixture clients post/claim/release, restart, dedup, owner transcript and torn-record refusal. Tests must pass on the target local computer before treating disk persistence as validated. No concurrent process or actual native editor/agent connection asserted.

Next step: one trusted local dispatcher owns this room and maps existing authorized agent sessions to the fixed identities. Expose bounded typed read/post/claim/release and owner-only read view only after independent review; never interpret user or agent text as commands. Real multi-client serialization, access-control, resource transactions and restart tests required. No engine source/defaults changed.
