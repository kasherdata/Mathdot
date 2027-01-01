# Fixed local owned-scene host fixture (review-only)

Companion to native MathdotOwnedScene at 41c0544d81df3d04fdfab58e5d6d412c4950f0df ([native fixture and scope](../native-owned-scene-authoring/README.md)). This adds a **local in-process GDScript adapter** and isolated test launcher, not a network server or a new globally enabled engine feature. It is intended to exercise the local request/response shape before a separately reviewed transport exists. No user project, PC, engine source or main branch changes in this review. Existing native editor fixture remains separate.

## Ownership and entrypoint
Only a trusted local editor fixture script calls `adapter.configure(trusted_owner, trusted_project)` using its own generated 32-lowercase-hex owner and project IDs. Owner/project values must exactly match the local project's explicit settings `mathdot/owned_authoring/host_owner_id` and `.../project_id`; both `.../host_enabled` and native `.../enabled` must be boolean true, default false. Editor hint and main thread required. Adapter creates exactly the fixed native class MathdotOwnedScene. Native additionally pins blank scene identity, path, original bytes/hash, editor history, revision token, ownership and exclusive in-process claim. An adapter cannot claim an arbitrary project, scene or owner via dispatch.

**Trust boundary:** this is not authentication or a security sandbox against arbitrary code already loaded into the trusted local editor. GDScript object references and fixture IDs are not secrets. Only the trusted fixture harness should possess the adapter; do not expose it to untrusted scripts, sockets, another process or a general MCP tool registry. No network listener, endpoint, auto-discovery, filesystem method, generic method invocation, user-selected class, shell, eval, resource loading, imported scripts, arbitrary paths, ability to choose a project, remote access, or persistence beyond the native fixed scene save. No retry of mutations after an uncertain error. Native token is kept in the adapter and never returned.

Local `dispatch(Dictionary)` exact keys:
- Every request: `owner_id`, `project_id`, `operation` (strings, exact matching IDs).
- `status`: no additional fields. Returns current local revision and, if active, fresh native capture; inactive or terminal status explicitly `live_verified=false`. It is not a reconnect/reopen API.
- `begin`: `expected_revision=0`, explicitly claims native blank scene.
- `capture`: current `expected_revision`; native verifies ownership/history/disk and returns typed snapshot without revision advance.
- `apply`: current `expected_revision` and `entries` (bounded typed descriptors below). Only blank phase.
- `undo`, `save`: current `expected_revision`, only applied phase.
- `discard`: current `expected_revision`, blank/applied/undone. Native undo applies only to own action; terminal, no write.

Integer revisions/parent indices accept exact integral JSON numbers, not strings/bools/fractional/nonfinite numbers. Local revision advances on every accepted state transition, including discard even if native revision unchanged; native token and native revision remain separately tracked. Mutations refused on stale revision, bad fields, owner/project mismatch or wrong phase before native mutation. Native failures may seal host and clear cached entries/token; responses preserve commit-attempted, rolled-back and disk-write-attempted signals, never silently retry. Terminal save receipt reports native SHA and readback node count, not a fresh capture. Disabled during session seals locally; not a rollback claim. Native save is terminal and does not mark editor history saved (per native scope); no generic editor save.

## Typed descriptors
At most 64 exact dictionaries, first parent -1, later parent earlier index, names ASCII letter then alphanumerics/underscore ≤32. Kinds fixed:
- group: no extra fields; only first.
- node2d: `position:[x,y]` in ±4096. node3d: `position:[x,y,z]` in ±100.
- rect2d/color_rect: position, `size:[w,h]` 1..1024, `color:[r,g,b,a]` 0..1.
- control: position,size. label/button: position,size,`text` printable ASCII ≤48.
- mesh3d, collision3d, static_body3d, character_body3d, area3d, camera3d, light3d: see [3D kinds](../native-owned-scene-3d-primitives/README.md).
All numbers finite, array lengths exact, no extra keys. Native authoritative checks parent compatibility/depth/duplicate sibling, actual built-in type, no script/resources/custom objects, ownership and editor constraints. Results convert only known native vector/color values to JSON arrays, validate resulting descriptors, never return native object or token. Native live snapshot, not inferred from request. Explicit example (local trusted fixture only):
```gdscript
var response = host.dispatch({
  "owner_id": owner_id, "project_id": project_id,
  "operation": "apply", "expected_revision": 1,
  "entries": [{"kind":"node2d","name":"Example","parent":-1,"position":[20,30]}]
})
```

## Test plan and execution
`node test.cjs <trusted absolute matching editor executable>`. The launcher copies only three known fixture files into each fresh temporary project with isolated user/cache/temp paths, random IDs, fixed initial scene SHA and fixed editor invocation, no shell. No existing project path is accepted. It retains logs in its owned temp workspace and compares source/project settings/scene hashes. It is a trusted test launcher, not callable by dispatch.

Five native editor cases: save, undo+discard, discard applied, foreign tree tamper, host-disabled while native enabled. Plus editor binary runtime class absence test. Test coverage includes default disabled, wrong trusted identity, no configuration, wrong owner/project, worker-thread refusal, stale revisions, extra path/resource keys, unknown operation/type, malformed vectors, bounds/nonfinite/fractional parent, forward parent, sibling duplicate native refusal and unchanged blank/history/disk, exclusive claim, JSON roundtrip, full typed readback, one undo action, post-layout live capture, terminal save SHA and count, saved receipt vs live capture, undo/discard unchanged disk, external tamper seals. No native token in replies. Explicit terminal state/revision checks.

**Validation status:** fixture/adapter source authored and host JavaScript syntax checked in V8; actual GDScript parsing, editor native compilation and runtime integration unrun here (no PC/build). Must be run on matching build and all native tests pass before claiming function. This is review-only and default-off. No networking/remote execution functionality is required or proposed.
