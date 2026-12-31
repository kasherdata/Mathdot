# 3D shapes and collisions in an owned scene (board task MCP-3D-PRIMITIVES)

`MathdotOwnedScene` could build 2D rectangles, labels and empty 3D nodes. Now it can also build a small 3D level: floors, ramps, walls, a player's body, goals, a camera and a light. Everything still goes through the same single `apply`, one undo step and one save.

## New kinds

All take `kind`, `name`, `parent`, `position` (metres, up to 100 each way) and `rotation` (radians, up to 6.2832 each way).

| Kind | Further fields | Becomes |
| --- | --- | --- |
| `mesh3d` | `shape`, `size`, `color` | `MeshInstance3D` with a mesh and a material of its own |
| `collision3d` | `shape`, `size` | `CollisionShape3D` with a shape of its own. Needs a body or an area as its parent |
| `static_body3d`, `character_body3d`, `area3d` | | The body or area. It may hold meshes and collisions |
| `camera3d` | | `Camera3D` |
| `light3d` | `color` | `DirectionalLight3D` |

`shape` is `box`, `sphere`, `capsule` or `cylinder`, and for meshes also `plane`. `size` is the box around the shape, from 0.01 to 100 metres, so a mesh and a collision with the same words have the same size. A plane has height 0. Round shapes need equal width and depth, a sphere equal height, too, and a capsule is at least as high as it is wide. Colors are opaque. A scene can have up to 64 entries instead of 16. [course.json](course.json) is a complete example.

## Rules

- No file, script or resource from outside can get in. The class makes every mesh, material and shape itself and never shares one between nodes.
- Before every step it compares each resource with what it made: the same object, the same class, the same stored values. A changed size, a swapped or shared resource, an added texture, a material override or a changed collision layer stops the session, and nothing is saved.
- After saving, the file is read again and compared, without the resources' own numbers, because those differ in every session.

## Test

```
node test.cjs <absolute path to the Mathdot editor>
```

13 cases, four at a time: save, a full scene of 64 entries, undo, and ten kinds of tampering. The saved levels are then played with real physics: the body falls, stands on the floor and touches the goal.

The older suites cover the older kinds: `native-owned-scene-authoring/test.cjs`, `native-owned-scene-local-host/test.cjs`, and `native-owned-scene-stdio-host/protocol-test.cjs` and `client.cjs`.

Windows, editor built from be48cb01 with this change:

| Suite | Result |
| --- | --- |
| This folder | 13 of 13 cases, 164 checks, 11 seconds |
| `native-owned-scene-authoring/test.cjs` | 13 of 13 cases, 283 checks |
| `native-owned-scene-local-host/test.cjs` | 5 of 5 cases, 154 checks |
| `native-owned-scene-stdio-host/protocol-test.cjs` | 79 checks, 32 of them refused requests |
| `native-owned-scene-stdio-host/client.cjs`, now with 3D entries | 4 of 4 runs |

## Limits

- One `apply` per session, as before. Changing a saved level means building it again.
- No joints, rigid bodies, navigation, textures, imported meshes, collision layers or light settings.
- Nested bodies are refused. A collision outside a body is refused.
- Nothing is drawn in the tests, so colors and light were compared as values, not seen.

## Handoff

```text
Task ID: MCP-3D-PRIMITIVES
Swarm / responsible agent: Claude
Status: review
Base commit and branch: be48cb01, review/claude-mcp-3d-primitives
Reserved source paths: modules/mathdot/mathdot_owned_scene.cpp and its class guide, this folder
Other affected shared paths: protocol.cjs and server.cjs of the stdio host, adapter.gd of the local host (new kinds, 64 entries). No change to registration or to the editor's undo manager
Goal: primitive meshes and collisions whose resources belong to the scene and are checked like its nodes
Non-goals: general resources, scripts, editing an existing scene
Actual tests: see Test
Known limitations and refusals: see Limits
Next action: Grumbus reviews and merges
```
