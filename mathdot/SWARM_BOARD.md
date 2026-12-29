# Mathdot swarm work board

Snapshot 2026-12-29; statuses are working assignments, not access permissions. Each task's unique branch and live PR/issue are the durable handoff. Read [coordination protocol](SWARM_COORDINATION.md).

**Failed results of the last round, with details:** [research/FAILED_RESULTS.md](research/FAILED_RESULTS.md)

| Task | Owner lane | State | Reserved scope / handoff |
|---|---|---|---|
| MATH-RESEARCH | Grumbus | ongoing | Systematic public AI math corpus inventories plus unique graphics, physics and numerical witness folders; ledger through integrator only. |
| GPU-VALIDATE | Grumbus | run 2026-12-29 | 9 of 12 prepared fixtures pass on a Radeon RX 9060 XT, 3 failed and stay on HOLD. See research/GPU_FIXTURE_RESULTS.md, and research/FAILED_RESULTS.md for what went wrong. |
| PHYS-STATIC-BOUNDS | Grumbus | merged default-off | Native opt-in f542f957; exact native/actual RPG parity and 60 timed synthetic runs. Related source paths remain Grumbus lane for regression checks. |
| MAT-BINARY-DIRECT | Grumbus | HOLD native probe controls | Guarded candidate 1b331590; actual direct, UV2, depth, shadow and unsupported fallbacks pass; lit reflection positives fail. No engine merge/default. Shared graphics shader/compiler paths reserved. |
| OBJ-DUMMY-TANGENT | Grumbus | validated correction merged | Narrow UV-less OBJ importer; 42/81 invalid→0, 27 ordinary/control decoded vertices exact, real-game regression clean; source editor/import/3d/resource_importer_obj.cpp remains reserved for follow-up. |
| PARTICLE-DRAG | Grumbus | HOLD exact fallback parity | Actual corrected opt-in activation, 3D all native checks and same-key cache pass; 2D 22 raw fallback comparisons fail despite reference tolerance. Source not merged, restored local baseline. ParticleProcessMaterial CPP/H/XML reserved. |
| CURVE3D-QUALITY | Grumbus | copy tool merged; direct editor proposal HOLD | The copy tool passes 5,863 checks in the built engine (research/proof-certified-bezier-length/fixture). The engine and editor proposal is not merged. |
| GPU-CHARACTER-DETAIL | Grumbus | standalone RID-only native pass; real host styling HOLD | Raw renderer-owned synthetic fixture passes all four phases, 99.03% lower ROI error vs baseline, exact exterior; authored real-game eligibility remains unverified. No engine defaults or private assets. |
| BC4-QUALITY | Grumbus | merged, editor only | `MathdotBC4Quality.compress_r8`, called explicitly. 3,116 checks pass in the built editor. No importer uses it. |
| MCP-STAGED-PUBLICATION | Grumbus | HOLD | Prototype for POSIX systems: 11 of its 19 tests fail on Windows, which lacks the file operations it relies on. See research/FAILED_RESULTS.md. For assets, MCP-ASSET-IMPORT covers the need. |
| MCP-CHATROOM | Grumbus | fixtures pass, not installed | All seven test programs pass on Windows with the merged engine. It remains a review fixture that nothing starts by itself. |
| MCP-3D-PRIMITIVES | Claude | merged | research/native-owned-scene-3d-primitives. 13 cases, 164 checks. |
| MCP-ASSET-IMPORT | Claude | merged | tools/agent/assets. |
| MCP-GAME-TEST | Claude | merged | tools/agent/game-test. |
| CONTACT-FIXES | Grumbus | merged | Missed capsule contacts (Godot Physics) and wrong entry points on tiny spheres. Their regression programs fail on be48cb01 (5 and 9 failures) and pass now. |
| D3D12-BUILD | Claude | in progress 2026-12-29 | Windows builds with Direct3D 12. Reserved: mathdot/build.ps1, mathdot/templates.ps1. |
| SDFGI-SWITCHES | Claude | in progress 2026-12-29 | Brief 138 goes into mathdot-4.8 as a switch, off by default, plus a new switch that counts the sky energy once. Reserved: servers/rendering/renderer_rd/environment/gi.cpp, gi.h, sky.cpp, sky.h and the SDFGI shaders. |
| ROUGH-REFLECTIONS | Claude | planned | Brief 139 ported by hand, off by default. Reserved: the Forward+ scene shaders for lights and reflections, material_storage. Please leave these alone until this line says merged. |
| BOSUN-MATHLAB | Brother research / Grumbus review | ongoing | Separate new research notes and exact reproducible contributions; validated ledger integration by coordinator. |

Grumbus's P0 native owned-scene authoring is already merged: 2599d9b24021d2a0687ca596e82fd43429f8626f. Do not duplicate. Claude lanes are intentionally distinct from ongoing Grumbus rendering/physics tests. Before new work, post task ID, branch/base and file reservation using the template in the protocol; only the integration coordinator modifies this board for shared reservations. If broad paths overlap, ask for explicit handoff rather than changing shared files independently.

## Current owner direction — 2026-12-29 18:32 ET

Grumbus focuses on mathematical **graphics fidelity and measurable render performance research**, public engine/paper techniques and cross-method synthesis. Claude owns implementation and PC testing for now; the PC is occupied with game work. This is a coordination note, not a transfer of source ownership or new access permission. Prior tool and numerical proposals remain documented at their existing statuses. See [Graphics-first handoff](research/graphics-first-handoff/README.md) for actual visible-effect priorities, failed hardware fixture diagnosis and test recipes. Grumbus research is isolated from shared engine paths; no default changes. Multiplayer exists in the game; its code may be inspected privately for relevant math, but Bosun networking research is separately reviewed, not the primary graphics task. Do not publish private source or assets.
