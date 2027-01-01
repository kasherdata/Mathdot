# Explicit owned-fixture semantic events and checkpoints — review-only

This is a **separate additive sibling** of historical native-agent-live-playtest exact commit a043a7837d39d87c8951aafbb95eb5e572ffc7b5. It copies only the fixed disposable synthetic fixture and its local adapter/tests, changes two game scripts and adds one read-only optional tool. It does not modify the shared live-playtest branch, semantic UI snapshot sibling, Mathdot engine, editor observer, actual user game or native MCP defaults. No arbitrary introspection, event strings, predicate expression/custom assertion code, RPC process args/path, OS/network controls or general game execution. This is a pattern to adapt explicitly for each of the three challenge fixtures, not a dynamic API that can discover arbitrary project semantics.

## Launch and default behavior

```sh
node mathdot_playtest_adapter.cjs /absolute/trusted/Mathdot
node mathdot_playtest_adapter.cjs /absolute/trusted/Mathdot --allow-semantic-events
```

Trusted launcher may also explicitly opt into the historical GPU visual flag. No RPC can enable the event capability. Default tool list still exactly eight, no field in game state's existing mailbox or public live response. The enabled local launcher adds one read-only tool, `get_fixture_events(revision,session,after_event_id)`, strict exact schema and cursor0..3. Existing start/state/step/capture/stop responses remain unchanged even when enabled. Event query requires this active idle owned session and exact revision; stale session/revision, busy, stopped/exited, unknown args and beyond-tail cursor refuse. Read returns no action, no command mailbox publication, no extra tick, no sequence increment; only validates and reads bounded fixed existing state. Query before stop if final events needed; no post-stop archive access.

## Fixed profile `coin_corridor_events_v1`

Actual game callbacks log only the first occurrence of these game-owned enums, bounded max three records, each `{id,kind,tick}` sequential IDs:
- session_started: actual live setup tick0.
- pickup_collected: actual Area2D pickup callback once, current live tick.
- wall_contact_first: actual first slide collision during a game physics tick, resulting live tick.

Tick is game simulation tick, not wall-clock. Session-start event is always first. Wall vs pickup on same tick is **indeterminate**, never inferred from callback scheduling order. No arbitrary free text or unbounded stream. Game-owned checkpoint statuses (pending/passed/failed/indeterminate as appropriate):
- pickup_collected_once: passed only actual picked flag + score1 + event; pending before collection.
- wall_contact_seen: passed only actual contacts>0 + event; pending before contact.
- pickup_before_first_wall: passed after pickup before any first wall; failed after first wall if pickup absent/later; indeterminate if same tick.
These are fixed intermediate checkpoint statuses, not a newly supplied arbitrary assertion. A pending objective is not automatically a failure at stop; agent can inspect and use game-owned final plan assertion independently.

Game publishes event snapshot only in explicitly enabled live mode using existing 4KiB state file and fresh local session ID. Canonical array includes fixed schema/profile, session/tick/completed seq/current numeric state hash, exact event rows and checkpoint rows; own SHA256. The adapter verifies exact fields, bounded IDs/ticks, unique enum, first/last rules, prefix monotonicity, no append without advancing ticks, actual score/contact corroboration, expected checkpoint statuses, canonical binding and SHA. Ready/capture game driver also checks semantic state digest alongside existing numeric state hash to catch changes while idle; no default effect. This is a consistency and accidental corruption check within a trusted disposable fixture revision, not cryptographic attestation against a malicious game. Event query is revision-bound in adapter, current files verified before and after read, and session isolated in the existing private copy/profile. Responses contain only suffix events after cursor, full fixed checkpoints, current session/revision/tick/seq/state hash and hash of **full** event history; suffix alone cannot reconstruct that hash without prior history.

## Tests

```sh
node test_semantic_event_schema.cjs
node test_native_live_port.cjs /absolute/trusted/Mathdot
node test_live_playtest_adapter.cjs /absolute/trusted/Mathdot
node test_playtest_adapter.cjs /absolute/trusted/Mathdot
node test_semantic_events_live.cjs /absolute/trusted/Mathdot
```

Independent V8 validation run: 30 pure schema/lifecycle/hash-binding/negative/readonly checks using injected deterministic mock digest, plus four actual session routing tests (default8/enabled9, annotation, disabled call rejection, enabled routes only read handler). The included Node schema test uses real SHA256 instead. Native compile/runtime not run by this lane, no PC access. Existing default checks copied; raw native port test additionally refuses semantic field at default. New native end-to-end test exercises enabled legacy/modern, disabled modern tool list, game-owned collision/pickup, missing/stale/bogus cursor, unchanged step sequence and state after query/capture, journal reset on edited revision, two-client isolation and independent exits. Do not claim native result until tested.

If integrating with semantic UI snapshot, use an explicit merge of the two sibling fixed profiles, keep both launcher flags separately scoped and regression-test enabled/disabled combinations, rather than silently expanding default capabilities. For challenge games define an explicit small game-owned event enum, bounded fields and fixed checkpoint predicates in that game's fixture; no generic node introspection or arbitrary expression execution.
