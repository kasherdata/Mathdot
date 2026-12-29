# Bringing models, textures and sounds into a game (board task MCP-ASSET-IMPORT)

An agent, or you, makes a file in an ordinary program such as Blender and saves it in a drop folder. These tools copy it into the game, let the engine import it and say it is ready only after the engine has loaded it once. Blender stays outside the engine, and the engine itself is not changed.

## Start

```
node server.cjs <Mathdot program> <game folder> <drop folder>
```

This is an MCP server over standard input and output. Whoever starts it picks the program and both folders. A tool call names a file in the drop folder and can't reach anything else.

| Tool | What it does |
| --- | --- |
| `asset_list` | Files waiting in the drop folder, and every published version with its path, lasting ID (`uid://`) and state |
| `asset_inspect` | Loads one version and says what is in it: triangles, bones, animations, size |
| `asset_publish` | Copies, imports and loads a file as a new version. Needs the catalog's revision from `asset_list` |

A Blender file becomes a model without opening Blender's window:

```
blender -b crate.blend --python-exit-code 1 --python export_glb.py -- <drop folder>/crate.glb
```

It takes `.glb`, `.png`, `.jpg`, `.webp`, `.wav`, `.ogg` and `.mp3`, up to 256 MiB each.

## What it promises

- Every version has its own folder, `res://imported/<kind>/<name>/r<number>/`. A new version never changes an older one, so scenes that use the older one stay as they are.
- `imported/catalog.json` lists a version only after the engine has loaded it.
- If somebody else published in the meantime, the answer is `catalog_changed` and nothing is written.
- One change at a time, also between two servers. A lock left by a server that is gone is cleared.
- The state is `ready`, `changed` (the file differs from what was published), `missing` or `not_imported`.
- A file that fails is taken out again, and the answer has the engine's errors.
- A model that points at other files is refused, because such a path could lead anywhere.

## Limits

- The engine's `--import` imports everything in the game that isn't imported yet, so the first run in a big game is slow.
- Close the editor for that game first. Two programs importing into one folder can disturb each other.
- If a server is killed while it publishes, its unfinished folder stays. The next version takes the next free folder, so the number in the path can then be higher than the version.
- After a failed import, unused files can stay in `.godot/imported`. They do no harm.
- The game's autoloads run while a file is imported or inspected, with all your rights, but in a temporary home folder, so saves are left alone. Only use it with games you trust.
- It publishes with the game's own import defaults. Import options per file are not offered.
- "Ready" means that the engine can load the file, not that it looks or sounds right.

## Test

```
node test.cjs <Mathdot program> [<Blender program>]
```

7 tests, about 40 seconds. The last one goes from a Blender file to a loaded model and needs Blender.

## Handoff

```text
Task ID: MCP-ASSET-IMPORT
Swarm / responsible agent: Claude
Status: review
Base commit and branch: be48cb01, review/claude-mcp-asset-import
Reserved source paths: mathdot/tools/agent/assets/, mathdot/tools/agent/mcp_stdio.cjs
Other affected shared paths: none. No editor registration was needed. mcp_stdio.cjs is the same file in review/claude-mcp-game-test
Goal: headless import, readiness, lasting IDs, versions that never change, Blender outside the engine
Non-goals: editor panels, per-file import options, deleting versions
Actual tests: node test.cjs with the Windows editor built from d58d013 and Blender 5.3: 6 of 6 passed
Known limitations and refusals: see Limits
Next action: Grumbus reviews and merges
```
