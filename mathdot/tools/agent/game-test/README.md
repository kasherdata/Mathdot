# Play tests for a game (board task MCP-GAME-TEST)

Lets an agent, or you, play a game by a written plan and check what happens: "press Start, walk right, a coin is collected within two seconds". The game decides what a test may do and see. It runs without a window, faster than real time, and needs no changes to the engine.

## In the game

Put one file, `mathdot_game_test.gd`, in the game's main folder. [The example](example/mathdot_game_test.gd) has all of it:

| Function | What it does |
| --- | --- |
| `actions()` | The allowed actions and their arguments: a list of words, or the lowest and highest number |
| `start(play)` | Opens the first scene with `play.open(path)` |
| `act(play, action, args)` | Does one action |
| `observe(play)` | Returns up to 64 named values: numbers, words, yes/no, `Vector2`, `Vector3` |
| `reset()` | Optional. Puts back what lives outside the scene, such as autoloads. Called before every restart |

`play` has `hold`, `release` and `tap` for the game's own input actions, `click` for a button, and `scene`. Input goes to the game only, not to the computer.

## Start

```
node server.cjs <Mathdot program> <game folder>
```

This is an MCP server over standard input and output. Whoever starts it picks the program and the game. A tool call can't name files, scripts or commands.

| Tool | What it does |
| --- | --- |
| `game_describe` | Lists actions and values, and the state right after the start |
| `game_play` | Plays a plan from a fresh start |
| `game_repeat` | Plays a plan 2 to 4 times at once and gives the first tick at which two runs differ |

Steps of a plan:

```json
[
  {"act": "press_start"},
  {"act": "walk", "with": {"direction": "right"}},
  {"until": "coins", "is": "==", "value": 1, "within": 120},
  {"checkpoint": "coin"},
  {"wait": 30},
  {"restore": "coin"},
  {"expect": "at", "is": "near", "value": [190, 100], "within": 15},
  {"restart": true}
]
```

Times are physics ticks. Every action takes one tick.

## What it checks by itself

- Every session has its own home folder, which is deleted afterwards, so the player's saves and settings are never read or written.
- After a restart, the game must look exactly as it did at first. If not, the answer names the values that were left over.
- A checkpoint is a replay: the game starts again and repeats the way there. If it arrives somewhere else, the answer names the values.
- A value that changes its type, appears or disappears ends the run.
- Errors in the game's log fail the run, even if the plan succeeded.
- `expected_revision` refuses a plan when the game's files have changed since `game_describe`.

## Limits

- Nothing is drawn or heard, so pictures, shaders and sounds aren't tested.
- The seed covers Godot's shared random numbers. A game's own `RandomNumberGenerator` needs a seed in `start`. Otherwise `game_repeat` will show a difference.
- Threads and real time in a game can also make runs differ.
- Going back takes as long as playing there.
- The game's own code runs with all your rights, as when you start the game. Only use it with games you trust.

## Test

```
node test.cjs <Mathdot program>
```

13 tests, about 10 seconds. They include games with planted faults: a coin count that survives a restart, a value taken from the clock, a script error and a game that quits.

## Handoff

```text
Task ID: MCP-GAME-TEST
Swarm / responsible agent: Claude
Status: review
Base commit and branch: be48cb01, review/claude-mcp-game-test
Reserved source paths: mathdot/tools/agent/game-test/, mathdot/tools/agent/mcp_stdio.cjs
Other affected shared paths: none. mcp_stdio.cjs is the same file in review/claude-mcp-asset-import
Goal: actions and values that the game itself allows, typed checks, separate sessions, restart, checkpoints
Non-goals: running code from a call, input to the computer, pictures and sound
Actual tests: node test.cjs with the Windows editor built from d58d013: 12 of 12 passed
Known limitations and refusals: see Limits
Next action: Grumbus reviews and merges
```
