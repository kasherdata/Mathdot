# Fixed terrain grid local stdio MCP proof

Run node test.cjs /absolute/trusted/Mathdot (or stock Godot 4.8). The host
copies only the five fixed fixture source files into an internally owned
temporary project, starts one headless local editor with fresh profile, and
offers exactly three tools on a single local stdio MCP session, protocol
2025-11-25. No caller project or resource paths, scripts, generic fields,
commands, or network endpoint. Token is local optimistic state identity, not
authorization. Read returns 4×3 native height data and history, apply accepts
one batch of 1–4 distinct typed x/z/expected/height cells; exact current token,
expected float32 stored height, bounded finite numeric replacement. JSON
numbers normalize to the native integer coordinates and float height. Typed
validator and native copy-on-write shape transaction are a standalone
EditorPlugin (not a new engine C++ class). Native PhysicsServer3D readback
verifies data and extrema. One successful transaction and stock native undo,
no save. Native phase and token gates reject stale and second transaction,
service seals on unexpected postcondition. Close verifies original and copy
file hashes, removes owned temporary directory, exits.

Actual restored Mathdot build SHA-256
97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881.
21/21 host integration checks passed. Two simultaneous requests on the same
stdio stream carry the same native revision; the serialized first commits
one edit, the stale second refuses with exact state unchanged. Native
PhysicsServer3D heights and min/max match, shared control untouched, stock
undo restores original shape identity and physical height data. No errors,
clean exit and source/copy bytes unchanged. This is not two independently
connected clients, not general terrain or arbitrary asset edits, not an
installed external client test, not real collision simulation, GPU/render
mesh, Windows or production authorization. Local disposable fixture only.

Independent root run on exact restored native review SHA97a00fb078a8dad109d4d8ee1ecd5f2f39eeff0011d6f2cbcffd64d2cd410881: third fresh run 21/21, exit0.
