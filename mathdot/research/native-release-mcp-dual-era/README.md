# Dual-era local release-fixture protocol proof

A narrow compatibility experiment on the previously tested local release MCP
fixture, not a general build service or a production MCP implementation. Its
original two native runner scripts, pinned manifest and all synthetic project
sources are unchanged from the prior release fixture (Mathdot
06499e6729515a4cde5f71b9d46ec24371b5d7c2). Only the outer wire negotiation
and local client tests change.

A trusted local operator supplies an absolute engine executable. The wire
catalog has exactly the three original tools: read fixture release status,
diagnose the fixed diagnostic projects, and build the fixed local synthetic
release pack. No caller project, paths, scripts, commands, network,
deployment, production data or additional tool execution. Native result
handling, source-identity checks, stale revision refusal, one attempted
diagnostic and one attempted build per process, fixed 32-message budget,
8192-byte request and 65536-byte response/log-read bounds, temporary staging
and 700-second outer POSIX runner timeout are unchanged. Source and copied
fixture bytes are checked before/after; packs are discarded.

Run:

```
python host.py /absolute/path/to/matched/godot
python test_clients.py /absolute/path/to/matched/godot
```

## Protocol scope

- 2025-11-25: initializes with a legacy handshake, supports legacy ping, and
  keeps existing content-only tool replies. Negotiation counteroffers this
  supported legacy version if a different version is requested in initialize.
- 2026-07-28: accepts discovery and tools directly with each request's
  required metadata in `params._meta`; does not rely on prior discovery or
  handshake. Unsupported versions return `-32022` with supported/requested
  fields; malformed required metadata returns `-32602`. Successful modern
  result envelopes include completion type and server identity metadata;
  discovery and catalog have zero-TTL, private cache hints. Legacy-only
  methods are not exposed in the modern path.
- Protocol metadata is not source selection or authorization information;
  both eras share the same immutable source identity and fixed operation
  limits. The catalog does not depend on client identity/capabilities.
- This proof uses local stdio only. It is synchronous and bounded; it does
  not implement asynchronous cancellation, progress streaming, subscriptions,
  tasks, automatic retries, external SDK clients or network transports. No
  full MCP conformance, installed-client interoperability, or Windows
  claim. The fixed 32-message budget is local test policy, not a general
  modern protocol session model.

Primary protocol references (checked 2026-12-28 UTC):
- [2025-11-25 lifecycle](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)
- [2026-07-28 versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)
- [2026-07-28 base protocol](https://modelcontextprotocol.io/specification/2026-07-28/basic)
- [2026-07-28 stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)
- [2026-07-28 result caching](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching)

Two independent original local wire clients each launch the fixed host.
Both query exact source/release status and catalog; the legacy client
performs the original native release proof once, and the modern client
performs the original native diagnostics once. Tests verify identical tool
catalog, direct modern calls without discovery, metadata/error shapes,
legacy initialization, native semantic pack-only execution and diagnostics,
stale revisions, extra argument rejection, operation caps, and source
hashes. No production pack is created or retained.

## Verification (Linux, matched native editor)

Engine SHA256
`97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881`.

```
DUAL_ERA_FIXTURE_CHECKS=38 PASS legacy=12 modern=24 native_release=23 native_diagnostics=25
```
