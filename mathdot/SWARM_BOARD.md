# Mathdot swarm work board

Snapshot 2026-12-28; statuses are working assignments, not access permissions. Each task's unique branch and live PR/issue are the durable handoff. Read [coordination protocol](SWARM_COORDINATION.md).

| Task | Owner lane | State | Reserved scope / handoff |
|---|---|---|---|
| MATH-RESEARCH | Grumbus | ongoing | Unique research folders; public proof/math, graphics, physics, numerical validation; research ledger through integrator only. |
| GPU-VALIDATE | Grumbus | ongoing | Owner-authorized local Radeon, isolated tests; avoid simultaneous renderer benchmarks. |
| PHYS-STATIC-BOUNDS | Grumbus | review | `servers/rendering/renderer_rd/storage_rd/mesh_storage.cpp/.h`, related setting/docs, diagnostic native bit parity; default-off, no merge unless actual regression and performance gates pass. |
| MAT-BINARY-DIRECT | Grumbus | review | Native lighting preflight, narrow explicit shared-roughness directional-only design; shared material shader/compiler files require integrator reservation. |
| MCP-CHATROOM | Grumbus | local MCP + native owner snapshot fixture passed; live refresh pending | New project-owned local transcript and task/resource coordination prototype in unique research path, informational only and isolated; no generic network bridge. |
| MCP-3D-PRIMITIVES | Claude | available when owner starts second swarm | Review-owned primitive 3D meshes plus collision shape/resource lifecycle on explicit blank-scene authoring; coordinate changes to already merged MathdotOwnedScene and shared registration/UndoRedo. Add only bounded typed descriptors/native validation. |
| MCP-ASSET-IMPORT | Claude | available | Headless asset import and readiness, typed resource IDs, safe catalog revision/copy-on-write, ordinary Blender workflow outside engine. Coordinate any shared editor registration paths. |
| MCP-GAME-TEST | Claude | available | Game-owned finite actions and semantic observations, typed assertions, isolated playtest sessions/restart/checkpoints; no arbitrary source eval or OS/global input. Existing scoped event/viewport fixture evidence in wishlist. |
| BOSUN-MATHLAB | Brother research / Grumbus review | ongoing | Separate new research notes and exact reproducible contributions; validated ledger integration by coordinator. |

Grumbus's P0 native owned-scene authoring is already merged: 2599d9b24021d2a0687ca596e82fd43429f8626f. Do not duplicate. Claude lanes are intentionally distinct from ongoing Grumbus rendering/physics tests. Before new work, post task ID, branch/base and file reservation using the template in the protocol; only the integration coordinator modifies this board for shared reservations. If broad paths overlap, ask for explicit handoff rather than changing shared files independently.
