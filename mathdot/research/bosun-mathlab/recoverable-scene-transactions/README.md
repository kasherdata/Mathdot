# Recoverable scene transactions — small synthetic fixture

This independently authored example is a **local generic three-cell model**, not an engine integration or a service. It demonstrates durable operation idempotency, invisible staging, atomic publication, and compensating undo without rewinding unrelated edits.

## Run

Python 3.10+ and its standard library:

```sh
python3 -m unittest -v test_transactions
```

The tests create temporary disposable SQLite databases. No network, engine/editor, external asset, package install, or user project is used. Thirteen focused test cases exercise all of the following:

- A prepared edit does not change the active scene; publication has a content digest.
- A semantic operation key is distinct from a transport request ID. Exact retry returns the original committed receipt even when base revision is now stale; different semantic request with same key is refused.
- Conflicting staged writers, changed import generation, altered staged content, token/scope errors and unknown state refuse safely.
- Before-publication cancellation discards staged bytes; after-publication cancellation returns the committed receipt rather than pretending to undo it.
- Actual separate process commits then exits without emitting a reply; a fresh process connection recovers the original result. A simulated precommit exception rolls back scene and receipt together.
- Compensating undo increments revision, preserves disjoint later edits, and refuses overlapping edits including value-return (ABA) using per-cell writer stamps.

## How to use the idea

The caller provides a stable operation key, exact project identity, expected base revision and import generation. The host validates the complete semantic request; a retry uses a new transport ID but the same operation key and semantic payload. Persist a committed response with the scene update before acknowledging. If a reply is lost, query durable operation status. Only the original verified receipt proves publication. Unknown does not prove either success or failure. Never bypass transport uncertainty or retry a mutation against an unrelated live project.

A local MCP host that already validates fixed descriptors, rejects reused request IDs and poisons ambiguous transport failures should keep these safeguards. This fixture would complement them as an application-level recovery and publication contract for a trusted, disposable scene, not relaxation of transport validation.

## Limitations

SQLite single-file atomicity is used for this toy state. There is no MCP transport, authentication, remote/cross-host locking, editor thread, native import/export, external artifact file publication, bound on database growth, crash-at-every-instruction simulation, power-loss test, filesystem portability audit, or production concurrency claim. The import generation increment is a mock, and the staged data is rederived from three fixed cells rather than compiled by an engine. The test manipulates its own database only for negative controls. Hashes are identities, not authorization or tamper-proof signatures. No arbitrary paths, shell execution, game scripts, or asset data are exposed by the fixture. The test subprocess only demonstrates a lost reply after commit. Use a real engine-specific disposable project integration, native artifact readback, process ownership, clear limits and host-specific evidence before any production adoption. No license claim or grant is made by this fixture.
